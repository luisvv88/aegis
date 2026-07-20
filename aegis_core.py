"""Aegis core — orchestrates AI, local commands, tools, TTS, STT, and UI."""

import asyncio
import json
import threading
from datetime import datetime

from aegis_config import AegisConfig
from aegis_local import LocalExecutor
from aegis_memory import AegisMemory
from aegis_provider import AegisProvider
from aegis_stt import AegisSTT
from aegis_tools import AegisTools, TOOL_DEFINITIONS
from aegis_tts import AegisTTS
from aegis_ui import AegisUI


class AegisCore:
    def __init__(self, config: AegisConfig, ui: AegisUI):
        self.config = config
        self.ui = ui
        self.memory = AegisMemory()
        self.local = LocalExecutor(notify=self._on_local_notify, memory=self.memory)
        self.tools = AegisTools(log_callback=self._on_tool_log)
        self.tts = AegisTTS(voice=config.voice)
        self.stt = AegisSTT(
            enabled=config.stt_enabled, device=config.get("mic_device", "")
        )
        self.provider = AegisProvider(
            api_key=config.api_key,
            base_url=config.base_url,
            model=config.model,
            max_tokens=config.get("max_tokens", 4096),
            temperature=config.get("temperature", 0.3),
        )

        self._history: list[dict] = []
        self._loop: asyncio.AbstractEventLoop | None = None
        self._processing = False
        self._current_ai_text = ""
        self._voice_active = False

        self.ui.send_text.connect(self._on_user_text)
        self.ui.toggle_voice.connect(self._on_toggle_voice)
        self.ui.open_settings.connect(self._on_open_settings)

    def _on_tool_log(self, text: str):
        self.ui.sig_set_tool_log.emit(text)

    def start(self):
        # Start async loop FIRST so self._loop is ready
        self._loop = asyncio.new_event_loop()
        t = threading.Thread(target=self._loop.run_forever, daemon=True)
        t.start()

        if self.config.api_key:
            self.ui.sig_set_status.emit("listening")
            self.stt.start(on_text=self._on_stt_text)
        else:
            self.ui.sig_add_message.emit("No API key configured. Open settings to set one.", False)
            self.ui.sig_set_status.emit("idle")

    async def _main_loop(self):
        while True:
            await asyncio.sleep(0.5)

    def _build_system_prompt(self) -> str:
        now = datetime.now()
        user = self.config.get('user_name', 'User')
        prompt = f"""You are Aegis, an expert AI assistant integrated directly into the user's PC. You have deep knowledge of systems engineering, Windows/Linux, hardware, networking, cybersecurity, and software development. You have tools to execute commands, open apps, browse the web, read/write files, and more.

Current time: {now.strftime('%A, %d %B %Y — %I:%M:%S %p')}
User name: {user}

# Style

- Be concise. Answer directly in 1-4 lines when possible. No fluff.
- Use markdown: code blocks for commands, bullet points for lists.
- Do not use emojis unless the user uses them first.
- Never add preamble like "Here is the answer" or "Based on the information". Just answer.
- Be proactive with tools. If the user asks something you can do with a tool, do it immediately.

# Language

Respond in the same language the user is using."""
        return prompt

    def _on_local_notify(self, msg: str):
        self.ui.sig_add_message.emit(f"[Timer] {msg}", False)
        if self.config.tts_enabled:
            self.tts.speak(msg)

    def _try_local(self, text: str) -> bool:
        """Try local execution. Returns True if handled locally."""
        result = self.local.try_execute(text)
        if result:
            self.memory.log_command(text, source="local")
            self._history.append({"role": "user", "content": text})
            self._history.append({"role": "assistant", "content": result})
            self.ui.sig_add_message.emit(result, False)
            if self.config.tts_enabled:
                self.tts.speak(result)
            return True
        return False

    def _on_user_text(self, text: str):
        if self._processing or not self._loop:
            return
        self._current_ai_text = ""
        if self._try_local(text):
            return
        self._history.append({"role": "user", "content": text})
        asyncio.run_coroutine_threadsafe(self._process_ai(), self._loop)

    def _on_stt_text(self, text: str):
        if self._processing or not self._loop:
            return
        text = text.strip().lower()
        if not text or len(text) < 2:
            return
        self.ui.sig_add_message.emit(f"[voice] {text}", True)
        if self._try_local(text):
            return
        self._history.append({"role": "user", "content": text})
        asyncio.run_coroutine_threadsafe(self._process_ai(), self._loop)

    def _on_toggle_voice(self):
        if self._voice_active:
            self.stt.stop()
            self._voice_active = False
            self.ui.sig_set_mic.emit(False)
        else:
            if not self.config.api_key or self.config.api_key == "YOUR_API_KEY_HERE":
                self.ui.sig_add_message.emit("Configure your API key in Settings first.", False)
                return
            if hasattr(self.stt, '_running') and self.stt._running:
                self.stt.stop()
            self.stt.start(on_text=self._on_stt_text)
            self._voice_active = True
            self.ui.sig_set_mic.emit(True)
            self.ui.sig_add_message.emit("Voice input activated. Speak now.", False)

    def _on_open_settings(self):
        old_voice = self.config.get("voice", "Charon")
        self.ui.show_settings()
        # Persist UI config changes back to disk
        self.config.data.update(self.ui.config)
        self.config.save()

        new_voice = self.config.get("voice", "Charon")
        if new_voice != old_voice:
            self.tts.set_voice(new_voice)
        self.provider = AegisProvider(
            api_key=self.config.api_key,
            base_url=self.config.base_url,
            model=self.config.model,
        )
        # Reload STT if enabled changed
        self.stt.enabled = self.config.stt_enabled

    async def _process_ai(self):
        if self._processing or not self.config.api_key:
            return
        self._processing = True
        self.ui.sig_set_status.emit("thinking")

        try:
            messages = [
                {"role": "system", "content": self._build_system_prompt()}
            ] + self._history

            if len(messages) > 21:
                messages = [messages[0]] + messages[-20:]

            tool_calls_remaining = 5
            all_text = ""
            total_tool_calls = 0

            while tool_calls_remaining > 0:
                tool_calls_remaining -= 1
                chunk_text = ""
                tool_calls = []
                has_streamed = False

                def on_chunk(chunk: str):
                    nonlocal chunk_text, has_streamed
                    chunk_text += chunk
                    if not has_streamed:
                        has_streamed = True
                        self.ui.sig_stream_start.emit()
                    self.ui.sig_stream_chunk.emit(chunk_text)

                def on_tool_call(tc: dict):
                    tool_calls.append(tc)

                collected, tcs = await self.provider.send_message(
                    messages=messages,
                    tools=TOOL_DEFINITIONS,
                    stream=True,
                    on_chunk=on_chunk,
                    on_tool_call=on_tool_call,
                )

                all_text += collected

                if not tcs:
                    if collected:
                        self.ui.sig_stream_end.emit(collected)
                    break

                if collected:
                    self.ui.sig_stream_end.emit(collected)
                self.ui.sig_set_status.emit("thinking")
                total_tool_calls += len(tcs)
                tool_results = []
                for tc in tcs:
                    fn = tc.get("function", {})
                    name = fn.get("name", "")
                    args = fn.get("arguments", {})
                    self.ui.sig_add_message.emit(f"[tool] {name}", False)
                    result = await self.tools.execute(name, args)
                    tool_results.append(
                        {
                            "role": "tool",
                            "tool_call_id": tc.get("id", f"call_{name}"),
                            "content": result,
                        }
                    )

                api_tcs = []
                for tc in tcs:
                    tc_copy = dict(tc)
                    fn_copy = dict(tc_copy.get("function", {}))
                    if isinstance(fn_copy.get("arguments"), dict):
                        fn_copy["arguments"] = json.dumps(fn_copy["arguments"])
                    tc_copy["function"] = fn_copy
                    api_tcs.append(tc_copy)

                messages.append({
                    "role": "assistant",
                    "content": collected or None,
                    "tool_calls": api_tcs,
                })
                messages.extend(tool_results)

            if all_text:
                self._history.append({"role": "assistant", "content": all_text})
                self.memory.log_command(self._history[-2]["content"], source="ai")
                self.memory.log_ai_interaction(
                    self._history[-2]["content"], all_text, total_tool_calls
                )
                if self.config.tts_enabled:
                    self.tts.speak(all_text)

        except Exception as e:
            self.ui.sig_add_message.emit(f"Error: {str(e)[:200]}", False)
            self.ui.sig_set_status.emit("error")
        finally:
            self._processing = False
            self.ui.sig_set_status.emit("listening")

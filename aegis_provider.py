"""Nova AI provider — OpenAI-compatible streaming with tool calling."""

import json
from typing import Callable

import httpx


class AegisProvider:
    def __init__(
        self,
        api_key: str,
        base_url: str = "https://openrouter.ai/api/v1",
        model: str = "deepseek/deepseek-v4-flash",
        max_tokens: int = 4096,
        temperature: float = 0.3,
    ):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        self._client = httpx.Client(timeout=120)
        self._async_client = httpx.AsyncClient(timeout=120)

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/nova-ai",
            "X-Title": "Aegis",
        }

    async def send_message(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
        stream: bool = True,
        on_chunk: Callable[[str], None] | None = None,
        on_tool_call: Callable[[dict], None] | None = None,
        timeout: float = 60.0,
    ) -> tuple[str, list[dict]]:
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
            "stream": stream,
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        collected_text = ""
        tool_calls_buf: dict[int, dict] = {}
        tool_calls_result: list[dict] = []

        try:
            async with self._async_client.stream(
                "POST",
                f"{self.base_url}/chat/completions",
                headers=self._headers(),
                json=payload,
                timeout=httpx.Timeout(timeout),
            ) as resp:
                if resp.status_code != 200:
                    error_text = await resp.aread()
                    raise RuntimeError(
                        f"API {resp.status_code}: {error_text[:200].decode()}"
                    )

                async for line in resp.aiter_lines():
                    if not line or line.startswith(":"):
                        continue
                    if not line.startswith("data: "):
                        continue

                    data_str = line[6:].strip()
                    if data_str == "[DONE]":
                        break

                    try:
                        chunk = json.loads(data_str)
                    except json.JSONDecodeError:
                        continue

                    delta = chunk.get("choices", [{}])[0].get("delta", {})

                    if content := delta.get("content"):
                        collected_text += content
                        if on_chunk:
                            on_chunk(content)

                    if tc_list := delta.get("tool_calls"):
                        for tc in tc_list:
                            idx = tc.get("index", 0)
                            fn = tc.get("function", {})
                            if idx not in tool_calls_buf:
                                tool_calls_buf[idx] = {
                                    "id": tc.get("id", f"call_{idx}"),
                                    "type": "function",
                                    "function": {
                                        "name": fn.get("name", ""),
                                        "arguments": fn.get("arguments", ""),
                                    },
                                }
                            else:
                                buf = tool_calls_buf[idx]["function"]
                                if fn.get("name"):
                                    buf["name"] += fn["name"]
                                if fn.get("arguments"):
                                    buf["arguments"] += fn["arguments"]

                    finish = chunk.get("choices", [{}])[0].get("finish_reason")
                    if finish == "tool_calls":
                        for tc in tool_calls_buf.values():
                            try:
                                tc["function"]["arguments"] = json.loads(
                                    tc["function"]["arguments"]
                                )
                            except (json.JSONDecodeError, KeyError):
                                pass
                            tool_calls_result.append(tc)
                            if on_tool_call:
                                on_tool_call(tc)

                    if finish in ("stop", "tool_calls"):
                        break
        except httpx.TimeoutException:
            raise RuntimeError(f"Request timed out after {timeout}s")

        return collected_text, tool_calls_result

    def close(self):
        self._client.close()

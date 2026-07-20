"""Nova TTS — edge-tts voice output."""

import asyncio
import os
import tempfile
import threading

import edge_tts
import sounddevice as sd
import soundfile as sf

VOICES = {
    "Aoede": "es-MX-DaliaNeural",
    "Kore": "es-ES-ElviraNeural",
    "Leda": "es-US-PalomaNeural",
    "Zephyr": "es-ES-AlvaroNeural",
    "Charon": "es-MX-JorgeNeural",
    "Puck": "es-ES-ArnauNeural",
    "Fenrir": "es-MX-BeatrizNeural",
    "Orus": "es-ES-TeoNeural",
    "Claude": "en-US-JennyNeural",
}


class AegisTTS:
    def __init__(self, voice: str = "Charon", rate: str = "+15%"):
        self.voice_name = voice
        self.voice_id = VOICES.get(voice, "es-MX-JorgeNeural")
        self.rate = rate
        self._playing = False

    @property
    def is_playing(self) -> bool:
        return self._playing

    def set_voice(self, voice: str):
        self.voice_name = voice
        self.voice_id = VOICES.get(voice, "es-MX-JorgeNeural")

    def speak(self, text: str, on_done: callable = None):
        async def _run():
            try:
                communicate = edge_tts.Communicate(
                    text, voice=self.voice_id, rate=self.rate
                )
                audio_data = bytearray()
                async for chunk in communicate.stream():
                    if chunk["type"] == "audio":
                        audio_data.extend(chunk["data"])

                if not audio_data:
                    if on_done:
                        on_done()
                    return

                tmp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
                tmp.write(audio_data)
                tmp.close()

                data, samplerate = sf.read(tmp.name)
                os.unlink(tmp.name)

                self._playing = True
                sd.play(data, samplerate)
                sd.wait()
                self._playing = False

                if on_done:
                    on_done()
            except Exception as e:
                print(f"[Aegis TTS] Error: {e}")
                self._playing = False
                if on_done:
                    on_done()

        def _thread():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(_run())
            loop.close()

        threading.Thread(target=_thread, daemon=True).start()

    def stop(self):
        sd.stop()
        self._playing = False

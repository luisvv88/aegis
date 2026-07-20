"""Nova STT — voice input via Vosk (offline)."""

import json
import os
import queue
import threading
import time
from pathlib import Path

import numpy as np
import sounddevice as sd

SAMPLE_RATE = 16000
CHUNK_SIZE = 512
SILENCE_TIMEOUT = 1.8


def ensure_vosk_model(model_dir: str = "config/vosk_model"):
    model_path = Path(model_dir)
    if model_path.exists():
        return model_path
    print("[Aegis STT] Downloading Vosk model...")
    import urllib.request
    import zipfile
    import shutil

    url = "https://alphacephei.com/vosk/models/vosk-model-small-es-0.42.zip"
    zip_path = "vosk_model.zip"
    urllib.request.urlretrieve(url, zip_path)
    with zipfile.ZipFile(zip_path, "r") as z:
        z.extractall("config")
    extract_path = Path("config/vosk-model-small-es-0.42")
    if extract_path.exists():
        shutil.move(str(extract_path), str(model_path))
    os.remove(zip_path)
    return model_path


class AegisSTT:
    def __init__(self, enabled: bool = True, device: str = ""):
        self.enabled = enabled
        self.device = device
        self._recognizer = None
        self._running = False
        self._on_text = None
        self._last_voice = 0.0
        self._pending = ""
        self._init_vosk()

    def _init_vosk(self):
        if not self.enabled:
            return
        try:
            import vosk

            model_path = ensure_vosk_model()
            model = vosk.Model(str(model_path))
            self._recognizer = vosk.KaldiRecognizer(model, SAMPLE_RATE)
            print("[Aegis STT] Vosk loaded")
        except Exception as e:
            print(f"[Aegis STT] Vosk init failed: {e}")
            self.enabled = False

    def start(self, on_text: callable):
        if self._running:
            return
        self._on_text = on_text
        if not self.enabled or not self._recognizer:
            return
        self._running = True

        def _callback(indata, frames, time_info, status):
            if not self._running:
                return
            now = time.time()
            rms = float(np.sqrt(np.mean(indata.astype(np.float32) ** 2))) / 32768.0
            if rms > 0.008:
                self._last_voice = now

            audio_data = indata.tobytes()
            if self._recognizer.AcceptWaveform(audio_data):
                res = json.loads(self._recognizer.Result())
                text = res.get("text", "").strip()
                if text:
                    self._pending = text

            if self._pending and (now - self._last_voice) > SILENCE_TIMEOUT:
                text = self._pending
                self._pending = ""
                if text and self._on_text:
                    self._on_text(text)

        self._stream = sd.InputStream(
            device=int(self.device) if self.device.isdigit() else None,
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="int16",
            blocksize=CHUNK_SIZE,
            callback=_callback,
        )
        self._stream.start()

    def stop(self):
        self._running = False
        if hasattr(self, "_stream"):
            self._stream.stop()
            self._stream.close()

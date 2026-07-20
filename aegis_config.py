import json
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config" / "config.json"


class AegisConfig:
    def __init__(self):
        self.data = self._load()

    def _load(self) -> dict:
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        data = {}
        if CONFIG_PATH.exists():
            try:
                data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {
            "api_key": os.environ.get("OPENROUTER_API_KEY", data.get("api_key", "")),
            "base_url": data.get("base_url", "https://openrouter.ai/api/v1"),
            "model": data.get("model", "deepseek/deepseek-v4-flash"),
            "max_tokens": data.get("max_tokens", 4096),
            "temperature": data.get("temperature", 0.3),
            "voice": data.get("voice", "Charon"),
            "theme": data.get("theme", "dark"),
            "stt_enabled": data.get("stt_enabled", True),
            "tts_enabled": data.get("tts_enabled", True),
            "mic_device": data.get("mic_device", ""),
            "speaker_device": data.get("speaker_device", ""),
            "timezone": data.get("timezone", "America/Bogota"),
            "user_name": data.get("user_name", ""),
        }

    def save(self):
        CONFIG_PATH.write_text(json.dumps(self.data, indent=2), encoding="utf-8")

    def get(self, key: str, default=None):
        return self.data.get(key, default)

    def set(self, key: str, value):
        if key == "api_key":
            os.environ["OPENROUTER_API_KEY"] = value
        self.data[key] = value
        self.save()

    @property
    def api_key(self) -> str:
        return os.environ.get("OPENROUTER_API_KEY") or self.data.get("api_key", "")

    @property
    def base_url(self) -> str:
        return self.data.get("base_url", "https://openrouter.ai/api/v1")

    @property
    def model(self) -> str:
        return self.data.get("model", "deepseek/deepseek-v4-flash")

    @property
    def voice(self) -> str:
        return self.data.get("voice", "Charon")

    @property
    def stt_enabled(self) -> bool:
        return self.data.get("stt_enabled", True)

    @property
    def tts_enabled(self) -> bool:
        return self.data.get("tts_enabled", True)

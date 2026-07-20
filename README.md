# Aegis — AI Desktop Assistant

**Aegis** is an expert AI assistant for Windows with voice and text interaction, powered by DeepSeek V4 Flash via OpenRouter. It features offline speech recognition (Vosk), natural TTS (edge-tts), and a suite of system tools for PC automation.

---

## Features

- **Chat interface** — PyQt6 modern UI with dark/light/purple themes
- **Voice input** — Offline STT via Vosk (Spanish model included)
- **Voice output** — edge-tts with 9 Spanish/English voices
- **Tool calling** — AI can execute commands, open apps/websites/files, search the web, manage reminders, and more
- **Streaming responses** — Real-time token-by-token output
- **Persistent config** — Settings saved to `config/config.json`
- **API key via env** — No secrets in code, uses `OPENROUTER_API_KEY`

---

## Requirements

- Python 3.12+
- Windows 10/11 (sounddevice requires Windows)
- Microphone (optional, for voice input)

---

## Installation

```bash
cd Aegis
pip install -r requirements.txt
```

### Vosk Model

Download a Vosk model and place it at `config/vosk_model/`. For Spanish:

```bash
# The app auto-downloads it on first run if missing.
# Or manually download from:
# https://alphacephei.com/vosk/models/vosk-model-small-es-0.42.zip
# Extract to: config/vosk_model/
```

### API Key

Set your OpenRouter API key as an environment variable:

```bash
set OPENROUTER_API_KEY=sk-or-v1-your-key-here
```

Or put it in `config/config.json` (this file is gitignored).

---

## Usage

```bash
python main.py
```

### Text Input
Type in the chat box and press Enter. Aegis responds with streaming text.

### Voice Input
Click the 🎤 button and speak. Aegis transcribes offline via Vosk and processes your request. Click again to stop.

### Settings
Click the ⚙ gear icon to configure:
- API key, base URL, model
- Voice (TTS)
- Theme (dark/light/purple)
- Voice input/output toggles
- Your name

---

## Tools

Aegis can use these tools via AI function calling:

| Tool | Description |
|------|-------------|
| `web_search` | Search the web via DuckDuckGo |
| `open_website` | Open a URL in the default browser |
| `open_app` | Launch applications (Chrome, VS Code, Notepad, etc.) |
| `open_folder` | Open system folders (Downloads, Desktop, Documents, etc.) |
| `run_command` | Execute terminal commands |
| `list_files` | List directory contents |
| `read_file` | Read file contents |
| `write_file` | Write content to a file |
| `set_reminder` | Set a timed reminder |
| `calculate` | Evaluate mathematical expressions |
| `get_time` | Get current date and time |

---

## System Prompt

Aegis uses a master prompt that makes it behave as an expert-level computer assistant with deep knowledge across hardware, OS, networking, programming, cybersecurity, and AI. It always responds in the user's language with structured diagnosis and solutions.

---

## Project Structure

```
Aegis/
├── main.py                 # Entry point
├── aegis_config.py         # Configuration manager (env + JSON)
├── aegis_core.py           # Orchestrator (AI + tools + voice)
├── aegis_provider.py       # OpenRouter streaming client
├── aegis_stt.py            # Vosk offline speech-to-text
├── aegis_tts.py            # edge-tts voice output
├── aegis_tools.py          # Tool definitions and execution
├── aegis_ui.py             # PyQt6 chat interface
├── config/
│   ├── config.json         # Persisted settings (gitignored)
│   └── vosk_model/         # Vosk offline model (gitignored)
├── .env.example            # API key template
├── requirements.txt
└── README.md
```

---

## Model

Default model: `deepseek/deepseek-v4-flash` via OpenRouter.

You can change the model, base URL, and API key in Settings.

---

## License

MIT

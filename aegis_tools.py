"""Nova tools — definitions and execution for AI function calling."""

import json
import os
import subprocess
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "get_time",
            "description": "Get the current date and time.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Search the web for information.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query"}
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "open_website",
            "description": "Open a website in the default browser.",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "Website URL"}
                },
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "open_app",
            "description": "Open an application on the computer.",
            "parameters": {
                "type": "object",
                "properties": {
                    "app_name": {
                        "type": "string",
                        "description": "Application name (e.g. 'notepad', 'chrome', 'spotify')",
                    }
                },
                "required": ["app_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "Run a terminal command.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "Command to execute"},
                    "timeout": {
                        "type": "integer",
                        "description": "Timeout in seconds (default: 30)",
                    },
                },
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List files in a directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Directory path (default: current directory)",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read the contents of a file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path"}
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write content to a file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path"},
                    "content": {"type": "string", "description": "Content to write"},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "set_reminder",
            "description": "Set a reminder (prints to console — implement actual notifications).",
            "parameters": {
                "type": "object",
                "properties": {
                    "message": {"type": "string", "description": "Reminder message"},
                    "seconds": {
                        "type": "integer",
                        "description": "Seconds from now",
                    },
                },
                "required": ["message", "seconds"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "Evaluate a mathematical expression.",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "Math expression (e.g., '2 + 2 * 3')",
                    }
                },
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "open_folder",
            "description": "Open a system folder in Explorer. Understands names like 'downloads', 'desktop', 'documents', 'music', 'pictures', 'videos', 'home', 'temp', or a full path.",
            "parameters": {
                "type": "object",
                "properties": {
                    "folder": {
                        "type": "string",
                        "description": "Folder name or path (e.g. 'downloads', 'C:/Users/Public')",
                    }
                },
                "required": ["folder"],
            },
        },
    },
]


class ToolResult:
    def __init__(self, success: bool, message: str, data: Any = None):
        self.success = success
        self.message = message
        self.data = data


class AegisTools:
    def __init__(self, log_callback: Callable[[str], None] | None = None):
        self.log = log_callback or print

    async def execute(self, tool_name: str, args: dict) -> str:
        handler = getattr(self, f"cmd_{tool_name}", None)
        if not handler:
            return json.dumps({"error": f"Unknown tool: {tool_name}"})

        try:
            result = await handler(**args)
            return json.dumps({"result": result.message, "data": result.data})
        except Exception as e:
            return json.dumps({"error": str(e)})

    async def cmd_get_time(self) -> ToolResult:
        now = datetime.now()
        return ToolResult(True, now.strftime("%A, %d %B %Y — %I:%M:%S %p"))

    async def cmd_web_search(self, query: str) -> ToolResult:
        self.log(f"🔍 Searching: {query}")
        try:
            import requests
            from urllib.parse import quote

            url = f"https://html.duckduckgo.com/html/?q={quote(query)}"
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            resp = requests.get(url, headers=headers, timeout=10)
            if resp.status_code != 200:
                return ToolResult(False, f"Search failed: {resp.status_code}")

            from bs4 import BeautifulSoup

            soup = BeautifulSoup(resp.text, "html.parser")
            results = []
            for r in soup.select(".result")[:5]:
                title = r.select_one(".result__title")
                snippet = r.select_one(".result__snippet")
                if title:
                    results.append(
                        f"- {title.get_text(strip=True)}: {snippet.get_text(strip=True) if snippet else ''}"
                    )
            if not results:
                return ToolResult(True, "No results found.")
            return ToolResult(True, "\n".join(results))
        except Exception as e:
            return ToolResult(False, f"Search error: {e}")

    async def cmd_open_website(self, url: str) -> ToolResult:
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        webbrowser.open(url)
        return ToolResult(True, f"Opened {url}")

    async def cmd_open_app(self, app_name: str) -> ToolResult:
        KNOWN = {
            "chrome": "chrome",
            "firefox": "firefox",
            "brave": "brave",
            "edge": "msedge",
            "notepad": "notepad",
            "calculator": "calc",
            "spotify": "spotify",
            "discord": "discord",
            "code": "code",
            "vscode": "code",
            "terminal": "cmd",
            "cmd": "cmd",
            "powershell": "powershell",
        }
        exe = KNOWN.get(app_name.lower().strip(), app_name)
        try:
            os.startfile(exe)
        except AttributeError:
            subprocess.Popen(["start", exe], shell=True)
        except Exception:
            try:
                subprocess.Popen(["start", exe], shell=True)
            except Exception:
                pass
        return ToolResult(True, f"Opening {app_name}")

    @staticmethod
    def _resolve_folder(name: str) -> str:
        known = {
            "downloads": Path.home() / "Downloads",
            "descargas": Path.home() / "Downloads",
            "desktop": Path.home() / "Desktop",
            "escritorio": Path.home() / "Desktop",
            "documents": Path.home() / "Documents",
            "documentos": Path.home() / "Documents",
            "music": Path.home() / "Music",
            "musica": Path.home() / "Music",
            "pictures": Path.home() / "Pictures",
            "imagenes": Path.home() / "Pictures",
            "videos": Path.home() / "Videos",
            "home": Path.home(),
        }
        key = name.strip().lower().replace("\\", "/").rstrip("/")
        if key in known:
            return str(known[key])
        p = Path(name).expanduser().resolve()
        if p.exists():
            return str(p)
        return str(Path.home() / name)

    async def cmd_open_folder(self, folder: str) -> ToolResult:
        path = self._resolve_folder(folder)
        try:
            os.startfile(path)
        except Exception:
            subprocess.Popen(["explorer", path], shell=True)
        return ToolResult(True, f"Opened folder: {path}")

    async def cmd_run_command(self, command: str, timeout: int = 30) -> ToolResult:
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            output = result.stdout.strip() or result.stderr.strip() or "(no output)"
            return ToolResult(result.returncode == 0, output[:1000])
        except subprocess.TimeoutExpired:
            return ToolResult(False, "Command timed out")
        except Exception as e:
            return ToolResult(False, f"Error: {e}")

    async def cmd_list_files(self, path: str = ".") -> ToolResult:
        try:
            p = Path(path).expanduser().resolve()
            if not p.exists():
                return ToolResult(False, f"Path not found: {path}")
            entries = []
            for entry in p.iterdir():
                suffix = "/" if entry.is_dir() else ""
                entries.append(f"{entry.name}{suffix}")
            return ToolResult(
                True,
                f"Contents of {p}:\n" + "\n".join(sorted(entries)[:50]),
            )
        except Exception as e:
            return ToolResult(False, f"Error: {e}")

    async def cmd_read_file(self, path: str) -> ToolResult:
        try:
            p = Path(path).expanduser().resolve()
            if not p.exists():
                return ToolResult(False, f"File not found: {path}")
            content = p.read_text(encoding="utf-8")
            return ToolResult(True, content[:3000])
        except Exception as e:
            return ToolResult(False, f"Error: {e}")

    async def cmd_write_file(self, path: str, content: str) -> ToolResult:
        try:
            p = Path(path).expanduser().resolve()
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
            return ToolResult(True, f"Written to {p}")
        except Exception as e:
            return ToolResult(False, f"Error: {e}")

    async def cmd_set_reminder(self, message: str, seconds: int) -> ToolResult:
        import threading

        def _remind():
            import time

            time.sleep(seconds)
            self.log(f"⏰ Reminder: {message}")

        threading.Thread(target=_remind, daemon=True).start()
        return ToolResult(True, f"Reminder set: '{message}' in {seconds}s")

    async def cmd_calculate(self, expression: str) -> ToolResult:
        try:
            result = eval(expression, {"__builtins__": {}}, {})
            return ToolResult(True, f"{expression} = {result}")
        except Exception as e:
            return ToolResult(False, f"Error: {e}")

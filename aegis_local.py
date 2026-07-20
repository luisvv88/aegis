"""Local command handler — executes common requests without calling the AI."""

import base64
import json
import math
import os
import random
import re
import subprocess
import time
import urllib.parse
import urllib.request
import webbrowser
from datetime import datetime, timedelta
from pathlib import Path
from threading import Thread

try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False

try:
    import pyperclip
    HAS_CLIPBOARD = True
except ImportError:
    HAS_CLIPBOARD = False

try:
    import pyautogui
    HAS_PYAUTOGUI = True
except ImportError:
    HAS_PYAUTOGUI = False

try:
    from bs4 import BeautifulSoup
    HAS_BS4 = True
except ImportError:
    HAS_BS4 = False


class Alarms:
    def __init__(self):
        self._alarms = []
        self._thread = Thread(target=self._check, daemon=True)
        self._thread.start()

    def add(self, seconds: int, label: str, callback):
        self._alarms.append({"at": time.time() + seconds, "label": label, "cb": callback})

    def _check(self):
        while True:
            now = time.time()
            for a in list(self._alarms):
                if now >= a["at"]:
                    try:
                        a["cb"](a["label"])
                    except Exception:
                        pass
                    self._alarms.remove(a)
            time.sleep(0.5)


ALARMS = Alarms()


class LocalExecutor:
    def __init__(self, notify=None, memory=None):
        self._notes = {}
        self._note_counter = 0
        self._notify = notify
        self._memory = memory
        self._history_cmds = []

    def try_execute(self, text: str) -> str | None:
        t = text.strip().lower()

        # Check alias first
        if self._memory:
            aliased = self._memory.resolve_alias(text)
            if aliased and aliased != text:
                return f"Alias executed. {self.try_execute(aliased) or 'Done.'}"

        self._history_cmds.append(t)
        if len(self._history_cmds) > 50:
            self._history_cmds.pop(0)

        checks = [
            self._match_memory,
            self._match_alias,
            self._match_learn,
            self._match_time_date,
            self._match_open,
            self._match_system,
            self._match_calc,
            self._match_convert,
            self._match_random,
            self._match_clipboard,
            self._match_screenshot,
            self._match_note,
            self._match_power,
            self._match_network,
            self._match_process,
            self._match_files,
            self._match_volume,
            self._match_window,
            self._match_weather,
            self._match_currency,
            self._match_text,
            self._match_web,
            self._match_pomodoro,
            self._match_help,
        ]
        for check in checks:
            result = check(t, text)
            if result is not None:
                return result
        return None

    def _match_time_date(self, t: str, raw: str) -> str | None:
        now = datetime.now()

        if re.search(r"\b(hora|time|qué hora|que hora)\b", t):
            return now.strftime("%H:%M:%S (%I:%M %p)")

        if re.search(r"\b(fecha|date|qué día|que dia|día es|dia es|hoy|today)\b", t):
            return now.strftime("%A, %d %B %Y").capitalize()

        if re.search(r"\b(calendario|calendar|mes|month)\b", t):
            import calendar
            return f"```\n{calendar.month(now.year, now.month)}\n```"

        if re.search(r"\b(semana|week|día de la semana|dia de la semana)\b", t):
            dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
            return f"Estamos a {dias[now.weekday()]}"

        if re.search(r"\btemporizador|timer|alarma|alarm|cuenta atrás\b", t):
            m = re.search(r"(\d+)\s*(?:segundos?|seconds?|minutos?|minutes?|s|m)", t)
            if m:
                val = int(m.group(1))
                unit = m.group(2)
                sec = val if "s" in unit else val * 60
                label = raw
                ALARMS.add(sec, label, lambda x: self._notify(f"[Timer] {x}") if self._notify else None)
                return f"Timer set for {val} {'seconds' if 's' in unit else 'minutes'}."

        return None

    def _match_open(self, t: str, raw: str) -> str | None:
        m = re.search(r"(?:abre|abrir|open|lanza|lanzar|inicia|iniciar|ejecuta|ejecutar)\s+(.+)", t)
        if not m:
            return None
        target = m.group(1).strip().strip("'\"")

        APP_MAP = {
            "chrome": "chrome", "brave": "brave", "edge": "msedge",
            "firefox": "firefox", "notepad": "notepad", "bloc de notas": "notepad",
            "calculator": "calc", "calculadora": "calc",
            "terminal": "cmd", "cmd": "cmd", "powershell": "powershell",
            "code": "code", "vscode": "code", "visual studio code": "code",
            "explorer": "explorer", "file explorer": "explorer",
            "spotify": "spotify", "discord": "discord", "outlook": "outlook",
            "word": "winword", "excel": "excel", "powerpoint": "powerpoint",
            "task manager": "taskmgr", "administrador de tareas": "taskmgr",
            "control panel": "control", "panel de control": "control",
            "settings": "ms-settings:", "configuración": "ms-settings:",
            "snipping tool": "snippingtool", "recortes": "snippingtool",
            "paint": "mspaint", "draw": "mspaint", "whatsapp": "whatsapp",
            "telegram": "telegram", "slack": "slack", "zoom": "zoom",
            "teams": "teams", "meet": "meet",
        }
        FOLDER_MAP = {
            "descargas": str(Path.home() / "Downloads"),
            "downloads": str(Path.home() / "Downloads"),
            "escritorio": str(Path.home() / "Desktop"),
            "desktop": str(Path.home() / "Desktop"),
            "documentos": str(Path.home() / "Documents"),
            "documents": str(Path.home() / "Documents"),
            "música": str(Path.home() / "Music"),
            "music": str(Path.home() / "Music"),
            "imágenes": str(Path.home() / "Pictures"),
            "pictures": str(Path.home() / "Pictures"),
            "videos": str(Path.home() / "Videos"),
            "home": str(Path.home()),
            "raíz": "C:\\", "root": "C:\\",
            "this pc": "::{20D04FE0-3AEA-1069-A2D8-08002B30309D}",
            "mi pc": "::{20D04FE0-3AEA-1069-A2D8-08002B30309D}",
        }
        SITE_MAP = {
            "youtube": "https://youtube.com",
            "google": "https://google.com",
            "github": "https://github.com",
            "gmail": "https://mail.google.com",
            "outlook": "https://outlook.com",
            "twitch": "https://twitch.tv",
            "reddit": "https://reddit.com",
            "x": "https://x.com", "twitter": "https://x.com",
            "chatgpt": "https://chatgpt.com",
            "claude": "https://claude.ai",
            "deepseek": "https://chat.deepseek.com",
            "netflix": "https://netflix.com",
            "prime video": "https://primevideo.com",
            "maps": "https://maps.google.com",
            "traductor": "https://translate.google.com",
            "translate": "https://translate.google.com",
            "wikipedia": "https://wikipedia.org",
            "amazon": "https://amazon.com",
            "mercadolibre": "https://mercadolibre.com",
            "stackoverflow": "https://stackoverflow.com",
            "linkedin": "https://linkedin.com",
            "facebook": "https://facebook.com",
            "instagram": "https://instagram.com",
            "tiktok": "https://tiktok.com",
            "spotify web": "https://open.spotify.com",
        }

        if target in APP_MAP:
            exe = APP_MAP[target]
            try:
                if exe.startswith("ms-"):
                    subprocess.Popen(["start", exe], shell=True)
                else:
                    subprocess.Popen([exe], shell=True)
            except Exception:
                try:
                    os.startfile(exe)
                except Exception:
                    return None
            return f"Opened {target}."

        if target in FOLDER_MAP:
            os.startfile(FOLDER_MAP[target])
            return f"Opened {target}."

        if target in SITE_MAP:
            webbrowser.open(SITE_MAP[target])
            return f"Opened {target}."

        if "." in target and " " not in target:
            url = target if target.startswith("http") else f"https://{target}"
            webbrowser.open(url)
            return f"Opened {target}."

        p = Path(target).expanduser()
        if p.exists():
            os.startfile(str(p))
            return f"Opened {target}."

        return None

    def _match_system(self, t: str, raw: str) -> str | None:
        if not HAS_PSUTIL:
            return None

        if re.search(r"\bcpu\b|\bprocesador\b|\bprocesador\b|\bprocesador\b", t):
            cpu = psutil.cpu_percent(interval=0.3)
            freq = psutil.cpu_freq()
            cores = psutil.cpu_count(logical=True)
            phys = psutil.cpu_count(logical=False)
            freq_str = f"{freq.current:.0f} MHz" if freq else "N/A"
            return f"CPU: {cpu}% | {phys}c/{cores}t | {freq_str}"

        if re.search(r"\bram\b|\b memoria\b|\bmemory\b", t):
            mem = psutil.virtual_memory()
            used = mem.used / (1024**3)
            total = mem.total / (1024**3)
            return f"RAM: {used:.1f} GB / {total:.1f} GB ({mem.percent}%)"

        if re.search(r"\bdisco\b|\bdisk\b|\balmacenamien\w*\b|\bstorage\b", t):
            parts = []
            for p in psutil.disk_partitions():
                if "cdrom" in p.opts or p.fstype == "":
                    continue
                try:
                    usage = psutil.disk_usage(p.mountpoint)
                    free = usage.free / (1024**3)
                    total = usage.total / (1024**3)
                    parts.append(f"{p.device}: {usage.percent}% used, {free:.1f} GB free / {total:.1f} GB")
                except Exception:
                    pass
            return "\n".join(parts) if parts else "No disks found."

        if re.search(r"\bbater[ií]a\b|\bbattery\b|\bbat\b", t):
            bat = psutil.sensors_battery()
            if bat is None:
                return "No battery detected."
            status = "charging" if bat.power_plugged else "discharging"
            secs = bat.secsleft if bat.secsleft > 0 else 0
            time_str = f", {secs // 3600}h{(secs % 3600) // 60}m remaining" if secs else ""
            return f"Battery: {bat.percent}% ({status}{time_str})"

        if re.search(r"\bsistema\b|\bsystem\b|\bso\b|\b spec\w*\b", t):
            lines = [
                f"OS: {os.environ.get('OS', '')}",
                f"User: {os.environ.get('USERNAME', '')}",
                f"Host: {os.environ.get('COMPUTERNAME', '')}",
                f"Arch: {os.environ.get('PROCESSOR_ARCHITECTURE', '')}",
                f"CPU: {psutil.cpu_percent(interval=0.2)}%",
                f"RAM: {psutil.virtual_memory().percent}%",
            ]
            return "\n".join(lines)

        if re.search(r"\b(?:uptime|encendido|tiempo activo|desde cu[áa]ndo)\b", t):
            boot = psutil.boot_time()
            delta = datetime.now() - datetime.fromtimestamp(boot)
            boot_str = datetime.fromtimestamp(boot).strftime("%H:%M:%S")
            return f"Uptime: {delta.days}d {delta.seconds // 3600}h {(delta.seconds % 3600) // 60}m (since {boot_str})"

        if re.search(r"\btemperatura\b|\btemp\b|\btemperature\b", t):
            if hasattr(psutil, "sensors_temperatures"):
                temps = psutil.sensors_temperatures()
                lines = []
                for name, entries in temps.items():
                    for e in entries:
                        lines.append(f"{name}: {e.current}C" + (f" (max {e.high}C)" if e.high else ""))
                return "\n".join(lines[:8]) if lines else "No temperature sensors found."
            return "Temperature sensors not available on this system."

    def _match_calc(self, t: str, raw: str) -> str | None:
        expr = None

        patterns = [
            r"(?:cu[áa]nto es|cuanto es|qu[eé] es|que es|calc|calculate|calcula|resultado de)\s+(.+)",
            r"^(.*[+\-*/].*)$",
        ]
        for p in patterns:
            m = re.search(p, raw, re.IGNORECASE)
            if m:
                expr = m.group(1).strip()
                break

        if not expr:
            clean = raw.replace("x", "*").replace("×", "*").replace("÷", "/")
            if re.match(r"^[\d\s+\-*/().,%]+$", clean):
                expr = clean

        if expr:
            safe = {
                "__builtins__": {},
                "abs": abs, "round": round, "int": int, "float": float,
                "min": min, "max": max, "pow": pow, "sum": sum,
                "sqrt": math.sqrt, "pi": math.pi, "e": math.e,
                "sin": math.sin, "cos": math.cos, "tan": math.tan,
                "log": math.log, "log10": math.log10,
            }
            try:
                result = eval(expr, safe, {})
                return f"{expr} = {result}"
            except Exception:
                pass
        return None

    def _match_convert(self, t: str, raw: str) -> str | None:
        m = re.search(r"(\d+\.?\d*)\s*(km|kilómetros?|kilometros?|millas?|cm|metros?|pulgadas?|inches?|feet?|pies?|yardas?)\s*(?:a|to|en)\s*(km|kilómetros?|kilometros?|millas?|cm|metros?|pulgadas?|inches?|feet?|pies?|yardas?)", t, re.IGNORECASE)
        if m:
            val = float(m.group(1))
            src = m.group(2).lower()
            dst = m.group(3).lower()
            METERS = {"km": 1000, "m": 1, "cm": 0.01, "mm": 0.001,
                      "mile": 1609.34, "milla": 1609.34, "yard": 0.9144,
                      "yarda": 0.9144, "foot": 0.3048, "feet": 0.3048,
                      "pie": 0.3048, "inch": 0.0254, "pulgada": 0.0254, "pulgadas": 0.0254}
            src_norm = "mile" if "mill" in src else "inch" if "pulg" in src or "inch" in src else "foot" if "feet" in src or "pie" in src else "yard" if "yard" in src else src
            dst_norm = "mile" if "mill" in dst else "inch" if "pulg" in dst or "inch" in dst else "foot" if "feet" in dst or "pie" in dst else "yard" if "yard" in dst else dst

            if src_norm in METERS and dst_norm in METERS:
                meters = val * METERS[src_norm]
                result = meters / METERS[dst_norm]
                return f"{val} {m.group(2)} = {result:.4f} {m.group(3)}"

        m = re.search(r"(\d+\.?\d*)\s*(kg|kilos?|kilogramos?|pounds?|libras?|oz|onzas?)\s*(?:a|to|en)\s*(kg|kilos?|kilogramos?|pounds?|libras?|oz|onzas?)", t, re.IGNORECASE)
        if m:
            val = float(m.group(1))
            src = m.group(2).lower()
            dst = m.group(3).lower()
            KG = {"kg": 1, "kilo": 1, "kilogramo": 1, "kilos": 1, "kilogramos": 1,
                  "pound": 0.453592, "pounds": 0.453592, "lb": 0.453592,
                  "libra": 0.453592, "libras": 0.453592,
                  "oz": 0.0283495, "onza": 0.0283495, "onzas": 0.0283495}
            src_norm = "pound" if "pound" in src or "libra" in src or "lb" in src else "oz" if "oz" in src or "onza" in src else "kg"
            dst_norm = "pound" if "pound" in dst or "libra" in dst or "lb" in dst else "oz" if "oz" in dst or "onza" in dst else "kg"
            if src_norm in KG and dst_norm in KG:
                kg = val * KG[src_norm]
                result = kg / KG[dst_norm]
                return f"{val} {m.group(2)} = {result:.4f} {m.group(3)}"

        return None

    def _match_random(self, t: str, raw: str) -> str | None:
        if re.search(r"\b(?:moneda|coin|cara o cruz|cara|sello)\b", t):
            return f"Coin flip: {'Heads' if random.randint(0, 1) else 'Tails'}"

        if re.search(r"\b(?:dado|dice|dados|roll)\b", t):
            return f"Dice: {random.randint(1, 6)}"

        if re.search(r"\b(?:random|azar|aleatorio|n[uú]mero aleatorio)\b", t):
            m = re.search(r"(?:entre|between|del)\s+(\d+)\s*(?:y|and|a|al)\s*(\d+)", t)
            if m:
                lo, hi = int(m.group(1)), int(m.group(2))
                if lo < hi:
                    return f"Random: {random.randint(lo, hi)}"
            return f"Random: {random.randint(0, 100)}"

    def _match_clipboard(self, t: str, raw: str) -> str | None:
        if not HAS_CLIPBOARD:
            return "Clipboard support requires pyperclip (`pip install pyperclip`)."

        if re.search(r"\bclipboard\b|\bportapapeles\b|\bclip\b", t):
            if "copiar" in t or "copy" in t or "guardar" in t:
                return "Say what to copy after the command."
            if "borrar" in t or "clear" in t or "limpiar" in t:
                pyperclip.copy("")
                return "Clipboard cleared."
            content = pyperclip.paste()
            if not content:
                return "Clipboard is empty."
            if len(content) > 500:
                content = content[:500] + "..."
            return f"Clipboard ({len(content)} chars): {content}"

    def _match_screenshot(self, t: str, raw: str) -> str | None:
        if not HAS_PYAUTOGUI:
            return "Screenshots require pyautogui (`pip install pyautogui`)."

        if re.search(r"\bcaptura\b|\bscreenshot\b|\bpantalla\b|\bscreen\b|\bfoto\b", t):
            try:
                dest = Path.home() / "Pictures" / f"screenshot_{int(time.time())}.png"
                pyautogui.screenshot(str(dest))
                return f"Screenshot saved to {dest}"
            except Exception as e:
                return f"Screenshot failed: {e}"

    def _match_note(self, t: str, raw: str) -> str | None:
        m = re.search(r"(?:nota|note|recuerda|remember|apunta)\s*:\s*(.+)", raw, re.IGNORECASE)
        if m:
            self._note_counter += 1
            self._notes[self._note_counter] = {"text": m.group(1).strip(), "time": datetime.now().isoformat()}
            return f"Note #{self._note_counter} saved."

        if re.search(r"\bnotas\b|\bnotes\b|\bmis notas\b|\bver notas\b", t):
            if not self._notes:
                return "No notes saved."
            lines = [f"#{k}: {v['text'][:80]}" for k, v in self._notes.items()]
            return "\n".join(lines[-10:])

        m = re.search(r"borrar nota\s+#?(\d+)", t)
        if m:
            nid = int(m.group(1))
            if nid in self._notes:
                del self._notes[nid]
                return f"Note #{nid} deleted."
            return f"Note #{nid} not found."

        m = re.search(r"borrar\s*(?:todas\s*las)?\s*notas", t)
        if m:
            self._notes.clear()
            return "All notes deleted."

    def _match_power(self, t: str, raw: str) -> str | None:
        if re.search(r"\b(?:apagar|shutdown|apagado|off)\b", t) and not re.search(r"cancel|abort|detener", t):
            subprocess.run("shutdown /s /t 5", shell=True)
            return "Shutting down in 5 seconds. Say 'cancel shutdown' to abort."

        if re.search(r"\breiniciar\b|\brestart\b|\breboot\b", t):
            subprocess.run("shutdown /r /t 5", shell=True)
            return "Restarting in 5 seconds. Say 'cancel shutdown' to abort."

        if re.search(r"\bcancel shutdown\b|\bcancelar apagado\b|\babort\b|\babortar\b", t):
            subprocess.run("shutdown /a", shell=True)
            return "Shutdown cancelled."

        if re.search(r"\bbloquear\b|\block\b|\bpantalla\b|\bcerrar sesión\b", t):
            subprocess.run("rundll32.exe user32.dll,LockWorkStation", shell=True)
            return "Workstation locked."

        if re.search(r"\bsuspender\b|\bsleep\b|\bhibernar\b|\bhibernate\b", t):
            subprocess.run("rundll32.exe powrprof.dll,SetSuspendState 0,1,0", shell=True)
            return "System suspended."

        if re.search(r"\b(?:cerrar sesión|log off|sign out|logout)\b", t):
            subprocess.run("shutdown /l", shell=True)
            return "Logging off."

    def _match_network(self, t: str, raw: str) -> str | None:
        if re.search(r"\b(?:ip|mi ip|dirección ip|direccion ip)\b", t):
            try:
                import socket
                hostname = socket.gethostname()
                ip = socket.gethostbyname(hostname)
                return f"IP: {ip} | Hostname: {hostname}"
            except Exception as e:
                return f"IP lookup failed: {e}"

        if re.search(r"\b(?:dns|internet|conexión|conexion|wifi|red|network)\b", t):
            try:
                result = subprocess.run(
                    "ping -n 1 8.8.8.8", shell=True, capture_output=True, text=True, timeout=5
                )
                if result.returncode == 0:
                    ms_line = [l for l in result.stdout.splitlines()
                              if "tiempo" in l.lower() or "time" in l.lower()]
                    ms = ms_line[0] if ms_line else "OK"
                    return f"Internet: connected ({ms})"
                return "Internet: disconnected"
            except Exception:
                return "Internet: check failed"

        if re.search(r"\b(?:mac address|mac|dirección mac|direccion mac)\b", t):
            try:
                result = subprocess.run("getmac", shell=True, capture_output=True, text=True, timeout=5)
                lines = [l.strip() for l in result.stdout.splitlines() if l.strip() and "\\" in l]
                return "\n".join(lines[:3]) if lines else result.stdout.strip()
            except Exception:
                return "MAC lookup failed."

    def _match_process(self, t: str, raw: str) -> str | None:
        if not HAS_PSUTIL:
            return None

        if re.search(r"\b(?:procesos|process|programas abiertos|ejecutando|running)\b", t):
            procs = []
            for p in psutil.process_iter(["name", "memory_info", "cpu_percent", "pid"]):
                try:
                    name = p.info["name"] or ""
                    mem = p.info["memory_info"]
                    mem_mb = mem.rss / (1024**2) if mem and mem.rss else 0
                    pid = p.info["pid"]
                    procs.append((mem_mb, name, pid))
                except Exception:
                    pass
            procs.sort(reverse=True)
            top = procs[:15]
            lines = [f"{name}: {mem:.0f} MB (PID {pid})" for mem, name, pid in top]
            return "Top processes:\n" + "\n".join(lines)

        m = re.search(r"(?:mata|kill|cerrar|close|termina|finaliza|stop)\s+(.+)", t)
        if m:
            target = m.group(1).strip().lower()
            killed = []
            for p in psutil.process_iter(["name"]):
                try:
                    pname = (p.info["name"] or "").lower()
                    if target in pname:
                        p.kill()
                        killed.append(pname)
                except Exception:
                    pass
            if killed:
                uniq = list(set(killed))[:5]
                return f"Killed {len(killed)} process(es): {', '.join(uniq)}."
            return f"No process matching '{target}' found."

    def _match_files(self, t: str, raw: str) -> str | None:
        m = re.search(r"(?:busca|find|search|buscar|encuentra|dónde está|donde esta)\s+(.+)", t)
        if m:
            query = m.group(1).strip().lower()
            if len(query) < 3:
                return "Search query too short (min 3 chars)."
            results = []
            search_dirs = [
                Path.home() / "Downloads",
                Path.home() / "Desktop",
                Path.home() / "Documents",
            ]
            for d in search_dirs:
                if d.exists():
                    for f in d.rglob(f"*{query}*"):
                        if f.is_file() and len(results) < 15:
                            results.append(f"{f.parent.name}/{f.name}")
            if results:
                return "Found:\n" + "\n".join(results[:15])
            return f"No files matching '{query}' found."

        if re.search(r"\b(?:vaciar|limpiar|clean|temp|temporales|basura)\b", t):
            try:
                temp = Path(os.environ.get("TEMP", ""))
                if temp.exists():
                    count = 0
                    for f in temp.iterdir():
                        try:
                            if f.is_file():
                                f.unlink()
                                count += 1
                        except Exception:
                            pass
                    return f"Cleaned {count} temp files from {temp}."
                return "Temp folder not found."
            except Exception as e:
                return f"Cleanup error: {e}"

        if re.search(r"\b(?:espacio|space|libre|free|tamaño|size)\b", t):
            if HAS_PSUTIL:
                parts = []
                for p in psutil.disk_partitions():
                    if "cdrom" in p.opts or p.fstype == "":
                        continue
                    try:
                        usage = psutil.disk_usage(p.mountpoint)
                        free = usage.free / (1024**3)
                        parts.append(f"{p.device}: {free:.1f} GB free")
                    except Exception:
                        pass
                return "\n".join(parts) if parts else "No disks found."
            return "Install psutil for disk info."

    def _match_volume(self, t: str, raw: str) -> str | None:
        if re.search(r"\b(?:volumen|volume|sonido|sound|silenciar|mute|subir|bajar)\b", t):
            try:
                from ctypes import cast, POINTER
                from comtypes import CLSCTX_ALL
                from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
                devices = AudioUtilities.GetSpeakers()
                interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                volume = cast(interface, POINTER(IAudioEndpointVolume))
                current = volume.GetMasterVolumeLevelScalar()

                if "silenciar" in t or "mute" in t or "silencio" in t:
                    volume.SetMute(1, None)
                    return "Muted."
                if "activar sonido" in t or "unmute" in t:
                    volume.SetMute(0, None)
                    return "Unmuted."

                m = re.search(r"(\d+)", t)
                if m:
                    target = int(m.group(1)) / 100.0
                    volume.SetMasterVolumeLevelScalar(max(0, min(1, target)), None)
                    return f"Volume set to {m.group(1)}%."
                if "subir" in t or "up" in t:
                    new_val = min(1, current + 0.1)
                    volume.SetMasterVolumeLevelScalar(new_val, None)
                    return f"Volume: {int(new_val * 100)}%"
                if "bajar" in t or "down" in t:
                    new_val = max(0, current - 0.1)
                    volume.SetMasterVolumeLevelScalar(new_val, None)
                    return f"Volume: {int(new_val * 100)}%"
                return f"Volume: {int(current * 100)}%"
            except ImportError:
                return "Install pycaw for volume control (`pip install pycaw comtypes`)."

    def _match_window(self, t: str, raw: str) -> str | None:
        if not HAS_PYAUTOGUI:
            return None
        import pygetwindow as gw

        if re.search(r"\b(?:minimizar|minimize|minimiza)\b", t):
            m = re.search(r"(?:minimizar|minimize|minimiza)\s+(.+)", t)
            target = m.group(1) if m else None
            wins = gw.getActiveWindow() if not target else None
            if wins:
                wins.minimize()
                return "Window minimized."
            if target:
                for w in gw.getWindowsWithTitle(target):
                    w.minimize()
                    return f"Minimized '{target}'."
            return "No window found."

        if re.search(r"\b(?:maximizar|maximize|maximiza)\b", t):
            m = re.search(r"(?:maximizar|maximize|maximiza)\s+(.+)", t)
            target = m.group(1) if m else None
            wins = gw.getActiveWindow() if not target else None
            if wins:
                wins.maximize()
                return "Window maximized."
            if target:
                for w in gw.getWindowsWithTitle(target):
                    w.maximize()
                    return f"Maximized '{target}'."
            return "No window found."

        if re.search(r"\b(?:cerrar|close|cierra)\b", t):
            m = re.search(r"(?:cerrar|close|cierra)\s+(.+)", t)
            target = m.group(1) if m else None
            if not target:
                gw.getActiveWindow().close()
                return "Window closed."
            for w in gw.getWindowsWithTitle(target):
                w.close()
                return f"Closed '{target}'."
            return "No window found."

        if re.search(r"\b(?:ventanas|windows|abiertas|open windows)\b", t):
            wins = gw.getAllWindows()
            titles = [w.title for w in wins if w.title.strip()][:10]
            return "Open windows:\n" + "\n".join(titles) if titles else "No open windows."

    def _match_weather(self, t: str, raw: str) -> str | None:
        if re.search(r"\b(?:clima|weather|tiempo|temperatura)\b", t):
            try:
                url = "wttr.in/?format=%C+%t+%h+%w"
                req = urllib.request.Request(url, headers={"User-Agent": "curl/8.0"})
                resp = urllib.request.urlopen(req, timeout=5)
                data = resp.read().decode().strip()
                return f"Weather: {data}" if data else None
            except Exception:
                return None

    def _match_currency(self, t: str, raw: str) -> str | None:
        m = re.search(r"(\d+\.?\d*)\s*(usd|eur|eurusd|d[oó]lares?|euros?|pesos?|mxn|cop|gbp|brl|ars|clp)\s*(?:a|to|en)\s*(usd|eur|d[oó]lares?|euros?|pesos?|mxn|cop|gbp|brl|ars|clp)", t, re.IGNORECASE)
        if m:
            try:
                url = f"https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/usd.json"
                req = urllib.request.Request(url, headers={"User-Agent": "Aegis/1.0"})
                resp = urllib.request.urlopen(req, timeout=5)
                rates = json.loads(resp.read().decode())["usd"]
                CURR = {"usd": "usd", "dolar": "usd", "dólar": "usd", "dolares": "usd", "dólares": "usd",
                        "eur": "eur", "euro": "eur", "euros": "eur", "gbp": "gbp", "cop": "cop",
                        "mxn": "mxn", "brl": "brl", "ars": "ars", "clp": "clp",
                        "pesos": "cop", "peso": "cop"}
                val = float(m.group(1))
                src_key = m.group(2).lower()
                dst_key = m.group(3).lower()
                src_cur = CURR.get(src_key, src_key)
                dst_cur = CURR.get(dst_key, dst_key)
                if src_cur in rates and dst_cur in rates:
                    in_usd = val / rates[src_cur]
                    result = in_usd * rates[dst_cur]
                    return f"{val} {m.group(2)} = {result:.2f} {m.group(3)}"
                return None
            except Exception:
                return None

    def _match_text(self, t: str, raw: str) -> str | None:
        if re.search(r"\b(?:contar|count|palabras|words|caracteres|chars|letras)\b", t):
            clean = raw
            words = len(clean.split())
            chars = len(clean)
            return f"Words: {words} | Characters: {chars}"

        if re.search(r"\b(?:may[úu]sculas?|uppercase|upper case)\b", t):
            m = re.search(r"(?:a|pon|convertir|convert|pasar)\s+(.+)\s+(?:a|en|to)\s+(?:may[úu]sculas?|uppercase)", raw, re.IGNORECASE)
            if m:
                return f"Result: {m.group(1).upper()}"
            return f"Result: {raw.upper()}"

        if re.search(r"\b(?:min[úu]sculas?|lowercase|lower case)\b", t):
            m = re.search(r"(?:a|pon|convertir|convert|pasar)\s+(.+)\s+(?:a|en|to)\s+(?:min[úu]sculas?|lowercase)", raw, re.IGNORECASE)
            if m:
                return f"Result: {m.group(1).lower()}"
            return f"Result: {raw.lower()}"

        if re.search(r"\bbase64\b", t):
            if "codificar" in t or "encode" in t or "cifrar" in t:
                try:
                    m = re.search(r"(?:como|cifrar|encode|codificar)\s+(.+)", raw, re.IGNORECASE)
                    text = m.group(1) if m else raw
                    encoded = base64.b64encode(text.encode()).decode()
                    return f"Base64: {encoded}"
                except Exception:
                    pass
            elif "decodificar" in t or "decode" in t or "descifrar" in t:
                m = re.search(r"(?:decode|decodificar|descifrar)\s+(.+)", raw, re.IGNORECASE)
                if m:
                    try:
                        decoded = base64.b64decode(m.group(1).strip()).decode()
                        return f"Decoded: {decoded}"
                    except Exception:
                        return "Invalid base64."

        if re.search(r"\b(?:url encode|url decode|urlencode|urldecode)\b", t):
            m = re.search(r"(?:encode|codificar)\s+(.+)", raw, re.IGNORECASE)
            if m:
                return f"URL encoded: {urllib.parse.quote(m.group(1))}"
            m = re.search(r"(?:decode|decodificar)\s+(.+)", raw, re.IGNORECASE)
            if m:
                try:
                    return f"URL decoded: {urllib.parse.unquote(m.group(1))}"
                except Exception:
                    pass

        if re.search(r"\b(?:json|formatear|format|pretty)\b", t):
            try:
                # Detect if there's JSON-like content in the message
                m = re.search(r"({.+}|\[.+\])", raw, re.DOTALL)
                if m:
                    parsed = json.loads(m.group(0))
                    return f"```json\n{json.dumps(parsed, indent=2)}\n```"
            except Exception:
                pass

    def _match_web(self, t: str, raw: str) -> str | None:
        m = re.search(r"(?:busca en internet|búscame|busca|search web|buscar web|googlea|google)\s+(.+)", t)
        if m and HAS_BS4:
            query = m.group(1).strip()
            try:
                from urllib.parse import quote
                url = f"https://html.duckduckgo.com/html/?q={quote(query)}"
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                resp = urllib.request.urlopen(req, timeout=5)
                soup = BeautifulSoup(resp.read(), "html.parser")
                results = []
                for r in soup.select(".result")[:3]:
                    title = r.select_one(".result__title")
                    snippet = r.select_one(".result__snippet")
                    if title:
                        t_text = title.get_text(strip=True)
                        s_text = snippet.get_text(strip=True) if snippet else ""
                        results.append(f"- {t_text}: {s_text}")
                if results:
                    return "Web results:\n" + "\n".join(results)
                return "No results found."
            except Exception:
                return "Web search unavailable."

    def _match_pomodoro(self, t: str, raw: str) -> str | None:
        if re.search(r"\bpomodoro\b", t):
            ALARMS.add(25 * 60, "Pomodoro session ended", lambda x: self._notify(x) if self._notify else None)
            return "Pomodoro: 25 min timer started. Focus!"

    def _match_memory(self, t: str, raw: str) -> str | None:
        if not self._memory:
            return None

        if re.search(r"\b(?:estad[ií]sticas?|stats|estad[ií]sticas?\s+de\s+uso|qu[eé]\s+sabes\s+de\s+m[ií]|memory\s*stats)\b", t):
            return self._memory.stats()

        if re.search(r"\b(?:qu[eé]\s+sabes?|dime\s+lo\s+que\s+sabes?|qu[eé]\s+has\s+aprendido|knowledge|conocimiento)\b", t):
            facts = self._memory.all_facts()
            if facts:
                return f"What I know:\n" + facts
            return "I haven't learned anything yet. Teach me with: recuerda que [tema] es [info]"

        if re.search(r"\b(?:comandos\s+frecuentes|frecuentes|frequent|top\s*commands|m[áa]s\s+usados)\b", t):
            top = self._memory.get_frequent_commands(10)
            if top:
                lines = [f"{i+1}. '{cmd}' ({n}x)" for i, (cmd, n) in enumerate(top)]
                return "Your most used commands:\n" + "\n".join(lines)
            return "No commands recorded yet."

    def _match_alias(self, t: str, raw: str) -> str | None:
        if not self._memory:
            return None

        m = re.search(r"(?:crea|create|define|alias|atajo)\s*(?:el\s+)?(?:alias|comando|shortcut)\s*(?:de\s+)?(?:llamado|para)?\s*[`'\"]*(\w+)[`'\"]*\s*(?:como|para|->|=>|=|:)?\s*(.+)", raw, re.IGNORECASE)
        if m:
            alias = m.group(1).strip().lower()
            command = m.group(2).strip()
            self._memory.set_alias(alias, command)
            return f"Alias saved: '{alias}' -> '{command}'"

        if re.search(r"\b(?:mis\s+alias|alias\s+guardados|ver\s+alias|show\s+aliases)\b", t):
            a = self._memory.all_aliases()
            if a:
                return f"Your aliases:\n{a}"
            return "No aliases defined. Use: alias 'nombre' como 'comando'"

        m = re.search(r"borrar\s+(?:el\s+)?alias\s+['\"]*(\w+)['\"]*", t)
        if m:
            alias = m.group(1).strip().lower()
            if self._memory.resolve_alias(alias):
                self._memory.data["aliases"].pop(alias, None)
                self._memory.save()
                return f"Alias '{alias}' deleted."
            return f"Alias '{alias}' not found."

    def _match_learn(self, t: str, raw: str) -> str | None:
        if not self._memory:
            return None

        m = re.search(r"(?:recuerda que|aprende que|remember|learn|guarda que|ten en cuenta que)\s+(.+?)\s+(?:es|son)\s+(.+)", raw, re.IGNORECASE)
        if not m:
            m = re.search(r"(?:recuerda que|aprende que|remember|learn|guarda que|ten en cuenta que)\s+(.+?):\s*(.+)", raw, re.IGNORECASE)
        if m:
            label = m.group(1).strip().lower()
            content = m.group(2).strip()
            if label and content:
                self._memory.learn_fact(label, content)
                return f"Learned: {label} = {content[:80]}"

        if re.search(r"\b(?:olvida|delete|forget|borra|elimina)\s+(?:lo\s+que\s+)?(?:s[eé]\s+)?(?:de\s+)?(.+)", t):
            target = re.search(r"(?:olvida|delete|forget|borra|elimina)\s+(?:lo\s+que\s+)?(?:s[eé]\s+)?(?:de\s+)?(.+)", t)
            if target:
                q = target.group(1).strip()
                results = self._memory.search_facts(q)
                if results:
                    for r in results:
                        self._memory.delete_fact(r["label"])
                    return f"Forgot about '{q}'."
                return f"Nothing found about '{q}'."

    def _match_help(self, t: str, raw: str) -> str | None:
        if re.search(r"\b(?:help|ayuda|comandos|commands|qu[eé] puedes hacer|que puedes hacer|funciones|tutorial)\b", t):
            return """I can do many things without AI. Examples:

System: cpu, ram, disk, battery, uptime, temperature, system info
Open: open chrome, open downloads, open youtube, open notepad
Network: ip, internet, mac
Power: shutdown, restart, sleep, lock, hibernate
Files: find file, clean temp, disk space
Processes: processes, kill notepad
Media: volume 50%, mute, screenshot
Tools: timer 5m, notes, calculator, dice, coin flip
Text: count words, uppercase, base64 encode
Web: weather, currency 100 usd to cop, search web
Windows: minimize, maximize, close window
Learning: recuerda que mi color favorito es el azul, que sabes, stats, alias
Help: help, commands

Or just ask normally and I'll figure it out."""
        return None

"""Aegis Memory — persistent self-learning system.

Tracks usage patterns, learns user preferences, and adapts over time.
"""

import json
import os
import re
import time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

MEMORY_PATH = Path(__file__).resolve().parent / "config" / "memory.json"


class AegisMemory:
    def __init__(self):
        self.data = self._load()
        self._session_start = time.time()

    def _load(self) -> dict:
        MEMORY_PATH.parent.mkdir(parents=True, exist_ok=True)
        if MEMORY_PATH.exists():
            try:
                return json.loads(MEMORY_PATH.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {
            "commands": {},           # command -> usage count
            "patterns": {},           # learned local patterns
            "facts": {},              # user-taught facts (label -> text)
            "preferences": {},        # user preferences
            "aliases": {},            # custom command aliases
            "daily_usage": {},        # date -> command count
            "suggestions": [],        # auto-detected automation suggestions
            "ai_history": [],         # last N AI interactions (summary)
            "known_places": {},       # learned folder/app names
            "learned_phrases": {},    # phrases that map to commands
            "user_profile": {
                "name": "",
                "common_hours": [],   # hours when user is most active
                "frequent_apps": [],
                "language": "es",
                "sessions_count": 0,
            },
        }

    def save(self):
        MEMORY_PATH.write_text(json.dumps(self.data, indent=2, ensure_ascii=False), encoding="utf-8")

    # --- Command tracking ---

    def log_command(self, command: str, source: str = "local"):
        cmd = command.lower().strip()
        self.data["commands"][cmd] = self.data["commands"].get(cmd, 0) + 1

        today = datetime.now().strftime("%Y-%m-%d")
        self.data["daily_usage"][today] = self.data["daily_usage"].get(today, 0) + 1

        if len(self.data["daily_usage"]) > 365:
            oldest = sorted(self.data["daily_usage"].keys())[0]
            del self.data["daily_usage"][oldest]

        self._learn_pattern(command)
        self.save()

    def _learn_pattern(self, command: str):
        """Extract patterns like 'abre X' and learn common X values."""
        t = command.lower().strip()

        patterns = [
            (r"abre\s+(.+)", "open_target"),
            (r"abrir\s+(.+)", "open_target"),
            (r"busca\s+(.+)", "search_query"),
            (r"buscar\s+(.+)", "search_query"),
            (r"nota\s*:\s*(.+)", "note_text"),
            (r"kill\s+(.+)", "kill_target"),
            (r"mata\s+(.+)", "kill_target"),
            (r"volumen\s+(\d+)", "volume_level"),
            (r"timer\s+(\d+)", "timer_seconds"),
        ]
        for pat, key in patterns:
            m = re.search(pat, t)
            if m:
                val = m.group(1).strip()
                if key not in self.data["patterns"]:
                    self.data["patterns"][key] = {}
                self.data["patterns"][key][val] = self.data["patterns"][key].get(val, 0) + 1

    def get_frequent_commands(self, limit: int = 10) -> list[tuple[str, int]]:
        sorted_cmds = sorted(self.data["commands"].items(), key=lambda x: -x[1])
        return sorted_cmds[:limit]

    def get_frequent_pattern(self, pattern_key: str, limit: int = 5) -> list[tuple[str, int]]:
        pats = self.data["patterns"].get(pattern_key, {})
        return sorted(pats.items(), key=lambda x: -x[1])[:limit]

    # --- Facts (user-taught knowledge) ---

    def learn_fact(self, label: str, content: str):
        self.data["facts"][label.lower().strip()] = {
            "content": content,
            "learned": datetime.now().isoformat(),
        }
        self.save()

    def get_fact(self, label: str) -> str | None:
        f = self.data["facts"].get(label.lower().strip())
        return f["content"] if f else None

    def search_facts(self, query: str) -> list[dict]:
        q = query.lower()
        results = []
        for label, info in self.data["facts"].items():
            if q in label or q in info["content"].lower():
                results.append({"label": label, "content": info["content"]})
        return results[:5]

    def all_facts(self) -> str:
        if not self.data["facts"]:
            return ""
        lines = [f"{k}: {v['content'][:100]}" for k, v in self.data["facts"].items()]
        return "\n".join(lines)

    def delete_fact(self, label: str) -> bool:
        if label.lower().strip() in self.data["facts"]:
            del self.data["facts"][label.lower().strip()]
            self.save()
            return True
        return False

    # --- Preferences ---

    def set_preference(self, key: str, value):
        self.data["preferences"][key] = value
        self.save()

    def get_preference(self, key: str, default=None):
        return self.data["preferences"].get(key, default)

    # --- Aliases (user-defined shortcuts) ---

    def set_alias(self, alias: str, command: str):
        self.data["aliases"][alias.lower().strip()] = command
        self.save()

    def resolve_alias(self, text: str) -> str | None:
        t = text.lower().strip()
        for alias, cmd in self.data["aliases"].items():
            if t == alias or t.startswith(alias + " "):
                return text.replace(alias, cmd, 1) if t.startswith(alias + " ") else cmd
        return None

    def all_aliases(self) -> str:
        if not self.data["aliases"]:
            return ""
        return "\n".join(f"{k} -> {v}" for k, v in self.data["aliases"].items())

    # --- Learned phrases ---

    def learn_phrase(self, phrase: str, command: str):
        self.data["learned_phrases"][phrase.lower().strip()] = command
        self.save()

    def match_phrase(self, text: str) -> str | None:
        t = text.lower().strip()
        for phrase, cmd in self.data["learned_phrases"].items():
            if phrase in t:
                return cmd
        return None

    # --- AI interaction logging ---

    def log_ai_interaction(self, user_text: str, ai_response: str, tool_calls: int = 0):
        self.data["ai_history"].append({
            "time": datetime.now().isoformat(),
            "user": user_text[:100],
            "ai": ai_response[:100],
            "tools": tool_calls,
        })
        if len(self.data["ai_history"]) > 100:
            self.data["ai_history"] = self.data["ai_history"][-100:]

        self.data["user_profile"]["sessions_count"] += 1
        hour = datetime.now().hour
        if hour not in self.data["user_profile"]["common_hours"]:
            self.data["user_profile"]["common_hours"].append(hour)
            if len(self.data["user_profile"]["common_hours"]) > 24:
                pass

        self.save()

    # --- Automation suggestions ---

    def analyze_for_suggestions(self) -> list[str]:
        """Detect repeated patterns that could be automated."""
        suggestions = []
        cmds = self.data["commands"]
        threshold = 3

        # Check for repeated open commands
        open_targets = self.get_frequent_pattern("open_target", 5)
        for target, count in open_targets:
            if count >= threshold:
                suggestions.append(f"You open '{target}' often ({count}x). Create an alias?")

        # Check for repeated search queries
        searches = self.get_frequent_pattern("search_query", 3)
        for q, count in searches:
            if count >= threshold:
                suggestions.append(f"You search for '{q}' frequently ({count}x). Save as shortcut?")

        # Check daily usage trend
        daily = self.data["daily_usage"]
        if len(daily) >= 3:
            recent = list(daily.values())[-3:]
            avg = sum(recent) / len(recent)
            if avg > 20:
                suggestions.append(f"High daily usage ({avg:.0f} commands/day). You might benefit from automation scripts.")

        if self.data["ai_history"] and len(self.data["ai_history"]) >= 5:
            ai_count = len(self.data["ai_history"])
            suggestions.append(f"{ai_count} AI calls made. Common topics could be turned into local commands.")

        return suggestions[:5]

    # --- Summary / stats ---

    def stats(self) -> str:
        total_cmds = sum(self.data["commands"].values())
        facts = len(self.data["facts"])
        aliases = len(self.data["aliases"])
        ai_calls = len(self.data["ai_history"])
        sessions = self.data["user_profile"]["sessions_count"]
        top = self.get_frequent_commands(5)
        top_str = ", ".join(f"'{c}'({n})" for c, n in top) if top else "none yet"
        return (
            f"Memory stats:\n"
            f"- Total commands: {total_cmds}\n"
            f"- Sessions: {sessions}\n"
            f"- AI calls: {ai_calls}\n"
            f"- Facts learned: {facts}\n"
            f"- Aliases: {aliases}\n"
            f"- Top commands: {top_str}"
        )

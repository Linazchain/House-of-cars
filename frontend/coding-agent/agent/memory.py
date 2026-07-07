"""
Layer 6 — Memory.

Persists project facts and a rolling history of what the agent has
done, so future prompts start smarter instead of from zero.
"""
import json
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List


class Memory:
    def __init__(self, root: str):
        self.path = Path(root).resolve() / ".agent" / "memory.json"
        self.data = self._load()

    def _load(self) -> Dict:
        if self.path.exists():
            try:
                return json.loads(self.path.read_text())
            except json.JSONDecodeError:
                pass
        return {"facts": {}, "history": []}

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, indent=2))

    def set_fact(self, key: str, value):
        self.data["facts"][key] = value
        self.save()

    def get_fact(self, key: str, default=None):
        return self.data["facts"].get(key, default)

    def facts_summary(self) -> str:
        if not self.data["facts"]:
            return "No known facts yet."
        return "\n".join(f"- {k}: {v}" for k, v in self.data["facts"].items())

    def log_event(self, goal: str, summary: str):
        self.data["history"].append({
            "time": datetime.now(timezone.utc).isoformat(),
            "goal": goal,
            "summary": summary,
        })
        self.data["history"] = self.data["history"][-50:]  # keep it bounded
        self.save()

    def recent_history(self, n: int = 5) -> List[Dict]:
        return self.data["history"][-n:]

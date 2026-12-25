"""Persistent calculation history & pinned favorites manager."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path


@dataclass
class HistoryEntry:
    timestamp: str
    mode: str
    query: str
    result: str
    latex: str = ""
    pinned: bool = False


class HistoryManager:
    def __init__(self, path: Path | None = None) -> None:
        if path is None:
            base = Path(os.path.expanduser("~")) / ".fx991ex_omni"
            base.mkdir(parents=True, exist_ok=True)
            path = base / "history.json"
        self.path = path
        self.entries: list[HistoryEntry] = []
        self.load()

    def load(self) -> None:
        if not self.path.exists():
            self.entries = []
            return
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            self.entries = [HistoryEntry(**item) for item in raw if isinstance(item, dict)]
        except Exception:
            self.entries = []

    def save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            data = [asdict(e) for e in self.entries[:500]]
            self.path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

    def add(self, mode: str, query: str, result: str, latex: str = "") -> HistoryEntry:
        entry = HistoryEntry(
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            mode=mode,
            query=query,
            result=result,
            latex=latex,
            pinned=False,
        )
        self.entries.insert(0, entry)
        if len(self.entries) > 500:
            self.entries = self.entries[:500]
        self.save()
        return entry

    def toggle_pin(self, index: int) -> None:
        if 0 <= index < len(self.entries):
            self.entries[index].pinned = not self.entries[index].pinned
            self.save()

    def delete(self, index: int) -> None:
        if 0 <= index < len(self.entries):
            self.entries.pop(index)
            self.save()

    def clear_unpinned(self) -> None:
        self.entries = [e for e in self.entries if e.pinned]
        self.save()

    def export_markdown(self) -> str:
        lines = ["# FX-991EX Omni Studio — Calculation History\n"]
        for e in self.entries:
            star = "★ " if e.pinned else ""
            lines.append(f"## {star}[{e.mode}] `{e.query}`")
            lines.append(f"- **Time:** {e.timestamp}")
            lines.append(f"- **Result:** `{e.result}`")
            if e.latex:
                lines.append(f"- **LaTeX:** `$${e.latex}$$`")
            lines.append("")
        return "\n".join(lines)

"""Local storage for MailPilot.

Everything lives in one JSON file on the user's machine. Writes are
atomic: the new state goes to a temporary file first and is then moved
into place, so a crash mid write can never corrupt the inbox.

Author: Aryanmouli Cherupalli
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path


def default_store_path() -> Path:
    return Path.home() / ".mailpilot" / "mailpilot.json"


class Store:
    """A tiny JSON backed store for messages, drafts and VIP senders."""

    def __init__(self, path: Path | str | None = None) -> None:
        self.path = Path(path) if path else default_store_path()
        self.data: dict = {"messages": [], "vips": [], "next_id": 1}
        self.load()

    def load(self) -> None:
        if not self.path.exists():
            return
        try:
            loaded = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return
        if isinstance(loaded, dict):
            self.data["messages"] = list(loaded.get("messages") or [])
            self.data["vips"] = list(loaded.get("vips") or [])
            self.data["next_id"] = int(loaded.get("next_id") or 1)

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        handle, temp_name = tempfile.mkstemp(
            dir=str(self.path.parent), prefix=".mailpilot-", suffix=".tmp"
        )
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                json.dump(self.data, stream, indent=2, ensure_ascii=False)
                stream.write("\n")
            os.replace(temp_name, self.path)
        except BaseException:
            try:
                os.unlink(temp_name)
            except OSError:
                pass
            raise

    @property
    def messages(self) -> list[dict]:
        return self.data["messages"]

    @property
    def vips(self) -> list[str]:
        return self.data["vips"]

    def add_message(self, sender: str, subject: str, body: str, received: str) -> dict:
        message = {
            "id": self.data["next_id"],
            "sender": sender.strip(),
            "subject": subject.strip() or "(no subject)",
            "body": body.strip(),
            "received": received,
            "status": "inbox",
            "category": "",
            "score": 0,
            "reasons": [],
            "draft": "",
        }
        self.data["next_id"] += 1
        self.messages.append(message)
        self.save()
        return message

    def find(self, message_id: int) -> dict | None:
        for message in self.messages:
            if message["id"] == message_id:
                return message
        return None

    def add_vip(self, name: str) -> bool:
        cleaned = name.strip().lower()
        if not cleaned or cleaned in self.vips:
            return False
        self.vips.append(cleaned)
        self.save()
        return True

    def is_vip(self, sender: str) -> bool:
        lowered = sender.lower()
        return any(vip in lowered for vip in self.vips)

"""The tools MailPilot can actually call.

Every tool works on the local store only. MailPilot reads messages the
user gives it, sorts them, and drafts replies. It never sends mail,
never deletes mail, and never touches a real mailbox on its own.

Author: Aryanmouli Cherupalli
"""

from __future__ import annotations

import email
import json
import mailbox
from collections import Counter
from datetime import date
from email import policy
from email.parser import BytesParser
from pathlib import Path

from .drafts import draft_reply
from .samples import sample_messages
from .store import Store
from .triage import triage_message, waiting_days

TOOL_NAMES = {
    "help", "load_sample", "add_message", "import_messages", "triage",
    "briefing", "list_messages", "draft_reply", "search_messages",
    "archive_message", "mark_done", "follow_ups", "add_vip",
}

HELP_TEXT = """Here is what I can do. Just say it in plain words:

  load sample inbox
  add message from Priya subject Interview body Are you free tomorrow?
  import messages from inbox.mbox
  triage my inbox
  briefing
  show urgent
  show reply needed
  draft a warm reply to message 1
  search messages for invoice
  who is waiting on me
  archive message 3
  mark message 2 done
  add vip Priya

I sort and draft. I never send or delete mail for you."""


def _line(message: dict) -> str:
    category = message.get("category") or "Not sorted"
    score = message.get("score") or 0
    return (
        f"  {message['id']}. [{category} {score}] {message['subject']} "
        f"from {message['sender']}"
    )


class Tools:
    def __init__(self, store: Store) -> None:
        self.store = store

    def run(self, tool: str, arguments: dict) -> str:
        handler = getattr(self, f"tool_{tool}", None)
        if handler is None:
            return "I do not have that tool. Say help to see what I can do."
        return handler(**arguments)

    def _sort_all(self) -> list[dict]:
        active = [m for m in self.store.messages if m["status"] == "inbox"]
        for message in active:
            result = triage_message(message, self.store.is_vip(message["sender"]))
            message.update(result)
        self.store.save()
        return sorted(active, key=lambda m: (-m["score"], m["id"]))

    def tool_help(self) -> str:
        return HELP_TEXT

    def tool_load_sample(self) -> str:
        added = 0
        for item in sample_messages():
            self.store.add_message(item["sender"], item["subject"], item["body"], item["received"])
            added += 1
        return f"Loaded {added} sample messages. Say triage my inbox to sort them."

    def tool_add_message(self, sender: str = "", subject: str = "", body: str = "") -> str:
        if not sender.strip():
            return "Tell me who it is from, like: add message from Priya subject Hello body How are you?"
        message = self.store.add_message(sender, subject, body, date.today().isoformat())
        result = triage_message(message, self.store.is_vip(sender))
        message.update(result)
        self.store.save()
        reasons = " ".join(result["reasons"])
        return (
            f"Saved message {message['id']} from {sender}. "
            f"Sorted as {result['category']} with score {result['score']}. {reasons}"
        )

    def tool_import_messages(self, path: str = "") -> str:
        source = Path(path).expanduser()
        if not source.exists():
            return f"I could not find {path}. Check the path and try again."
        try:
            items = _read_import_file(source)
        except (OSError, ValueError, json.JSONDecodeError) as error:
            return f"I could not read {source.name}: {error}"
        if not items:
            return f"No messages found in {source.name}."
        for item in items:
            self.store.add_message(
                item["sender"], item["subject"], item["body"],
                item.get("received") or date.today().isoformat(),
            )
        return (
            f"Imported {len(items)} messages from {source.name}. "
            "Say triage my inbox to sort them."
        )

    def tool_triage(self) -> str:
        ordered = self._sort_all()
        if not ordered:
            return "Your inbox is empty. Say load sample inbox or add a message first."
        counts = Counter(m["category"] for m in ordered)
        summary = ", ".join(f"{name} {counts[name]}" for name in counts)
        lines = [f"Sorted {len(ordered)} messages: {summary}.", "Most important first:"]
        for message in ordered:
            lines.append(_line(message))
            for reason in message["reasons"]:
                lines.append(f"      {reason}")
        return "\n".join(lines)

    def tool_briefing(self) -> str:
        ordered = self._sort_all()
        if not ordered:
            return "Your inbox is empty. Say load sample inbox to see me work."
        counts = Counter(m["category"] for m in ordered)
        lines = [f"Inbox briefing: {len(ordered)} messages waiting."]
        for category in ("Urgent", "Reply needed", "FYI", "Receipt", "Newsletter", "Spam risk"):
            if counts.get(category):
                lines.append(f"  {category}: {counts[category]}")
        top = [m for m in ordered if m["category"] in ("Urgent", "Reply needed")][:3]
        if top:
            lines.append("Start with these:")
            lines.extend(_line(m) for m in top)
        spam = counts.get("Spam risk", 0)
        if spam:
            lines.append(f"Careful: {spam} message(s) flagged as spam risk. Do not click or reply.")
        return "\n".join(lines)

    def tool_list_messages(self, category: str = "") -> str:
        ordered = self._sort_all()
        if category:
            ordered = [m for m in ordered if m["category"].lower() == category.lower()]
        if not ordered:
            label = category or "inbox"
            return f"No {label} messages right now."
        title = f"{category} messages:" if category else "Your inbox, most important first:"
        return "\n".join([title] + [_line(m) for m in ordered])

    def tool_draft_reply(self, message_id: int = 0, tone: str = "warm") -> str:
        message = self.store.find(int(message_id))
        if message is None:
            return f"I could not find message {message_id}. Say triage my inbox to see the numbers."
        result = triage_message(message, self.store.is_vip(message["sender"]))
        message.update(result)
        if result["category"] == "Spam risk":
            self.store.save()
            return (
                f"Message {message_id} is flagged as spam risk, so I will not draft a reply. "
                "Do not click its links. Verify through an official channel instead."
            )
        draft = draft_reply(message, tone)
        message["draft"] = draft
        self.store.save()
        return (
            f"Draft reply to message {message_id} in a {tone} tone. "
            "Review it, fill the brackets, and send it yourself. I never send mail.\n\n"
            + draft
        )

    def tool_search_messages(self, query: str = "") -> str:
        needle = query.strip().lower()
        if not needle:
            return "Tell me what to search for, like: search messages for invoice."
        hits = [
            m for m in self._sort_all()
            if needle in f"{m['sender']} {m['subject']} {m['body']}".lower()
        ]
        if not hits:
            return f"No messages mention {query}."
        return "\n".join([f"Found {len(hits)} message(s) about {query}:"] + [_line(m) for m in hits])

    def tool_archive_message(self, message_id: int = 0) -> str:
        return self._set_status(int(message_id), "archived", "archived")

    def tool_mark_done(self, message_id: int = 0) -> str:
        return self._set_status(int(message_id), "done", "marked done")

    def _set_status(self, message_id: int, status: str, verb: str) -> str:
        message = self.store.find(message_id)
        if message is None:
            return f"I could not find message {message_id}."
        message["status"] = status
        self.store.save()
        return f"Message {message_id} ({message['subject']}) {verb}. It stays in your local store."

    def tool_follow_ups(self) -> str:
        ordered = self._sort_all()
        waiting = [
            m for m in ordered
            if m["category"] in ("Urgent", "Reply needed") and waiting_days(m) >= 2
        ]
        if not waiting:
            return "Nobody has been waiting two days or more for a reply. Clean slate."
        lines = ["These senders are still waiting on you:"]
        for message in sorted(waiting, key=lambda m: -waiting_days(m)):
            lines.append(
                f"  {message['id']}. {message['sender']} about {message['subject']}, "
                f"waiting {waiting_days(message)} days."
            )
        return "\n".join(lines)

    def tool_add_vip(self, name: str = "") -> str:
        if not name.strip():
            return "Tell me the sender name, like: add vip Priya."
        if self.store.add_vip(name):
            return f"{name.strip()} is now a VIP. Their messages score higher in triage."
        return f"{name.strip()} is already on your VIP list."


def _body_text(message: email.message.EmailMessage) -> str:
    if message.is_multipart():
        for part in message.walk():
            if part.get_content_type() == "text/plain":
                return part.get_content()
        return ""
    try:
        return message.get_content()
    except (LookupError, ValueError):
        payload = message.get_payload(decode=True) or b""
        return payload.decode("utf-8", errors="replace")


def _from_email(message: email.message.EmailMessage) -> dict:
    received = ""
    raw_date = message.get("Date")
    if raw_date:
        try:
            received = email.utils.parsedate_to_datetime(str(raw_date)).date().isoformat()
        except (TypeError, ValueError):
            received = ""
    return {
        "sender": str(message.get("From") or "Unknown sender"),
        "subject": str(message.get("Subject") or "(no subject)"),
        "body": _body_text(message).strip(),
        "received": received,
    }


def _read_import_file(source: Path) -> list[dict]:
    suffix = source.suffix.lower()
    if suffix == ".eml":
        with source.open("rb") as stream:
            return [_from_email(BytesParser(policy=policy.default).parse(stream))]
    if suffix == ".mbox":
        box = mailbox.mbox(str(source))
        try:
            return [
                _from_email(email.message_from_bytes(item.as_bytes(), policy=policy.default))
                for item in box
            ]
        finally:
            box.close()
    if suffix == ".json":
        loaded = json.loads(source.read_text(encoding="utf-8"))
        if not isinstance(loaded, list):
            raise ValueError("JSON import needs a list of messages.")
        items = []
        for entry in loaded:
            if isinstance(entry, dict) and entry.get("sender"):
                items.append({
                    "sender": str(entry["sender"]),
                    "subject": str(entry.get("subject") or "(no subject)"),
                    "body": str(entry.get("body") or ""),
                    "received": str(entry.get("received") or ""),
                })
        return items
    if suffix == ".txt":
        text = source.read_text(encoding="utf-8", errors="replace")
        return [{"sender": "Imported note", "subject": source.stem, "body": text, "received": ""}]
    raise ValueError("Supported imports: .eml, .mbox, .json and .txt files.")

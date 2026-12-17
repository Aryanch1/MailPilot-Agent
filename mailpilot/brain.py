"""Understanding plain language commands.

MailPilot runs fully offline with a local rule based brain. That is
the clearly labelled demo mode: no model key is needed and nothing
leaves the machine. If GEMINI_API_KEY is set in the environment,
Google Gemini is asked to classify the command into the same small
intent shape, and any failure falls back to the local brain. The key
is read from the environment only and is never stored.

Author: Aryanmouli Cherupalli
"""

from __future__ import annotations

import json
import os
import re
import urllib.request
from dataclasses import dataclass, field
from typing import Callable

from .tools import TOOL_NAMES


@dataclass(frozen=True)
class Intent:
    tool: str
    arguments: dict = field(default_factory=dict)
    understood: str = ""


_CATEGORY_WORDS = {
    "urgent": "Urgent",
    "reply needed": "Reply needed",
    "reply": "Reply needed",
    "fyi": "FYI",
    "receipt": "Receipt",
    "receipts": "Receipt",
    "newsletter": "Newsletter",
    "newsletters": "Newsletter",
    "spam": "Spam risk",
    "spam risk": "Spam risk",
}


def understand_locally(command: str) -> Intent:
    """Map one plain language command to one validated tool call."""
    text = command.strip()
    lowered = text.lower().strip(" .")

    if lowered in {"help", "what can you do", "commands"}:
        return Intent("help", {}, "You asked what I can do.")
    if lowered in {"load sample inbox", "load sample", "sample inbox", "add sample messages"}:
        return Intent("load_sample", {}, "You want the sample inbox loaded.")
    if lowered in {"triage my inbox", "triage", "sort my inbox", "sort the inbox"}:
        return Intent("triage", {}, "You want your inbox sorted with reasons.")
    if lowered in {"briefing", "brief me", "inbox briefing", "what needs me", "good morning"}:
        return Intent("briefing", {}, "You asked for an inbox briefing.")
    if lowered in {"who is waiting on me", "follow ups", "followups", "who is waiting"}:
        return Intent("follow_ups", {}, "You asked who is still waiting for a reply.")
    if lowered in {"list messages", "show inbox", "my inbox", "show messages"}:
        return Intent("list_messages", {"category": ""}, "You asked to see your inbox.")

    match = re.match(r"show\s+(.+?)(?:\s+messages)?$", lowered)
    if match and match.group(1) in _CATEGORY_WORDS:
        category = _CATEGORY_WORDS[match.group(1)]
        return Intent("list_messages", {"category": category}, f"You asked for {category} messages.")

    match = re.match(
        r"draft\s+(?:a\s+)?(short|warm|formal)?\s*reply\s+to\s+(?:message\s+)?(\d+)$",
        lowered,
    )
    if match:
        tone = match.group(1) or "warm"
        return Intent(
            "draft_reply",
            {"message_id": int(match.group(2)), "tone": tone},
            f"You want a {tone} draft reply to message {match.group(2)}.",
        )

    match = re.match(r"archive\s+(?:message\s+)?(\d+)$", lowered)
    if match:
        return Intent("archive_message", {"message_id": int(match.group(1))},
                      f"You want message {match.group(1)} archived.")

    match = re.match(r"(?:mark\s+)?(?:message\s+)?(\d+)\s+done$|mark\s+done\s+(?:message\s+)?(\d+)$", lowered)
    if match:
        number = match.group(1) or match.group(2)
        return Intent("mark_done", {"message_id": int(number)},
                      f"You want message {number} marked done.")

    match = re.match(r"search messages(?:\s+for)?\s+(.+)$", text, re.IGNORECASE)
    if match:
        return Intent("search_messages", {"query": match.group(1).strip(" .")},
                      "You want to search your messages.")

    match = re.match(r"add vip\s+(.+)$", text, re.IGNORECASE)
    if match:
        return Intent("add_vip", {"name": match.group(1).strip(" .")},
                      "You want a sender marked as VIP.")

    match = re.match(r"import messages from\s+(.+)$", text, re.IGNORECASE)
    if match:
        return Intent("import_messages", {"path": match.group(1).strip(" .\"'")},
                      "You want messages imported from a file.")

    match = re.match(
        r"add message from\s+(.+?)(?:\s+subject\s+(.+?))?(?:\s+body\s+(.+))?$",
        text, re.IGNORECASE,
    )
    if match:
        sender = match.group(1).strip(" .")
        subject = (match.group(2) or "").strip(" .")
        body = (match.group(3) or "").strip()
        if not subject and ":" in sender:
            sender, subject = [part.strip() for part in sender.split(":", 1)]
        return Intent(
            "add_message",
            {"sender": sender, "subject": subject, "body": body},
            f"You want a message from {sender} saved and sorted.",
        )

    return Intent("help", {}, "I did not understand that command yet, so here is what I can do.")


Transport = Callable[[str, dict, dict], dict]


def _default_transport(url: str, payload: dict, headers: dict) -> dict:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=20) as response:  # noqa: S310 - fixed https base
        return json.loads(response.read().decode("utf-8"))


class Brain:
    """Local brain by default, optional model brain when a key is present."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        transport: Transport | None = None,
    ) -> None:
        self.api_key = (
            api_key if api_key is not None
            else os.environ.get("GEMINI_API_KEY", "") or os.environ.get("MAILPILOT_AI_API_KEY", "")
        )
        self.base_url = (
            base_url
            or os.environ.get("MAILPILOT_AI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai")
        ).rstrip("/")
        self.model = model or os.environ.get("MAILPILOT_AI_MODEL", "gemini-3.5-flash-lite")
        self.transport = transport or _default_transport

    @property
    def mode_label(self) -> str:
        if self.api_key:
            return f"Model mode: {self.model} classifies commands, tools run locally."
        return "Demo mode: local brain, no model key set, nothing leaves this machine."

    def understand(self, command: str) -> Intent:
        if not self.api_key:
            return understand_locally(command)
        try:
            return self._understand_with_model(command)
        except Exception:
            return understand_locally(command)

    def _understand_with_model(self, command: str) -> Intent:
        prompt = (
            "Classify this inbox assistant command. Reply with JSON only: "
            '{"tool": "<one tool name>", "arguments": {...}}. '
            f"Tool names: {sorted(TOOL_NAMES)}. "
            "add_message arguments: sender, subject, body. "
            "import_messages arguments: path. "
            "list_messages arguments: category. "
            "draft_reply arguments: message_id, tone. "
            "search_messages arguments: query. "
            "archive_message and mark_done arguments: message_id. "
            "add_vip arguments: name. "
            f"Command: {command}"
        )
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0,
        }
        headers = {"Authorization": f"Bearer {self.api_key}"}
        reply = self.transport(f"{self.base_url}/chat/completions", payload, headers)
        content = reply["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        tool = parsed["tool"]
        if tool not in TOOL_NAMES:
            raise ValueError("Model named an unknown tool.")
        arguments = parsed.get("arguments") or {}
        if not isinstance(arguments, dict):
            raise ValueError("Model arguments were not an object.")
        return Intent(tool, arguments, "The model classified your command.")

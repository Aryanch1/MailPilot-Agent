"""Reply drafts that never send themselves.

A draft is a starting point in the user's voice. Anything MailPilot
does not know is left as a clear bracketed placeholder for the user to
fill in. It never invents a fact, a date or a promise on their behalf.

Author: Aryanmouli Cherupalli
"""

from __future__ import annotations

import re

TONES = ("short", "warm", "formal")


def _first_name(sender: str) -> str:
    cleaned = re.sub(r"<[^>]+>", "", sender).strip(" \"'")
    if "@" in cleaned:
        cleaned = cleaned.split("@")[0].replace(".", " ").replace("_", " ")
    parts = [part for part in re.split(r"\s+", cleaned) if part]
    return parts[0].title() if parts else "there"


def _intent(text: str) -> str:
    lowered = text.lower()
    if any(word in lowered for word in ("interview", "schedule a call", "meeting", "available")):
        return "meeting"
    if any(word in lowered for word in ("deadline", "due", "deliver", "submit")):
        return "deadline"
    if any(word in lowered for word in ("invoice", "payment", "bill", "charged")):
        return "payment"
    if "?" in text:
        return "question"
    return "general"


_BODIES = {
    "meeting": {
        "short": "Thanks for reaching out. [Day and time] works for me. Please send the invite and I will be there.",
        "warm": "Thank you for thinking of me. I would love to talk. [Day and time] works well on my side. Please send the invite and I will come prepared.",
        "formal": "Thank you for your message. I am available on [day and time]. Please share the calendar invite and any material you would like me to review beforehand.",
    },
    "deadline": {
        "short": "Got it, thank you. I am on it and will update you by [time].",
        "warm": "Thank you for the clear note. I have picked this up and I will send you an update by [time]. Shout if anything changes on your side.",
        "formal": "Thank you for your message. I have noted the deadline and will confirm completion by [time]. Please let me know if the requirements change.",
    },
    "payment": {
        "short": "Thanks for sending this over. I will check it and confirm by [time].",
        "warm": "Thank you for sending this over. I will review the details and confirm back to you by [time].",
        "formal": "Thank you for your message. I will review the details and confirm by [time]. Please share any supporting document you would like me to check.",
    },
    "question": {
        "short": "Thanks for asking. [Your answer here]. Happy to share more if useful.",
        "warm": "Great question, thank you for asking. [Your answer here]. I am happy to walk through it in more detail if that helps.",
        "formal": "Thank you for your question. [Your answer here]. Please let me know if you would like any supporting detail.",
    },
    "general": {
        "short": "Thanks for your message. Noted, and I will follow up by [time].",
        "warm": "Thank you for writing in. I have read this carefully and I will follow up by [time] with next steps.",
        "formal": "Thank you for your message. I have noted the details and will respond in full by [time].",
    },
}

_GREETINGS = {"short": "Hi {name},", "warm": "Hi {name},", "formal": "Dear {name},"}
_SIGNOFFS = {
    "short": "Best,\n[Your name]",
    "warm": "Warm regards,\n[Your name]",
    "formal": "Kind regards,\n[Your name]",
}


def draft_reply(message: dict, tone: str = "warm") -> str:
    """Build one reply draft. The user reviews and sends it themselves."""
    tone = tone.lower() if tone and tone.lower() in TONES else "warm"
    name = _first_name(str(message.get("sender", "")))
    subject = str(message.get("subject", "")).strip()
    if not subject.lower().startswith("re:"):
        subject = f"Re: {subject}"
    intent = _intent(f"{message.get('subject', '')}\n{message.get('body', '')}")
    lines = [
        f"Subject: {subject}",
        "",
        _GREETINGS[tone].format(name=name),
        "",
        _BODIES[intent][tone],
        "",
        _SIGNOFFS[tone],
    ]
    return "\n".join(lines)

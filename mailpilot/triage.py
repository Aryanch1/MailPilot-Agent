"""The triage engine: sort every message and say why.

MailPilot never sorts silently. Each message gets a category, a score
and a plain list of reasons, so the user can check every call and
override it. Spam and phishing signals are flagged, never trusted.

Author: Aryanmouli Cherupalli
"""

from __future__ import annotations

import re
from datetime import date

CATEGORIES = ("Urgent", "Reply needed", "FYI", "Receipt", "Newsletter", "Spam risk")

_SPAM_SIGNALS = (
    "you have won", "you won", "claim your prize", "gift card",
    "wire transfer", "verify your password", "account will be closed",
    "click here immediately", "crypto giveaway", "double your money",
    "send your bank details", "lottery",
)
_NEWSLETTER_SIGNALS = (
    "unsubscribe", "weekly digest", "newsletter", "view in browser",
    "manage your preferences", "you are receiving this",
)
_RECEIPT_SIGNALS = (
    "receipt", "invoice", "order confirmed", "order shipped",
    "payment received", "your bill", "amount charged", "tracking number",
)
_URGENT_SIGNALS = (
    "urgent", "asap", "immediately", "deadline", "action required",
    "expires today", "final notice", "payment due", "overdue",
)
_TIME_SIGNALS = ("today", "tonight", "tomorrow", "this evening", "by eod", "end of day")
_OPPORTUNITY_SIGNALS = ("interview", "offer letter", "shortlisted", "next round")
_QUESTION = re.compile(r"\?")
_REPLY_ASK = re.compile(
    r"\b(please reply|let me know|can you|could you|would you|confirm|"
    r"your thoughts|what do you think|are you available)\b",
    re.IGNORECASE,
)
_NO_REPLY = re.compile(r"no[.\-_]?reply|do[.\-_]?not[.\-_]?reply|notifications@", re.IGNORECASE)


def _hits(text: str, signals: tuple[str, ...]) -> list[str]:
    return [signal for signal in signals if signal in text]


def triage_message(message: dict, is_vip: bool = False, today: date | None = None) -> dict:
    """Return category, score and reasons for one message."""
    today = today or date.today()
    text = f"{message.get('subject', '')}\n{message.get('body', '')}".lower()
    sender = str(message.get("sender", ""))
    reasons: list[str] = []
    score = 10

    spam = _hits(text, _SPAM_SIGNALS)
    if spam:
        reasons.append(f"Spam or phishing signals: {', '.join(spam[:3])}.")
        reasons.append("Do not click links or reply. Verify through an official channel.")
        return {"category": "Spam risk", "score": 95, "reasons": reasons}

    newsletter = _hits(text, _NEWSLETTER_SIGNALS)
    if newsletter and not _REPLY_ASK.search(text):
        reasons.append(f"Bulk mail signals: {', '.join(newsletter[:3])}.")
        return {"category": "Newsletter", "score": 5, "reasons": reasons}

    receipt = _hits(text, _RECEIPT_SIGNALS)
    if receipt and not _hits(text, ("payment due", "overdue", "final notice")):
        reasons.append(f"Money record signals: {', '.join(receipt[:3])}.")
        return {"category": "Receipt", "score": 15, "reasons": reasons}

    urgent = _hits(text, _URGENT_SIGNALS)
    if urgent:
        score += 40
        reasons.append(f"Urgency words: {', '.join(urgent[:3])}.")
    timing = _hits(text, _TIME_SIGNALS)
    if timing:
        score += 20
        reasons.append(f"Time pressure: {', '.join(timing[:2])}.")
    opportunity = _hits(text, _OPPORTUNITY_SIGNALS)
    if opportunity:
        score += 25
        reasons.append(f"Opportunity at stake: {', '.join(opportunity[:2])}.")
    if _QUESTION.search(text):
        score += 15
        reasons.append("Asks you a direct question.")
    if _REPLY_ASK.search(text):
        score += 20
        reasons.append("Asks you to reply or confirm.")
    if is_vip:
        score += 20
        reasons.append("Sender is on your VIP list.")
    if _NO_REPLY.search(sender):
        score -= 10
        reasons.append("Sent from a no reply address.")

    waiting = _waiting_days(message, today)
    if waiting >= 3 and score >= 30:
        score += min(waiting, 10)
        reasons.append(f"Waiting {waiting} days already.")

    score = max(0, min(score, 100))
    if score >= 65:
        category = "Urgent"
    elif score >= 30:
        category = "Reply needed"
    else:
        category = "FYI"
        if not reasons:
            reasons.append("No action signals found. Safe to read later.")
    return {"category": category, "score": score, "reasons": reasons}


def _waiting_days(message: dict, today: date) -> int:
    raw = str(message.get("received") or "")
    try:
        received = date.fromisoformat(raw[:10])
    except ValueError:
        return 0
    return max(0, (today - received).days)


def waiting_days(message: dict, today: date | None = None) -> int:
    return _waiting_days(message, today or date.today())

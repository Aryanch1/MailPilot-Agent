"""A realistic sample inbox so the demo shows real triage at work.

Dates are relative to today, so follow up ages always look right.
Every sender here is fictional and made for the demo.

Author: Aryanmouli Cherupalli
"""

from __future__ import annotations

from datetime import date, timedelta


def sample_messages(today: date | None = None) -> list[dict]:
    today = today or date.today()

    def days_ago(count: int) -> str:
        return (today - timedelta(days=count)).isoformat()

    return [
        {
            "sender": "Priya Nair <priya@example.com>",
            "subject": "Interview scheduling for the backend role",
            "body": "Hi, your profile was shortlisted. Are you available for an interview tomorrow? Please reply today so we can lock a slot.",
            "received": days_ago(0),
        },
        {
            "sender": "Accounts Team <accounts@example.com>",
            "subject": "Invoice 1042 payment due",
            "body": "This is a reminder that invoice 1042 is overdue. Payment due immediately to avoid a late fee. Please confirm once paid.",
            "received": days_ago(4),
        },
        {
            "sender": "Weekly Digest <digest@example.com>",
            "subject": "Your weekly digest is ready",
            "body": "Here are the top stories this week. View in browser. Unsubscribe or manage your preferences any time.",
            "received": days_ago(1),
        },
        {
            "sender": "Store Orders <orders@example.com>",
            "subject": "Order confirmed, receipt attached",
            "body": "Order confirmed. Amount charged to your card. Your receipt and tracking number are in this message.",
            "received": days_ago(2),
        },
        {
            "sender": "Prize Center <winner@prize-example.com>",
            "subject": "You have won a gift card",
            "body": "You won. Claim your prize now. Click here immediately and verify your password to release the gift card.",
            "received": days_ago(0),
        },
        {
            "sender": "Sam Carter <sam@example.com>",
            "subject": "Notes from the planning call",
            "body": "Sharing the notes from our planning call for your records. No action needed from your side.",
            "received": days_ago(3),
        },
        {
            "sender": "Meera Joshi <meera@example.com>",
            "subject": "Can you review the launch checklist?",
            "body": "Could you review the launch checklist and let me know your thoughts? The deadline is this evening.",
            "received": days_ago(5),
        },
    ]

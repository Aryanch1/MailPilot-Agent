"""Triage engine tests. Author: Aryanmouli Cherupalli"""

from datetime import date, timedelta

from mailpilot.triage import triage_message, waiting_days

TODAY = date(2026, 12, 17)


def message(sender="A <a@example.com>", subject="", body="", days_ago=0):
    return {
        "sender": sender,
        "subject": subject,
        "body": body,
        "received": (TODAY - timedelta(days=days_ago)).isoformat(),
    }


def test_spam_is_flagged_with_warning():
    result = triage_message(message(body="You have won a gift card. Verify your password."), today=TODAY)
    assert result["category"] == "Spam risk"
    assert any("Do not click" in reason for reason in result["reasons"])


def test_newsletter_sorted_low():
    result = triage_message(message(body="Weekly digest. Unsubscribe any time."), today=TODAY)
    assert result["category"] == "Newsletter"
    assert result["score"] < 20


def test_receipt_sorted_as_receipt():
    result = triage_message(message(subject="Order confirmed", body="Receipt attached."), today=TODAY)
    assert result["category"] == "Receipt"


def test_overdue_invoice_is_not_a_plain_receipt():
    result = triage_message(
        message(subject="Invoice overdue", body="Payment due immediately. Please confirm."),
        today=TODAY,
    )
    assert result["category"] in {"Urgent", "Reply needed"}


def test_interview_tomorrow_is_urgent():
    result = triage_message(
        message(subject="Interview", body="Are you available tomorrow? Please reply today."),
        today=TODAY,
    )
    assert result["category"] == "Urgent"
    assert result["score"] >= 65


def test_plain_question_needs_reply():
    result = triage_message(message(body="Could you review this and let me know?"), today=TODAY)
    assert result["category"] == "Reply needed"


def test_quiet_note_is_fyi_with_reason():
    result = triage_message(message(body="Sharing notes for your records."), today=TODAY)
    assert result["category"] == "FYI"
    assert result["reasons"]


def test_vip_sender_scores_higher():
    base = message(body="Could you review this?")
    plain = triage_message(base, is_vip=False, today=TODAY)
    vip = triage_message(base, is_vip=True, today=TODAY)
    assert vip["score"] > plain["score"]


def test_waiting_message_scores_higher():
    fresh = triage_message(message(body="Could you review this?", days_ago=0), today=TODAY)
    stale = triage_message(message(body="Could you review this?", days_ago=5), today=TODAY)
    assert stale["score"] > fresh["score"]


def test_score_stays_in_range():
    result = triage_message(
        message(body="Urgent deadline today tomorrow interview please reply confirm?"),
        is_vip=True, today=TODAY,
    )
    assert 0 <= result["score"] <= 100


def test_waiting_days_counts():
    assert waiting_days(message(days_ago=4), today=TODAY) == 4
    assert waiting_days({"received": "not a date"}, today=TODAY) == 0

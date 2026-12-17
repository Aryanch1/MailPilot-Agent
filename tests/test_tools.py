"""Tools, drafts, import and store tests. Author: Aryanmouli Cherupalli"""

import json

import pytest

from mailpilot.drafts import draft_reply
from mailpilot.store import Store
from mailpilot.tools import Tools


@pytest.fixture()
def tools(tmp_path):
    return Tools(Store(tmp_path / "store.json"))


def test_add_message_sorts_immediately(tools):
    output = tools.run("add_message", {
        "sender": "Priya", "subject": "Interview",
        "body": "Are you available tomorrow? Please reply today.",
    })
    assert "Urgent" in output


def test_import_json(tools, tmp_path):
    source = tmp_path / "inbox.json"
    source.write_text(json.dumps([
        {"sender": "Sam", "subject": "Hello", "body": "Could you confirm?"},
        {"sender": "Digest", "subject": "News", "body": "Unsubscribe here."},
    ]), encoding="utf-8")
    output = tools.run("import_messages", {"path": str(source)})
    assert "Imported 2" in output


def test_import_eml(tools, tmp_path):
    source = tmp_path / "note.eml"
    source.write_text(
        "From: Meera <meera@example.com>\nSubject: Checklist\n"
        "Content-Type: text/plain; charset=utf-8\n\nCould you review this?\n",
        encoding="utf-8",
    )
    output = tools.run("import_messages", {"path": str(source)})
    assert "Imported 1" in output
    assert "Checklist" in tools.run("triage", {})


def test_import_missing_file_is_plain(tools):
    assert "could not find" in tools.run("import_messages", {"path": "/nope/missing.mbox"})


def test_vip_round_trip(tools):
    assert "VIP" in tools.run("add_vip", {"name": "Priya"})
    assert "already" in tools.run("add_vip", {"name": "Priya"})


def test_mark_done_removes_from_inbox(tools):
    tools.run("load_sample", {})
    tools.run("mark_done", {"message_id": 1})
    assert "Interview scheduling" not in tools.run("list_messages", {"category": ""})


def test_unknown_message_id_is_plain(tools):
    assert "could not find" in tools.run("draft_reply", {"message_id": 99})


def test_draft_tones_differ():
    message = {"sender": "Priya Nair <priya@example.com>", "subject": "Call",
               "body": "Are you available for a meeting?"}
    short = draft_reply(message, "short")
    formal = draft_reply(message, "formal")
    assert short != formal
    assert "Dear Priya" in formal
    assert "[Your name]" in short


def test_draft_does_not_double_re():
    message = {"sender": "Sam", "subject": "Re: Plan", "body": "Thoughts?"}
    assert draft_reply(message).count("Re:") == 1


def test_store_persists(tmp_path):
    path = tmp_path / "store.json"
    first = Store(path)
    first.add_message("Sam", "Hello", "Body", "2026-12-17")
    second = Store(path)
    assert second.messages[0]["subject"] == "Hello"
    assert second.data["next_id"] == 2

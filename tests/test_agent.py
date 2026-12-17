"""Agent and brain tests. Author: Aryanmouli Cherupalli"""

import json

import pytest

from mailpilot.agent import MailPilot
from mailpilot.brain import Brain, understand_locally
from mailpilot.store import Store


@pytest.fixture()
def agent(tmp_path):
    return MailPilot(store=Store(tmp_path / "store.json"), brain=Brain(api_key=""))


def test_demo_mode_label_without_key():
    assert "Demo mode" in Brain(api_key="").mode_label


def test_brain_understands_triage():
    assert understand_locally("triage my inbox").tool == "triage"


def test_brain_understands_draft_with_tone():
    intent = understand_locally("draft a formal reply to message 3")
    assert intent.tool == "draft_reply"
    assert intent.arguments == {"message_id": 3, "tone": "formal"}


def test_brain_understands_add_message():
    intent = understand_locally("add message from Priya subject Interview body Are you free tomorrow?")
    assert intent.tool == "add_message"
    assert intent.arguments["sender"] == "Priya"
    assert intent.arguments["subject"] == "Interview"


def test_brain_understands_category_list():
    intent = understand_locally("show urgent")
    assert intent.arguments["category"] == "Urgent"


def test_unknown_command_falls_back_to_help():
    assert understand_locally("sing me a song").tool == "help"


def test_sample_then_triage(agent):
    agent.handle("load sample inbox", show_steps=False)
    output = agent.handle("triage my inbox", show_steps=False)
    assert "Sorted 7 messages" in output
    assert "Spam risk" in output
    assert "Urgent" in output


def test_briefing_names_top_actions(agent):
    agent.handle("load sample inbox", show_steps=False)
    output = agent.handle("briefing", show_steps=False)
    assert "Inbox briefing" in output
    assert "Start with these" in output


def test_draft_never_sends_and_keeps_placeholders(agent):
    agent.handle("load sample inbox", show_steps=False)
    output = agent.handle("draft a warm reply to message 1", show_steps=False)
    assert "I never send mail" in output
    assert "[Day and time]" in output
    assert "Re: Interview scheduling" in output


def test_no_draft_for_spam(agent):
    agent.handle("load sample inbox", show_steps=False)
    output = agent.handle("draft a reply to message 5", show_steps=False)
    assert "spam risk" in output
    assert "Subject:" not in output


def test_follow_ups_and_archive(agent):
    agent.handle("load sample inbox", show_steps=False)
    waiting = agent.handle("who is waiting on me", show_steps=False)
    assert "waiting" in waiting
    agent.handle("archive message 7", show_steps=False)
    output = agent.handle("show reply needed", show_steps=False)
    assert "launch checklist" not in output


def test_chained_commands(agent):
    output = agent.handle("load sample inbox and then briefing", show_steps=False)
    assert "Loaded 7" in output
    assert "Inbox briefing" in output


def test_search_finds_invoice(agent):
    agent.handle("load sample inbox", show_steps=False)
    output = agent.handle("search messages for invoice", show_steps=False)
    assert "Invoice 1042" in output


def test_model_brain_validates_tool_allowlist():
    def transport(url, payload, headers):
        return {"choices": [{"message": {"content": json.dumps(
            {"tool": "delete_everything", "arguments": {}})}}]}

    brain = Brain(api_key="test", transport=transport)
    assert brain.understand("triage my inbox").tool == "triage"


def test_model_brain_accepts_known_tool():
    def transport(url, payload, headers):
        return {"choices": [{"message": {"content": json.dumps(
            {"tool": "briefing", "arguments": {}})}}]}

    brain = Brain(api_key="test", transport=transport)
    assert brain.understand("what needs me").tool == "briefing"

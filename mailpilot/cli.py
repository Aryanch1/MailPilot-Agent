"""Command line entry point for MailPilot.

Run one command, open an interactive session, or watch the demo.
The demo uses a throwaway store, so it never touches real messages.

Author: Aryanmouli Cherupalli
"""

from __future__ import annotations

import argparse
import tempfile
from pathlib import Path

from .agent import MailPilot
from .brain import Brain
from .store import Store

DEMO_COMMANDS = [
    "load sample inbox",
    "triage my inbox",
    "briefing",
    "draft a warm reply to message 1",
    "who is waiting on me",
    "search messages for invoice",
]


def run_demo() -> str:
    with tempfile.TemporaryDirectory() as folder:
        agent = MailPilot(
            store=Store(Path(folder) / "demo.json"),
            brain=Brain(api_key=""),
        )
        lines = [
            "MailPilot demo session. Demo mode: local brain, no model key set, "
            "nothing leaves this machine.",
            "",
        ]
        for command in DEMO_COMMANDS:
            lines.append(f"You: {command}")
            lines.append(agent.handle(command))
            lines.append("")
        return "\n".join(lines).rstrip()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="mailpilot",
        description="A Jarvis style inbox agent that triages messages and drafts replies.",
    )
    parser.add_argument("command", nargs="*", help="One plain language command.")
    parser.add_argument("--demo", action="store_true", help="Run the offline demo session.")
    parser.add_argument("--store", default="", help="Path to the local JSON store.")
    parser.add_argument("--quiet", action="store_true", help="Hide the agent steps.")
    args = parser.parse_args(argv)

    if args.demo:
        print(run_demo())
        return 0

    agent = MailPilot(store=Store(args.store) if args.store else Store())
    if args.command:
        print(agent.handle(" ".join(args.command), show_steps=not args.quiet))
        return 0

    print(f"MailPilot ready. {agent.mode_label}")
    print("Say help to see commands. Say quit to leave.")
    while True:
        try:
            command = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if command.lower() in {"quit", "exit"}:
            return 0
        if command:
            print(agent.handle(command, show_steps=not args.quiet))
            print()

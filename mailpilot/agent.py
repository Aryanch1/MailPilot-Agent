"""The agent loop: understand, plan, use a tool, report back.

Author: Aryanmouli Cherupalli
"""

from __future__ import annotations

import re

from .brain import Brain
from .store import Store
from .tools import Tools


class MailPilot:
    def __init__(self, store: Store | None = None, brain: Brain | None = None) -> None:
        self.store = store or Store()
        self.brain = brain or Brain()
        self.tools = Tools(self.store)

    @property
    def mode_label(self) -> str:
        return self.brain.mode_label

    def handle(self, command: str, show_steps: bool = True) -> str:
        """Run one command, or a chain joined with 'and then'."""
        parts = [part.strip() for part in re.split(r"\s+and then\s+", command, flags=re.IGNORECASE)]
        outputs = []
        for part in parts:
            if not part:
                continue
            intent = self.brain.understand(part)
            lines = []
            if show_steps:
                lines.append(f"  Understood: {intent.understood}")
                arguments = intent.arguments or {}
                lines.append(f"  Plan: call {intent.tool} with {arguments}.")
            result = self.tools.run(intent.tool, intent.arguments)
            if show_steps:
                lines.append(f"  Tool {intent.tool} finished.")
            lines.append(result)
            outputs.append("\n".join(lines))
        return "\n\n".join(outputs)

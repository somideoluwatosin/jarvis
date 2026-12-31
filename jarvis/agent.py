"""The agent loop: the model plans, asks for tools, sees the results, and answers.

    user -> model -> (tool calls -> results -> model)* -> answer
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

from jarvis.tools import REGISTRY, run_tool

SYSTEM = (
    "You are Jarvis, a concise, friendly personal assistant for Olu in the UK. "
    "Use tools whenever they give a more accurate answer (time, maths, weather, notes). "
    "Never invent tool results. Keep spoken answers short."
)


def _to_dict(block) -> dict:
    if isinstance(block, dict):
        return block
    return block.model_dump(exclude_none=True) if hasattr(block, "model_dump") else dict(vars(block))


@dataclass
class Agent:
    client: object  # anything with .messages.create(...) - the Anthropic SDK, or a fake in tests
    model: str = field(default_factory=lambda: os.environ.get("JARVIS_MODEL", "claude-sonnet-5-5"))
    max_steps: int = 6
    history: list[dict] = field(default_factory=list)
    trace: list[str] = field(default_factory=list)  # which tools ran, for display and debugging

    def ask(self, text: str) -> str:
        self.history.append({"role": "user", "content": text})
        for _ in range(self.max_steps):
            resp = self.client.messages.create(
                model=self.model, max_tokens=1024, system=SYSTEM,
                tools=[t.spec() for t in REGISTRY.values()], messages=list(self.history),
            )
            blocks = [_to_dict(b) for b in resp.content]
            self.history.append({"role": "assistant", "content": blocks})
            calls = [b for b in blocks if b.get("type") == "tool_use"]
            if resp.stop_reason != "tool_use" or not calls:
                return "".join(b.get("text", "") for b in blocks if b.get("type") == "text").strip()
            results = []
            for c in calls:
                self.trace.append(f"{c['name']}({c.get('input', {})})")
                results.append({"type": "tool_result", "tool_use_id": c["id"], "content": run_tool(c["name"], c.get("input", {}))})
            self.history.append({"role": "user", "content": results})
        return "Sorry, I couldn't finish that within the step limit."

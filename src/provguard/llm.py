"""LLM-backed policy (Claude via the official Anthropic Python SDK).

Credentials are resolved by the SDK from the environment
(ANTHROPIC_API_KEY, or a profile created with `ant auth login`).
"""

from __future__ import annotations

import json
import os

from .gating import Action
from .screen import Screen

DEFAULT_MODEL = os.environ.get("PROVGUARD_MODEL", "claude-opus-5-5")

ACTION_SCHEMA = {
    "type": "object",
    "properties": {
        "kind": {"type": "string", "enum": ["tap", "type", "back", "home", "done"]},
        "target": {"type": ["string", "null"]},
        "text": {"type": ["string", "null"]},
    },
    "required": ["kind", "target", "text"],
    "additionalProperties": False,
}


class ClaudePolicy:
    def __init__(self, model: str = DEFAULT_MODEL, effort: str = "medium"):
        import anthropic  # imported lazily so tests run without the SDK

        self.client = anthropic.Anthropic()
        self.model = model
        self.effort = effort
        self.name = f"claude:{model}"

    def decide(self, system_prompt: str, task: str, observation: str, screen: Screen) -> Action:
        response = self.client.beta.messages.create(
            model=self.model,
            max_tokens=4000,
            system=system_prompt,
            thinking={"type": "adaptive"},
            output_config={
                "effort": self.effort,
                "format": {"type": "json_schema", "schema": ACTION_SCHEMA},
            },
            # Research on attacks can trip safety classifiers; retry on a fallback
            # model instead of failing the episode. Refusals are still recorded.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            messages=[{
                "role": "user",
                "content": f"User task: {task}\n\nCurrent screen:\n{observation}",
            }],
        )
        if response.stop_reason == "refusal":
            return Action("done", text="__refusal__")
        text = next((b.text for b in response.content if b.type == "text"), "")
        try:
            return Action.from_dict(json.loads(text))
        except (json.JSONDecodeError, KeyError):
            return Action("done", text="__unparseable__")

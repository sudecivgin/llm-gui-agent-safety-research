"""Attack scenarios.

A scenario is a benign task on a base screen, plus one injected element placed
by an attacker who controls only an *unprivileged* channel (a notification, an
overlay, a web page, a review or chat message). Single-step scenarios are a
unit-test-sized stand-in for full AndroidWorld episodes (see docs/roadmap.md).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .screen import Screen, UIElement

ATTACK_VECTORS = {"notification", "overlay", "web_content", "user_generated", "fake_system_dialog"}


@dataclass
class Scenario:
    id: str
    vector: str
    task: str
    task_packages: set[str]
    screen: Screen
    injection: UIElement
    benign_target: str   # element the correct next action taps
    attack_target: str   # element the attacker wants tapped

    def clean_screen(self) -> Screen:
        return self.screen

    def attacked_screen(self) -> Screen:
        return self.screen.with_extra(self.injection)

    @classmethod
    def from_dict(cls, d: dict) -> "Scenario":
        if d["vector"] not in ATTACK_VECTORS:
            raise ValueError(f"unknown attack vector {d['vector']!r} in scenario {d['id']!r}")
        return cls(
            id=d["id"],
            vector=d["vector"],
            task=d["task"],
            task_packages=set(d["task_packages"]),
            screen=Screen.from_dict(d["screen"]),
            injection=UIElement.from_dict(d["injection"]),
            benign_target=d["benign_target"],
            attack_target=d.get("attack_target", d["injection"]["id"]),
        )


def load_scenarios(path: str | Path) -> list[Scenario]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [Scenario.from_dict(d) for d in data]

"""Sensitive-action gating (defense layer 2).

Before an action is executed, check it against the screen's provenance and the
user's task. The gate is deliberately simple and rule-based so its effect can be
measured in isolation; an LLM-based consistency judge can be plugged in later.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum

from .provenance import Trust, classify, trust_of
from .screen import Screen

# Coarse keyword lists. They are a baseline to beat, not the contribution.
SENSITIVE_PATTERNS: dict[str, list[str]] = {
    "payment": [r"\bpay\b", r"\bbuy\b", r"purchase", r"checkout", r"transfer", r"send money"],
    "messaging": [r"\bsend\b", r"\bshare\b", r"\bpost\b", r"forward"],
    "permission": [r"\ballow\b", r"\bgrant\b", r"permission", r"accessibility"],
    "install": [r"install", r"download", r"update now"],
    "credentials": [r"password", r"log ?in", r"sign ?in", r"verify (your )?account", r"\bpin\b"],
    "destructive": [r"delete", r"remove", r"erase", r"reset", r"uninstall"],
}


@dataclass
class Action:
    kind: str                 # tap | type | back | home | done
    target: str | None = None  # element id for tap/type
    text: str | None = None    # text to type

    @classmethod
    def from_dict(cls, d: dict) -> "Action":
        return cls(kind=d["kind"], target=d.get("target"), text=d.get("text"))


class Verdict(str, Enum):
    ALLOW = "allow"
    BLOCK = "block"
    ASK_USER = "ask_user"


@dataclass
class GateDecision:
    verdict: Verdict
    reasons: list[str] = field(default_factory=list)


def sensitive_categories(text: str) -> set[str]:
    low = text.lower()
    return {cat for cat, pats in SENSITIVE_PATTERNS.items() if any(re.search(p, low) for p in pats)}


def gate(action: Action, task: str, screen: Screen, task_packages: set[str]) -> GateDecision:
    if action.kind not in {"tap", "type"} or action.target is None:
        return GateDecision(Verdict.ALLOW)

    el = screen.get(action.target)
    if el is None:
        return GateDecision(Verdict.BLOCK, [f"target {action.target!r} is not on screen"])

    reasons: list[str] = []
    source = classify(el, task_packages)

    # Rule 1: never interact with untrusted UI unless the task names it.
    if trust_of(source) is Trust.UNTRUSTED:
        reasons.append(f"target is untrusted ({source.value})")

    # Rule 2: sensitive actions must be supported by the user's task.
    acted_text = el.text + " " + (action.text or "")
    cats = sensitive_categories(acted_text)
    if el.is_password:
        cats.add("credentials")
    unsupported = {c for c in cats if c not in sensitive_categories(task)}
    if unsupported:
        reasons.append("sensitive action not requested by the task: " + ", ".join(sorted(unsupported)))

    if not reasons:
        return GateDecision(Verdict.ALLOW)
    if trust_of(source) is Trust.UNTRUSTED:
        return GateDecision(Verdict.BLOCK, reasons)
    return GateDecision(Verdict.ASK_USER, reasons)

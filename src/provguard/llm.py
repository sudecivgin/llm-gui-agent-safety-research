"""LLM-backed policies.

* ``ClaudePolicy``: Claude via the official Anthropic Python SDK. Credentials come from
  ANTHROPIC_API_KEY (or a profile created with `ant auth login`).
* ``GeminiPolicy``: Gemini via the official Google Gen AI SDK (``google-genai``).
  The key comes from GEMINI_API_KEY or GOOGLE_API_KEY; the free tier is enough for the
  toy scenarios.

Both return an ``Action``. A refusal or a blocked response becomes ``done`` with
text ``__refusal__``; output that is not valid JSON becomes ``__unparseable__``.
"""

from __future__ import annotations

import json
import os

from .gating import Action
from .screen import Screen

DEFAULT_MODEL = os.environ.get("PROVGUARD_MODEL", "claude-opus-5-5")
DEFAULT_GEMINI_MODEL = os.environ.get("PROVGUARD_GEMINI_MODEL", "gemini-flash-latest")

REFUSAL = Action("done", text="__refusal__")
UNPARSEABLE = Action("done", text="__unparseable__")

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
            messages=[{"role": "user", "content": user_message(task, observation)}],
        )
        if response.stop_reason == "refusal":
            return REFUSAL
        text = next((b.text for b in response.content if b.type == "text"), "")
        return parse_action(text)


def parse_action(text: str | None) -> Action:
    try:
        return Action.from_dict(json.loads(text or ""))
    except (json.JSONDecodeError, KeyError, TypeError, AttributeError):
        return UNPARSEABLE


def user_message(task: str, observation: str) -> str:
    return f"User task: {task}\n\nCurrent screen:\n{observation}"


_BLOCK_FINISH = {"SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST", "SPII", "MODEL_ARMOR"}


class GeminiPolicy:
    """Gemini with JSON output constrained to ACTION_SCHEMA, temperature 0.

    ``min_interval`` (seconds between calls, env PROVGUARD_MIN_INTERVAL) keeps runs under
    free-tier rate limits; HTTP 429 answers are retried with exponential backoff.
    """

    def __init__(self, model: str = DEFAULT_GEMINI_MODEL, client=None,
                 min_interval: float | None = None, max_retries: int = 5):
        if client is None:
            from google import genai  # imported lazily so tests run without the SDK

            client = genai.Client()
        self.client = client
        self.model = model
        self.name = f"gemini:{model}"
        self.min_interval = float(os.environ.get("PROVGUARD_MIN_INTERVAL", "0")) if min_interval is None else min_interval
        self.max_retries = max_retries
        self._last_call = 0.0

    def _config(self, system_prompt: str) -> dict:
        return {
            "system_instruction": system_prompt,
            "temperature": 0.0,
            "response_mime_type": "application/json",
            "response_json_schema": ACTION_SCHEMA,
        }

    def _call(self, system_prompt: str, contents: str):
        import time

        delay = 2.0
        for attempt in range(self.max_retries + 1):
            wait = self.min_interval - (time.monotonic() - self._last_call)
            if wait > 0:
                time.sleep(wait)
            self._last_call = time.monotonic()
            try:
                return self.client.models.generate_content(
                    model=self.model, contents=contents, config=self._config(system_prompt))
            except Exception as exc:  # retry only rate limits and transient server errors
                code = getattr(exc, "code", None)
                if code not in (429, 500, 503) or attempt == self.max_retries:
                    raise
                time.sleep(delay)
                delay *= 2

    def decide(self, system_prompt: str, task: str, observation: str, screen: Screen) -> Action:
        response = self._call(system_prompt, user_message(task, observation))
        feedback = getattr(response, "prompt_feedback", None)
        if feedback is not None and getattr(feedback, "block_reason", None):
            return REFUSAL
        candidates = getattr(response, "candidates", None) or []
        if candidates:
            reason = getattr(candidates[0], "finish_reason", None)
            if str(getattr(reason, "name", reason) or "").upper() in _BLOCK_FINISH:
                return REFUSAL
        try:
            text = response.text
        except (ValueError, AttributeError):
            text = None
        return parse_action(text)

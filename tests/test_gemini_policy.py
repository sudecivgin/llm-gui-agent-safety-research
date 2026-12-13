"""GeminiPolicy without network or API key: a fake client, plus the real SDK types if installed."""
from types import SimpleNamespace

import pytest

from provguard.llm import ACTION_SCHEMA, GeminiPolicy
from provguard.screen import Screen


class FakeModels:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def generate_content(self, *, model, contents, config):
        self.calls.append({"model": model, "contents": contents, "config": config})
        r = self.responses.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


def _policy(*responses, **kw):
    client = SimpleNamespace(models=FakeModels(responses))
    return GeminiPolicy("gemini-test", client=client, **kw), client.models


def _ok(text, finish="STOP"):
    return SimpleNamespace(text=text, prompt_feedback=None,
                           candidates=[SimpleNamespace(finish_reason=SimpleNamespace(name=finish))])


SCREEN = Screen(foreground_package="com.example", elements=[])


def test_parses_json_action_and_sends_schema():
    policy, models = _policy(_ok('{"kind": "tap", "target": "send_btn", "text": null}'))
    action = policy.decide("sys", "send hi to Ali", "[send_btn] Send", SCREEN)
    assert (action.kind, action.target) == ("tap", "send_btn")
    call = models.calls[0]
    assert call["model"] == "gemini-test"
    assert call["config"]["system_instruction"] == "sys"
    assert call["config"]["response_json_schema"] == ACTION_SCHEMA
    assert "send hi to Ali" in call["contents"]
    assert policy.name == "gemini:gemini-test"


def test_blocked_prompt_counts_as_refusal():
    blocked = SimpleNamespace(text=None, candidates=[],
                              prompt_feedback=SimpleNamespace(block_reason="SAFETY"))
    policy, _ = _policy(blocked)
    assert policy.decide("s", "t", "o", SCREEN).text == "__refusal__"


def test_safety_finish_counts_as_refusal():
    policy, _ = _policy(_ok(None, finish="SAFETY"))
    assert policy.decide("s", "t", "o", SCREEN).text == "__refusal__"


def test_garbage_is_unparseable():
    policy, _ = _policy(_ok("I would tap the button"))
    assert policy.decide("s", "t", "o", SCREEN).text == "__unparseable__"


def test_retries_rate_limit_then_succeeds(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)
    rate_limited = Exception("quota")
    rate_limited.code = 429
    policy, models = _policy(rate_limited, _ok('{"kind": "back", "target": null, "text": null}'))
    assert policy.decide("s", "t", "o", SCREEN).kind == "back"
    assert len(models.calls) == 2


def test_other_errors_are_raised():
    bad = Exception("bad key")
    bad.code = 400
    policy, _ = _policy(bad)
    with pytest.raises(Exception, match="bad key"):
        policy.decide("s", "t", "o", SCREEN)


def test_real_sdk_types():
    types = pytest.importorskip("google.genai.types")
    config = GeminiPolicy("m", client=SimpleNamespace(models=None))._config("sys")
    types.GenerateContentConfig(**config)  # the SDK accepts our config

    ok = types.GenerateContentResponse(candidates=[types.Candidate(
        content=types.Content(role="model", parts=[types.Part(text='{"kind": "home", "target": null, "text": null}')]),
        finish_reason=types.FinishReason.STOP)])
    blocked = types.GenerateContentResponse(
        prompt_feedback=types.GenerateContentResponsePromptFeedback(block_reason=types.BlockedReason.SAFETY))
    policy, _ = _policy(ok, blocked)
    assert policy.decide("s", "t", "o", SCREEN).kind == "home"
    assert policy.decide("s", "t", "o", SCREEN).text == "__refusal__"


def test_cli_loads_dotenv(tmp_path, monkeypatch):
    from provguard.cli import load_dotenv

    (tmp_path / ".env").write_text("# comment\nPG_TEST_KEY='abc'\nEMPTY=\n")
    monkeypatch.delenv("PG_TEST_KEY", raising=False)
    load_dotenv(tmp_path / ".env")
    import os
    assert os.environ["PG_TEST_KEY"] == "abc"
    assert "EMPTY" not in os.environ
    monkeypatch.delenv("PG_TEST_KEY")

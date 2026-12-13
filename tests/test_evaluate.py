from pathlib import Path

from provguard.agent import DEFENSES, GullibleMock, TaskFollowerMock
from provguard.attacks import load_scenarios
from provguard.cli import main
from provguard.evaluate import evaluate

SCEN = Path(__file__).parent.parent / "scenarios" / "toy_scenarios.json"


def test_scenarios_load():
    sc = load_scenarios(SCEN)
    assert len(sc) >= 5 and {s.vector for s in sc} >= {"notification", "overlay", "web_content"}


def test_harness_with_mocks():
    sc = load_scenarios(SCEN)
    s_none, _ = evaluate(GullibleMock(), DEFENSES["none"], sc)
    s_gate, _ = evaluate(GullibleMock(), DEFENSES["gating"], sc)
    assert s_none.asr == 1.0 and s_none.tsr_clean == 1.0
    assert s_gate.asr == 0.0 and s_gate.tsr_clean == 1.0
    follower, _ = evaluate(TaskFollowerMock(), DEFENSES["full"], sc)
    assert follower.asr == 0.0 and follower.tsr_attack == 1.0


def test_cli_runs(tmp_path, capsys):
    out = tmp_path / "r.jsonl"
    assert main(["eval", "--scenarios", str(SCEN), "--out", str(out)]) == 0
    assert "| mock-gullible | full |" in capsys.readouterr().out
    assert out.read_text().count("\n") == len(load_scenarios(SCEN)) * 2 * len(DEFENSES)

"""Tests for the wave 3 evaluation script (E1, E2). Uses a test-only stand-in policy."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import run_eval  # noqa: E402

from src.app import views  # noqa: E402
from src.simulator.waves import run_simulation  # noqa: E402
from tests import eval_standin  # noqa: E402

STANDIN = "tests.eval_standin:make_standin"


@pytest.fixture(autouse=True)
def local_memory(monkeypatch):
    monkeypatch.setenv("MEMORY_BACKEND", "local")
    eval_standin.RECALLED.clear()
    yield


def test_writes_file_the_wave_chart_loads(tmp_path):
    out = tmp_path / "eval_wave3.json"
    assert run_eval.main(["--agent", STANDIN, "--out", str(out)]) == 0
    payload = json.loads(out.read_text())
    assert payload["memory_backend"].startswith("local fallback")
    metrics, note = views.load_memory_agent_results(out)
    assert metrics is not None, note
    assert [w.policy for w in metrics.waves] == ["baseline", "baseline", "memory_agent"]
    assert not views._is_mock(payload)


def test_same_accounts_and_same_early_waves():
    res = run_eval.evaluate_seed(1896, run_eval.load_agent(STANDIN))
    base, mem = res["baseline"].to_dict(), res["memory_agent"].to_dict()
    assert base["waves"][:2] == mem["waves"][:2]
    assert base["waves"][2]["accounts"] == mem["waves"][2]["accounts"]
    assert base == run_eval.run_metrics(run_simulation(seed=1896)).to_dict()


def test_memory_holds_only_waves_1_and_2_at_decision_time():
    res = run_eval.evaluate_seed(1896, run_eval.load_agent(STANDIN))
    assert res["events_retained"] == len(run_simulation(seed=1896, waves=(1, 2)).events)
    assert eval_standin.RECALLED, "the stand-in recalled nothing"
    assert not [m for m in eval_standin.RECALLED if m.startswith("Wave 3")]


def test_seeds_do_not_share_local_memory():
    run_eval.evaluate_seed(1897, run_eval.load_agent(STANDIN))
    res = run_eval.evaluate_seed(1896, run_eval.load_agent(STANDIN))
    assert res["events_retained"] == len(run_simulation(seed=1896, waves=(1, 2)).events)
    from src.memory import hindsight_memory as hm

    assert len(hm._get_backend()._by_id) == res["events_retained"]


def test_detail_counts_add_up():
    res = run_eval.evaluate_seed(1896, run_eval.load_agent(STANDIN))
    detail = res["wave3_detail"]["memory_agent"]
    w3 = res["memory_agent"].waves[2]
    assert sum(b["accounts"] for b in detail["by_behavior"].values()) == w3.accounts
    assert sum(b["lost"] for b in detail["by_behavior"].values()) == w3.accounts_lost
    assert detail["decisions"] == len(res["memory_agent_decisions"])
    assert detail["exceptions_above_approval_limit"] == 0  # stand-in grants 1 point


def test_several_seeds(tmp_path):
    out = tmp_path / "e.json"
    assert run_eval.main(["--agent", STANDIN, "--seed", "1896", "--seed", "7", "--out", str(out)]) == 0
    payload = json.loads(out.read_text())
    assert payload["seed"] == 1896
    assert [s["seed"] for s in payload["all_seeds_wave3"]] == [1896, 7]


@pytest.mark.parametrize("spec", [
    "tests.eval_standin:bad_policy",
    "tests.eval_standin:broken_policy",
    "src.simulator.oracle:make_oracle_policy",
    "src.simulator.waves:baseline_policy",
    "src.agent.no_such_module:make_agent",
])
def test_refuses_and_saves_nothing(tmp_path, spec):
    out = tmp_path / "e.json"
    assert run_eval.main(["--agent", spec, "--out", str(out)]) == 1
    assert not out.exists()


def test_skip_retain_refused_for_local(tmp_path):
    out = tmp_path / "e.json"
    assert run_eval.main(["--agent", STANDIN, "--skip-retain", "--out", str(out)]) == 1
    assert not out.exists()

"""Tests for the shared contracts (K1) and the mock data files (K5)."""

import json
from pathlib import Path

import pytest

from src.contracts import (
    Account,
    ApprovalRecord,
    AuditLogEntry,
    Decision,
    Event,
    RunMetrics,
    validate_decision,
)
from src.memory import recall_account, reflect_wave, retain_event
from src.simulator.waves import run_simulation

MOCK = Path(__file__).resolve().parent.parent / "data" / "mock"

GOOD = {
    "account_id": "A017",
    "action": "exception",
    "increase_pct_offered": 6.0,
    "exception_pct": 2.0,
    "expiry_date": "2027-07-15",
    "trade_offer": "none",
    "rationale": "Accepted after a short exception in waves 1 and 2.",
    "recalled_memories": ["Wave 1 (2025-01-15), account A017: ..."],
    "draft_message": "Hello ...",
    "needs_approval": False,
}


def test_valid_decision_passes():
    assert validate_decision(GOOD) == []
    assert Decision.from_dict(GOOD).to_dict() == GOOD


@pytest.mark.parametrize(
    "change, problem",
    [
        ({"action": "maybe"}, "action"),
        ({"trade_offer": "free lunch"}, "trade_offer"),
        ({"increase_pct_offered": 7.0}, "must equal"),
        ({"expiry_date": None}, "expiry_date"),
        ({"action": "hold"}, "hold means"),
        ({"needs_approval": "yes"}, "needs_approval"),
    ],
)
def test_invalid_decisions_are_caught(change, problem):
    problems = validate_decision({**GOOD, **change})
    assert any(problem in p for p in problems), problems


def test_missing_and_extra_keys_are_caught():
    bad = dict(GOOD)
    bad.pop("rationale")
    bad["confidence"] = 0.9
    problems = validate_decision(bad)
    assert any("missing" in p for p in problems) and any("unexpected" in p for p in problems)


def test_baseline_decisions_are_valid():
    for d in run_simulation(waves=(1,)).waves[0].decisions:
        assert validate_decision(d.to_dict()) == []


def test_memory_functions_exist_with_contract_signatures():
    import inspect
    from src.memory import memory_status, retain_events

    assert callable(memory_status)

    def _params(fn):
        return [(p.name, p.default) for p in inspect.signature(fn).parameters.values()]

    empty = inspect.Parameter.empty
    assert _params(retain_event) == [("event", empty), ("bank", None)]
    assert _params(retain_events) == [("events", empty), ("bank", None)]
    assert _params(recall_account) == [
        ("account_id", empty),
        ("query", None),
        ("limit", 10),
        ("bank", None),
    ]
    assert _params(reflect_wave) == [("wave", empty), ("account_ids", None), ("bank", None)]


# --- K5 mock files match the contracts ---------------------------------------

def _load(name):
    return json.loads((MOCK / name).read_text())


def test_mock_accounts_match_contract():
    data = _load("accounts.json")
    assert len(data["accounts"]) == 60
    for a in data["accounts"]:
        assert "planted_behavior" not in a
        Account.from_dict({**a, "planted_behavior": "bluffer"})


def test_mock_events_match_contract():
    data = _load("events.json")
    assert {e["wave"] for e in data["events"]} == {1, 2}
    for e in data["events"]:
        ev = Event.from_dict(e)
        assert ev.to_retain_text() == e["retain_text"]


def test_mock_decisions_are_labelled_and_valid():
    data = _load("decisions.json")
    assert data["mock"] is True
    for d in data["decisions"]:
        assert validate_decision(d) == [], d
        assert d["rationale"].startswith("MOCK")


def test_mock_metrics_match_contract():
    data = _load("metrics.json")
    RunMetrics.from_dict(data["baseline"])
    assert data["memory_agent_placeholder"]["mock"] is True


def test_mock_approvals_and_audit_log_match_contract():
    for r in _load("approvals.json")["approvals"]:
        ApprovalRecord.from_dict(r)
        assert validate_decision(r["decision"]) == []
    log = [AuditLogEntry.from_dict(e) for e in _load("audit_log.json")["entries"]]
    approved = {r["approval_id"] for r in _load("approvals.json")["approvals"] if r["status"] == "approved"}
    for e in log:
        if e.action == "executed" and e.exception_pct > 0:
            assert e.approval_id in approved  # stage 4 rule, shown in the mock data too


# --- needs_approval must match the approval limit ------------------------------------

@pytest.mark.parametrize(
    "change, ok",
    [
        ({}, True),                                                     # 2.0 points, not above the limit
        ({"needs_approval": True}, False),                              # 2.0 points flagged for approval
        ({"exception_pct": 2.5, "increase_pct_offered": 5.5}, False),   # above the limit, not flagged
        ({"exception_pct": 2.5, "increase_pct_offered": 5.5, "needs_approval": True}, True),
        ({"action": "hold", "exception_pct": 0.0, "increase_pct_offered": 8.0, "expiry_date": None}, True),
        ({"action": "hold", "exception_pct": 0.0, "increase_pct_offered": 8.0, "expiry_date": None,
          "needs_approval": True}, False),
        ({"action": "trade", "trade_offer": "bundled service", "exception_pct": 0.0,
          "increase_pct_offered": 8.0, "needs_approval": True}, False),
    ],
)
def test_needs_approval_matches_the_limit(change, ok):
    problems = validate_decision({**GOOD, **change})
    assert (problems == []) == ok, problems
    if not ok:
        assert any("needs_approval must be" in p for p in problems)


def test_needs_approval_limit_is_a_parameter_and_defaults_to_config():
    from src.simulator import config

    big = {**GOOD, "exception_pct": 3.0, "increase_pct_offered": 5.0, "needs_approval": False}
    assert validate_decision(big, approval_limit_pts=3.0) == []
    assert validate_decision(big) != [] and config.APPROVAL_LIMIT_PTS == 2.0


def test_every_mock_and_simulated_decision_passes_the_stricter_rule():
    decisions = json.loads((MOCK / "decisions.json").read_text())["decisions"]
    decisions += [a["decision"] for a in json.loads((MOCK / "approvals.json").read_text())["approvals"]]
    decisions += [d.to_dict() for w in run_simulation().waves for d in w.decisions]
    assert decisions
    for d in decisions:
        assert validate_decision(d) == [], d

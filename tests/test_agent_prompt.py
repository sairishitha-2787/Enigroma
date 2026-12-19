"""Tests for the decision prompt and JSON schema (A1)."""

import json

import pytest

from src.agent import DECISION_JSON_SCHEMA, build_decision_prompt, build_retry_prompt, parse_decision
from src.agent.prompts import add_months
from src.contracts import DECISION_KEYS, Decision, Event
from src.simulator.waves import run_simulation

GOOD = {
    "account_id": "A001",
    "action": "exception",
    "increase_pct_offered": 6.5,
    "exception_pct": 1.5,
    "expiry_date": "2027-07-15",
    "trade_offer": "none",
    "rationale": "Short exception, as in [M2].",
    "recalled_memories": ["Wave 1 (2025-01-15), account A001: ..."],
    "draft_message": "We can apply 6.5% until 2027-07-15, then the standard price applies.",
    "needs_approval": False,
}


@pytest.fixture(scope="module")
def wave3():
    run = run_simulation()
    pb = next(e for e in run.waves[2].events if e.event_type == "pushback")
    acc = next(a for a in run.accounts if a.account_id == pb.account_id)
    mems = [e.to_retain_text() for e in run.memory_events() if e.account_id == acc.account_id]
    return acc, pb, mems


def test_schema_keys_match_the_contract():
    assert DECISION_JSON_SCHEMA["required"] == list(DECISION_KEYS)
    assert set(DECISION_JSON_SCHEMA["properties"]) == set(DECISION_KEYS)
    assert DECISION_JSON_SCHEMA["additionalProperties"] is False
    json.dumps(DECISION_JSON_SCHEMA)


def test_schema_constraints_and_conditional_expiry():
    import re

    props = DECISION_JSON_SCHEMA["properties"]
    for field in ("rationale", "draft_message"):
        assert props[field]["type"] == "string"
        assert props[field]["minLength"] == 1
        pat = props[field]["pattern"]
        assert re.search(pat, "   \t\n") is None
        assert re.search(pat, "Valid text.") is not None
    assert props["recalled_memories"] == {"type": "array", "items": {"type": "string"}}

    assert DECISION_JSON_SCHEMA["if"] == {
        "properties": {"action": {"const": "hold"}},
        "required": ["action"],
    }
    assert DECISION_JSON_SCHEMA["then"] == {
        "properties": {"expiry_date": {"type": "null"}},
    }
    assert DECISION_JSON_SCHEMA["else"] == {
        "properties": {
            "expiry_date": {
                "type": "string",
                "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}$",
            }
        },
    }


def test_prompt_has_account_memories_and_rules(wave3):
    acc, pb, mems = wave3
    p = build_decision_prompt(acc.public_dict(), pb, mems, wave=3)
    assert acc.account_id in p.user
    assert "[M1]" in p.user and mems[0] in p.user
    for key in DECISION_KEYS:
        assert key in p.system
    assert "2.0 points" in p.system and "2027-07-15" in p.system
    assert "planted_behavior" not in p.system + p.user
    assert acc.planted_behavior not in p.system + p.user
    assert [m["role"] for m in p.messages()] == ["system", "user"]


def test_prompt_refuses_hidden_behavior(wave3):
    acc, pb, mems = wave3
    with pytest.raises(ValueError, match="planted_behavior"):
        build_decision_prompt(acc.to_dict(), pb, mems, wave=3)


def test_prompt_refuses_wrong_event(wave3):
    acc, pb, mems = wave3
    other = Event(event_id="W3-A999-01", wave=3, date=pb.date, account_id="A999",
                  event_type="pushback", announced_increase_pct=8.0, reason="threatened_to_leave")
    with pytest.raises(ValueError):
        build_decision_prompt(acc.public_dict(), other, mems, wave=3)


def test_prompt_without_memories_says_none(wave3):
    acc, pb, _ = wave3
    assert "(none" in build_decision_prompt(acc.public_dict(), pb, [], wave=3).user


def test_parse_good_reply_and_fenced_reply():
    data, problems = parse_decision(json.dumps(GOOD), account_id="A001")
    assert problems == [] and Decision.from_dict(data).account_id == "A001"
    data, problems = parse_decision("```json\n" + json.dumps(GOOD) + "\n```")
    assert problems == []


def test_parse_valid_hold_and_trade_decisions():
    hold = {
        **GOOD,
        "action": "hold",
        "increase_pct_offered": 8.0,
        "exception_pct": 0.0,
        "expiry_date": None,
        "trade_offer": "none",
        "needs_approval": False,
    }
    trade = {
        **GOOD,
        "action": "trade",
        "increase_pct_offered": 8.0,
        "exception_pct": 0.0,
        "expiry_date": "2027-07-15",
        "trade_offer": "bundled service",
        "needs_approval": False,
    }
    for payload in (hold, trade):
        data, problems = parse_decision(json.dumps(payload), account_id="A001")
        assert problems == [] and Decision.from_dict(data).action == payload["action"]


@pytest.mark.parametrize(
    "text, problem",
    [
        ("not json", "not valid JSON"),
        ("[1, 2]", "one JSON object"),
        (
            '{"account_id": "A001", "action": "exception", "increase_pct_offered": NaN, '
            '"exception_pct": NaN, "expiry_date": "2027-07-15", "trade_offer": "none", '
            '"rationale": "x", "recalled_memories": [], "draft_message": "x", "needs_approval": false}',
            "not valid JSON",
        ),
        (
            '{"account_id": "A001", "action": "exception", "increase_pct_offered": Infinity, '
            '"exception_pct": 0.0, "expiry_date": "2027-07-15", "trade_offer": "none", '
            '"rationale": "x", "recalled_memories": [], "draft_message": "x", "needs_approval": false}',
            "not valid JSON",
        ),
        (json.dumps({**GOOD, "needs_approval": True}), "needs_approval must be false"),
        (json.dumps({**GOOD, "exception_pct": 3.0, "increase_pct_offered": 5.0}), "needs_approval must be true"),
        (json.dumps({**GOOD, "extra": 1}), "unexpected keys"),
        (json.dumps({**GOOD, "expiry_date": None}), "expiry_date"),
        (json.dumps({**GOOD, "expiry_date": "2027-02-31"}), "YYYY-MM-DD"),
        (json.dumps({**GOOD, "expiry_date": "20270715"}), "YYYY-MM-DD"),
        (json.dumps({**GOOD, "expiry_date": "next year"}), "YYYY-MM-DD"),
        (json.dumps({**GOOD, "expiry_date": 123}), "YYYY-MM-DD"),
        (
            json.dumps({
                **GOOD,
                "action": "hold",
                "increase_pct_offered": 8.0,
                "exception_pct": 0.0,
                "trade_offer": "none",
                "expiry_date": "2027-07-15",
            }),
            "hold must have expiry_date null",
        ),
        (json.dumps({**GOOD, "rationale": "   "}), "rationale must be a non-empty string"),
        (json.dumps({**GOOD, "rationale": 123}), "rationale must be a non-empty string"),
        (json.dumps({**GOOD, "draft_message": ""}), "draft_message must be a non-empty string"),
        (json.dumps({**GOOD, "draft_message": None}), "draft_message must be a non-empty string"),
        (json.dumps({**GOOD, "recalled_memories": [123]}), "recalled_memories must contain only strings"),
    ],
)
def test_parse_catches_problems(text, problem):
    _, problems = parse_decision(text)
    assert any(problem in p for p in problems), problems


def test_parse_checks_account_id():
    _, problems = parse_decision(json.dumps(GOOD), account_id="A002")
    assert any("account_id" in p for p in problems)


def test_parse_reports_account_id_with_other_errors():
    bad = {**GOOD, "needs_approval": True}
    _, problems = parse_decision(json.dumps(bad), account_id="A002")
    assert any("needs_approval must be false" in p for p in problems), problems
    assert any("account_id must be 'A002'" in p for p in problems), problems


def test_retry_prompt_lists_problems():
    text = build_retry_prompt("oops", ["reply is not valid JSON"])
    assert "- reply is not valid JSON" in text and "oops" in text


def test_add_months():
    assert add_months("2027-01-15", 6) == "2027-07-15"
    assert add_months("2027-01-31", 1) == "2027-02-28"
    assert add_months("2027-07-15", 12) == "2028-07-15"

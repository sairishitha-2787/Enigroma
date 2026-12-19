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


@pytest.mark.parametrize(
    "text, problem",
    [
        ("not json", "not valid JSON"),
        ("[1, 2]", "one JSON object"),
        (json.dumps({**GOOD, "needs_approval": True}), "needs_approval must be false"),
        (json.dumps({**GOOD, "exception_pct": 3.0, "increase_pct_offered": 5.0}), "needs_approval must be true"),
        (json.dumps({**GOOD, "extra": 1}), "unexpected keys"),
        (json.dumps({**GOOD, "expiry_date": None}), "expiry_date"),
    ],
)
def test_parse_catches_problems(text, problem):
    _, problems = parse_decision(text)
    assert any(problem in p for p in problems), problems


def test_parse_checks_account_id():
    _, problems = parse_decision(json.dumps(GOOD), account_id="A002")
    assert any("account_id" in p for p in problems)


def test_retry_prompt_lists_problems():
    text = build_retry_prompt("oops", ["reply is not valid JSON"])
    assert "- reply is not valid JSON" in text and "oops" in text


def test_add_months():
    assert add_months("2027-01-15", 6) == "2027-07-15"
    assert add_months("2027-01-31", 1) == "2027-02-28"
    assert add_months("2027-07-15", 12) == "2028-07-15"

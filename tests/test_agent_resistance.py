"""Tests for A4 qualitative resistance advice (src/agent/resistance.py)."""

from __future__ import annotations

import json
import re

import pytest

from src.agent import build_resistance_advice, make_memory_agent_policy
from src.contracts import Account, Decision, Event, validate_decision
from src.memory import hindsight_memory


@pytest.fixture(autouse=True)
def _isolated_local_memory(monkeypatch):
    monkeypatch.setenv("MEMORY_BACKEND", "local")
    hindsight_memory._local_backend.clear_bank()
    yield
    hindsight_memory._local_backend.clear_bank()


def _sample_account(account_id: str = "A017") -> Account:
    return Account(
        account_id=account_id,
        segment="Mid-market",
        annual_spend=120_000.0,
        starting_discount_pct=5.0,
        tenure_years=4,
        contract_end_date="2027-06-30",
        support_tickets_12m=3,
        planted_behavior="bluffer",
    )


def _sample_pushback(account_id: str = "A017") -> Event:
    return Event(
        event_id=f"W3-{account_id}-01",
        wave=3,
        date="2027-01-15",
        account_id=account_id,
        event_type="pushback",
        announced_increase_pct=8.0,
        reason="budget_cannot_absorb",
    )


def _valid_decision_json(account_id: str = "A017") -> str:
    return json.dumps(
        {
            "account_id": account_id,
            "action": "trade",
            "increase_pct_offered": 8.0,
            "exception_pct": 0.0,
            "expiry_date": "2027-07-15",
            "trade_offer": "phased increase",
            "rationale": "Used [M1] and resistance advice.",
            "recalled_memories": [],
            "draft_message": "We can offer a phased increase through 2027-07-15, then standard pricing applies.",
            "needs_approval": False,
        }
    )


def _assert_no_churn_predictions(text: str) -> None:
    lower = text.lower()
    assert "churn probability" not in lower
    assert "churn score" not in lower
    assert "will leave" not in lower
    assert not re.search(r"\b\d+%\s*(chance|probability|likelihood)\b", lower)


def test_budget_pushback_resistance_advice():
    events = [
        Event("W2-A017-01", 2, "2026-01-15", "A017", "pushback", 8.0, reason="budget_cannot_absorb"),
        Event("W2-A017-02", 2, "2026-01-15", "A017", "increase_held", 8.0),
        Event("W2-A017-03", 2, "2026-01-15", "A017", "increase_accepted", 8.0, final_increase_pct=8.0, days_to_respond=6),
    ]
    advice = build_resistance_advice("A017", [e.to_retain_text() for e in events])
    assert "Wave 2" in advice
    assert "budget" in advice.lower()
    assert "phased increase" in advice.lower()
    assert "6 days" in advice
    _assert_no_churn_predictions(advice)


def test_competitor_pushback_resistance_advice():
    events = [
        Event("W2-A017-01", 2, "2026-01-15", "A017", "pushback", 8.0, reason="evaluating_competitors"),
        Event("W2-A017-02", 2, "2026-01-15", "A017", "exception_granted", 8.0, exception_pct=2.0, expiry_date="2027-01-15"),
        Event("W2-A017-03", 2, "2026-01-15", "A017", "increase_accepted", 8.0, final_increase_pct=6.0, days_to_respond=9),
    ]
    advice = build_resistance_advice("A017", [e.to_retain_text() for e in events])
    assert "competitor" in advice.lower()
    assert "bundled-service" in advice.lower()
    _assert_no_churn_predictions(advice)


def test_accepted_after_exception_advice():
    events = [
        Event("W1-A017-01", 1, "2025-01-15", "A017", "pushback", 8.0, reason="threatened_to_leave"),
        Event("W1-A017-02", 1, "2025-01-15", "A017", "exception_granted", 8.0, exception_pct=3.0, expiry_date="2026-01-15"),
        Event("W1-A017-03", 1, "2025-01-15", "A017", "increase_accepted", 8.0, final_increase_pct=5.0, days_to_respond=4),
    ]
    advice = build_resistance_advice("A017", [e.to_retain_text() for e in events])
    assert "time-limited exception" in advice.lower()
    assert "permanent discount" in advice.lower()
    _assert_no_churn_predictions(advice)


def test_previous_trade_advice():
    events = [
        Event("W2-A017-01", 2, "2026-01-15", "A017", "pushback", 8.0, reason="asked_for_value_evidence"),
        Event("W2-A017-02", 2, "2026-01-15", "A017", "trade_agreed", 8.0, trade_offer="bundled service", expiry_date="2027-01-15"),
        Event("W2-A017-03", 2, "2026-01-15", "A017", "increase_accepted", 8.0, final_increase_pct=8.0, days_to_respond=5),
    ]
    advice = build_resistance_advice("A017", [e.to_retain_text() for e in events])
    assert "non-price trade" in advice.lower()
    assert "bundled service" in advice.lower()
    _assert_no_churn_predictions(advice)


def test_no_previous_history_returns_insufficient_history():
    advice = build_resistance_advice("A017", [])
    assert "insufficient history" in advice.lower()
    _assert_no_churn_predictions(advice)


def test_prioritizes_most_recent_relevant_increase():
    events = [
        Event("W1-A017-01", 1, "2025-01-15", "A017", "pushback", 8.0, reason="threatened_to_leave"),
        Event("W1-A017-02", 1, "2025-01-15", "A017", "increase_held", 8.0),
        Event("W1-A017-03", 1, "2025-01-15", "A017", "increase_accepted", 8.0, final_increase_pct=8.0, days_to_respond=3),
        Event("W2-A017-01", 2, "2026-01-15", "A017", "pushback", 8.0, reason="evaluating_competitors"),
        Event("W2-A017-02", 2, "2026-01-15", "A017", "trade_agreed", 8.0, trade_offer="phased increase", expiry_date="2027-01-15"),
        Event("W2-A017-03", 2, "2026-01-15", "A017", "increase_accepted", 8.0, final_increase_pct=8.0, days_to_respond=7),
    ]
    advice = build_resistance_advice("A017", [e.to_retain_text() for e in events])
    assert "Most recent relevant increase (Wave 2):" in advice
    assert "evaluating competitors" in advice.lower()


def test_loop_integrates_advice_preserves_retries_and_hides_planted_behavior():
    acc = _sample_account("A017")
    pb = _sample_pushback("A017")
    hindsight_memory.retain_event(
        Event("W2-A017-01", 2, "2026-01-15", "A017", "pushback", 8.0, reason="budget_cannot_absorb")
    )
    hindsight_memory.retain_event(
        Event("W2-A017-02", 2, "2026-01-15", "A017", "increase_accepted", 8.0, final_increase_pct=8.0, days_to_respond=4)
    )

    calls: list[list[dict[str, str]]] = []

    def fake_client(messages: list[dict[str, str]]) -> str:
        calls.append(messages)
        if len(calls) == 1:
            return "not valid json"
        return _valid_decision_json("A017")

    policy = make_memory_agent_policy(client=fake_client, max_retries=2)
    decision = policy(acc.public_dict(), pb, wave=3, announced_pct=8.0)

    assert len(calls) == 2
    assert isinstance(decision, Decision)
    assert validate_decision(decision.to_dict(), announced_increase_pct=8.0) == []
    user_prompt = calls[0][1]["content"]
    assert "Resistance advice for A017" in user_prompt
    assert "planted_behavior" not in user_prompt
    assert acc.planted_behavior not in user_prompt


def test_reordered_wave_entries_selects_highest_wave():
    profile = (
        "Account A017 profile (local fallback, not Hindsight)\n"
        "What it did after each: Wave 3: pushback (evaluating competitors) -> refused -> accepted 8.0% after 5 days; "
        "Wave 1: pushback (budget cannot absorb) -> 2.0-point exception (expires 2026-01-15) -> accepted 6.0% after 3 days"
    )
    advice = build_resistance_advice("A017", ["Wave 1 ..."], profile_text=profile)
    assert "Most recent relevant increase (Wave 3):" in advice
    assert "evaluating competitors" in advice.lower()
    assert "5 days" in advice
    _assert_no_churn_predictions(advice)


@pytest.mark.parametrize(
    "profile_text",
    [
        "",
        "Account A017 profile (local fallback, not Hindsight)\nWhat it did after each: none",
        "Account A017 profile (local fallback, not Hindsight)\nWhat it did after each: malformed entry; Wave X: bad; ;",
    ],
)
def test_empty_or_malformed_profile_returns_insufficient_history(profile_text: str):
    advice = build_resistance_advice("A017", ["Wave 1 ..."], profile_text=profile_text)
    assert "insufficient history" in advice.lower()
    _assert_no_churn_predictions(advice)


def test_combined_exception_and_trade_in_same_wave():
    events = [
        Event("W2-A017-01", 2, "2026-01-15", "A017", "pushback", 8.0, reason="budget_cannot_absorb"),
        Event("W2-A017-02", 2, "2026-01-15", "A017", "exception_granted", 8.0, exception_pct=1.5, expiry_date="2027-01-15"),
        Event("W2-A017-03", 2, "2026-01-15", "A017", "trade_agreed", 8.0, trade_offer="phased increase", expiry_date="2027-01-15"),
        Event("W2-A017-04", 2, "2026-01-15", "A017", "increase_accepted", 8.0, final_increase_pct=6.5, days_to_respond=8),
    ]
    advice = build_resistance_advice("A017", [e.to_retain_text() for e in events])
    assert "Most recent relevant increase (Wave 2):" in advice
    assert "both a time-limited exception and a non-price trade" in advice.lower()
    assert "accepted 6.5% after 8 days" in advice.lower()
    _assert_no_churn_predictions(advice)


def test_wave_has_trade_matches_exact_wave_number():
    from src.agent.resistance import _wave_has_trade

    profile_w2 = "Trades: Wave 2: phased increase (expires 2027-01-15)"
    assert _wave_has_trade(2, "pushback -> 1.5-point exception", profile_w2) is True
    assert _wave_has_trade(1, "pushback -> 1.5-point exception", profile_w2) is False

    profile_w1 = "Trades: Wave 1: bundled service (expires 2026-01-15)"
    assert _wave_has_trade(2, "pushback -> 1.5-point exception", profile_w1) is False

    profile_reordered = "Trades: Wave 3: prepayment; Wave 1: bundled service"
    assert _wave_has_trade(1, "pushback -> 1.5-point exception", profile_reordered) is True
    assert _wave_has_trade(2, "pushback -> 1.5-point exception", profile_reordered) is False
    assert _wave_has_trade(3, "pushback -> 1.5-point exception", profile_reordered) is True
    assert _wave_has_trade(None, "pushback -> 1.5-point exception", profile_reordered) is False

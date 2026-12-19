"""Tests for the live data behind the interface (I1). No network and no Streamlit."""

import json

import pytest

from src.app import data, live


@pytest.fixture(autouse=True)
def no_model(monkeypatch):
    for name in ("LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL"):
        monkeypatch.setenv(name, "")


def test_portfolio_comes_from_the_simulator_without_hidden_fields():
    accounts, events = live.load_portfolio()
    assert len(accounts) == 60
    assert all(data.HIDDEN_FIELD not in a for a in accounts)
    assert {e["wave"] for e in events} == {1, 2}
    assert all(e["retain_text"] for e in events)


def test_source_falls_back_to_labelled_mock(monkeypatch, tmp_path):
    monkeypatch.setattr(live.views, "load_saved_proposals", lambda: (None, "no results file yet"))
    source, decisions, note = live.proposal_source()
    assert source == live.MOCK and decisions and "no model is configured" in note


def test_source_uses_the_agent_when_a_model_is_configured(monkeypatch):
    monkeypatch.setattr(live.views, "load_saved_proposals", lambda: (None, "no results file yet"))
    monkeypatch.setattr(live, "agent_configured", lambda: True)
    assert live.proposal_source()[:2] == (live.AGENT, [])


def test_ask_agent_returns_a_decision_for_a_wave3_pushback():
    account_id = next(iter(live.wave3_pushbacks()))
    reply = json.dumps({
        "account_id": account_id, "action": "hold", "increase_pct_offered": 8.0, "exception_pct": 0.0,
        "expiry_date": None, "trade_offer": "none", "rationale": "test reply", "recalled_memories": [],
        "draft_message": "test", "needs_approval": False,
    })
    decision = live.ask_agent(account_id, client=lambda messages: reply)
    assert decision["account_id"] == account_id and decision["action"] == "hold"

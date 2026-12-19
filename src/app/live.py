"""Live data for the interface (task I1): simulator accounts and events, and the memory agent.

Accounts and past events come from the simulator, not data/mock/. Wave 3 proposals come from,
in order: the saved evaluation results, the memory agent run on request (needs the LLM_*
settings), or, when neither exists, the labelled MOCK file. Synthetic data only.
"""

from __future__ import annotations

from typing import Any

from src.agent.loop import LLMClient, LLMConfig, make_memory_agent_policy
from src.app import data, views
from src.contracts import Event
from src.simulator import config
from src.simulator.waves import run_simulation

SAVED, AGENT, MOCK = "saved", "agent", "mock"
EVAL_WAVE = 3


def load_portfolio(seed: int = config.DEFAULT_SEED) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Public account fields and the wave 1 and 2 events. No planted behavior."""
    run = run_simulation(seed=seed, waves=(1, 2))
    accounts = [a.public_dict() for a in run.accounts]
    events = [{**e.to_dict(), "retain_text": e.to_retain_text()} for e in run.memory_events()]
    return accounts, events


def wave3_pushbacks(seed: int = config.DEFAULT_SEED) -> dict[str, Event]:
    """account_id -> its wave 3 pushback. Only the pushback is read, never what happened after."""
    run = run_simulation(seed=seed)
    wave = next(w for w in run.waves if w.wave == EVAL_WAVE)
    return {e.account_id: e for e in wave.events if e.event_type == "pushback"}


def agent_configured() -> bool:
    try:
        LLMConfig.from_env()
    except ValueError:
        return False
    return True


def proposal_source() -> tuple[str, list[dict[str, Any]], str]:
    """(source, decisions, note). The agent source starts with no decisions."""
    saved, why = views.load_saved_proposals()
    if saved is not None:
        return SAVED, saved, why
    if agent_configured():
        return AGENT, [], "Proposals come from the memory agent, run when you ask for one."
    return MOCK, data.load_decisions()[0], f"{why}, and no model is configured (LLM_* in .env)"


def ask_agent(account_id: str, seed: int = config.DEFAULT_SEED,
              client: LLMClient | None = None) -> dict[str, Any]:
    """Run the memory agent on one account's wave 3 pushback and return its Decision as a dict."""
    accounts, _ = load_portfolio(seed)
    account = next(a for a in accounts if a["account_id"] == account_id)
    pushback = wave3_pushbacks(seed)[account_id]
    views.ensure_memory(seed)  # waves 1 and 2 must be in memory before the agent recalls
    policy = make_memory_agent_policy(client=client)
    return policy(account, pushback, EVAL_WAVE, config.ANNOUNCED_INCREASE_PCT).to_dict()

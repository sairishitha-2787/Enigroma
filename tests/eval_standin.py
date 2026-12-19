"""TEST USE ONLY. A stand-in policy for testing scripts/run_eval.py. Not the agent, not a result.

It recalls memory the way an agent would (so the tests can check that wave 3 events are never
in memory at decision time), then makes a fixed, valid choice. Its numbers mean nothing.
"""

from __future__ import annotations

from typing import Any

from src.contracts import Decision, Event
from src.memory import recall_account

RECALLED: list[str] = []


def standin_policy(account: dict[str, Any], pushback: Event, wave: int, announced: float) -> Decision:
    memories = recall_account(account["account_id"], limit=5)
    RECALLED.extend(memories)
    small = 1.0
    return Decision(
        account_id=account["account_id"],
        action="exception",
        increase_pct_offered=round(announced - small, 2),
        exception_pct=small,
        expiry_date="2027-07-15",
        trade_offer="none",
        rationale="Test stand-in, not the agent.",
        recalled_memories=memories[:1],
        draft_message="Test stand-in message.",
        needs_approval=False,
    )


def make_standin() -> Any:
    return standin_policy


def bad_policy(account: dict[str, Any], pushback: Event, wave: int, announced: float) -> Decision:
    """Returns a decision whose points do not add up to the announced increase."""
    d = standin_policy(account, pushback, wave, announced)
    d.increase_pct_offered = announced
    return d


def broken_policy(account: dict[str, Any], pushback: Event, wave: int, announced: float) -> Decision:
    raise RuntimeError("model unreachable")

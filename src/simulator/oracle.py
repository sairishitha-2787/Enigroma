"""TEST AND MOCK USE ONLY. Not an agent, not a result.

This policy cheats: it reads the hidden planted behavior. The tests use it to check
that the response model rewards the right moves, and scripts/make_mock_data.py uses
it to fill MOCK decisions for the UI. Never report its numbers as the memory agent's.
"""

from __future__ import annotations

from typing import Any

from src.contracts import Account, Decision, Event
from src.simulator import config
from src.simulator.waves import Policy, _add_months


def make_oracle_policy(accounts: list[Account], expiry_months: int = config.MOCK_EXPIRY_MONTHS) -> Policy:
    behavior = {a.account_id: a.planted_behavior for a in accounts}

    def policy(account: dict[str, Any], pushback: Event, wave: int, announced: float) -> Decision:
        b = behavior[account["account_id"]]
        expiry = _add_months(pushback.date, expiry_months)
        if b == "flight_risk":
            action, trade, exc = "trade", "phased increase", 0.0
        elif b == "value_responder":
            action, trade, exc = "trade", "bundled service", 0.0
        else:
            action, trade, exc = "hold", "none", 0.0
        return Decision(
            account_id=account["account_id"],
            action=action,  # type: ignore[arg-type]
            increase_pct_offered=announced - exc,
            exception_pct=exc,
            expiry_date=None if action == "hold" else expiry,
            trade_offer=trade,  # type: ignore[arg-type]
            rationale="MOCK (oracle reads hidden labels; not an agent decision).",
            recalled_memories=[],
            draft_message="MOCK draft message.",
            needs_approval=exc > config.APPROVAL_LIMIT_PTS,
        )

    return policy

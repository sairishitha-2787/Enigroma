"""Planted behaviors and the customer response model (task S2).

Illustrative rules, not a model of real customers. Each rule is listed in
docs/DEFAULTS.md so the team can change it.

| Behavior        | Pushes back? | Seller holds        | Exception of X points       | Trade                                     |
| --------------- | ------------ | ------------------- | --------------------------- | ----------------------------------------- |
| quiet_accepter  | never        | accepts 8%          | accepts 8 - X               | accepts (phased collects 75%)             |
| bluffer         | always       | accepts 8%          | accepts 8 - X               | accepts (phased collects 75%)             |
| flight_risk     | always       | leaves              | stays at 8 - X if X >= 3    | phased: stays at 75%; bundled: stays at 8%; |
|                 |              |                     | else leaves                 | longer term / prepayment: leaves          |
| value_responder | always       | stays at 6%         | accepts 8 - X               | bundled service / longer term: 8%;        |
|                 |              |                     |                             | prepayment / phased: same as a hold (6%)  |
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from src.contracts import Account, Decision
from src.simulator import config

PRIMARY_REASON = {
    "bluffer": "threatened_to_leave",
    "flight_risk": "budget_cannot_absorb",
    "value_responder": "asked_for_value_evidence",
}
OTHER_REASONS = ["threatened_to_leave", "budget_cannot_absorb", "evaluating_competitors", "asked_for_value_evidence"]

# Days the customer takes to answer the seller's response: (low, high).
RESPONSE_DAYS = {
    "quiet_accepter": (1, 5),
    "bluffer": (1, 3),        # folds fast once the seller answers
    "flight_risk": (10, 21),
    "value_responder": (5, 10),
}

# Trades that show value to a value responder; the others are urgency or timing offers.
VALUE_TRADES = {"bundled service", "longer term"}


@dataclass
class Response:
    stayed: bool
    final_increase_pct: float  # 0.0 when the account left
    days_to_respond: int


def pushes_back(account: Account) -> bool:
    return account.planted_behavior != "quiet_accepter"


def pushback_reason(account: Account, rng: random.Random) -> str:
    """The usual reason for this behavior most of the time, another reason otherwise."""
    primary = PRIMARY_REASON[account.planted_behavior]
    if rng.random() < config.PRIMARY_REASON_PROB:
        return primary
    return rng.choice([r for r in OTHER_REASONS if r != primary])


def _trade_pct(trade: str, announced: float) -> float:
    if trade == "phased increase":
        return round(announced * config.PHASED_COLLECTED_SHARE, 2)
    return announced


def respond(account: Account, decision: Decision | None, announced: float, rng: random.Random) -> Response:
    """How the account responds to the seller's decision.

    decision is None for an account that did not push back (it accepts the full increase).
    """
    days = rng.randint(*RESPONSE_DAYS[account.planted_behavior])
    behavior = account.planted_behavior

    if decision is None:
        return Response(True, announced, days)

    offered = announced - decision.exception_pct

    if behavior in ("quiet_accepter", "bluffer"):
        if decision.action == "trade":
            return Response(True, _trade_pct(decision.trade_offer, offered), days)
        return Response(True, offered, days)

    if behavior == "flight_risk":
        if decision.action == "exception":
            if decision.exception_pct >= config.FLIGHT_RISK_MIN_EXCEPTION:
                return Response(True, offered, days)
            return Response(False, 0.0, days)
        if decision.action == "trade":
            if decision.trade_offer == "phased increase":
                return Response(True, _trade_pct("phased increase", offered), days)
            if decision.trade_offer == "bundled service":
                return Response(True, offered, days)
            return Response(False, 0.0, days)
        return Response(False, 0.0, days)  # hold

    if behavior == "value_responder":
        no_value = min(config.VALUE_RESPONDER_NO_VALUE_PCT, offered)
        if decision.action == "exception":
            return Response(True, offered, days)
        if decision.action == "trade" and decision.trade_offer in VALUE_TRADES:
            return Response(True, offered, days)
        return Response(True, no_value, days)  # hold, or an urgency/timing trade

    raise ValueError(f"unknown behavior {behavior!r}")

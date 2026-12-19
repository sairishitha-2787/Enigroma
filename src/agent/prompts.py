"""Decision prompt template (task A1, owner: Karthik).

The agent loop (A2) fills this template from the account's public fields, the wave's
pushback event and the memories recalled for that account, sends it to the model, and
parses the reply with parse_decision() in src/agent/schema.py.

No model calls here, and no provider is assumed: build_decision_prompt() returns plain
system and user text, and DecisionPrompt.messages() gives the usual role/content list.

The template never receives the planted behavior. Pass Account.public_dict() only.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from typing import Any

from src.contracts import DECISION_KEYS, REASON_TEXT, TRADE_OFFERS, Event
from src.simulator import config

# Open defaults for Karthik to tune (sunset by default).
DEFAULT_EXPIRY_MONTHS = 6
MAX_EXPIRY_MONTHS = 12

SYSTEM_TEMPLATE = """\
You are a pricing assistant for a software company that is running a price increase.
For one customer account that pushed back on the increase, you decide one of three actions:

- "hold": keep the full {announced:.1f}% increase. exception_pct 0, trade_offer "none", expiry_date null.
- "trade": keep the increase but give something in return. trade_offer is one of: {trades}.
  A trade may also carry a small exception_pct. expiry_date is required.
- "exception": take points off the increase for a limited time. exception_pct above 0,
  trade_offer "none" unless you also give a trade, expiry_date required.

Rules:
1. Base the decision on the account's public fields and the recalled memories only.
   The memories are past events for this account. If there are none, say so in the rationale.
2. increase_pct_offered + exception_pct must equal {announced:.1f} exactly.
3. Every exception or trade ends. Use expiry_date {default_expiry} unless the memories give a
   reason for another date, and never later than {max_expiry}.
4. needs_approval is true when exception_pct is above {limit:.1f} points, and false otherwise.
   A manager reviews those before anything is sent.
5. Prefer the smallest concession the memories support. Granting the same exception every
   year turns it into a permanent discount.
6. rationale: two or three sentences that name the memories you used, as [M1], [M2] and so on.
7. recalled_memories: copy the text of each memory you used, word for word. Use [] if none.
8. draft_message: a short, polite message to the customer in the seller's voice. For an
   exception or trade, state the end date and that the standard price applies after it.
   Do not mention memory, other customers, approval limits or internal reasoning.

Reply with one JSON object and nothing else: no markdown, no code fence, no extra keys.
The keys are exactly: {keys}.
"""

USER_TEMPLATE = """\
Wave {wave}, dated {wave_date}. Announced increase: {announced:.1f}%.

Account (public fields):
{account_json}

This wave's pushback: the customer {reason_text}.

Recalled memories for {account_id}:
{memories}

Return the decision JSON for account {account_id}.
"""

FORMAT_EXAMPLE = {
    "account_id": "A000",
    "action": "trade",
    "increase_pct_offered": 8.0,
    "exception_pct": 0.0,
    "expiry_date": "2027-07-15",
    "trade_offer": "bundled service",
    "rationale": "Format example only, not a recommendation. [M1] ...",
    "recalled_memories": ["Wave 1 (2025-01-15), account A000: ..."],
    "draft_message": "...",
    "needs_approval": False,
}

RETRY_TEMPLATE = """\
Your last reply could not be used:
{problems}

Your last reply was:
{previous}

Reply again with one corrected JSON object and nothing else.
"""


def add_months(iso: str, months: int) -> str:
    """ISO date plus whole months, day capped at 28 so every month is valid."""
    d = date.fromisoformat(iso)
    m = d.month - 1 + months
    return date(d.year + m // 12, m % 12 + 1, min(d.day, 28)).isoformat()


@dataclass
class DecisionPrompt:
    system: str
    user: str
    account_id: str
    announced_increase_pct: float
    approval_limit_pts: float

    def messages(self) -> list[dict[str, str]]:
        return [{"role": "system", "content": self.system}, {"role": "user", "content": self.user}]


def _memory_block(memories: list[str]) -> str:
    if not memories:
        return "(none: no past events were recalled for this account)"
    return "\n".join(f"[M{i}] {text}" for i, text in enumerate(memories, start=1))


def build_decision_prompt(
    account_public: dict[str, Any],
    pushback: Event,
    recalled_memories: list[str],
    wave: int,
    announced_pct: float = config.ANNOUNCED_INCREASE_PCT,
    approval_limit_pts: float = config.APPROVAL_LIMIT_PTS,
    wave_date: str | None = None,
    default_expiry_months: int = DEFAULT_EXPIRY_MONTHS,
    max_expiry_months: int = MAX_EXPIRY_MONTHS,
    include_example: bool = True,
) -> DecisionPrompt:
    """Fill the template for one account. Raises ValueError if the hidden behavior is passed."""
    if "planted_behavior" in account_public:
        raise ValueError("pass Account.public_dict(): the agent must not see planted_behavior")
    if pushback.event_type != "pushback":
        raise ValueError(f"expected a pushback event, got {pushback.event_type!r}")
    account_id = account_public["account_id"]
    if pushback.account_id != account_id:
        raise ValueError("pushback event is for a different account")
    day = wave_date or pushback.date
    system = SYSTEM_TEMPLATE.format(
        announced=announced_pct,
        trades=", ".join(f'"{t}"' for t in TRADE_OFFERS if t != "none"),
        default_expiry=add_months(day, default_expiry_months),
        max_expiry=add_months(day, max_expiry_months),
        limit=approval_limit_pts,
        keys=", ".join(DECISION_KEYS),
    )
    if include_example:
        system += "\nFormat example (shape only, values are placeholders):\n" + json.dumps(FORMAT_EXAMPLE)
    user = USER_TEMPLATE.format(
        wave=wave,
        wave_date=day,
        announced=announced_pct,
        account_json=json.dumps(account_public, indent=2),
        reason_text=REASON_TEXT.get(pushback.reason or "", "objected to the increase"),
        account_id=account_id,
        memories=_memory_block(recalled_memories),
    )
    return DecisionPrompt(system, user, account_id, announced_pct, approval_limit_pts)


def build_retry_prompt(previous_reply: str, problems: list[str]) -> str:
    """Follow-up user message for the A3 retry loop when parse_decision() finds problems."""
    return RETRY_TEMPLATE.format(
        problems="\n".join(f"- {p}" for p in problems),
        previous=previous_reply.strip(),
    )

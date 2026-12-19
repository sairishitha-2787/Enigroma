"""Decision JSON schema and parsing helpers (task A1, owner: Karthik).

The Decision format is fixed (docs/CONTRACTS.md, src/contracts.py). This module gives:

- DECISION_JSON_SCHEMA: a JSON Schema (draft 2020-12) for the same shape, for models or
  libraries that accept a schema for structured output.
- parse_decision(text): turns the model's reply into a dict and lists every problem,
  using validate_decision() from src/contracts.py plus the approval-limit rule.

Standard library only. No model calls here.
"""

from __future__ import annotations

import json
import re
from typing import Any

from src.contracts import ACTIONS, DECISION_KEYS, TRADE_OFFERS, validate_decision
from src.simulator import config

DECISION_JSON_SCHEMA: dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "Decision",
    "description": "One pricing decision for one account. Fixed format: no extra keys.",
    "type": "object",
    "additionalProperties": False,
    "required": list(DECISION_KEYS),
    "properties": {
        "account_id": {"type": "string", "pattern": "^A[0-9]{3}$"},
        "action": {"type": "string", "enum": list(ACTIONS)},
        "increase_pct_offered": {"type": "number", "minimum": 0},
        "exception_pct": {"type": "number", "minimum": 0},
        "expiry_date": {
            "type": ["string", "null"],
            "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}$",
            "description": "ISO date. Null only when action is hold.",
        },
        "trade_offer": {"type": "string", "enum": list(TRADE_OFFERS)},
        "rationale": {"type": "string", "description": "Short. Cites the recalled memories used."},
        "recalled_memories": {"type": "array", "items": {"type": "string"}},
        "draft_message": {"type": "string", "description": "Message to the customer, in the seller's voice."},
        "needs_approval": {"type": "boolean"},
    },
}

_FENCE = re.compile(r"^\s*```(?:json)?\s*(.*?)\s*```\s*$", re.DOTALL)


def extract_json_text(text: str) -> str:
    """Strip a ```json fence if the model added one. The prompt asks for bare JSON."""
    m = _FENCE.match(text)
    return m.group(1) if m else text.strip()


def check_decision(
    data: dict[str, Any],
    announced_increase_pct: float = config.ANNOUNCED_INCREASE_PCT,
    approval_limit_pts: float = config.APPROVAL_LIMIT_PTS,
    account_id: str | None = None,
) -> list[str]:
    """validate_decision() plus the rules it leaves to the caller.

    - needs_approval must be true exactly when exception_pct is above the approval limit.
    - account_id must match the account the prompt was about, when given.
    """
    problems = validate_decision(data, announced_increase_pct)
    if problems:
        return problems
    if isinstance(data["exception_pct"], (int, float)) and isinstance(data["needs_approval"], bool):
        should = data["exception_pct"] > approval_limit_pts
        if data["needs_approval"] != should:
            problems.append(
                f"needs_approval must be {str(should).lower()} when exception_pct is "
                f"{data['exception_pct']} (approval limit {approval_limit_pts} points)"
            )
    if account_id is not None and data["account_id"] != account_id:
        problems.append(f"account_id must be {account_id!r}")
    return problems


def parse_decision(
    text: str,
    announced_increase_pct: float = config.ANNOUNCED_INCREASE_PCT,
    approval_limit_pts: float = config.APPROVAL_LIMIT_PTS,
    account_id: str | None = None,
) -> tuple[dict[str, Any] | None, list[str]]:
    """Parse a model reply. Returns (decision dict or None, problems).

    An empty problem list means the dict can go into Decision.from_dict(). The A3 retry
    loop can send the problems back with build_retry_prompt() in src/agent/prompts.py.
    """
    try:
        data = json.loads(extract_json_text(text))
    except json.JSONDecodeError as exc:
        return None, [f"reply is not valid JSON: {exc.msg} (line {exc.lineno}, column {exc.colno})"]
    if not isinstance(data, dict):
        return None, ["reply must be one JSON object"]
    return data, check_decision(data, announced_increase_pct, approval_limit_pts, account_id)

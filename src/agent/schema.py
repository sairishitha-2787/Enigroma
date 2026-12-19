"""Decision JSON schema and parsing helpers (task A1, owner: Karthik).

The Decision format is fixed (docs/CONTRACTS.md, src/contracts.py). This module gives:

- DECISION_JSON_SCHEMA: a JSON Schema (draft 2020-12) for the same shape, for models or
  libraries that accept a schema for structured output.
- parse_decision(text): turns the model's reply into a dict and lists every problem,
  using validate_decision() from src/contracts.py plus the approval-limit rule.

Standard library only. No model calls here.
"""

from __future__ import annotations

from datetime import date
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
        "rationale": {
            "type": "string",
            "minLength": 1,
            "pattern": r"\S",
            "description": "Short. Cites the recalled memories used.",
        },
        "recalled_memories": {"type": "array", "items": {"type": "string"}},
        "draft_message": {
            "type": "string",
            "minLength": 1,
            "pattern": r"\S",
            "description": "Message to the customer, in the seller's voice.",
        },
        "needs_approval": {"type": "boolean"},
    },
    "if": {
        "properties": {"action": {"const": "hold"}},
        "required": ["action"],
    },
    "then": {
        "properties": {"expiry_date": {"type": "null"}},
    },
    "else": {
        "properties": {
            "expiry_date": {
                "type": "string",
                "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}$",
            }
        },
    },
}

_FENCE = re.compile(r"^\s*```(?:json)?\s*(.*?)\s*```\s*$", re.DOTALL)
_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _reject_non_finite_json(constant: str) -> Any:
    raise ValueError(f"non-standard JSON constant {constant!r} is not allowed")


def _is_valid_iso_date(value: Any) -> bool:
    if not isinstance(value, str) or not _ISO_DATE.match(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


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
    """validate_decision() (which also checks needs_approval against the approval limit),
    plus: account_id match, non-empty rationale/draft_message, string recalled_memories,
    and ISO calendar date validation for expiry_date (null only for hold).
    """
    problems = validate_decision(data, announced_increase_pct, approval_limit_pts)
    if account_id is not None and "account_id" in data and data["account_id"] != account_id:
        problems.append(f"account_id must be {account_id!r}")
    for key in ("rationale", "draft_message"):
        if key in data and (not isinstance(data[key], str) or not data[key].strip()):
            problems.append(f"{key} must be a non-empty string")
    memories = data.get("recalled_memories")
    if isinstance(memories, list) and any(not isinstance(m, str) for m in memories):
        problems.append("recalled_memories must contain only strings")
    if "expiry_date" in data:
        exp = data["expiry_date"]
        if data.get("action") == "hold":
            if exp is not None:
                problems.append("hold must have expiry_date null")
        elif exp is not None and not _is_valid_iso_date(exp):
            problems.append("expiry_date must be a valid YYYY-MM-DD date")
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
        data = json.loads(extract_json_text(text), parse_constant=_reject_non_finite_json)
    except json.JSONDecodeError as exc:
        return None, [f"reply is not valid JSON: {exc.msg} (line {exc.lineno}, column {exc.colno})"]
    except ValueError as exc:
        return None, [f"reply is not valid JSON: {exc}"]
    if not isinstance(data, dict):
        return None, ["reply must be one JSON object"]
    return data, check_decision(data, announced_increase_pct, approval_limit_pts, account_id)

"""Hindsight memory wrapper (task M2, owner: Vedha). STUBS ONLY.

The signatures below are the K1 draft. Fill in the bodies with hindsight-client.
- One event per retain call, using Event.to_retain_text() so the text names the account.
- Confirm the reflect call on the Hindsight docs Reflect page first (task M1).
- Read keys from the environment (.env), never from code.
"""

from __future__ import annotations

import os

from src.contracts import Event

ENV_API_KEY = "HINDSIGHT_API_KEY"
ENV_BASE_URL = "HINDSIGHT_BASE_URL"
ENV_BANK_ID = "HINDSIGHT_BANK_ID"


def bank_id() -> str:
    """The memory bank for the demo, from HINDSIGHT_BANK_ID."""
    return os.environ.get(ENV_BANK_ID, "")


def retain_event(event: Event, bank: str | None = None) -> None:
    """Store one event in memory as one line of plain text (event.to_retain_text())."""
    raise NotImplementedError("M2 (Vedha): call Hindsight retain with event.to_retain_text().")


def retain_events(events: list[Event], bank: str | None = None) -> int:
    """Store many events, one retain call each. Returns how many were stored."""
    for ev in events:
        retain_event(ev, bank)
    return len(events)


def recall_account(account_id: str, query: str | None = None, limit: int = 10, bank: str | None = None) -> list[str]:
    """Return the memory texts for one account, most relevant first.

    Stage 2 check: after a run, recall_account("A017") returns that account's events.
    """
    raise NotImplementedError("M2 (Vedha): call Hindsight recall with a query that names the account id.")


def reflect_wave(wave: int, account_ids: list[str] | None = None, bank: str | None = None) -> str:
    """Summarize what a wave taught about how accounts negotiate. Returns plain text.

    Do not guess the reflect signature: confirm it on the docs page first (M1).
    """
    raise NotImplementedError("M1/M2 (Vedha): confirm the reflect signature, then implement.")

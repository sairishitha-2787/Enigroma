"""Memory feedback loop (task B4, owner: Samith).

Converts approved seller decisions and customer outcomes into Event objects
(src/contracts.py) so they can be retained in memory via ``event.to_retain_text()``.
Enforces the Stage 4 rule: no exception is retained/executed without an approved
ApprovalRecord.
"""

from __future__ import annotations

from typing import Callable

from src.approval.audit_log import AuditLog
from src.contracts import ApprovalRecord, Event, EventType
from src.simulator import config

ACTION_TO_EVENT_TYPE: dict[str, EventType] = {
    "hold": "increase_held",
    "exception": "exception_granted",
    "trade": "trade_agreed",
}


def decision_to_event(
    record: ApprovalRecord,
    date: str,
    announced_increase_pct: float = config.ANNOUNCED_INCREASE_PCT,
    policy: str = "memory_agent",
    seq: int = 2,
) -> Event:
    """Convert an ApprovalRecord's proposed decision into a seller-move Event."""
    decision = record.decision
    action = decision.get("action")
    if action not in ACTION_TO_EVENT_TYPE:
        raise ValueError(
            f"unknown decision action {action!r}; expected one of {tuple(ACTION_TO_EVENT_TYPE)}"
        )
    return Event(
        event_id=f"W{record.wave}-{record.account_id}-{seq:02d}",
        wave=record.wave,
        date=date,
        account_id=record.account_id,
        event_type=ACTION_TO_EVENT_TYPE[action],
        announced_increase_pct=announced_increase_pct,
        policy=policy,
        exception_pct=float(decision.get("exception_pct", 0.0)),
        trade_offer=decision.get("trade_offer", "none"),
        expiry_date=decision.get("expiry_date"),
    )


def outcome_to_event(
    wave: int,
    date: str,
    account_id: str,
    announced_increase_pct: float,
    stayed: bool,
    final_increase_pct: float | None = None,
    days_to_respond: int | None = None,
    policy: str = "memory_agent",
    seq: int = 3,
) -> Event:
    """Convert a customer response (stayed or left) into an outcome Event."""
    if stayed and final_increase_pct is None:
        raise ValueError("final_increase_pct is required when stayed=True")
    event_type: EventType = "increase_accepted" if stayed else "account_lost"
    return Event(
        event_id=f"W{wave}-{account_id}-{seq:02d}",
        wave=wave,
        date=date,
        account_id=account_id,
        event_type=event_type,
        announced_increase_pct=announced_increase_pct,
        policy=policy,
        final_increase_pct=float(final_increase_pct) if stayed and final_increase_pct is not None else None,
        days_to_respond=days_to_respond,
    )


def record_feedback(
    record: ApprovalRecord,
    date: str,
    retain_fn: Callable[[Event], None],
    audit_log: AuditLog | None = None,
    stayed: bool | None = None,
    final_increase_pct: float | None = None,
    days_to_respond: int | None = None,
    announced_increase_pct: float = config.ANNOUNCED_INCREASE_PCT,
    policy: str = "memory_agent",
) -> list[Event]:
    """Retain an approved decision (and optional customer outcome) into memory.

    Refuses to retain any exception (``exception_pct > 0``) unless
    ``record.status == "approved"``. If ``audit_log`` is provided, appends an
    ``"executed"`` entry referencing ``record.approval_id``.
    """
    decision = record.decision
    exception_pct = float(decision.get("exception_pct", 0.0))
    if exception_pct > 0 and record.status != "approved":
        raise ValueError(
            f"{record.approval_id} is {record.status!r}; "
            "cannot retain an exception without approval"
        )

    decision_event = decision_to_event(
        record,
        date=date,
        announced_increase_pct=announced_increase_pct,
        policy=policy,
        seq=2,
    )
    events: list[Event] = [decision_event]

    if stayed is not None:
        resolved_final = final_increase_pct
        if stayed and resolved_final is None:
            resolved_final = float(
                decision.get("increase_pct_offered", announced_increase_pct - exception_pct)
            )
        outcome_event = outcome_to_event(
            wave=record.wave,
            date=date,
            account_id=record.account_id,
            announced_increase_pct=announced_increase_pct,
            stayed=stayed,
            final_increase_pct=resolved_final,
            days_to_respond=days_to_respond,
            policy=policy,
            seq=3,
        )
        events.append(outcome_event)

    for ev in events:
        retain_fn(ev)

    if audit_log is not None:
        increase_pct = float(
            decision.get("increase_pct_offered", announced_increase_pct - exception_pct)
        )
        note = str(decision.get("action", ""))
        if stayed is True:
            note = f"{note}; accepted"
        elif stayed is False:
            note = f"{note}; account_lost"
        audit_log.append(
            actor="system",
            action="executed",
            account_id=record.account_id,
            wave=record.wave,
            decision_ref=record.decision_ref,
            increase_pct=increase_pct,
            exception_pct=exception_pct,
            approval_id=record.approval_id,
            note=note,
        )

    return events

"""Tests for the memory feedback loop (task B4, owner: Samith)."""

import pytest

from src.approval import (
    AuditLog,
    decision_to_event,
    outcome_to_event,
    record_feedback,
)
from src.contracts import ApprovalRecord, Event


def _record(
    account_id="A017",
    wave=3,
    action="exception",
    exc=3.0,
    trade="none",
    expiry="2027-07-15",
    status="approved",
):
    decision = {
        "account_id": account_id,
        "action": action,
        "increase_pct_offered": 8.0 - exc,
        "exception_pct": exc,
        "expiry_date": None if action == "hold" else expiry,
        "trade_offer": trade,
        "rationale": "test rationale",
        "recalled_memories": [],
        "draft_message": "test draft",
        "needs_approval": exc > 2.0,
    }
    return ApprovalRecord(
        approval_id=f"APR-W{wave}-{account_id}",
        decision_ref=f"W{wave}-{account_id}",
        account_id=account_id,
        wave=wave,
        decision=decision,
        status=status,
        requested_at="2027-01-16T09:00:00+05:30",
        approver="Manager" if status != "pending" else None,
        decided_at="2027-01-16T10:00:00+05:30" if status != "pending" else None,
    )


def test_approved_exception_retains_events_and_logs_executed(tmp_path):
    rec = _record(account_id="A017", wave=3, action="exception", exc=3.0, status="approved")
    log = AuditLog(path=tmp_path / "audit_log.jsonl")
    retained: list[Event] = []

    events = record_feedback(
        rec,
        date="2027-01-16",
        retain_fn=retained.append,
        audit_log=log,
        stayed=True,
        final_increase_pct=5.0,
        days_to_respond=7,
    )

    assert len(events) == 2
    assert retained == events

    dec_ev, out_ev = events
    assert dec_ev.event_id == "W3-A017-02"
    assert dec_ev.event_type == "exception_granted"
    assert dec_ev.exception_pct == 3.0
    assert dec_ev.expiry_date == "2027-07-15"
    assert dec_ev.policy == "memory_agent"

    assert out_ev.event_id == "W3-A017-03"
    assert out_ev.event_type == "increase_accepted"
    assert out_ev.final_increase_pct == 5.0
    assert out_ev.days_to_respond == 7

    for ev in events:
        text = ev.to_retain_text()
        assert "A017" in text
        assert "Wave 3" in text

    entries = log.read_all()
    assert len(entries) == 1
    assert entries[0].action == "executed"
    assert entries[0].approval_id == "APR-W3-A017"
    assert entries[0].exception_pct == 3.0
    assert entries[0].increase_pct == 5.0


def test_unapproved_exception_raises_and_never_retains(tmp_path):
    log = AuditLog(path=tmp_path / "audit_log.jsonl")
    for status in ("pending", "rejected"):
        rec = _record(status=status)
        retained: list[Event] = []
        with pytest.raises(ValueError, match="without approval"):
            record_feedback(
                rec,
                date="2027-01-16",
                retain_fn=retained.append,
                audit_log=log,
                stayed=True,
                final_increase_pct=5.0,
            )
        assert retained == []
    assert log.read_all() == []


def test_hold_and_trade_mapping():
    hold_rec = _record(account_id="A004", wave=3, action="hold", exc=0.0, status="pending")
    hold_ev = decision_to_event(hold_rec, date="2027-01-16")
    assert hold_ev.event_id == "W3-A004-02"
    assert hold_ev.event_type == "increase_held"
    assert hold_ev.exception_pct == 0.0
    assert hold_ev.trade_offer == "none"
    assert "A004" in hold_ev.to_retain_text()
    assert "Wave 3" in hold_ev.to_retain_text()

    trade_rec = _record(
        account_id="A009",
        wave=3,
        action="trade",
        exc=0.0,
        trade="bundled service",
        expiry="2027-07-15",
        status="pending",
    )
    trade_ev = decision_to_event(trade_rec, date="2027-01-16")
    assert trade_ev.event_id == "W3-A009-02"
    assert trade_ev.event_type == "trade_agreed"
    assert trade_ev.trade_offer == "bundled service"
    assert trade_ev.expiry_date == "2027-07-15"
    assert "A009" in trade_ev.to_retain_text()
    assert "Wave 3" in trade_ev.to_retain_text()

    # Hold and exception-free trade can be retained via record_feedback without waiting for approval.
    retained: list[Event] = []
    out = record_feedback(hold_rec, date="2027-01-16", retain_fn=retained.append)
    assert len(out) == 1 and out[0].event_type == "increase_held"


def test_account_lost_event_when_stayed_false():
    rec = _record(account_id="A022", wave=3, action="hold", exc=0.0, status="approved")
    retained: list[Event] = []

    events = record_feedback(
        rec,
        date="2027-01-16",
        retain_fn=retained.append,
        stayed=False,
        days_to_respond=12,
    )
    assert len(events) == 2
    lost_ev = events[1]
    assert lost_ev.event_id == "W3-A022-03"
    assert lost_ev.event_type == "account_lost"
    assert lost_ev.final_increase_pct is None
    assert lost_ev.days_to_respond == 12
    text = lost_ev.to_retain_text()
    assert "A022" in text and "Wave 3" in text and "left" in text


def test_outcome_to_event_requires_final_increase_when_stayed():
    with pytest.raises(ValueError, match="final_increase_pct"):
        outcome_to_event(
            wave=3,
            date="2027-01-16",
            account_id="A017",
            announced_increase_pct=8.0,
            stayed=True,
            final_increase_pct=None,
        )


def test_record_feedback_defaults_final_increase_when_stayed_true():
    rec = _record(account_id="A030", wave=3, action="exception", exc=3.0, status="approved")
    retained: list[Event] = []
    events = record_feedback(rec, date="2027-01-16", retain_fn=retained.append, stayed=True)
    assert events[1].event_type == "increase_accepted"
    assert events[1].final_increase_pct == 5.0
    assert "A030" in events[1].to_retain_text()
    assert "Wave 3" in events[1].to_retain_text()


def test_unknown_action_raises_before_retaining():
    rec = _record(action="exception", exc=0.0, status="approved")
    rec.decision["action"] = "discount"
    retained: list[Event] = []
    with pytest.raises(ValueError, match="unknown decision action"):
        record_feedback(rec, date="2027-01-16", retain_fn=retained.append)
    assert retained == []

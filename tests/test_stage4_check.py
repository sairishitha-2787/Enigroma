"""Tests for the Stage 4 gate check (task B5, owner: Samith)."""

import subprocess
import sys
from pathlib import Path

import pytest

from scripts.stage4_check import run_standalone_pipeline_check
from src.approval import (
    ApprovalQueue,
    AuditLog,
    ConcessionLedger,
    check_stage4,
    record_feedback,
)
from src.contracts import Event

ROOT = Path(__file__).resolve().parent.parent


def _exception_proposal(account_id: str = "A017", exc: float = 3.0, expiry: str = "2027-06-30") -> dict:
    return {
        "account_id": account_id,
        "action": "exception",
        "increase_pct_offered": 8.0 - exc,
        "exception_pct": exc,
        "expiry_date": expiry,
        "trade_offer": "none",
        "rationale": f"Test exception for {account_id}.",
        "recalled_memories": [],
        "draft_message": "Temporary pricing exception.",
        "needs_approval": exc > 2.0,
    }


def test_stage4_script_exits_zero_and_prints_summary():
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "stage4_check.py")],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "4. B1-B4 standalone pipeline" in result.stdout
    assert "Stage 4 check: PASS" in result.stdout


def test_standalone_pipeline_check_passes_in_tmp_dir(tmp_path):
    problems, stats = run_standalone_pipeline_check(tmp_path)
    assert problems == []
    assert stats["proposals_logged"] == 1
    assert stats["unapproved_executions"] == 0
    assert stats["retained_events"] == 2
    assert stats["log_entries"] == 4
    assert (tmp_path / "approvals.json").exists()
    assert (tmp_path / "audit_log.jsonl").exists()
    assert (tmp_path / "concession_ledger.json").exists()


def test_pending_exception_cannot_execute_or_retain(tmp_path):
    queue = ApprovalQueue(path=tmp_path / "approvals.json")
    log = AuditLog(path=tmp_path / "audit_log.jsonl")
    rec = queue.submit_proposal(_exception_proposal(), wave=3)
    log.append("memory_agent", "proposed", rec.account_id, rec.wave, rec.decision_ref, 5.0, 3.0)
    log.append("system", "approval_requested", rec.account_id, rec.wave, rec.decision_ref, 5.0, 3.0, rec.approval_id)

    with pytest.raises(ValueError, match="approval_id"):
        log.append("system", "executed", rec.account_id, rec.wave, rec.decision_ref, 5.0, 3.0, approval_id=None)

    retained: list[Event] = []
    with pytest.raises(ValueError, match="without approval"):
        record_feedback(rec, date="2027-01-16", retain_fn=retained.append, audit_log=log)

    assert retained == []
    assert log.entries(action="executed") == []
    assert check_stage4(queue.list_all(), log.read_all(), expected_refs=[rec.decision_ref]) == []


def test_rejected_proposal_stays_unexecuted(tmp_path):
    queue = ApprovalQueue(path=tmp_path / "approvals.json")
    log = AuditLog(path=tmp_path / "audit_log.jsonl")
    ledger = ConcessionLedger(path=tmp_path / "concession_ledger.json")

    rec = queue.submit_proposal(_exception_proposal("A021"), wave=3)
    log.append("memory_agent", "proposed", rec.account_id, rec.wave, rec.decision_ref, 5.0, 3.0)
    log.append("system", "approval_requested", rec.account_id, rec.wave, rec.decision_ref, 5.0, 3.0, rec.approval_id)

    rejected = queue.reject(rec.approval_id, "Manager", "hold instead")
    log.append("manager", "rejected", rejected.account_id, rejected.wave, rejected.decision_ref, 5.0, 3.0, rejected.approval_id)

    retained: list[Event] = []
    with pytest.raises(ValueError, match="without approval"):
        record_feedback(rejected, date="2027-01-16", retain_fn=retained.append, audit_log=log)

    assert retained == []
    assert log.entries(action="executed") == []
    assert ledger.list_all() == []
    assert check_stage4(queue.list_all(), log.read_all(), expected_refs=[rec.decision_ref]) == []


def test_approved_exception_satisfies_all_stage4_invariants(tmp_path):
    queue = ApprovalQueue(path=tmp_path / "approvals.json")
    log = AuditLog(path=tmp_path / "audit_log.jsonl")
    ledger = ConcessionLedger(path=tmp_path / "concession_ledger.json")

    prop = _exception_proposal("A017", exc=3.0, expiry="2027-06-30")
    rec = queue.submit_proposal(prop, wave=3)
    log.append("memory_agent", "proposed", rec.account_id, rec.wave, rec.decision_ref, 5.0, 3.0)
    log.append("system", "approval_requested", rec.account_id, rec.wave, rec.decision_ref, 5.0, 3.0, rec.approval_id)

    approved = queue.approve(rec.approval_id, "Samith", "one renewal only")
    log.append("manager", "approved", approved.account_id, approved.wave, approved.decision_ref, 5.0, 3.0, approved.approval_id)

    retained: list[Event] = []
    record_feedback(
        approved,
        date="2027-01-16",
        retain_fn=retained.append,
        audit_log=log,
        stayed=True,
        final_increase_pct=5.0,
    )
    entry = ledger.record(
        approval_id=approved.approval_id,
        decision_ref=approved.decision_ref,
        account_id=approved.account_id,
        wave=approved.wave,
        exception_pct=3.0,
        reason=prop["rationale"],
        expiry_date=prop["expiry_date"],
    )

    assert len(retained) == 2
    assert entry.exception_pct == 3.0
    assert entry.reason == prop["rationale"]
    assert entry.expiry_date == "2027-06-30"
    assert entry.outcome == "granted"
    assert check_stage4(queue.list_all(), log.read_all(), expected_refs=[rec.decision_ref]) == []

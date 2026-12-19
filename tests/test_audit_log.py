"""Tests for the append-only JSONL AuditLog (task B2, owner: Samith)."""

import json
from pathlib import Path

import pytest

from src.approval import AuditLog, DEFAULT_AUDIT_LOG_PATH
from src.approval.audit import AuditLog as ReexportedAuditLog
from src.approval.audit_log import AuditLog as DirectAuditLog
from src.contracts import AuditLogEntry


def test_exports_and_default_path():
    assert DEFAULT_AUDIT_LOG_PATH == Path("data/audit_log.jsonl")
    assert AuditLog is DirectAuditLog
    assert AuditLog is ReexportedAuditLog


def test_append_writes_valid_jsonl_with_incrementing_ids(tmp_path):
    path = tmp_path / "audit_log.jsonl"
    log = AuditLog(path=path)

    e1 = log.append(
        actor="memory_agent",
        action="proposed",
        account_id="A017",
        wave=3,
        decision_ref="W3-A017",
        increase_pct=5.0,
        exception_pct=3.0,
        note="exception proposed",
    )
    e2 = log.append(
        "system",
        "approval_requested",
        "A017",
        3,
        "W3-A017",
        5.0,
        3.0,
        approval_id="APR-W3-A017",
    )
    e3 = log.append(
        "manager",
        "approved",
        "A017",
        3,
        "W3-A017",
        5.0,
        3.0,
        approval_id="APR-W3-A017",
        note="ok for one renewal",
    )
    e4 = log.append(
        "system",
        "executed",
        "A017",
        3,
        "W3-A017",
        5.0,
        3.0,
        approval_id="APR-W3-A017",
    )

    assert [e.entry_id for e in (e1, e2, e3, e4)] == [
        "LOG-000001",
        "LOG-000002",
        "LOG-000003",
        "LOG-000004",
    ]
    assert all(isinstance(e, AuditLogEntry) for e in (e1, e2, e3, e4))

    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 4
    parsed = [json.loads(line) for line in lines]
    assert [row["entry_id"] for row in parsed] == [
        "LOG-000001",
        "LOG-000002",
        "LOG-000003",
        "LOG-000004",
    ]


def test_reopen_continues_id_sequence_without_overwriting(tmp_path):
    path = tmp_path / "audit_log.jsonl"
    first = AuditLog(path=path)
    first.append("memory_agent", "proposed", "A001", 3, "W3-A001", 8.0, 0.0)
    first.append("system", "executed", "A001", 3, "W3-A001", 8.0, 0.0)
    original_lines = path.read_text(encoding="utf-8").splitlines()

    reopened = AuditLog(path=path)
    assert reopened.next_id() == "LOG-000003"
    e3 = reopened.append("memory_agent", "proposed", "A002", 3, "W3-A002", 5.0, 3.0)
    assert e3.entry_id == "LOG-000003"

    new_lines = path.read_text(encoding="utf-8").splitlines()
    assert new_lines[:2] == original_lines
    assert len(new_lines) == 3
    assert json.loads(new_lines[2])["account_id"] == "A002"


def test_executed_exception_without_approval_id_raises(tmp_path):
    path = tmp_path / "audit_log.jsonl"
    log = AuditLog(path=path)

    for bad_id in (None, "", "   "):
        with pytest.raises(ValueError, match="approval_id"):
            log.append(
                actor="system",
                action="executed",
                account_id="A017",
                wave=3,
                decision_ref="W3-A017",
                increase_pct=5.0,
                exception_pct=3.0,
                approval_id=bad_id,
            )
    assert log.read_all() == []
    assert not path.exists()

    # Executing a hold (exception_pct == 0) does not require approval_id.
    hold = log.append("system", "executed", "A018", 3, "W3-A018", 8.0, 0.0)
    assert hold.entry_id == "LOG-000001"
    assert hold.approval_id is None


def test_invalid_actor_or_action_rejected(tmp_path):
    log = AuditLog(path=tmp_path / "audit_log.jsonl")
    with pytest.raises(ValueError, match="actor"):
        log.append("unknown_actor", "proposed", "A001", 3, "W3-A001", 8.0, 0.0)
    with pytest.raises(ValueError, match="action"):
        log.append("system", "deleted", "A001", 3, "W3-A001", 8.0, 0.0)


def test_read_all_and_filter_by_account(tmp_path):
    path = tmp_path / "audit_log.jsonl"
    log = AuditLog(path=path)
    log.append("memory_agent", "proposed", "A001", 3, "W3-A001", 8.0, 0.0)
    log.append("memory_agent", "proposed", "A017", 3, "W3-A017", 5.0, 3.0)
    log.append("system", "executed", "A001", 3, "W3-A001", 8.0, 0.0)
    log.append("system", "approval_requested", "A017", 3, "W3-A017", 5.0, 3.0, approval_id="APR-W3-A017")

    all_entries = log.read_all()
    assert [e.entry_id for e in all_entries] == [
        "LOG-000001",
        "LOG-000002",
        "LOG-000003",
        "LOG-000004",
    ]
    a017 = log.filter_by_account("A017")
    assert [e.entry_id for e in a017] == ["LOG-000002", "LOG-000004"]
    assert all(e.account_id == "A017" for e in a017)
    assert log.filter_by_account("A999") == []


def test_in_memory_read_all_and_filter():
    log = AuditLog()
    log.append("baseline_policy", "proposed", "A003", 1, "W1-A003", 5.0, 3.0)
    assert len(log.read_all()) == 1
    assert [e.account_id for e in log.filter_by_account("A003")] == ["A003"]

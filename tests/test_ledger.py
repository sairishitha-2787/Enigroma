"""Tests for the ConcessionLedger (task B3, owner: Samith)."""

import json
from pathlib import Path

import pytest

from src.approval import ConcessionEntry, ConcessionLedger, DEFAULT_LEDGER_PATH
from src.approval.ledger import LedgerError


def test_exports_and_default_path():
    assert DEFAULT_LEDGER_PATH == Path("data/concession_ledger.json")
    assert ConcessionEntry is not None
    assert ConcessionLedger is not None


def test_record_persists_and_reloads(tmp_path):
    path = tmp_path / "concession_ledger.json"
    ledger = ConcessionLedger(path=path)

    e1 = ledger.record(
        approval_id="APR-W3-A017",
        decision_ref="W3-A017",
        account_id="A017",
        wave=3,
        exception_pct=3.0,
        reason="budget_cannot_absorb",
        expiry_date="2027-07-15",
    )
    assert e1.entry_id == "CON-000001"
    assert e1.approval_id == "APR-W3-A017"
    assert e1.decision_ref == "W3-A017"
    assert e1.account_id == "A017"
    assert e1.wave == 3
    assert e1.exception_pct == 3.0
    assert e1.reason == "budget_cannot_absorb"
    assert e1.expiry_date == "2027-07-15"
    assert e1.outcome == "granted"
    assert e1.recorded_at
    assert path.exists()

    reloaded = ConcessionLedger(path=path)
    assert len(reloaded.list_all()) == 1
    got = reloaded.get("CON-000001")
    assert got.to_dict() == e1.to_dict()

    e2 = reloaded.record(
        approval_id="APR-W3-A021",
        decision_ref="W3-A021",
        account_id="A021",
        wave=3,
        exception_pct=2.5,
        reason="evaluating_competitors",
        expiry_date="2027-08-15",
    )
    assert e2.entry_id == "CON-000002"
    assert reloaded.total_exception_pct() == 5.5


def test_record_validation_rejects_bad_inputs(tmp_path):
    path = tmp_path / "concession_ledger.json"
    ledger = ConcessionLedger(path=path)

    # Missing or blank expiry_date
    for bad_expiry in ("", "   "):
        with pytest.raises(ValueError, match="expiry_date"):
            ledger.record("APR-W3-A001", "W3-A001", "A001", 3, 3.0, "reason", bad_expiry)

    # Malformed expiry_date
    with pytest.raises(ValueError):
        ledger.record("APR-W3-A001", "W3-A001", "A001", 3, 3.0, "reason", "not-a-date")

    # Missing or blank approval_id
    for bad_id in ("", "   "):
        with pytest.raises(ValueError, match="approval_id"):
            ledger.record(bad_id, "W3-A001", "A001", 3, 3.0, "reason", "2027-07-15")

    # exception_pct <= 0 or non-numeric / bool
    for bad_pct in (0, 0.0, -1.5, True):
        with pytest.raises(ValueError, match="exception_pct"):
            ledger.record("APR-W3-A001", "W3-A001", "A001", 3, bad_pct, "reason", "2027-07-15")

    assert ledger.list_all() == []
    assert not path.exists()


def test_update_outcome_persists_and_validates(tmp_path):
    path = tmp_path / "concession_ledger.json"
    ledger = ConcessionLedger(path=path)
    entry = ledger.record(
        "APR-W3-A017", "W3-A017", "A017", 3, 3.0, "flight risk pushback", "2027-07-15"
    )
    updated = ledger.update_outcome(entry.entry_id, "accepted", note="signed renewal")
    assert updated.outcome == "accepted"
    assert updated.outcome_at is not None
    assert updated.note == "signed renewal"

    reloaded = ConcessionLedger(path=path)
    assert reloaded.get(entry.entry_id).outcome == "accepted"

    reloaded.update_outcome(entry.entry_id, "lost")
    assert reloaded.get(entry.entry_id).is_active_on("2027-05-01") is False

    with pytest.raises(LedgerError):
        reloaded.update_outcome("CON-999999", "accepted")
    with pytest.raises(ValueError, match="outcome"):
        reloaded.update_outcome(entry.entry_id, "invalid_outcome")


def test_filter_by_account_and_total_exception_pct(tmp_path):
    ledger = ConcessionLedger(path=tmp_path / "concession_ledger.json")
    ledger.record("APR-W2-A017", "W2-A017", "A017", 2, 2.5, "budget", "2027-01-15")
    ledger.record("APR-W3-A002", "W3-A002", "A002", 3, 3.0, "competitor", "2027-07-15")
    ledger.record("APR-W3-A017", "W3-A017", "A017", 3, 1.5, "value", "2027-07-15")

    assert [e.decision_ref for e in ledger.filter_by_account("A017")] == ["W2-A017", "W3-A017"]
    assert [e.decision_ref for e in ledger.filter_by_account("A002")] == ["W3-A002"]
    assert ledger.filter_by_account("A999") == []
    assert ledger.total_exception_pct() == 7.0
    assert len(ledger.expiring_between("2027-06-01", "2027-08-01")) == 2


def test_from_dict_accepts_b3_alias_keys(tmp_path):
    raw = {
        "entry_id": "CON-000010",
        "approval_id": "APR-W3-A010",
        "decision_ref": "W3-A010",
        "account_id": "A010",
        "wave": 3,
        "exception_pct": 2.5,
        "reason": "test alias",
        "expiry_date": "2027-09-01",
        "outcome": "granted",
        "recorded_at": "2027-01-16T10:00:00+05:30",
    }
    entry = ConcessionEntry.from_dict(raw)
    assert entry.entry_id == "CON-000010"
    assert entry.exception_pct == 2.5
    assert entry.recorded_at == "2027-01-16T10:00:00+05:30"
    assert entry.increase_pct_offered == 5.5

    path = tmp_path / "concession_ledger.json"
    path.write_text(json.dumps([raw]), encoding="utf-8")
    loaded = ConcessionLedger(path=path)
    assert loaded.next_id() == "CON-000011"

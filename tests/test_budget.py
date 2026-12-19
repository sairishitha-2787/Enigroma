"""Tests for ExceptionBudget (stretch goal X1, owner: Samith)."""

import pytest

from src.approval import (
    DEFAULT_EXCEPTION_BUDGET_CAP_PCT,
    ConcessionLedger,
    ExceptionBudget,
)


def test_exports_and_default_cap():
    assert DEFAULT_EXCEPTION_BUDGET_CAP_PCT == 25.0


def test_empty_ledger_snapshot():
    ledger = ConcessionLedger()
    budget = ExceptionBudget(ledger)
    snap = budget.snapshot()

    assert budget.used_pct() == 0.0
    assert budget.remaining_pct() == DEFAULT_EXCEPTION_BUDGET_CAP_PCT
    assert snap == {
        "cap_pct": 25.0,
        "used_pct": 0.0,
        "remaining_pct": 25.0,
        "utilization_pct": 0.0,
        "proposed_exception_pct": 0.0,
        "would_exceed": False,
        "wave": None,
        "entry_count": 0,
    }


def test_recording_exceptions_updates_remaining_and_utilization(tmp_path):
    ledger = ConcessionLedger(path=tmp_path / "concession_ledger.json")
    budget = ExceptionBudget(ledger, cap_pct=10.0)

    ledger.record("APR-W3-A001", "W3-A001", "A001", 3, 3.0, "flight risk", "2027-07-15")
    ledger.record("APR-W3-A002", "W3-A002", "A002", 3, 2.5, "budget", "2027-07-15")

    snap = budget.snapshot()
    assert snap["used_pct"] == 5.5
    assert snap["remaining_pct"] == 4.5
    assert snap["utilization_pct"] == 55.0
    assert snap["entry_count"] == 2
    assert snap["would_exceed"] is False

    # Overspending clamps remaining_pct at 0.0 while utilization_pct exceeds 100.
    ledger.record("APR-W3-A003", "W3-A003", "A003", 3, 6.0, "competitor", "2027-07-15")
    over = budget.snapshot()
    assert over["used_pct"] == 11.5
    assert over["remaining_pct"] == 0.0
    assert over["utilization_pct"] == 115.0
    assert over["entry_count"] == 3


def test_wave_filtering_and_excluded_outcomes():
    ledger = ConcessionLedger()
    e_w2 = ledger.record("APR-W2-A017", "W2-A017", "A017", 2, 3.0, "budget", "2027-01-15")
    ledger.record("APR-W3-A001", "W3-A001", "A001", 3, 4.0, "competitor", "2027-07-15")
    e_w3_exp = ledger.record("APR-W3-A002", "W3-A002", "A002", 3, 2.0, "old", "2027-01-15")
    ledger.update_outcome(e_w3_exp.entry_id, "expired")

    budget = ExceptionBudget(ledger, cap_pct=20.0)
    assert budget.used_pct(wave=2) == 3.0
    assert budget.used_pct(wave=3) == 4.0
    assert budget.used_pct() == 7.0

    snap_w3 = budget.snapshot(wave=3)
    assert snap_w3["wave"] == 3
    assert snap_w3["used_pct"] == 4.0
    assert snap_w3["remaining_pct"] == 16.0
    assert snap_w3["utilization_pct"] == 20.0
    assert snap_w3["entry_count"] == 1

    # Also verify non-expired wave 2 entry is still active.
    assert e_w2.outcome == "granted"


def test_would_exceed_flags_proposals_crossing_cap():
    ledger = ConcessionLedger()
    ledger.record("APR-W3-A001", "W3-A001", "A001", 3, 7.0, "budget", "2027-07-15")
    budget = ExceptionBudget(ledger, cap_pct=10.0)

    assert budget.would_exceed(3.0, wave=3) is False  # exact cap allowed
    assert budget.would_exceed(3.1, wave=3) is True   # exceeds cap
    assert budget.would_exceed(4.0, wave=2) is False  # wave 2 is empty

    snap = budget.snapshot(wave=3, proposed_exception_pct=3.5)
    assert snap["proposed_exception_pct"] == 3.5
    assert snap["would_exceed"] is True


def test_invalid_cap_and_proposed_values_raise():
    ledger = ConcessionLedger()
    for bad_cap in (0, 0.0, -5.0, True, "10"):
        with pytest.raises(ValueError, match="cap_pct"):
            ExceptionBudget(ledger, cap_pct=bad_cap)  # type: ignore[arg-type]

    budget = ExceptionBudget(ledger, cap_pct=10.0)
    for bad_prop in (-1.0, True, "2"):
        with pytest.raises(ValueError, match="proposed_exception_pct"):
            budget.would_exceed(bad_prop)  # type: ignore[arg-type]

"""Live exception budget tracker (stretch goal X1, owner: Samith).

Tracks the running total of granted exception percentage points in a
ConcessionLedger against a configurable budget cap and exposes a UI-ready
snapshot dict for display before a manager clicks Approve.
"""

from __future__ import annotations

from typing import Any

from src.approval.ledger import ConcessionEntry, ConcessionLedger

DEFAULT_EXCEPTION_BUDGET_CAP_PCT: float = 25.0

_EXCLUDED_OUTCOMES: frozenset[str] = frozenset({"expired", "rejected"})


class ExceptionBudget:
    """Computes live exception utilization against a configurable cap."""

    def __init__(
        self,
        ledger: ConcessionLedger,
        cap_pct: float = DEFAULT_EXCEPTION_BUDGET_CAP_PCT,
    ) -> None:
        if isinstance(cap_pct, bool) or not isinstance(cap_pct, (int, float)) or cap_pct <= 0:
            raise ValueError(f"cap_pct must be a positive number, not {cap_pct!r}")
        self.ledger = ledger
        self.cap_pct = float(cap_pct)

    @staticmethod
    def _validate_proposed(proposed_exception_pct: float) -> float:
        if (
            isinstance(proposed_exception_pct, bool)
            or not isinstance(proposed_exception_pct, (int, float))
            or proposed_exception_pct < 0
        ):
            raise ValueError(
                f"proposed_exception_pct must be a non-negative number, not {proposed_exception_pct!r}"
            )
        return float(proposed_exception_pct)

    def _active_entries(self, wave: int | None = None) -> list[ConcessionEntry]:
        return [
            e
            for e in self.ledger.list_all()
            if (wave is None or e.wave == wave)
            and e.outcome not in _EXCLUDED_OUTCOMES
            and e.exception_pct > 0
        ]

    def used_pct(self, wave: int | None = None) -> float:
        """Total active exception points (optionally scoped to one wave)."""
        return round(sum(e.exception_pct for e in self._active_entries(wave)), 4)

    def remaining_pct(self, wave: int | None = None) -> float:
        """Remaining budget points before reaching cap_pct (clamped at 0.0)."""
        return round(max(0.0, self.cap_pct - self.used_pct(wave=wave)), 4)

    def would_exceed(
        self,
        proposed_exception_pct: float,
        wave: int | None = None,
    ) -> bool:
        """True if approving proposed_exception_pct would push used_pct above cap_pct."""
        proposed = self._validate_proposed(proposed_exception_pct)
        return (self.used_pct(wave=wave) + proposed) > self.cap_pct

    def snapshot(
        self,
        wave: int | None = None,
        proposed_exception_pct: float = 0.0,
    ) -> dict[str, Any]:
        """Return a UI-ready summary dict of current exception budget usage."""
        proposed = self._validate_proposed(proposed_exception_pct)
        entries = self._active_entries(wave)
        used = round(sum(e.exception_pct for e in entries), 4)
        remaining = round(max(0.0, self.cap_pct - used), 4)
        utilization = round((used / self.cap_pct) * 100.0, 1)
        return {
            "cap_pct": self.cap_pct,
            "used_pct": used,
            "remaining_pct": remaining,
            "utilization_pct": utilization,
            "proposed_exception_pct": proposed,
            "would_exceed": (used + proposed) > self.cap_pct,
            "wave": wave,
            "entry_count": len(entries),
        }

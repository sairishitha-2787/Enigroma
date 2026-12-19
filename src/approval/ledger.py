"""Concession ledger (task B3, owner: Samith).

One ConcessionEntry per executed exception or trade: its size, the reason, when it ends
and what happened. Holds are not concessions and are not in the ledger.

ConcessionEntry is local to the approval module for now. If the UI or evaluation needs
it, propose it for src/contracts.py at the team check-in rather than adding it there alone.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, fields
from datetime import date
from typing import Any, Literal, Optional, get_args

ConcessionKind = Literal["exception", "trade"]
ConcessionOutcome = Literal["open", "accepted", "account_lost", "expired", "renewed", "withdrawn"]
OUTCOMES: tuple[str, ...] = get_args(ConcessionOutcome)


@dataclass
class ConcessionEntry:
    concession_id: str          # "CON-W3-A017"
    decision_ref: str           # "W3-A017"
    account_id: str
    wave: int
    kind: ConcessionKind
    size_pct: float             # points off the announced increase (0.0 for a trade with no exception)
    trade_offer: str            # "none" for a plain exception
    increase_pct_offered: float
    reason: str                 # why it was given: pushback reason and the decision's rationale
    granted_at: str             # ISO datetime it was executed
    expiry_date: str            # ISO date it ends
    approval_id: Optional[str] = None
    outcome: ConcessionOutcome = "open"
    outcome_at: Optional[str] = None
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ConcessionEntry":
        names = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in names})

    def is_active_on(self, day: str) -> bool:
        """Still running on this ISO date (not ended by outcome or expiry)."""
        if self.outcome in ("account_lost", "expired", "withdrawn"):
            return False
        return date.fromisoformat(day) <= date.fromisoformat(self.expiry_date)


class LedgerError(ValueError):
    pass


class ConcessionLedger:
    def __init__(self, entries: list[ConcessionEntry] | None = None) -> None:
        self._entries: dict[str, ConcessionEntry] = {e.concession_id: e for e in entries or []}

    def __len__(self) -> int:
        return len(self._entries)

    def add(self, entry: ConcessionEntry) -> ConcessionEntry:
        if entry.concession_id in self._entries:
            raise LedgerError(f"{entry.concession_id} is already in the ledger")
        if entry.kind not in get_args(ConcessionKind):
            raise LedgerError(f"kind must be one of {get_args(ConcessionKind)}")
        if not entry.expiry_date:
            raise LedgerError("every concession needs an expiry_date")
        date.fromisoformat(entry.expiry_date)
        self._entries[entry.concession_id] = entry
        return entry

    def get(self, concession_id: str) -> ConcessionEntry:
        try:
            return self._entries[concession_id]
        except KeyError:
            raise LedgerError(f"no concession {concession_id!r}") from None

    def for_decision(self, decision_ref: str) -> ConcessionEntry | None:
        return next((e for e in self._entries.values() if e.decision_ref == decision_ref), None)

    def record_outcome(self, concession_id: str, outcome: str, at: str, note: str = "") -> ConcessionEntry:
        if outcome not in OUTCOMES or outcome == "open":
            raise LedgerError(f"outcome must be one of {[o for o in OUTCOMES if o != 'open']}")
        e = self.get(concession_id)
        e.outcome = outcome  # type: ignore[assignment]
        e.outcome_at = at
        if note:
            e.note = note
        return e

    def entries(self, account_id: str | None = None, wave: int | None = None) -> list[ConcessionEntry]:
        return [
            e for e in self._entries.values()
            if (account_id is None or e.account_id == account_id) and (wave is None or e.wave == wave)
        ]

    def active_on(self, day: str) -> list[ConcessionEntry]:
        return [e for e in self._entries.values() if e.is_active_on(day)]

    def expiring_between(self, start: str, end: str) -> list[ConcessionEntry]:
        """Open concessions whose expiry falls in [start, end]: the re-pricing notice list."""
        s, t = date.fromisoformat(start), date.fromisoformat(end)
        return sorted(
            (e for e in self._entries.values()
             if e.outcome in ("open", "accepted") and s <= date.fromisoformat(e.expiry_date) <= t),
            key=lambda e: (e.expiry_date, e.account_id),
        )

    def summary(self) -> dict[str, Any]:
        """Counts and the average exception size, for the UI."""
        items = list(self._entries.values())
        exceptions = [e for e in items if e.size_pct > 0]
        by_outcome = {o: sum(1 for e in items if e.outcome == o) for o in OUTCOMES}
        return {
            "concessions": len(items),
            "exceptions": len(exceptions),
            "trades": sum(1 for e in items if e.kind == "trade"),
            "avg_exception_pct": round(sum(e.size_pct for e in exceptions) / len(exceptions), 2) if exceptions else 0.0,
            "by_outcome": by_outcome,
        }

    def to_list(self) -> list[dict[str, Any]]:
        return [e.to_dict() for e in self._entries.values()]

    @classmethod
    def from_list(cls, data: list[dict[str, Any]]) -> "ConcessionLedger":
        return cls([ConcessionEntry.from_dict(d) for d in data])

"""Concession ledger (task B3, owner: Samith).

One ConcessionEntry per executed exception or trade: its size, the reason, when it ends
and what happened. Holds are not concessions and are not in the ledger.

ConcessionEntry is local to the approval module for now. If the UI or evaluation needs
it, propose it for src/contracts.py at the team check-in rather than adding it there alone.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from dataclasses import asdict, dataclass, fields
from datetime import date, datetime
from pathlib import Path
from typing import Any, Literal, Optional, get_args

from src.simulator import config

DEFAULT_LEDGER_PATH: Path = Path("data/concession_ledger.json")

ConcessionKind = Literal["exception", "trade"]
ConcessionOutcome = Literal["open", "accepted", "account_lost", "expired", "renewed", "withdrawn"]
OUTCOMES: tuple[str, ...] = get_args(ConcessionOutcome)
UPDATE_OUTCOMES: tuple[str, ...] = (
    "granted",
    "open",
    "accepted",
    "account_lost",
    "lost",
    "expired",
    "renewed",
    "withdrawn",
)

_CON_ID_RE = re.compile(r"^CON-(\d+)$")


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _parse_id_number(entry_id: str) -> int:
    match = _CON_ID_RE.fullmatch(entry_id)
    return int(match.group(1)) if match else 0


@dataclass
class ConcessionEntry:
    concession_id: str          # "CON-W3-A017" or "CON-000001"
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
    outcome: str = "open"
    outcome_at: Optional[str] = None
    note: str = ""

    @property
    def entry_id(self) -> str:
        return self.concession_id

    @property
    def exception_pct(self) -> float:
        return self.size_pct

    @property
    def recorded_at(self) -> str:
        return self.granted_at

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ConcessionEntry":
        normalized = dict(data)
        if "concession_id" not in normalized and "entry_id" in normalized:
            normalized["concession_id"] = normalized["entry_id"]
        if "size_pct" not in normalized and "exception_pct" in normalized:
            normalized["size_pct"] = normalized["exception_pct"]
        if "granted_at" not in normalized and "recorded_at" in normalized:
            normalized["granted_at"] = normalized["recorded_at"]
        normalized.setdefault("kind", "exception")
        normalized.setdefault("trade_offer", "none")
        if "increase_pct_offered" not in normalized:
            size = float(normalized.get("size_pct", 0.0))
            normalized["increase_pct_offered"] = round(max(0.0, config.ANNOUNCED_INCREASE_PCT - size), 4)
        names = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in normalized.items() if k in names})

    def is_active_on(self, day: str) -> bool:
        """Still running on this ISO date (not ended by outcome or expiry)."""
        if self.outcome in ("account_lost", "lost", "expired", "withdrawn"):
            return False
        return date.fromisoformat(day) <= date.fromisoformat(self.expiry_date)


class LedgerError(ValueError):
    pass


class ConcessionLedger:
    """In-memory or JSON-backed ledger of executed concessions.

    Pass ``path=DEFAULT_LEDGER_PATH`` (or any file path) to load on init and persist
    every change automatically. Leaving ``path=None`` keeps the ledger in memory
    (used by ``ApprovalService``, which persists inside its combined store).
    """

    def __init__(
        self,
        entries: list[ConcessionEntry] | None = None,
        *,
        path: str | Path | None = None,
    ) -> None:
        self.path = Path(path) if path is not None else None
        self._entries: dict[str, ConcessionEntry] = {e.concession_id: e for e in entries or []}
        if self.path is not None and self.path.exists():
            self._load(self.path)
        self._next_num: int = max(
            (_parse_id_number(e.concession_id) for e in self._entries.values()),
            default=0,
        ) + 1

    def __len__(self) -> int:
        return len(self._entries)

    def next_id(self) -> str:
        return f"CON-{self._next_num:06d}"

    def record(
        self,
        approval_id: str,
        decision_ref: str,
        account_id: str,
        wave: int,
        exception_pct: float,
        reason: str,
        expiry_date: str,
        outcome: str = "granted",
        *,
        recorded_at: str | None = None,
        increase_pct_offered: float | None = None,
    ) -> ConcessionEntry:
        """Record an executed exception with required approval_id, size > 0, and expiry_date."""
        if not isinstance(approval_id, str) or not approval_id.strip():
            raise ValueError("approval_id is required to record an exception")
        if isinstance(exception_pct, bool) or not isinstance(exception_pct, (int, float)):
            raise ValueError("exception_pct must be a number")
        if exception_pct <= 0:
            raise ValueError("exception_pct must be greater than 0")
        if not isinstance(expiry_date, str) or not expiry_date.strip():
            raise ValueError("expiry_date is required for every exception (sunset by default)")
        exp = expiry_date.strip()
        date.fromisoformat(exp)
        if not isinstance(outcome, str) or outcome not in UPDATE_OUTCOMES:
            raise ValueError(f"outcome must be one of {UPDATE_OUTCOMES}, not {outcome!r}")

        size = float(exception_pct)
        offered = (
            float(increase_pct_offered)
            if increase_pct_offered is not None
            else round(max(0.0, config.ANNOUNCED_INCREASE_PCT - size), 4)
        )
        entry = ConcessionEntry(
            concession_id=self.next_id(),
            decision_ref=decision_ref,
            account_id=account_id,
            wave=wave,
            kind="exception",
            size_pct=size,
            trade_offer="none",
            increase_pct_offered=offered,
            reason=reason,
            granted_at=recorded_at or _now(),
            expiry_date=exp,
            approval_id=approval_id.strip(),
            outcome=outcome,
        )
        self._entries[entry.concession_id] = entry
        self._next_num += 1
        if self.path is not None:
            self.save()
        return entry

    def add(self, entry: ConcessionEntry) -> ConcessionEntry:
        if entry.concession_id in self._entries:
            raise LedgerError(f"{entry.concession_id} is already in the ledger")
        if entry.kind not in get_args(ConcessionKind):
            raise LedgerError(f"kind must be one of {get_args(ConcessionKind)}")
        if not entry.expiry_date:
            raise LedgerError("every concession needs an expiry_date")
        date.fromisoformat(entry.expiry_date)
        self._entries[entry.concession_id] = entry
        num = _parse_id_number(entry.concession_id)
        if num >= self._next_num:
            self._next_num = num + 1
        if self.path is not None:
            self.save()
        return entry

    def get(self, concession_id: str) -> ConcessionEntry:
        try:
            return self._entries[concession_id]
        except KeyError:
            raise LedgerError(f"no concession {concession_id!r}") from None

    def for_decision(self, decision_ref: str) -> ConcessionEntry | None:
        return next((e for e in self._entries.values() if e.decision_ref == decision_ref), None)

    def update_outcome(self, entry_id: str, outcome: str, *, note: str = "") -> ConcessionEntry:
        """Update an entry's outcome (e.g. 'accepted', 'lost', 'expired', 'renewed')."""
        if not isinstance(outcome, str) or outcome not in UPDATE_OUTCOMES:
            raise ValueError(f"outcome must be one of {UPDATE_OUTCOMES}, not {outcome!r}")
        e = self.get(entry_id)
        e.outcome = outcome
        e.outcome_at = _now()
        if note:
            e.note = note
        if self.path is not None:
            self.save()
        return e

    def record_outcome(self, concession_id: str, outcome: str, at: str, note: str = "") -> ConcessionEntry:
        if outcome not in OUTCOMES or outcome == "open":
            raise LedgerError(f"outcome must be one of {[o for o in OUTCOMES if o != 'open']}")
        e = self.get(concession_id)
        e.outcome = outcome
        e.outcome_at = at
        if note:
            e.note = note
        if self.path is not None:
            self.save()
        return e

    def list_all(self) -> list[ConcessionEntry]:
        return list(self._entries.values())

    def filter_by_account(self, account_id: str) -> list[ConcessionEntry]:
        return [e for e in self._entries.values() if e.account_id == account_id]

    def total_exception_pct(self) -> float:
        return round(sum(e.size_pct for e in self._entries.values()), 4)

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
             if e.outcome in ("open", "granted", "accepted") and s <= date.fromisoformat(e.expiry_date) <= t),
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

    def _load(self, path: Path) -> None:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(raw, list):
            items = raw
        else:
            items = raw.get("entries", raw.get("ledger", []))
        self._entries = {e.concession_id: e for e in (ConcessionEntry.from_dict(d) for d in items)}

    def save(self, path: str | Path | None = None) -> Path:
        """Persist ledger entries as JSON (atomic replace). Returns the path written."""
        target = Path(path) if path is not None else self.path
        if target is None:
            raise ValueError("no path: pass one here or to ConcessionLedger(path=...)")
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = {"entries": self.to_list()}
        fd, tmp = tempfile.mkstemp(dir=target.parent, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2)
            fh.write("\n")
        os.replace(tmp, target)
        return target

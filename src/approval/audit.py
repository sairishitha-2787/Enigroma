"""Audit log (task B2, owner: Samith).

An append-only list of AuditLogEntry (src/contracts.py): every proposed, requested,
approved, rejected or executed price change gets one entry. Entry ids increase:
LOG-000001, LOG-000002, ... Entries are never edited or removed.
"""

from __future__ import annotations

from typing import Any, Optional

from src.contracts import AuditLogEntry


class AuditLog:
    def __init__(self, entries: list[AuditLogEntry] | None = None) -> None:
        self._entries: list[AuditLogEntry] = list(entries or [])

    def __len__(self) -> int:
        return len(self._entries)

    def next_id(self) -> str:
        return f"LOG-{len(self._entries) + 1:06d}"

    def append(
        self,
        *,
        timestamp: str,
        actor: str,
        action: str,
        account_id: str,
        wave: int,
        decision_ref: str,
        increase_pct: float,
        exception_pct: float,
        approval_id: Optional[str] = None,
        note: str = "",
    ) -> AuditLogEntry:
        entry = AuditLogEntry(
            entry_id=self.next_id(),
            timestamp=timestamp,
            actor=actor,  # type: ignore[arg-type]
            action=action,  # type: ignore[arg-type]
            account_id=account_id,
            wave=wave,
            decision_ref=decision_ref,
            increase_pct=increase_pct,
            exception_pct=exception_pct,
            approval_id=approval_id,
            note=note,
        )
        self._entries.append(entry)
        return entry

    def entries(
        self,
        account_id: str | None = None,
        decision_ref: str | None = None,
        action: str | None = None,
    ) -> list[AuditLogEntry]:
        """All entries in order, optionally filtered."""
        return [
            e for e in self._entries
            if (account_id is None or e.account_id == account_id)
            and (decision_ref is None or e.decision_ref == decision_ref)
            and (action is None or e.action == action)
        ]

    def to_list(self) -> list[dict[str, Any]]:
        return [e.to_dict() for e in self._entries]

    @classmethod
    def from_list(cls, data: list[dict[str, Any]]) -> "AuditLog":
        return cls([AuditLogEntry.from_dict(d) for d in data])

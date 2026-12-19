"""Append-only JSONL audit log (task B2, owner: Samith).

Stores AuditLogEntry records (src/contracts.py), one JSON object per line in
data/audit_log.jsonl. Existing lines are never deleted, rewritten, or truncated.
Entry ids auto-increment: LOG-000001, LOG-000002, ...

Pass ``path=DEFAULT_AUDIT_LOG_PATH`` (or any file path) to load existing entries
on init and append each new entry directly to disk. Leaving ``path=None`` keeps
the log in memory (used by ``ApprovalService``, which persists inside its combined store).
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Optional, get_args

from src.contracts import AuditAction, AuditActor, AuditLogEntry

DEFAULT_AUDIT_LOG_PATH: Path = Path("data/audit_log.jsonl")

AUDIT_ACTORS: tuple[str, ...] = get_args(AuditActor)
AUDIT_ACTIONS: tuple[str, ...] = get_args(AuditAction)

_LOG_ID_RE = re.compile(r"^LOG-(\d+)$")


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _parse_id_number(entry_id: str) -> int:
    match = _LOG_ID_RE.fullmatch(entry_id)
    return int(match.group(1)) if match else 0


class AuditLog:
    def __init__(
        self,
        entries: list[AuditLogEntry] | None = None,
        *,
        path: str | Path | None = None,
    ) -> None:
        self.path = Path(path) if path is not None else None
        self._entries: list[AuditLogEntry] = list(entries or [])
        if self.path is not None and self.path.exists():
            self._entries = self._read_file(self.path)
        self._next_num: int = max(
            (_parse_id_number(e.entry_id) for e in self._entries),
            default=0,
        ) + 1

    def __len__(self) -> int:
        return len(self._entries)

    def next_id(self) -> str:
        return f"LOG-{self._next_num:06d}"

    def append(
        self,
        actor: str,
        action: str,
        account_id: str,
        wave: int,
        decision_ref: str,
        increase_pct: float,
        exception_pct: float,
        approval_id: Optional[str] = None,
        note: str = "",
        *,
        timestamp: str | None = None,
    ) -> AuditLogEntry:
        if actor not in AUDIT_ACTORS:
            raise ValueError(f"actor must be one of {AUDIT_ACTORS}, not {actor!r}")
        if action not in AUDIT_ACTIONS:
            raise ValueError(f"action must be one of {AUDIT_ACTIONS}, not {action!r}")
        if action == "executed" and exception_pct > 0:
            if not isinstance(approval_id, str) or not approval_id.strip():
                raise ValueError(
                    f"executed exception ({exception_pct}%) for {decision_ref} "
                    "requires a non-empty approval_id"
                )

        entry = AuditLogEntry(
            entry_id=self.next_id(),
            timestamp=timestamp or _now(),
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

        if self.path is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry.to_dict()) + "\n")

        self._entries.append(entry)
        self._next_num += 1
        return entry

    @staticmethod
    def _read_file(path: Path) -> list[AuditLogEntry]:
        if not path.exists():
            return []
        result: list[AuditLogEntry] = []
        with path.open("r", encoding="utf-8") as fh:
            for line in fh:
                text = line.strip()
                if text:
                    result.append(AuditLogEntry.from_dict(json.loads(text)))
        return result

    def read_all(self) -> list[AuditLogEntry]:
        """Return all audit entries in order (reading from disk when path is set)."""
        if self.path is not None:
            return self._read_file(self.path)
        return list(self._entries)

    def filter_by_account(self, account_id: str) -> list[AuditLogEntry]:
        """Return all audit entries for a given account_id in order."""
        return [e for e in self.read_all() if e.account_id == account_id]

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

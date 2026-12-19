"""Approval queue (task B1, owner: Samith).

Holds ApprovalRecord (src/contracts.py). A record starts "pending" and a manager moves
it to "approved" or "rejected" once. Exceptions above the approval limit (2.0 points by
default, src/simulator/config.py) wait here until a manager decides.
"""

from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

from src.contracts import ApprovalRecord, Decision, validate_decision
from src.simulator import config

DEFAULT_APPROVAL_LIMIT_PCT: float = config.APPROVAL_LIMIT_PTS
DEFAULT_QUEUE_PATH: Path = Path("data/approvals.json")


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


class ApprovalError(ValueError):
    """Raised when an approval step is not allowed (unknown id, already decided, ...)."""


class ApprovalQueue:
    """In-memory or JSON-backed approval queue holding ApprovalRecord entries.

    Pass ``path=DEFAULT_QUEUE_PATH`` (or any file path) to load on init and persist
    every change automatically. Leaving ``path=None`` keeps the queue in memory
    (used by ``ApprovalService``, which persists the queue inside its combined store).
    """

    def __init__(
        self,
        records: list[ApprovalRecord] | None = None,
        *,
        path: str | Path | None = None,
        approval_limit_pct: float = DEFAULT_APPROVAL_LIMIT_PCT,
        announced_increase_pct: float = config.ANNOUNCED_INCREASE_PCT,
    ) -> None:
        self.path = Path(path) if path is not None else None
        self.approval_limit_pct = approval_limit_pct
        self.announced_increase_pct = announced_increase_pct
        self._records: dict[str, ApprovalRecord] = {r.approval_id: r for r in records or []}
        if self.path is not None and self.path.exists():
            self._load(self.path)

    def __len__(self) -> int:
        return len(self._records)

    def __contains__(self, approval_id: str) -> bool:
        return approval_id in self._records

    @staticmethod
    def _decision_dict(decision: Decision | dict[str, Any]) -> dict[str, Any]:
        return decision.to_dict() if isinstance(decision, Decision) else dict(decision)

    def requires_approval(self, decision: Decision | dict[str, Any]) -> bool:
        """True when a decision exceeds approval_limit_pct or sets needs_approval=True."""
        d = self._decision_dict(decision)
        return bool(d.get("needs_approval", False) or d.get("exception_pct", 0.0) > self.approval_limit_pct)

    def new_id(self, decision_ref: str) -> str:
        """APR-W3-A017 for the first request on a decision, then APR-W3-A017-2, -3, ..."""
        base = f"APR-{decision_ref}"
        if base not in self._records:
            return base
        n = 2
        while f"{base}-{n}" in self._records:
            n += 1
        return f"{base}-{n}"

    def submit_proposal(
        self,
        decision: Decision | dict[str, Any],
        wave: int,
        comment: str = "",
        *,
        requested_at: str | None = None,
    ) -> ApprovalRecord:
        """Validate a Decision and enqueue it as a pending ApprovalRecord.

        Raises ValueError when validate_decision() reports any problem or account_id
        is missing. Uses approval_id=f"APR-W{wave}-{account_id}" (suffixed only on
        later requests for the same decision_ref) and decision_ref=f"W{wave}-{account_id}".
        """
        d = self._decision_dict(decision)
        problems = validate_decision(
            d,
            announced_increase_pct=self.announced_increase_pct,
            approval_limit_pts=self.approval_limit_pct,
        )
        if problems:
            raise ValueError(f"invalid decision for {d.get('account_id')}: {problems}")
        account_id = d["account_id"]
        if not isinstance(account_id, str) or not account_id.strip():
            raise ValueError("account_id must be a non-empty string")
        ref = f"W{wave}-{account_id}"
        return self.request(
            decision_ref=ref,
            account_id=account_id,
            wave=wave,
            decision=d,
            requested_at=requested_at or _now(),
            comment=comment,
        )

    def request(
        self,
        *,
        decision_ref: str,
        account_id: str,
        wave: int,
        decision: dict[str, Any],
        requested_at: str,
        comment: str = "",
    ) -> ApprovalRecord:
        rec = ApprovalRecord(
            approval_id=self.new_id(decision_ref),
            decision_ref=decision_ref,
            account_id=account_id,
            wave=wave,
            decision=dict(decision),
            status="pending",
            requested_at=requested_at,
            comment=comment,
        )
        self._records[rec.approval_id] = rec
        if self.path is not None:
            self.save()
        return rec

    def get(self, approval_id: str) -> ApprovalRecord:
        try:
            return self._records[approval_id]
        except KeyError:
            raise ApprovalError(f"no approval record {approval_id!r}") from None

    def get_by_decision_ref(self, decision_ref: str) -> ApprovalRecord | None:
        """Return the most recent ApprovalRecord matching decision_ref, or None."""
        for rec in reversed(list(self._records.values())):
            if rec.decision_ref == decision_ref:
                return rec
        return None

    def _decide(
        self,
        approval_id: str,
        status: str,
        approver: str,
        decided_at: str | None,
        comment: str,
    ) -> ApprovalRecord:
        rec = self.get(approval_id)
        if rec.status != "pending":
            raise ApprovalError(f"{approval_id} is already {rec.status}")
        if not isinstance(approver, str) or not approver.strip():
            raise ApprovalError("an approver name is required")
        rec.status = status  # type: ignore[assignment]
        rec.approver = approver.strip()
        rec.decided_at = decided_at or _now()
        if comment:
            rec.comment = comment
        if self.path is not None:
            self.save()
        return rec

    def approve(
        self,
        approval_id: str,
        approver: str,
        comment: str = "",
        *,
        decided_at: str | None = None,
    ) -> ApprovalRecord:
        return self._decide(approval_id, "approved", approver, decided_at, comment)

    def reject(
        self,
        approval_id: str,
        approver: str,
        comment: str = "",
        *,
        decided_at: str | None = None,
    ) -> ApprovalRecord:
        return self._decide(approval_id, "rejected", approver, decided_at, comment)

    def records(self, status: str | None = None, wave: int | None = None) -> list[ApprovalRecord]:
        return [
            r for r in self._records.values()
            if (status is None or r.status == status) and (wave is None or r.wave == wave)
        ]

    def list_pending(self, wave: int | None = None) -> list[ApprovalRecord]:
        return self.records(status="pending", wave=wave)

    def list_all(self) -> list[ApprovalRecord]:
        return list(self._records.values())

    def pending(self) -> list[ApprovalRecord]:
        return self.records(status="pending")

    def approved_for(self, decision_ref: str) -> ApprovalRecord | None:
        """The approved record for a decision, if there is one."""
        for r in self._records.values():
            if r.decision_ref == decision_ref and r.status == "approved":
                return r
        return None

    def to_list(self) -> list[dict[str, Any]]:
        return [r.to_dict() for r in self._records.values()]

    @classmethod
    def from_list(cls, data: list[dict[str, Any]]) -> "ApprovalQueue":
        return cls([ApprovalRecord.from_dict(d) for d in data])

    def _load(self, path: Path) -> None:
        raw = json.loads(path.read_text(encoding="utf-8"))
        items = raw if isinstance(raw, list) else raw.get("approvals", [])
        self._records = {r.approval_id: r for r in (ApprovalRecord.from_dict(d) for d in items)}

    def save(self, path: str | Path | None = None) -> Path:
        """Persist queue records as JSON (atomic replace). Returns the path written."""
        target = Path(path) if path is not None else self.path
        if target is None:
            raise ValueError("no path: pass one here or to ApprovalQueue(path=...)")
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = {"approvals": self.to_list()}
        fd, tmp = tempfile.mkstemp(dir=target.parent, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2)
            fh.write("\n")
        os.replace(tmp, target)
        return target

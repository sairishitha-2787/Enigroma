"""Approval queue (task B1, owner: Samith).

Holds ApprovalRecord (src/contracts.py). A record starts "pending" and a manager moves
it to "approved" or "rejected" once. Exceptions above the approval limit (2.0 points by
default, src/simulator/config.py) wait here until a manager decides.
"""

from __future__ import annotations

from typing import Any

from src.contracts import ApprovalRecord


class ApprovalError(ValueError):
    """Raised when an approval step is not allowed (unknown id, already decided, ...)."""


class ApprovalQueue:
    def __init__(self, records: list[ApprovalRecord] | None = None) -> None:
        self._records: dict[str, ApprovalRecord] = {r.approval_id: r for r in records or []}

    def __len__(self) -> int:
        return len(self._records)

    def __contains__(self, approval_id: str) -> bool:
        return approval_id in self._records

    def new_id(self, decision_ref: str) -> str:
        """APR-W3-A017 for the first request on a decision, then APR-W3-A017-2, -3, ..."""
        base = f"APR-{decision_ref}"
        if base not in self._records:
            return base
        n = 2
        while f"{base}-{n}" in self._records:
            n += 1
        return f"{base}-{n}"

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
        return rec

    def get(self, approval_id: str) -> ApprovalRecord:
        try:
            return self._records[approval_id]
        except KeyError:
            raise ApprovalError(f"no approval record {approval_id!r}") from None

    def _decide(self, approval_id: str, status: str, approver: str, decided_at: str, comment: str) -> ApprovalRecord:
        rec = self.get(approval_id)
        if rec.status != "pending":
            raise ApprovalError(f"{approval_id} is already {rec.status}")
        if not approver.strip():
            raise ApprovalError("an approver name is required")
        rec.status = status  # type: ignore[assignment]
        rec.approver = approver
        rec.decided_at = decided_at
        if comment:
            rec.comment = comment
        return rec

    def approve(self, approval_id: str, approver: str, decided_at: str, comment: str = "") -> ApprovalRecord:
        return self._decide(approval_id, "approved", approver, decided_at, comment)

    def reject(self, approval_id: str, approver: str, decided_at: str, comment: str = "") -> ApprovalRecord:
        return self._decide(approval_id, "rejected", approver, decided_at, comment)

    def records(self, status: str | None = None, wave: int | None = None) -> list[ApprovalRecord]:
        return [
            r for r in self._records.values()
            if (status is None or r.status == status) and (wave is None or r.wave == wave)
        ]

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

"""Data access for the interface (task F1, owner: Snehitha).

Plain functions that read data/mock/ (or any folder with the same file names) and shape
rows for the screens. No Streamlit here, so the tests run without it installed.

The planted behavior never reaches the UI: load_accounts() refuses a file that has it.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent.parent
MOCK_DIR = ROOT / "data" / "mock"
HIDDEN_FIELD = "planted_behavior"


def load_file(name: str, data_dir: Path | str = MOCK_DIR) -> dict[str, Any]:
    return json.loads((Path(data_dir) / name).read_text())


def load_accounts(data_dir: Path | str = MOCK_DIR) -> list[dict[str, Any]]:
    accounts = load_file("accounts.json", data_dir)["accounts"]
    if any(HIDDEN_FIELD in a for a in accounts):
        raise ValueError("accounts file includes the hidden planted behavior; use Account.public_dict()")
    return accounts


def load_events(data_dir: Path | str = MOCK_DIR) -> list[dict[str, Any]]:
    return load_file("events.json", data_dir)["events"]


def load_decisions(data_dir: Path | str = MOCK_DIR) -> tuple[list[dict[str, Any]], bool]:
    """Wave 3 proposals and whether they are mock placeholders."""
    payload = load_file("decisions.json", data_dir)
    return payload["decisions"], bool(payload.get("mock"))


def load_approvals(data_dir: Path | str = MOCK_DIR) -> list[dict[str, Any]]:
    return load_file("approvals.json", data_dir)["approvals"]


def load_audit_log(data_dir: Path | str = MOCK_DIR) -> list[dict[str, Any]]:
    return load_file("audit_log.json", data_dir)["entries"]


def load_metrics(data_dir: Path | str = MOCK_DIR) -> dict[str, Any]:
    return load_file("metrics.json", data_dir)


def account_rows(
    accounts: list[dict[str, Any]],
    events: list[dict[str, Any]] | None = None,
    decisions: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """One row per account for the account list."""
    events = events or []
    proposals = {d["account_id"]: d for d in decisions or []}
    rows = []
    for a in accounts:
        mine = [e for e in events if e["account_id"] == a["account_id"]]
        lost = any(e["event_type"] == "account_lost" for e in mine)
        p = proposals.get(a["account_id"])
        rows.append({
            "Account": a["account_id"],
            "Segment": a["segment"],
            "Annual spend (USD)": a["annual_spend"],
            "Discount %": a["starting_discount_pct"],
            "Tenure (yrs)": a["tenure_years"],
            "Contract end": a["contract_end_date"],
            "Tickets (12m)": a["support_tickets_12m"],
            "Pushbacks (W1-2)": sum(e["event_type"] == "pushback" for e in mine),
            "Exceptions (W1-2)": sum(e["event_type"] == "exception_granted" for e in mine),
            "Status": "Lost" if lost else "Active",
            "Wave 3 proposal": p["action"] if p else "",
        })
    return rows


def filter_rows(rows: list[dict[str, Any]], segments: list[str] | None = None, search: str = "") -> list[dict[str, Any]]:
    """Keep rows in the chosen segments whose account id contains the search text."""
    s = search.strip().upper()
    return [
        r for r in rows
        if (not segments or r["Segment"] in segments) and (not s or s in r["Account"].upper())
    ]


def account_history(account_id: str, events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The account's events in order, with the text memory stores."""
    mine = [e for e in events if e["account_id"] == account_id]
    return sorted(mine, key=lambda e: (e["wave"], e["event_id"]))


def portfolio_summary(accounts: list[dict[str, Any]]) -> dict[str, Any]:
    by_segment: dict[str, int] = {}
    for a in accounts:
        by_segment[a["segment"]] = by_segment.get(a["segment"], 0) + 1
    return {
        "accounts": len(accounts),
        "total_spend": round(sum(a["annual_spend"] for a in accounts), 2),
        "by_segment": by_segment,
    }

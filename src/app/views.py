"""Logic behind the memory panel, proposal view and wave chart (tasks F2 to F4, owner: Snehitha).

Plain functions with no Streamlit import, so the tests run without it installed. The
screens in streamlit_app.py only lay out what these functions return.

- F4 wave chart: the baseline line comes from the real simulator and metrics (src/simulator,
  src/metrics). The memory agent line comes only from the evaluation results file that E2
  writes (RESULTS_FILE). Until that file exists the chart shows the baseline alone and says the
  memory agent results are pending. A file marked "mock" is refused, so the MOCK placeholder in
  data/mock/metrics.json is never plotted as a result.
- F2 memory panel: recalled memories and the account profile through the memory wrapper
  (src/memory). With no Hindsight credentials the wrapper uses its local fallback, which starts
  empty in each process, so ensure_memory() retains waves 1 and 2 into it first. Wave 3 is never
  retained here.
- F3 proposal view: shapes a Decision for display and runs approve or reject through
  ApprovalService (queue, audit log and ledger in src/approval).

All data is synthetic.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.approval.queue import ApprovalError
from src.approval.service import ApprovalService, decision_ref
from src.contracts import RunMetrics, validate_decision
from src.simulator import config

ROOT = Path(__file__).resolve().parent.parent.parent

# Where E2 saves the evaluation (open: E2 can move it; change this constant to match).
# Expected shape: {"memory_agent": <RunMetrics.to_dict()>, "baseline": <optional RunMetrics.to_dict()>}
# or one RunMetrics dict whose policy names the memory agent.
RESULTS_FILE = ROOT / "data" / "eval_wave3.json"
MEMORY_AGENT = "memory_agent"
PENDING_LABEL = "Memory agent results pending evaluation"

# Validated categorical slots 1 and 2 (blue, orange), light mode.
SERIES_COLORS = {"Baseline": "#257de0", "Memory agent": "#f47230"}


# -- F4: wave chart ---------------------------------------------------------------


def baseline_run_metrics(seed: int = config.DEFAULT_SEED) -> RunMetrics:
    """Baseline realization by wave from the simulator itself (not from mock files)."""
    from src.metrics.measures import run_metrics
    from src.simulator.waves import run_simulation

    return run_metrics(run_simulation(seed=seed))


def _is_mock(payload: Any) -> bool:
    if isinstance(payload, dict):
        if payload.get("mock") is True:
            return True
        return any(_is_mock(v) for v in payload.values())
    if isinstance(payload, list):
        return any(_is_mock(v) for v in payload)
    return False


def load_memory_agent_results(path: Path | str = RESULTS_FILE) -> tuple[RunMetrics | None, str]:
    """The memory agent's RunMetrics from the evaluation file, and a status note.

    Returns (None, reason) when the file is missing, marked mock, or has no memory agent run.
    """
    p = Path(path)
    if not p.exists():
        return None, f"{PENDING_LABEL}: no results file yet ({_rel(p)})."
    try:
        payload = json.loads(p.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        return None, f"{PENDING_LABEL}: could not read {_rel(p)} ({exc})."
    if _is_mock(payload):
        return None, f"{PENDING_LABEL}: {_rel(p)} is marked mock, so it is not plotted."
    run = payload.get(MEMORY_AGENT) if isinstance(payload, dict) else None
    if run is None and isinstance(payload, dict) and MEMORY_AGENT in str(payload.get("policy", "")):
        run = payload
    if not isinstance(run, dict) or not run.get("waves"):
        return None, f"{PENDING_LABEL}: {_rel(p)} has no memory agent run."
    try:
        metrics = RunMetrics.from_dict(run)
    except (KeyError, TypeError) as exc:
        return None, f"{PENDING_LABEL}: {_rel(p)} is not in the RunMetrics shape ({exc})."
    if not any(MEMORY_AGENT in w.policy for w in metrics.waves):
        return None, f"{PENDING_LABEL}: no wave in {_rel(p)} ran the memory agent."
    return metrics, f"Memory agent: seed {metrics.seed}, from {_rel(p)}."


def _rel(p: Path) -> str:
    try:
        return str(p.resolve().relative_to(ROOT))
    except ValueError:
        return str(p)


def wave_chart_data(baseline: RunMetrics, memory: RunMetrics | None = None) -> dict[str, list[Any]]:
    """Columns for the line chart: Wave, Baseline (%) and, once results exist, Memory agent (%).

    The memory agent run uses the baseline in waves 1 and 2 and the agent in wave 3, so its line
    is plotted exactly as the evaluation file reports each wave.
    """
    waves = sorted({w.wave for w in baseline.waves} | ({w.wave for w in memory.waves} if memory else set()))
    by_wave = {w.wave: w for w in baseline.waves}
    data: dict[str, list[Any]] = {
        "Wave": waves,
        "Baseline": [_pct(by_wave[w].realization_rate) if w in by_wave else None for w in waves],
    }
    if memory is not None:
        mem = {w.wave: w for w in memory.waves}
        data["Memory agent"] = [_pct(mem[w].realization_rate) if w in mem else None for w in waves]
    return data


def _pct(rate: float) -> float:
    return round(rate * 100, 1)


def wave_table_rows(baseline: RunMetrics, memory: RunMetrics | None = None) -> list[dict[str, Any]]:
    """Table view under the chart: one row per run and wave."""
    rows = []
    runs = [("Baseline", baseline)] + ([("Memory agent run", memory)] if memory else [])
    for label, run in runs:
        for w in sorted(run.waves, key=lambda x: x.wave):
            rows.append({
                "Run": label,
                "Wave": w.wave,
                "Policy this wave": w.policy,
                "Accounts": w.accounts,
                "Realization %": _pct(w.realization_rate),
                "Exception rate %": _pct(w.exception_rate),
                "Avg exception (pts)": w.avg_exception_pct,
                "Accounts lost": w.accounts_lost,
                "Revenue retained %": _pct(w.revenue_retained_pct),
            })
    return rows


# -- F2: memory panel -------------------------------------------------------------


def ensure_memory(seed: int = config.DEFAULT_SEED) -> dict[str, Any]:
    """Make sure memory holds waves 1 and 2 before the panel recalls from it.

    Local fallback: it starts empty in every process, so retain the simulator's wave 1 and 2
    events when it holds none of them. Hindsight: retain nothing here; scripts/retain_waves.py fills the bank.
    Returns memory_status() after the check.
    """
    from src.memory import memory_status, recall_account, retain_events
    from src.simulator.waves import run_simulation

    status = memory_status()
    if "local" not in str(status.get("backend", "")).lower():
        return status
    events = run_simulation(seed=seed).memory_events(waves=(1, 2))
    if events and not recall_account(events[0].account_id, limit=1):
        retain_events(events)  # the local store keys events by event_id, so this never duplicates
        status = memory_status()
    return status


def memory_panel(account_id: str, limit: int = 20) -> dict[str, Any]:
    """Recalled memories and the account profile for one account, via the memory wrapper."""
    from src.memory import account_profile, memory_status, recall_account

    status = memory_status()
    try:
        memories = recall_account(account_id, limit=limit)
        profile = account_profile(account_id)
        error = ""
    except Exception as exc:  # the panel shows the problem instead of crashing the app
        memories, profile, error = [], "", f"{type(exc).__name__}: {exc}"
    return {
        "account_id": account_id,
        "backend": status.get("backend", ""),
        "bank_id": status.get("bank_id", ""),
        "memories": memories,
        "profile": profile,
        "error": error,
    }


# -- F3: proposal view and approve button -----------------------------------------


def load_saved_proposals(path: Path | str = RESULTS_FILE) -> tuple[list[dict[str, Any]] | None, str]:
    """The memory agent's wave 3 decisions from the evaluation file, and a note on their source.

    Returns (None, reason) when the file is missing, unreadable, marked mock, has no decisions
    or has an invalid one, so the app keeps showing its labelled MOCK proposals.
    """
    p = Path(path)
    if not p.exists():
        return None, f"no results file yet ({_rel(p)})"
    try:
        payload = json.loads(p.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        return None, f"could not read {_rel(p)} ({exc})"
    if not isinstance(payload, dict) or _is_mock(payload):
        return None, f"{_rel(p)} is marked mock or is not a results file"
    decisions = payload.get("memory_agent_decisions")
    if not isinstance(decisions, list) or not decisions:
        return None, f"{_rel(p)} holds no memory agent decisions"
    announced = payload.get("announced_increase_pct", config.ANNOUNCED_INCREASE_PCT)
    for d in decisions:
        if not isinstance(d, dict) or validate_decision(d, announced):
            return None, f"{_rel(p)} has an invalid decision"
    backend = payload.get("memory_backend") or "not recorded"
    return decisions, f"Saved result from the wave 3 evaluation (memory: {backend}), not a live run."


def proposal_view(decision: dict[str, Any], status: str = "", mock: bool = False) -> dict[str, Any]:
    """Display fields for one Decision."""
    action = decision["action"]
    if action == "hold":
        summary = f"Hold the full {decision['increase_pct_offered']:.1f}% increase"
    elif action == "exception":
        summary = (f"Exception of {decision['exception_pct']:.1f} points: "
                   f"{decision['increase_pct_offered']:.1f}% instead of the announced "
                   f"{decision['increase_pct_offered'] + decision['exception_pct']:.1f}%")
    else:
        summary = f"Trade: {decision['trade_offer']} at {decision['increase_pct_offered']:.1f}%"
        if decision["exception_pct"] > 0:
            summary += f" with {decision['exception_pct']:.1f} points off"
    return {
        "account_id": decision["account_id"],
        "label": ("MOCK " if mock else "") + action,
        "summary": summary,
        "expiry": decision.get("expiry_date") or "none",
        "trade_offer": decision["trade_offer"],
        "rationale": decision.get("rationale", ""),
        "recalled_memories": list(decision.get("recalled_memories") or []),
        "draft_message": decision.get("draft_message", ""),
        "needs_approval": bool(decision["needs_approval"]),
        "status": status,
    }


def build_approval_service(decisions: list[dict[str, Any]], wave: int = 3,
                           actor: str = MEMORY_AGENT, path: Path | str | None = None,
                           mock: bool = False) -> ApprovalService:
    """An ApprovalService with every decision proposed. path=None keeps it in memory.

    Holds and small exceptions are executed at once; exceptions above the limit wait for
    the approve button. Every proposal gets a "proposed" audit entry. With mock=True the
    audit notes say the decision is a MOCK placeholder, not agent output.
    """
    svc = ApprovalService(path)
    for d in decisions:
        ref = decision_ref(wave, d["account_id"])
        if ref not in svc.proposals:
            svc.propose(d, wave=wave, actor=actor, reason="MOCK decision, not agent output" if mock else "")
    return svc


def proposal_status(svc: ApprovalService, account_id: str, wave: int = 3) -> str:
    ref = decision_ref(wave, account_id)
    return svc.status(ref) if ref in svc.proposals else ""


def pending_approval_id(svc: ApprovalService, account_id: str, wave: int = 3) -> str | None:
    ref = decision_ref(wave, account_id)
    for rec in svc.queue.pending():
        if rec.decision_ref == ref:
            return rec.approval_id
    return None


def approve_proposal(svc: ApprovalService, account_id: str, approver: str,
                     comment: str = "", wave: int = 3) -> str:
    """Approve the account's pending exception (it is then executed). Returns the new status."""
    if not approver.strip():
        raise ApprovalError("enter the approver's name first")
    approval_id = pending_approval_id(svc, account_id, wave)
    if approval_id is None:
        raise ApprovalError(f"{decision_ref(wave, account_id)} has nothing waiting for approval")
    svc.approve(approval_id, approver.strip(), comment)
    return proposal_status(svc, account_id, wave)


def reject_proposal(svc: ApprovalService, account_id: str, approver: str,
                    comment: str = "", wave: int = 3) -> str:
    if not approver.strip():
        raise ApprovalError("enter the approver's name first")
    approval_id = pending_approval_id(svc, account_id, wave)
    if approval_id is None:
        raise ApprovalError(f"{decision_ref(wave, account_id)} has nothing waiting for approval")
    svc.reject(approval_id, approver.strip(), comment)
    return proposal_status(svc, account_id, wave)


def audit_rows(svc: ApprovalService, account_id: str | None = None) -> list[dict[str, Any]]:
    """Audit log entries as table rows, optionally for one account."""
    rows = []
    for e in svc.audit.to_list():
        if account_id and e["account_id"] != account_id:
            continue
        rows.append({
            "Entry": e["entry_id"],
            "Time": e["timestamp"],
            "Actor": e["actor"],
            "Action": e["action"],
            "Account": e["account_id"],
            "Increase %": e["increase_pct"],
            "Exception (pts)": e["exception_pct"],
            "Approval": e["approval_id"] or "",
            "Note": e["note"],
        })
    return rows


def queue_rows(svc: ApprovalService) -> list[dict[str, Any]]:
    return [{
        "Approval": r["approval_id"],
        "Account": r["account_id"],
        "Exception (pts)": r["decision"]["exception_pct"],
        "Status": r["status"],
        "Approver": r["approver"] or "",
        "Comment": r["comment"],
    } for r in svc.queue.to_list()]

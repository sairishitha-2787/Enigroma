"""End-to-end integration runner (task I1, owner: Samith).

Wires simulator (S1-S4), memory (M2), agent (A1-A4), approval/audit/ledger/feedback
(B1-B4), and metrics (S4) into one CLI entry point.

    python scripts/run_integration.py --use-local-memory
    python scripts/run_integration.py --seed 1896 --policy memory_agent --wave 3 --use-local-memory
    python scripts/run_integration.py --use-local-memory --auto-approve-for-demo

By default, --auto-approve-for-demo is False so any exception above the approval
limit stops in "pending" state awaiting human approval in the UI.
All data is synthetic. Never writes to data/mock/.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.agent.loop import (  # noqa: E402
    ENV_LLM_API_KEY,
    ENV_LLM_BASE_URL,
    ENV_LLM_MODEL,
    _load_dotenv,
    make_memory_agent_policy,
)
from src.approval import (  # noqa: E402
    ApprovalQueue,
    AuditLog,
    ConcessionLedger,
    record_feedback,
)
from src.contracts import (  # noqa: E402
    Account,
    AccountOutcome,
    ApprovalRecord,
    Decision,
    Event,
    RunMetrics,
    validate_decision,
)
from src.memory import hindsight_memory  # noqa: E402
from src.metrics.measures import wave_metrics, wave_result_metrics  # noqa: E402
from src.simulator import config, generate_accounts, run_simulation  # noqa: E402
from src.simulator.behaviors import pushes_back, pushback_reason, respond  # noqa: E402
from src.simulator.waves import (  # noqa: E402
    WaveResult,
    _account_rng,
    _add_months,
    make_baseline_policy,
)

DEFAULT_OUTPUT_DIR = ROOT / "data" / "integration_run"
MOCK_DIR = ROOT / "data" / "mock"

DecideFn = Callable[[dict[str, Any], Event, list[str], int, float], Decision]


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _llm_configured() -> bool:
    _load_dotenv()
    return all(
        os.environ.get(name, "").strip()
        for name in (ENV_LLM_BASE_URL, ENV_LLM_API_KEY, ENV_LLM_MODEL)
    )


def _resolve_decider(
    policy_name: str,
    seed: int,
    decide_fn: DecideFn | None,
) -> tuple[DecideFn, str]:
    """Return (decider_callable, description_of_source)."""
    if policy_name == "baseline":
        baseline = make_baseline_policy(seed)

        def _baseline_decide(
            account_public: dict[str, Any],
            pushback: Event,
            memories: list[str],
            wave: int,
            announced: float,
        ) -> Decision:
            return baseline(account_public, pushback, wave, announced)

        return _baseline_decide, "baseline_policy"

    if decide_fn is not None:
        return decide_fn, "custom decide_fn"

    if _llm_configured():
        agent_policy = make_memory_agent_policy()

        def _agent_decide(
            account_public: dict[str, Any],
            pushback: Event,
            memories: list[str],
            wave: int,
            announced: float,
        ) -> Decision:
            return agent_policy(account_public, pushback, wave, announced)

        return _agent_decide, "memory_agent (LLM)"

    # Offline fallback when no LLM credentials are present in .env.
    fallback = make_baseline_policy(seed)

    def _fallback_decide(
        account_public: dict[str, Any],
        pushback: Event,
        memories: list[str],
        wave: int,
        announced: float,
    ) -> Decision:
        dec = fallback(account_public, pushback, wave, announced)
        return Decision(
            account_id=dec.account_id,
            action=dec.action,
            increase_pct_offered=dec.increase_pct_offered,
            exception_pct=dec.exception_pct,
            expiry_date=dec.expiry_date,
            trade_offer=dec.trade_offer,
            rationale=(
                f"Fallback baseline (LLM env vars not set); "
                f"recalled {len(memories)} memory item(s)."
            ),
            recalled_memories=list(memories),
            draft_message=dec.draft_message,
            needs_approval=dec.needs_approval,
        )

    return _fallback_decide, "baseline fallback (LLM env vars not configured)"


def _run_integration_inner(
    *,
    seed: int,
    policy_name: str,
    wave: int,
    auto_approve_for_demo: bool,
    use_local_memory: bool,
    output_dir: Path,
    decide_fn: DecideFn | None,
    announced: float,
) -> dict[str, Any]:
    if output_dir.resolve() == MOCK_DIR.resolve():
        raise ValueError("refusing to write integration outputs into data/mock/")
    if policy_name not in ("baseline", "memory_agent"):
        raise ValueError(f"policy must be 'baseline' or 'memory_agent', not {policy_name!r}")
    if wave < 1:
        raise ValueError("wave must be >= 1")

    output_dir.mkdir(parents=True, exist_ok=True)
    queue_path = output_dir / "approvals.json"
    log_path = output_dir / "audit_log.jsonl"
    ledger_path = output_dir / "concession_ledger.json"
    metrics_path = output_dir / "metrics.json"

    # Start fresh in output_dir for reproducible single-run artifacts.
    for artifact in (queue_path, log_path, ledger_path, metrics_path):
        if artifact.exists():
            artifact.unlink()

    if use_local_memory:
        hindsight_memory._local_backend.clear_bank()

    queue = ApprovalQueue(path=queue_path, announced_increase_pct=announced)
    audit_log = AuditLog(path=log_path)
    ledger = ConcessionLedger(path=ledger_path)

    decider, decider_source = _resolve_decider(policy_name, seed, decide_fn)
    print(f"Policy: {policy_name} (decider: {decider_source})")
    if use_local_memory:
        print("Memory backend: local fallback, not Hindsight")
    else:
        status = hindsight_memory.memory_status()
        print(f"Memory backend: {status['backend']} (bank: {status['bank_id'] or 'unset'})")

    # 1. History waves (waves 1..wave-1) retained into memory.
    history_waves: list[WaveResult] = []
    history_events_retained = 0
    if wave > 1:
        history_run = run_simulation(
            seed=seed,
            waves=tuple(range(1, wave)),
            announced=announced,
        )
        history_waves = history_run.waves
        for ev in history_run.events:
            hindsight_memory.retain_event(ev)
            history_events_retained += 1
        lost = {o.account_id for w in history_waves for o in w.outcomes if not o.stayed}
        remaining: list[Account] = [a for a in history_run.accounts if a.account_id not in lost]
    else:
        remaining = generate_accounts(seed)

    # 2. Target wave with memory recall, approval gating, audit logging, and feedback.
    day = config.WAVE_DATES.get(wave, _add_months(config.WAVE_DATES[1], 12 * (wave - 1)))
    outcomes: list[AccountOutcome] = []
    proposals_queued = 0
    proposals_pending = 0
    decisions_executed = 0
    retained_feedback_count = 0

    for acc in remaining:
        rng = _account_rng(seed, wave, acc.account_id)
        public_acc = acc.public_dict()
        assert "planted_behavior" not in public_acc

        if not pushes_back(acc):
            resp = respond(acc, None, announced, rng)
            ev = Event(
                event_id=f"W{wave}-{acc.account_id}-01",
                wave=wave,
                date=day,
                account_id=acc.account_id,
                event_type="increase_accepted",
                announced_increase_pct=announced,
                policy=policy_name,
                final_increase_pct=resp.final_increase_pct,
                days_to_respond=resp.days_to_respond,
            )
            hindsight_memory.retain_event(ev)
            outcomes.append(
                AccountOutcome(
                    wave=wave,
                    account_id=acc.account_id,
                    policy=policy_name,
                    annual_spend=acc.annual_spend,
                    announced_increase_pct=announced,
                    pushed_back=False,
                    action=None,
                    exception_pct=0.0,
                    trade_offer="none",
                    stayed=resp.stayed,
                    final_increase_pct=resp.final_increase_pct if resp.stayed else 0.0,
                )
            )
            continue

        # Pushback event -> retain -> recall -> decide.
        pb = Event(
            event_id=f"W{wave}-{acc.account_id}-01",
            wave=wave,
            date=day,
            account_id=acc.account_id,
            event_type="pushback",
            announced_increase_pct=announced,
            policy=policy_name,
            reason=pushback_reason(acc, rng),  # type: ignore[arg-type]
        )
        hindsight_memory.retain_event(pb)
        memories = hindsight_memory.recall_account(acc.account_id, limit=10)

        decision = decider(public_acc, pb, memories, wave, announced)
        d_dict = decision.to_dict()
        problems = validate_decision(
            d_dict,
            announced_increase_pct=announced,
            approval_limit_pts=queue.approval_limit_pct,
        )
        if problems:
            raise ValueError(f"invalid decision for {acc.account_id}: {problems}")

        ref = f"W{wave}-{acc.account_id}"
        audit_actor = "baseline_policy" if policy_name == "baseline" else "memory_agent"
        audit_log.append(
            actor=audit_actor,
            action="proposed",
            account_id=acc.account_id,
            wave=wave,
            decision_ref=ref,
            increase_pct=decision.increase_pct_offered,
            exception_pct=decision.exception_pct,
            note=f"{decision.action}; {pb.reason}",
        )

        # Approval gating.
        rec: ApprovalRecord | None = None
        if queue.requires_approval(decision):
            rec = queue.submit_proposal(decision, wave=wave, comment=decision.rationale)
            proposals_queued += 1
            audit_log.append(
                actor="system",
                action="approval_requested",
                account_id=acc.account_id,
                wave=wave,
                decision_ref=ref,
                increase_pct=decision.increase_pct_offered,
                exception_pct=decision.exception_pct,
                approval_id=rec.approval_id,
                note=f"exception above {queue.approval_limit_pct:.1f} points",
            )
            if auto_approve_for_demo:
                rec = queue.approve(
                    rec.approval_id,
                    "Demo Auto-Approver",
                    "auto-approved via --auto-approve-for-demo",
                )
                audit_log.append(
                    actor="manager",
                    action="approved",
                    account_id=acc.account_id,
                    wave=wave,
                    decision_ref=ref,
                    increase_pct=decision.increase_pct_offered,
                    exception_pct=decision.exception_pct,
                    approval_id=rec.approval_id,
                    note="auto-approved for demo",
                )
            else:
                proposals_pending += 1
                continue
        elif decision.exception_pct > 0:
            # Small exception within approval limit gets a system approval record.
            rec = queue.submit_proposal(decision, wave=wave, comment="within approval limit")
            proposals_queued += 1
            audit_log.append(
                actor="system",
                action="approval_requested",
                account_id=acc.account_id,
                wave=wave,
                decision_ref=ref,
                increase_pct=decision.increase_pct_offered,
                exception_pct=decision.exception_pct,
                approval_id=rec.approval_id,
                note="within approval limit",
            )
            rec = queue.approve(
                rec.approval_id,
                "system (within approval limit)",
                "exception at or under approval limit",
            )
            audit_log.append(
                actor="system",
                action="approved",
                account_id=acc.account_id,
                wave=wave,
                decision_ref=ref,
                increase_pct=decision.increase_pct_offered,
                exception_pct=decision.exception_pct,
                approval_id=rec.approval_id,
                note=f"exception at or under {queue.approval_limit_pct:.1f} points",
            )
        else:
            # Hold or exception-free trade executes without requiring manager approval.
            rec = ApprovalRecord(
                approval_id=f"AUTO-{ref}",
                decision_ref=ref,
                account_id=acc.account_id,
                wave=wave,
                decision=d_dict,
                status="approved",
                requested_at=_now(),
                approver="system (no exception)",
                decided_at=_now(),
                comment="no exception requested",
            )

        # Execute decision -> customer response -> retain feedback -> audit -> ledger.
        resp = respond(acc, decision, announced, rng)
        retained_events = record_feedback(
            rec,
            date=day,
            retain_fn=hindsight_memory.retain_event,
            audit_log=audit_log,
            stayed=resp.stayed,
            final_increase_pct=resp.final_increase_pct if resp.stayed else None,
            days_to_respond=resp.days_to_respond,
            announced_increase_pct=announced,
            policy=policy_name,
        )
        retained_feedback_count += len(retained_events)
        decisions_executed += 1

        if decision.exception_pct > 0:
            ledger.record(
                approval_id=rec.approval_id,
                decision_ref=ref,
                account_id=acc.account_id,
                wave=wave,
                exception_pct=decision.exception_pct,
                reason=decision.rationale,
                expiry_date=decision.expiry_date or _add_months(day, 6),
                outcome="accepted" if resp.stayed else "lost",
            )

        outcomes.append(
            AccountOutcome(
                wave=wave,
                account_id=acc.account_id,
                policy=policy_name,
                annual_spend=acc.annual_spend,
                announced_increase_pct=announced,
                pushed_back=True,
                action=decision.action,
                exception_pct=decision.exception_pct,
                trade_offer=decision.trade_offer,
                stayed=resp.stayed,
                final_increase_pct=resp.final_increase_pct if resp.stayed else 0.0,
            )
        )

    # Always write all four artifact files so downstream readers find valid schemas.
    if not queue_path.exists():
        queue.save()
    if not ledger_path.exists():
        ledger.save()
    if not log_path.exists():
        log_path.write_text("", encoding="utf-8")

    # 3. Compute wave metrics and save RunMetrics JSON.
    all_wave_metrics = [wave_result_metrics(w) for w in history_waves]
    target_metrics = wave_metrics(outcomes, wave=wave, policy=policy_name)
    all_wave_metrics.append(target_metrics)
    run_metrics = RunMetrics(
        seed=seed,
        policy=policy_name,
        announced_increase_pct=announced,
        waves=all_wave_metrics,
    )
    metrics_path.write_text(json.dumps(run_metrics.to_dict(), indent=2) + "\n", encoding="utf-8")

    summary = {
        "seed": seed,
        "policy": policy_name,
        "decider_source": decider_source,
        "wave": wave,
        "auto_approve_for_demo": auto_approve_for_demo,
        "use_local_memory": use_local_memory,
        "output_dir": str(output_dir),
        "accounts_processed": len(remaining),
        "history_events_retained": history_events_retained,
        "proposals_queued": proposals_queued,
        "proposals_pending": proposals_pending,
        "decisions_executed": decisions_executed,
        "feedback_events_retained": retained_feedback_count,
        "audit_log_entries": len(audit_log.read_all()),
        "ledger_entries": len(ledger.list_all()),
        "realization_rate": target_metrics.realization_rate,
    }

    print("\nIntegration run summary (synthetic data only):")
    print(f"  Accounts processed:        {summary['accounts_processed']}")
    print(f"  History events retained:   {summary['history_events_retained']}")
    print(f"  Proposals queued:          {summary['proposals_queued']} ({summary['proposals_pending']} pending)")
    print(f"  Decisions executed:        {summary['decisions_executed']}")
    print(f"  Feedback events retained:  {summary['feedback_events_retained']}")
    print(f"  Audit log entries written: {summary['audit_log_entries']}")
    print(f"  Ledger entries written:    {summary['ledger_entries']}")
    print(f"  Wave {wave} realization rate:  {summary['realization_rate']:.1%}")
    print(f"  Output directory:          {output_dir}")
    return summary


def run_integration(
    seed: int = config.DEFAULT_SEED,
    policy_name: str = "memory_agent",
    wave: int = 3,
    auto_approve_for_demo: bool = False,
    use_local_memory: bool = False,
    output_dir: str | Path = DEFAULT_OUTPUT_DIR,
    decide_fn: DecideFn | None = None,
    announced: float = config.ANNOUNCED_INCREASE_PCT,
) -> dict[str, Any]:
    """Run the full end-to-end integration pipeline and write artifacts to output_dir."""
    prev_backend = os.environ.get(hindsight_memory.ENV_BACKEND)
    if use_local_memory:
        os.environ[hindsight_memory.ENV_BACKEND] = "local"
    try:
        return _run_integration_inner(
            seed=seed,
            policy_name=policy_name,
            wave=wave,
            auto_approve_for_demo=auto_approve_for_demo,
            use_local_memory=use_local_memory,
            output_dir=Path(output_dir),
            decide_fn=decide_fn,
            announced=announced,
        )
    finally:
        if use_local_memory:
            if prev_backend is None:
                os.environ.pop(hindsight_memory.ENV_BACKEND, None)
            else:
                os.environ[hindsight_memory.ENV_BACKEND] = prev_backend


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=config.DEFAULT_SEED)
    parser.add_argument("--policy", choices=("baseline", "memory_agent"), default="memory_agent")
    parser.add_argument("--wave", type=int, default=3)
    parser.add_argument(
        "--auto-approve-for-demo",
        action="store_true",
        help="Auto-approve exceptions ONLY for headless dry runs (default: False).",
    )
    parser.add_argument(
        "--use-local-memory",
        action="store_true",
        help="Force local in-memory fallback instead of Hindsight Cloud.",
    )
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()

    run_integration(
        seed=args.seed,
        policy_name=args.policy,
        wave=args.wave,
        auto_approve_for_demo=args.auto_approve_for_demo,
        use_local_memory=args.use_local_memory,
        output_dir=args.output_dir,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Wave 3 evaluation (tasks E1, E2, owner: Rishitha).

E1: run the baseline and the memory agent on the same wave 3 accounts with the same
announced increase. Both runs share waves 1 and 2 (the baseline), so the wave 3 accounts
and every account's customer randomness are identical. Before any wave 3 decision, only
waves 1 and 2 events are retained into memory; wave 3 events are never retained first.

E2: save the numbers to data/eval_wave3.json in the shape the wave chart (F4) reads:
    {"memory_agent": RunMetrics.to_dict(), "baseline": RunMetrics.to_dict(), ...}
plus wave 3 detail (result by planted behavior, exceptions above the approval limit),
which only the evaluation sees. The agent never sees planted_behavior.

The agent is passed in, not built here (A2 to A5 are Karthik's):
    python scripts/run_eval.py --agent src.agent.loop:make_agent
--agent names a Policy, policy(account_public, pushback, wave, announced) -> Decision,
or a function with no required arguments that returns one. If the agent calls a model,
its keys come from .env (see .env.example), never from this script.

Memory backend: whatever src.memory resolves (Hindsight with HINDSIGHT_* in .env and the
hindsight-client package, otherwise the local fallback). The backend label is saved in the
results file so nobody reports local fallback numbers as Hindsight ones.

This script reports what the run produces. It never fills in a decision: if the agent
raises or returns an invalid decision, the run stops and nothing is saved.
"""

from __future__ import annotations

import argparse
import importlib
import inspect
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.contracts import BEHAVIORS, Account, AccountOutcome, Decision, Event, validate_decision
from src.memory import hindsight_memory as memory
from src.metrics.measures import format_metrics, run_metrics
from src.simulator import config
from src.simulator.waves import Policy, SimulationRun, WaveResult, run_simulation, run_wave

RESULTS_FILE = ROOT / "data" / "eval_wave3.json"
PROGRESS_FILE = ROOT / "data" / ".eval_progress.jsonl"
MEMORY_AGENT = "memory_agent"
EVAL_WAVE = 3
MEMORY_WAVES = (1, 2)


class EvalError(RuntimeError):
    """The evaluation cannot produce honest numbers (bad agent, invalid decision, ...)."""


# -- loading the agent --------------------------------------------------------------


def load_agent(spec: str) -> Policy:
    """'module.path:attr' -> a Policy. attr is a Policy or a no-argument factory for one."""
    if ":" not in spec:
        raise EvalError(f"--agent must look like module.path:name, got {spec!r}")
    module_name, attr = spec.split(":", 1)
    if module_name.split(".")[-1] == "oracle" or "oracle" in attr.lower():
        raise EvalError("the oracle reads the hidden planted behavior; it is not the agent")
    if module_name == "src.simulator.waves":
        raise EvalError("that is the baseline, not the memory agent")
    try:
        module = importlib.import_module(module_name)
    except ImportError as exc:
        raise EvalError(f"could not import {module_name!r} ({exc}). Is the agent loop (A2) built?") from exc
    obj = getattr(module, attr, None)
    if obj is None or not callable(obj):
        raise EvalError(f"{module_name} has no callable {attr!r}")
    required = [
        p for p in inspect.signature(obj).parameters.values()
        if p.default is p.empty and p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD, p.KEYWORD_ONLY)
    ]
    if not required:
        obj = obj()
        if not callable(obj):
            raise EvalError(f"{spec} returned {type(obj).__name__}, not a policy")
    return obj


def checked(policy: Policy, announced: float, log: list[dict[str, Any]]) -> Policy:
    """Wrap the agent: every decision must be valid, and errors stop the run."""

    def wrapped(account: dict[str, Any], pushback: Event, wave: int, ann: float) -> Decision:
        if "planted_behavior" in account:  # run_wave passes public_dict(); keep it that way
            raise EvalError("the agent was handed planted_behavior")
        try:
            decision = policy(account, pushback, wave, ann)
        except EvalError:
            raise
        except Exception as exc:
            raise EvalError(f"agent failed on {account['account_id']}: {type(exc).__name__}: {exc}") from exc
        if not isinstance(decision, Decision):
            raise EvalError(f"agent returned {type(decision).__name__} for {account['account_id']}, not a Decision")
        problems = validate_decision(decision.to_dict(), announced)
        if decision.account_id != account["account_id"]:
            problems.append("decision is for a different account")
        if problems:
            raise EvalError(f"invalid decision for {account['account_id']}: {'; '.join(problems)}")
        log.append(decision.to_dict())
        return decision

    return wrapped


# -- progress saving (resume after a failure) -------------------------------------------


class Progress:
    """Scratch file of finished decisions: first line is the run settings, then one decision per line.

    Key: account id, wave, pushback event id. Reused decisions skip the model call.
    """

    def __init__(self, path: Path, settings: dict[str, Any]):
        self.path = path
        self.saved: dict[str, dict[str, Any]] = {}
        self.reused = 0
        self.computed = 0
        self.warning = ""
        if path.exists():
            lines = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
            old = lines[0].get("settings", {}) if lines else {}
            diff = [k for k in settings if k in old and old[k] != settings[k]]
            if diff:
                self.warning = (
                    "WARNING: saved decisions in the progress file were made with a different "
                    + ", ".join(f"{k} ({old[k]!r} vs now {settings[k]!r})" for k in diff)
                    + ". Use --fresh to start over."
                )
            for rec in lines[1:]:
                self.saved[rec["key"]] = rec["decision"]
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"settings": settings}) + "\n", encoding="utf-8")

    @staticmethod
    def key(account_id: str, wave: int, event_id: str) -> str:
        return f"{account_id}|{wave}|{event_id}"

    def get(self, key: str) -> dict[str, Any] | None:
        return self.saved.get(key)

    def put(self, key: str, decision: dict[str, Any]) -> None:
        self.saved[key] = decision
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"key": key, "decision": decision}) + "\n")


def resumable(policy: Policy, progress: Progress, total: int, every: int = 5) -> Policy:
    """Reuse saved decisions, save new ones, and print progress every `every` accounts."""
    start = time.monotonic()
    done = 0

    def wrapped(account: dict[str, Any], pushback: Event, wave: int, ann: float) -> Decision:
        nonlocal done
        key = Progress.key(account["account_id"], wave, pushback.event_id)
        saved = progress.get(key)
        if saved is not None:
            decision = Decision.from_dict(saved)
            progress.reused += 1
        else:
            decision = policy(account, pushback, wave, ann)
            if isinstance(decision, Decision):
                progress.put(key, decision.to_dict())
            progress.computed += 1
        done += 1
        if done % every == 0 or done == total:
            print(f"progress: {done}/{total} accounts, {(time.monotonic() - start) / 60:.1f} min elapsed",
                  file=sys.stderr, flush=True)
        return decision

    return wrapped


def _llm_model() -> str:
    try:
        from src.agent.loop import _load_dotenv
        _load_dotenv()
    except Exception:
        pass
    return os.environ.get("LLM_MODEL", "")


# -- memory -------------------------------------------------------------------------


def backend_label() -> str:
    return memory.memory_status()["backend"]


def prepare_memory(events: list[Event], retain: bool) -> int:
    """Retain waves 1-2 events. The local fallback is cleared first so seeds never mix."""
    bad = [e.event_id for e in events if e.wave not in MEMORY_WAVES]
    if bad:
        raise EvalError(f"refusing to retain events outside waves {MEMORY_WAVES}: {bad[:3]}")
    backend = memory._get_backend()
    if isinstance(backend, memory.LocalBackend):
        if not retain:
            raise EvalError("--skip-retain only makes sense with Hindsight; the local fallback starts empty")
        backend.clear_bank()
    elif not retain:
        return 0
    return memory.retain_events(events)


# -- detail the chart does not need ---------------------------------------------------


def _summary(outcomes: list[AccountOutcome]) -> dict[str, Any]:
    exc = [o.exception_pct for o in outcomes if o.action == "exception" and o.exception_pct > 0]
    intended = sum(o.annual_spend * o.announced_increase_pct / 100 for o in outcomes)
    collected = sum(o.annual_spend * o.final_increase_pct / 100 for o in outcomes if o.stayed)
    return {
        "accounts": len(outcomes),
        "pushed_back": sum(o.pushed_back for o in outcomes),
        "holds": sum(o.action == "hold" for o in outcomes),
        "trades": sum(o.action == "trade" for o in outcomes),
        "exceptions": len(exc),
        "avg_exception_pct": round(sum(exc) / len(exc), 2) if exc else 0.0,
        "lost": sum(not o.stayed for o in outcomes),
        "realization_rate": round(collected / intended, 4) if intended else 0.0,
    }


def wave_detail(result: WaveResult, accounts: list[Account], limit: float) -> dict[str, Any]:
    behavior = {a.account_id: a.planted_behavior for a in accounts}
    by_behavior = {
        b: _summary([o for o in result.outcomes if behavior[o.account_id] == b]) for b in BEHAVIORS
    }
    return {
        "policy": result.policy,
        "decisions": len(result.decisions),
        "exceptions_above_approval_limit": sum(d.exception_pct > limit for d in result.decisions),
        "approval_limit_pts": limit,
        "by_behavior": by_behavior,
    }


# -- one seed -----------------------------------------------------------------------


def evaluate_seed(
    seed: int,
    agent: Policy,
    announced: float = config.ANNOUNCED_INCREASE_PCT,
    retain: bool = True,
    progress: Progress | None = None,
) -> dict[str, Any]:
    baseline_run = run_simulation(seed=seed, announced=announced)

    early = run_simulation(seed=seed, waves=MEMORY_WAVES, announced=announced)
    for a, b in zip(early.waves, baseline_run.waves):
        if [o.to_dict() for o in a.outcomes] != [o.to_dict() for o in b.outcomes]:
            raise EvalError(f"waves 1-2 differ between runs for seed {seed}")
    lost = {o.account_id for w in early.waves for o in w.outcomes if not o.stayed}
    remaining = [a for a in early.accounts if a.account_id not in lost]
    base_w3 = next(w for w in baseline_run.waves if w.wave == EVAL_WAVE)
    if [o.account_id for o in base_w3.outcomes] != [a.account_id for a in remaining]:
        raise EvalError(f"wave 3 accounts differ between runs for seed {seed}")

    retained = prepare_memory(early.memory_events(MEMORY_WAVES), retain)
    decisions: list[dict[str, Any]] = []
    if progress is not None:
        agent = resumable(agent, progress, len(remaining))
    mem_w3 = run_wave(remaining, EVAL_WAVE, checked(agent, announced, decisions), MEMORY_AGENT, seed, announced)
    memory_run = SimulationRun(seed=seed, accounts=early.accounts, waves=[*early.waves, mem_w3])

    limit = config.APPROVAL_LIMIT_PTS
    return {
        "seed": seed,
        "events_retained": retained,
        "baseline": run_metrics(baseline_run, announced),
        "memory_agent": run_metrics(memory_run, announced),
        "wave3_detail": {
            "baseline": wave_detail(base_w3, early.accounts, limit),
            MEMORY_AGENT: wave_detail(mem_w3, early.accounts, limit),
        },
        "memory_agent_decisions": decisions,
    }


def _w3(metrics_dict: dict[str, Any]) -> dict[str, Any]:
    return next(w for w in metrics_dict["waves"] if w["wave"] == EVAL_WAVE)


def build_payload(results: list[dict[str, Any]], agent_spec: str, backend: str, announced: float) -> dict[str, Any]:
    main_seed = results[0]
    payload: dict[str, Any] = {
        "description": (
            "Wave 3 evaluation on synthetic accounts: baseline vs memory agent, same accounts, "
            "same announced increase. Waves 1-2 are the baseline in both runs. Generated by "
            "scripts/run_eval.py; not real customers or real-world results."
        ),
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "seed": main_seed["seed"],
        "announced_increase_pct": announced,
        "agent": agent_spec,
        "memory_backend": backend,
        "events_retained": main_seed["events_retained"],
        MEMORY_AGENT: main_seed["memory_agent"].to_dict(),
        "baseline": main_seed["baseline"].to_dict(),
        "wave3_detail": main_seed["wave3_detail"],
        "memory_agent_decisions": main_seed["memory_agent_decisions"],
    }
    if len(results) > 1:
        payload["all_seeds_wave3"] = [
            {
                "seed": r["seed"],
                "baseline": _w3(r["baseline"].to_dict()),
                MEMORY_AGENT: _w3(r["memory_agent"].to_dict()),
                "wave3_detail": r["wave3_detail"],
            }
            for r in results
        ]
    return payload


def format_comparison(payload: dict[str, Any]) -> str:
    rows = [("realization_rate", "realization", "{:.1%}"), ("exception_rate", "exception rate", "{:.1%}"),
            ("avg_exception_pct", "avg exception (pts)", "{:.2f}"), ("trade_rate", "trade rate", "{:.1%}"),
            ("accounts_lost", "accounts lost", "{}"), ("revenue_retained_pct", "revenue retained", "{:.1%}")]
    seeds = payload.get("all_seeds_wave3") or [
        {"seed": payload["seed"], "baseline": _w3(payload["baseline"]), MEMORY_AGENT: _w3(payload[MEMORY_AGENT])}
    ]
    out = [f"Memory backend: {payload['memory_backend']}   agent: {payload['agent']}"]
    for s in seeds:
        out.append(f"\nWave 3, seed {s['seed']} ({s['baseline']['accounts']} accounts)")
        out.append(f"  {'':22}{'baseline':>12}{'memory agent':>14}")
        for key, label, fmt in rows:
            out.append(f"  {label:22}{fmt.format(s['baseline'][key]):>12}{fmt.format(s[MEMORY_AGENT][key]):>14}")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--agent", required=True, help="module.path:name of the memory agent policy or its factory")
    parser.add_argument("--seed", type=int, action="append", dest="seeds",
                        help=f"seed (repeat for more; default {config.DEFAULT_SEED}). The first goes in the chart.")
    parser.add_argument("--announced", type=float, default=config.ANNOUNCED_INCREASE_PCT)
    parser.add_argument("--out", type=Path, default=RESULTS_FILE)
    parser.add_argument("--skip-retain", action="store_true",
                        help="Hindsight only: the bank already holds this seed's waves 1-2 events")
    parser.add_argument("--no-save", action="store_true", help="print the comparison, write nothing")
    parser.add_argument("--fresh", action="store_true",
                        help=f"delete the progress file ({PROGRESS_FILE.name}) and start over")
    parser.add_argument("--progress-file", type=Path, default=PROGRESS_FILE, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    seeds = args.seeds or [config.DEFAULT_SEED]
    started = time.monotonic()

    if args.fresh and args.progress_file.exists():
        args.progress_file.unlink()
    progress = Progress(args.progress_file, {
        "seed": seeds[0] if len(seeds) == 1 else seeds,
        "announced": args.announced,
        "LLM_MODEL": _llm_model(),
    })
    if progress.warning:
        print(progress.warning, file=sys.stderr, flush=True)
    if progress.saved:
        print(f"progress file has {len(progress.saved)} saved decisions", file=sys.stderr, flush=True)

    try:
        agent = load_agent(args.agent)
        backend = backend_label()
        if not isinstance(memory._get_backend(), memory.LocalBackend) and len(seeds) > 1:
            raise EvalError("with Hindsight, run one seed per bank so seeds do not share memories")
        results = [evaluate_seed(s, agent, args.announced, retain=not args.skip_retain, progress=progress)
                   for s in seeds]
        if backend_label() != backend:
            raise EvalError("the memory backend changed during the run")
    except EvalError as exc:
        print(f"Evaluation stopped: {exc}", file=sys.stderr)
        print(f"Results file not written. {len(progress.saved)} decisions are saved in "
              f"{args.progress_file} and will be reused on the next run.", file=sys.stderr)
        return 1
    finally:
        print(f"model decisions this run: {progress.computed}, reused from progress file: {progress.reused}, "
              f"elapsed: {(time.monotonic() - started) / 60:.1f} min", file=sys.stderr, flush=True)

    payload = build_payload(results, args.agent, backend, args.announced)
    print(format_comparison(payload))
    print("\nFull runs (waves 1-2 are the baseline in both):")
    print(format_metrics(results[0]["baseline"]))
    print(format_metrics(results[0]["memory_agent"]))
    if not args.no_save:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(payload, indent=2) + "\n")
        print(f"\nSaved {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

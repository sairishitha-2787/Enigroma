"""Metrics (task S4): realization rate, exception rate and average size, accounts lost,
revenue retained, and the learning curve across waves.

Definitions (also in docs/CONTRACTS.md):
- increase intended  = sum(spend * announced%) over accounts in the wave
- increase collected = sum(spend * final%) over accounts that stayed
- realization rate   = collected / intended
- exception rate     = accounts granted an exception / accounts in the wave
- avg exception size = mean exception points among accounts granted one
- accounts lost      = accounts that left this wave
- revenue retained   = sum(spend * (1 + final%)) over accounts that stayed
"""

from __future__ import annotations

from src.contracts import AccountOutcome, RunMetrics, WaveMetrics
from src.simulator.waves import SimulationRun, WaveResult


def wave_metrics(outcomes: list[AccountOutcome], wave: int, policy: str) -> WaveMetrics:
    n = len(outcomes)
    intended = sum(o.annual_spend * o.announced_increase_pct / 100 for o in outcomes)
    collected = sum(o.annual_spend * o.final_increase_pct / 100 for o in outcomes if o.stayed)
    before = sum(o.annual_spend for o in outcomes)
    retained = sum(o.annual_spend * (1 + o.final_increase_pct / 100) for o in outcomes if o.stayed)
    exceptions = [o.exception_pct for o in outcomes if o.action == "exception" and o.exception_pct > 0]
    trades = [o for o in outcomes if o.action == "trade"]
    return WaveMetrics(
        policy=policy,
        wave=wave,
        accounts=n,
        realization_rate=round(collected / intended, 4) if intended else 0.0,
        exception_rate=round(len(exceptions) / n, 4) if n else 0.0,
        avg_exception_pct=round(sum(exceptions) / len(exceptions), 2) if exceptions else 0.0,
        trade_rate=round(len(trades) / n, 4) if n else 0.0,
        accounts_lost=sum(1 for o in outcomes if not o.stayed),
        revenue_before=round(before, 2),
        revenue_retained=round(retained, 2),
        revenue_retained_pct=round(retained / before, 4) if before else 0.0,
        increase_intended=round(intended, 2),
        increase_collected=round(collected, 2),
    )


def wave_result_metrics(result: WaveResult) -> WaveMetrics:
    return wave_metrics(result.outcomes, result.wave, result.policy)


def run_metrics(run: SimulationRun, announced: float | None = None) -> RunMetrics:
    """Metrics for every wave of a run. policy is the wave policies joined, e.g. 'baseline'."""
    waves = [wave_result_metrics(w) for w in run.waves]
    names = sorted({w.policy for w in run.waves})
    pct = announced if announced is not None else (
        run.waves[0].outcomes[0].announced_increase_pct if run.waves and run.waves[0].outcomes else 0.0
    )
    return RunMetrics(seed=run.seed, policy="+".join(names), announced_increase_pct=pct, waves=waves)


def format_metrics(m: RunMetrics) -> str:
    """Plain-text table for the stage 1 check script."""
    lines = [
        f"Policy: {m.policy}   seed: {m.seed}   announced increase: {m.announced_increase_pct:.1f}%",
        f"{'wave':>4} {'accts':>5} {'realization':>11} {'exc rate':>8} {'avg exc':>7} "
        f"{'lost':>4} {'revenue retained':>17} {'retained %':>10}",
    ]
    for w in sorted(m.waves, key=lambda x: x.wave):
        lines.append(
            f"{w.wave:>4} {w.accounts:>5} {w.realization_rate:>11.1%} {w.exception_rate:>8.1%} "
            f"{w.avg_exception_pct:>6.1f}p {w.accounts_lost:>4} {w.revenue_retained:>17,.0f} "
            f"{w.revenue_retained_pct:>10.1%}"
        )
    lines.append("Learning curve (realization by wave): "
                 + ", ".join(f"{r:.1%}" for r in m.learning_curve))
    return "\n".join(lines)

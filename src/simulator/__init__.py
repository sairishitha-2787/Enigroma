"""Simulator (tasks S1 to S3, owner: Rishitha). Synthetic accounts, planted behaviors, wave runner."""

from src.simulator.accounts import generate_accounts
from src.simulator.waves import (
    Policy,
    SimulationRun,
    WaveResult,
    baseline_hold,
    baseline_policy,
    baseline_refuses,
    make_baseline_policy,
    run_simulation,
    run_wave,
    wave3_accounts,
)

__all__ = [
    "Policy",
    "SimulationRun",
    "WaveResult",
    "baseline_hold",
    "baseline_policy",
    "baseline_refuses",
    "make_baseline_policy",
    "generate_accounts",
    "run_simulation",
    "run_wave",
    "wave3_accounts",
]

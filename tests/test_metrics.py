"""Tests for the metrics (S4) and the stage 1 check (S5)."""

import json

import pytest

from src.contracts import AccountOutcome, RunMetrics
from src.metrics import format_metrics, run_metrics, wave_metrics
from src.simulator.accounts import generate_accounts
from src.simulator.oracle import make_oracle_policy
from src.simulator.waves import run_simulation


def _o(spend, final, stayed=True, action=None, exc=0.0, trade="none"):
    return AccountOutcome(1, "A001", "test", spend, 8.0, action is not None, action, exc, trade, stayed,
                          final if stayed else 0.0)


def test_metrics_by_hand():
    outcomes = [
        _o(100_000, 8.0),                                   # full increase
        _o(100_000, 5.0, action="exception", exc=3.0),      # 3-point exception
        _o(200_000, 0.0, stayed=False, action="hold"),      # lost
        _o(100_000, 6.0, action="trade", trade="phased increase"),
    ]
    m = wave_metrics(outcomes, wave=1, policy="test")
    # intended = 8% of 500k = 40k; collected = 8k + 5k + 6k = 19k
    assert m.increase_intended == pytest.approx(40_000)
    assert m.increase_collected == pytest.approx(19_000)
    assert m.realization_rate == pytest.approx(0.475)
    assert m.exception_rate == pytest.approx(0.25)
    assert m.avg_exception_pct == pytest.approx(3.0)
    assert m.trade_rate == pytest.approx(0.25)
    assert m.accounts_lost == 1
    assert m.revenue_before == pytest.approx(500_000)
    assert m.revenue_retained == pytest.approx(108_000 + 105_000 + 106_000)
    assert m.revenue_retained_pct == pytest.approx(319_000 / 500_000)


def test_no_exceptions_means_zero_average():
    m = wave_metrics([_o(100_000, 8.0)], 1, "test")
    assert m.exception_rate == 0 and m.avg_exception_pct == 0 and m.realization_rate == 1.0


def test_baseline_run_has_all_metrics_and_learning_curve():
    m = run_metrics(run_simulation())
    assert [w.wave for w in m.waves] == [1, 2, 3]
    assert len(m.learning_curve) == 3
    for w in m.waves:
        assert 0 < w.realization_rate < 1        # baseline gives concessions, so below 100%
        assert w.exception_rate > 0
        assert w.avg_exception_pct == pytest.approx(3.0)
        assert w.revenue_retained > 0


def test_same_seed_same_numbers():
    assert run_metrics(run_simulation(seed=5)).to_dict() == run_metrics(run_simulation(seed=5)).to_dict()


def test_different_seed_different_numbers():
    assert run_metrics(run_simulation(seed=5)).to_dict() != run_metrics(run_simulation(seed=6)).to_dict()


def test_metrics_round_trip_through_json():
    m = run_metrics(run_simulation())
    again = RunMetrics.from_dict(json.loads(json.dumps(m.to_dict())))
    assert again.to_dict() == m.to_dict()


def test_response_model_rewards_the_right_moves():
    """Sanity check on the planted behaviors, not a result: a policy that reads the hidden
    labels should beat the baseline in wave 3. The memory agent's numbers come from stage 6."""
    accounts = generate_accounts()
    base = run_metrics(run_simulation()).waves[2]
    oracle = run_metrics(run_simulation(policies={3: ("oracle_mock", make_oracle_policy(accounts))})).waves[2]
    assert oracle.realization_rate > base.realization_rate
    assert oracle.accounts_lost == 0


def test_format_metrics_prints_every_metric():
    text = format_metrics(run_metrics(run_simulation()))
    for word in ("realization", "exc rate", "avg exc", "lost", "revenue retained", "Learning curve"):
        assert word in text

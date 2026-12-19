"""Tests for the simulator (S1 to S3)."""

from collections import Counter
from datetime import date

import pytest

from src.contracts import BEHAVIORS, EVENT_TYPES, SEGMENTS, Decision, Event
from src.simulator import config
from src.simulator.accounts import generate_accounts
from src.simulator.behaviors import respond
from src.simulator.oracle import make_oracle_policy
from src.simulator.waves import (
    baseline_policy,
    baseline_refuses,
    make_baseline_policy,
    run_simulation,
    run_wave,
    wave3_accounts,
)


# --- S1: accounts -----------------------------------------------------------

def test_sixty_accounts_with_ids_a001_to_a060():
    accounts = generate_accounts()
    assert len(accounts) == 60
    assert [a.account_id for a in accounts] == [f"A{i:03d}" for i in range(1, 61)]


def test_account_fields_are_in_range():
    for a in generate_accounts():
        assert a.segment in SEGMENTS
        lo, hi = config.SPEND_RANGES[a.segment]
        assert lo <= a.annual_spend <= hi
        assert 0 <= a.starting_discount_pct <= 20
        assert 1 <= a.tenure_years <= 10
        assert 0 <= a.support_tickets_12m <= 30
        date.fromisoformat(a.contract_end_date)


def test_same_seed_same_accounts_and_different_seed_differs():
    assert generate_accounts(7) == generate_accounts(7)
    assert generate_accounts(7) != generate_accounts(8)


def test_public_dict_hides_planted_behavior():
    a = generate_accounts()[0]
    assert "planted_behavior" not in a.public_dict()


# --- S2: behaviors and response model ---------------------------------------

def test_behavior_shares_match_brief():
    counts = Counter(a.planted_behavior for a in generate_accounts())
    assert counts == {"quiet_accepter": 21, "bluffer": 15, "flight_risk": 12, "value_responder": 12}
    assert set(counts) == set(BEHAVIORS)


def _decision(action, exc=0.0, trade="none"):
    return Decision("A001", action, 8.0 - exc, exc, None if action == "hold" else "2027-07-15",
                    trade, "", [], "", False)


def _account(behavior):
    a = generate_accounts()[0]
    a.planted_behavior = behavior
    return a


@pytest.mark.parametrize(
    "behavior, decision, stayed, final",
    [
        ("quiet_accepter", None, True, 8.0),
        ("bluffer", _decision("hold"), True, 8.0),
        ("bluffer", _decision("exception", 3.0), True, 5.0),
        ("flight_risk", _decision("hold"), False, 0.0),
        ("flight_risk", _decision("exception", 2.0), False, 0.0),
        ("flight_risk", _decision("exception", 3.0), True, 5.0),
        ("flight_risk", _decision("trade", trade="phased increase"), True, 6.0),
        ("flight_risk", _decision("trade", trade="bundled service"), True, 8.0),
        ("flight_risk", _decision("trade", trade="prepayment"), False, 0.0),
        ("value_responder", _decision("hold"), True, 6.0),
        ("value_responder", _decision("trade", trade="bundled service"), True, 8.0),
        ("value_responder", _decision("trade", trade="prepayment"), True, 6.0),
        ("value_responder", _decision("exception", 3.0), True, 5.0),
    ],
)
def test_response_rules(behavior, decision, stayed, final):
    import random
    r = respond(_account(behavior), decision, 8.0, random.Random(0))
    assert r.stayed is stayed
    assert r.final_increase_pct == pytest.approx(final)


# --- S3: waves --------------------------------------------------------------

def test_wave3_baseline_concedes_three_points_on_every_pushback():
    run = run_simulation()
    w = run.waves[2]
    pushbacks = [e for e in w.events if e.event_type == "pushback"]
    assert len(w.decisions) == len(pushbacks) > 0
    for d in w.decisions:
        assert d.action == "exception"
        assert d.exception_pct == 3.0
        assert d.increase_pct_offered == 5.0


def test_waves_1_and_2_baseline_refuses_a_seeded_share_and_concedes_otherwise():
    run = run_simulation(waves=(1, 2))
    w1 = run.waves[0]
    assert len([e for e in w1.events if e.event_type == "pushback"]) == 39  # all but 21 quiet accepters
    for w in run.waves:
        holds = [d for d in w.decisions if d.action == "hold"]
        assert holds, f"wave {w.wave} should have at least one refusal"
        assert len(holds) < len(w.decisions)
        for d in w.decisions:
            refused = baseline_refuses(run.seed, w.wave, d.account_id)
            if refused:
                assert (d.action, d.exception_pct, d.increase_pct_offered, d.trade_offer) == ("hold", 0.0, 8.0, "none")
                assert d.expiry_date is None and d.needs_approval is False
            else:
                assert (d.action, d.exception_pct, d.increase_pct_offered) == ("exception", 3.0, 5.0)


def test_refusals_show_as_increase_held_events_and_follow_the_behavior_rules():
    run = run_simulation(waves=(1, 2))
    behavior = {a.account_id: a.planted_behavior for a in run.accounts}
    seen = set()
    for w in run.waves:
        held = {e.account_id for e in w.events if e.event_type == "increase_held"}
        assert held == {d.account_id for d in w.decisions if d.action == "hold"}
        for o in w.outcomes:
            if o.action != "hold":
                continue
            b = behavior[o.account_id]
            seen.add(b)
            if b == "bluffer":
                assert o.stayed and o.final_increase_pct == 8.0
            elif b == "flight_risk":
                assert not o.stayed
            elif b == "value_responder":
                assert o.stayed and o.final_increase_pct == 6.0
        for e in w.events:
            if e.event_type == "increase_held":
                assert "held the full 8.0% increase" in e.to_retain_text()
    assert seen == {"bluffer", "flight_risk", "value_responder"}


def test_refusals_are_deterministic_per_seed_and_can_be_switched_off():
    def holds(seed):
        run = run_simulation(seed=seed, waves=(1, 2))
        return [(d.account_id, w.wave) for w in run.waves for d in w.decisions if d.action == "hold"]

    assert holds(5) == holds(5)
    assert holds(5) != holds(6)
    off = run_wave(generate_accounts(), 1, make_baseline_policy(refusal_share=0.0))
    assert all(d.action == "exception" for d in off.decisions)
    assert not any(baseline_refuses(1896, 3, f"A{i:03d}") for i in range(1, 61))


def test_accounts_lost_in_wave_1_are_not_in_wave_2():
    run = run_simulation(waves=(1, 2))
    lost = {o.account_id for o in run.waves[0].outcomes if not o.stayed}
    assert lost  # refused flight risks leave
    assert not lost & {o.account_id for o in run.waves[1].outcomes}


def test_waves_1_and_2_emit_events_in_contract_format():
    run = run_simulation(waves=(1, 2))
    events = run.memory_events()
    assert {e.wave for e in events} == {1, 2}
    for e in events:
        assert isinstance(e, Event)
        assert e.event_type in EVENT_TYPES
        text = e.to_retain_text()
        assert e.account_id in text and "\n" not in text
    # Every account has events (an account lost in wave 1 only has wave 1 events), so recall by
    # account id has something to find.
    assert {e.account_id for e in events} == {f"A{i:03d}" for i in range(1, 61)}
    assert any(e.account_id == "A017" for e in events)


def test_event_ids_are_unique():
    ids = [e.event_id for e in run_simulation().events]
    assert len(ids) == len(set(ids))


def test_same_seed_same_events():
    a = [e.to_dict() for e in run_simulation(seed=11).events]
    b = [e.to_dict() for e in run_simulation(seed=11).events]
    assert a == b


def test_wave3_customer_randomness_does_not_depend_on_policy():
    accounts = generate_accounts()
    base = run_simulation(waves=(1, 2, 3)).waves[2]
    alt = run_simulation(waves=(1, 2, 3), policies={3: ("oracle_mock", make_oracle_policy(accounts))}).waves[2]
    reasons = lambda w: [(e.account_id, e.reason) for e in w.events if e.event_type == "pushback"]
    assert reasons(base) == reasons(alt)
    assert [o.account_id for o in base.outcomes] == [a.account_id for a in wave3_accounts()]


def test_policy_never_sees_planted_behavior():
    seen = []

    def spy(account, pushback, wave, announced):
        seen.append(account)
        return baseline_policy(account, pushback, wave, announced)

    run_simulation(waves=(1,), policies={1: ("spy", spy)})
    assert seen and all("planted_behavior" not in a for a in seen)

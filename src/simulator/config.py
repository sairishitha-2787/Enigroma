"""Simulator defaults. Every value here is an illustrative team default, open to change.

docs/DEFAULTS.md lists each one in plain words. Change a value here, then rerun
`python scripts/stage1_check.py` and the tests.
"""

DEFAULT_SEED = 1896
NUM_ACCOUNTS = 60

# From the brief (illustrative).
ANNOUNCED_INCREASE_PCT = 8.0
BASELINE_CONCESSION_PTS = 3.0

# Baseline refusals in the history waves (open defaults D22, D23).
# In these waves the baseline holds the full increase on a share of pushbacks, picked by the seed,
# so memory sees how accounts react to a firm "no". Wave 3 keeps the brief's baseline (always concede).
BASELINE_REFUSAL_SHARE = 0.25       # chance that a pushback is refused (about 1 in 4)
BASELINE_REFUSAL_WAVES = (1, 2)     # waves where the baseline may refuse

# Planted behavior counts: exact counts from the brief's shares (35/25/20/20 of 60).
BEHAVIOR_COUNTS = {
    "quiet_accepter": 21,
    "bluffer": 15,
    "flight_risk": 12,
    "value_responder": 12,
}

# Wave dates: waves 1 and 2 are past increases, wave 3 is the next one.
WAVE_DATES = {1: "2025-01-15", 2: "2026-01-15", 3: "2027-01-15"}

# Account generator ranges.
SEGMENT_WEIGHTS = {"SMB": 0.50, "Mid-market": 0.35, "Enterprise": 0.15}
SPEND_RANGES = {  # USD per year, synthetic
    "SMB": (20_000, 80_000),
    "Mid-market": (80_000, 300_000),
    "Enterprise": (300_000, 1_200_000),
}
DISCOUNT_RANGE = (0.0, 20.0)        # percent, in 0.5 steps
TENURE_RANGE = (1, 10)              # years
CONTRACT_END_RANGE = ("2027-01-31", "2027-12-31")
TICKETS_RANGE = (0, 30)             # support tickets in the last 12 months

# Customer response model.
PRIMARY_REASON_PROB = 0.75          # chance a pushback gives its behavior's usual reason
PHASED_COLLECTED_SHARE = 0.75       # share of the increase a phased increase collects in the period
VALUE_RESPONDER_NO_VALUE_PCT = 6.0  # increase a value responder accepts when no value is shown
FLIGHT_RISK_MIN_EXCEPTION = 3.0     # smallest exception (points) that keeps a flight risk

# Approval: exceptions above this many points need a manager's approval.
APPROVAL_LIMIT_PTS = 2.0
# Expiry the mock memory-agent decisions use (sunset by default).
MOCK_EXPIRY_MONTHS = 6

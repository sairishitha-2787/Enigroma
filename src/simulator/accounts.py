"""Account generator (task S1). 60 seeded synthetic accounts. No real customers."""

from __future__ import annotations

import random
from datetime import date, timedelta

from src.contracts import Account
from src.simulator import config


def _random_date(rng: random.Random, start: str, end: str) -> str:
    d0, d1 = date.fromisoformat(start), date.fromisoformat(end)
    return (d0 + timedelta(days=rng.randint(0, (d1 - d0).days))).isoformat()


def generate_accounts(seed: int = config.DEFAULT_SEED, n: int = config.NUM_ACCOUNTS) -> list[Account]:
    """Return n synthetic accounts. The same seed always gives the same accounts."""
    if n != sum(config.BEHAVIOR_COUNTS.values()):
        # Scale the planted counts to n, keeping the brief's shares as close as possible.
        total = sum(config.BEHAVIOR_COUNTS.values())
        counts = {b: round(c * n / total) for b, c in config.BEHAVIOR_COUNTS.items()}
        counts["quiet_accepter"] += n - sum(counts.values())
    else:
        counts = dict(config.BEHAVIOR_COUNTS)

    rng = random.Random(seed)
    behaviors = [b for b, c in counts.items() for _ in range(c)]
    rng.shuffle(behaviors)

    segments = list(config.SEGMENT_WEIGHTS)
    weights = list(config.SEGMENT_WEIGHTS.values())
    accounts: list[Account] = []
    for i in range(n):
        segment = rng.choices(segments, weights=weights)[0]
        lo, hi = config.SPEND_RANGES[segment]
        accounts.append(
            Account(
                account_id=f"A{i + 1:03d}",
                segment=segment,  # type: ignore[arg-type]
                annual_spend=float(round(rng.uniform(lo, hi), -2)),
                starting_discount_pct=round(rng.uniform(*config.DISCOUNT_RANGE) * 2) / 2,
                tenure_years=rng.randint(*config.TENURE_RANGE),
                contract_end_date=_random_date(rng, *config.CONTRACT_END_RANGE),
                support_tickets_12m=rng.randint(*config.TICKETS_RANGE),
                planted_behavior=behaviors[i],  # type: ignore[arg-type]
            )
        )
    return accounts

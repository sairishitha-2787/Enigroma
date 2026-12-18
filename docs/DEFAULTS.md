# Simulator defaults: open for the team to change

The brief leaves these open. Each one is a simple, readable default picked so stage 1 could run.
All values live in `src/simulator/config.py` and `src/simulator/behaviors.py`. Change them there,
then rerun `python scripts/stage1_check.py`, `python scripts/make_mock_data.py` and `pytest`.

Everything here is illustrative and synthetic. None of it describes real customers.

## From the brief (not open)

- 60 accounts, seeded generator.
- Behavior shares 35 / 25 / 20 / 20%: exactly 21 quiet accepters, 15 bluffers, 12 flight risks, 12 value responders, shuffled by the seed.
- Announced increase 8%. Baseline concedes 3 points to any account that pushes back.
- Waves 1 and 2 run the baseline; wave 3 runs baseline and memory agent on the same accounts.

## Open choices

| # | Choice | Default |
| --- | --- | --- |
| D1 | Default seed | 1896 |
| D2 | Wave dates | Yearly: 2025-01-15, 2026-01-15, 2027-01-15 (wave 3 is the next increase) |
| D3 | Segment mix | SMB 50%, Mid-market 35%, Enterprise 15% |
| D4 | Annual spend (synthetic USD) | SMB 20k to 80k, Mid-market 80k to 300k, Enterprise 300k to 1.2M |
| D5 | Starting discount | 0 to 20%, in 0.5 steps |
| D6 | Tenure | 1 to 10 years |
| D7 | Contract end dates | 2027-01-31 to 2027-12-31 |
| D8 | Support tickets (12 months) | 0 to 30 |
| D9 | Who pushes back | Everyone except quiet accepters, every wave |
| D10 | Pushback reason | 75% the behavior's usual reason (bluffer: threatened to leave; flight risk: budget cannot absorb it; value responder: asked for value evidence), 25% a random other reason |
| D11 | Days to respond | Quiet 1 to 5, bluffer 1 to 3, flight risk 10 to 21, value responder 5 to 10 |
| D12 | Bluffer | Accepts whatever is offered, including a full hold |
| D13 | Flight risk | Leaves on a hold, on an exception under 3 points, or on a longer-term or prepayment trade. Stays at the offered price with an exception of 3 points or more, with a bundled service, or with a phased increase |
| D14 | Value responder | With a bundled service or longer term (value shown): accepts the full increase. On a hold or an urgency or timing trade (prepayment, phased): stays but accepts only 6%. With an exception: accepts the offered price |
| D15 | Phased increase | Collects 75% of the increase within the wave (8% becomes 6%) |
| D16 | Quiet accepter given a concession anyway | Accepts the lower price |
| D17 | Lost accounts | Removed from later waves |
| D18 | Spend across waves | Each wave measures the increase on the same starting spend (waves do not compound) |
| D19 | Baseline exception expiry | Lasts until the next wave (12 months) |
| D20 | Approval limit | Exceptions above 2.0 points need a manager |
| D21 | Mock decision expiry | 6 months after the wave |

## Something to decide early

The baseline concedes to every pushback, so in waves 1 and 2 nobody is ever refused. Memory therefore
never sees how an account reacts to a firm "no". What it can learn from is the pushback reason (D10) and
how fast the account accepts (D11). If the team wants stayed-after-refusal learning (stretch X2) to have
real signal, one option is to let the baseline refuse a share of pushbacks in wave 2. Decide this before
M3 retains the events.

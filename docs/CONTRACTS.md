# Shared data contracts (K1)

**Status: DRAFT for the team to confirm on day 1.** Owner of the freeze: Samith. Everyone reads this before coding.

The code version lives in `src/contracts.py`. If this page and the code disagree, the code wins; fix the page.
The simulator's open choices (ranges and response rules) are in `docs/DEFAULTS.md`.

All data is synthetic. Planted behaviors are illustrative. No real customers.

## Who uses what

| Contract | Made by | Used by |
| --- | --- | --- |
| Account | Simulator (Rishitha, S1) | Agent, UI, metrics |
| Event and its retain text | Simulator (S3), approval (B4) | Memory (Vedha, M2/M3), UI memory panel |
| Decision (fixed JSON) | Agent (Karthik, A1 to A3) | Approval (Samith, B1), UI proposal view, simulator |
| Metrics output | Metrics (Rishitha, S4), evaluation (E1/E2) | UI wave chart (Snehitha, F4) |
| Approval record, audit log entry | Approval (Samith, B1/B2) | UI approve button, stage 4 check |
| Memory wrapper signatures | Memory (Vedha, M2) | Agent, backend |

Mock files for every contract are in `data/mock/` (K5). Regenerate with `python scripts/make_mock_data.py`.

## Account

| Field | Type | Notes |
| --- | --- | --- |
| account_id | string | "A001" to "A060" |
| segment | "SMB" \| "Mid-market" \| "Enterprise" | |
| annual_spend | number | synthetic USD per year, before the increase |
| starting_discount_pct | number | 0 to 20 |
| tenure_years | int | 1 to 10 |
| contract_end_date | ISO date | in 2027 |
| support_tickets_12m | int | 0 to 30 |
| planted_behavior | "quiet_accepter" \| "bluffer" \| "flight_risk" \| "value_responder" | **Hidden.** Simulator and evaluation only. Never passed to the agent, memory or UI. Use `Account.public_dict()`. |

## Event

One event per thing that happened to one account in one wave. Memory stores one event per `retain` call.

| Field | Type | Notes |
| --- | --- | --- |
| event_id | string | "W1-A017-01" (wave, account, sequence) |
| wave | int | 1, 2 or 3 |
| date | ISO date | the wave's date |
| account_id | string | |
| event_type | see below | |
| announced_increase_pct | number | 8.0 |
| policy | string | "baseline" or "memory_agent" |
| reason | string or null | only on `pushback`: threatened_to_leave, budget_cannot_absorb, evaluating_competitors, asked_for_value_evidence |
| exception_pct | number | points off the increase (exception_granted, trade_agreed) |
| trade_offer | string | "none", "longer term", "prepayment", "bundled service", "phased increase" |
| final_increase_pct | number or null | on `increase_accepted` |
| expiry_date | ISO date or null | on `exception_granted`, `trade_agreed` |
| days_to_respond | int or null | on `increase_accepted`, `account_lost` |

Event types: `pushback`, `increase_held`, `exception_granted`, `trade_agreed`, `increase_accepted`, `account_lost`.
A quiet account emits only `increase_accepted`. An account that pushes back emits `pushback`, then the seller's move, then `increase_accepted` or `account_lost`.

**Retain text.** `Event.to_retain_text()` gives one line of plain text that always names the account, for example:

```
Wave 1 (2025-01-15), account A017: pushed back on the announced 8.0% increase and asked for evidence of the value they get.
Wave 1 (2025-01-15), account A017: seller granted a 3.0-point exception (5.0% instead of 8.0%), expires 2026-01-15 (baseline policy).
Wave 1 (2025-01-15), account A017: accepted a 5.0% increase after 8 days and stayed.
```

## Decision (fixed: from the brief)

The agent returns this JSON and nothing else. Keys are fixed; the notes below are the draft rules for the values.

```json
{
  "account_id": "A017",
  "action": "hold | trade | exception",
  "increase_pct_offered": 8.0,
  "exception_pct": 0.0,
  "expiry_date": "2027-06-30",
  "trade_offer": "none | longer term | prepayment | bundled service | phased increase",
  "rationale": "short, cites the recalled memories used",
  "recalled_memories": ["..."],
  "draft_message": "...",
  "needs_approval": true
}
```

Draft value rules (checked by `validate_decision()` in `src/contracts.py`):

- `increase_pct_offered + exception_pct` equals the announced increase.
- `hold`: exception_pct 0, trade_offer "none", expiry_date may be null.
- `exception`: exception_pct above 0, expiry_date required (sunset by default).
- `trade`: trade_offer is not "none", expiry_date required.
- `needs_approval` is true exactly when exception_pct is above the approval limit (draft: 2.0 points,
  `APPROVAL_LIMIT_PTS` in `src/simulator/config.py`), so it is false for every hold and for a trade with no exception.
  `validate_decision()` rejects a decision where it does not match.

The baseline policy returns the same format with an empty `recalled_memories`. In waves 1 and 2 it holds
(action `hold`, event `increase_held`) on a seeded share of pushbacks and gives the 3-point exception on
the rest; in wave 3 it always gives the exception (`docs/DEFAULTS.md`, D22 and D23). No contract fields changed.

## Agent and policy signature

An agent is a policy the simulator can call:

```python
policy(account_public: dict, pushback: Event, wave: int, announced_pct: float) -> Decision
```

It gets public account fields only. Wave 3 runs the baseline and the agent on the same accounts with
`run_simulation(policies={3: ("memory_agent", my_policy)})`.

## Metrics output

`WaveMetrics`, one per policy per wave:

| Field | Meaning |
| --- | --- |
| policy, wave, accounts | which run, which wave, how many accounts got the increase |
| realization_rate | increase collected / increase intended (0 to 1) |
| exception_rate | share of accounts granted an exception (0 to 1) |
| avg_exception_pct | mean exception in points, among those granted one |
| trade_rate | share of accounts given a trade |
| accounts_lost | accounts that left this wave |
| revenue_before | annual spend of these accounts before the wave |
| revenue_retained | annual revenue after the wave from accounts that stayed, increase included |
| revenue_retained_pct | revenue_retained / revenue_before (can be above 100% because it includes the increase) |
| increase_intended, increase_collected | the two sides of the realization rate, in USD |

`RunMetrics`: `seed`, `policy`, `announced_increase_pct`, `waves` (list of WaveMetrics), and `learning_curve`
(realization rate per wave, in wave order). Evaluation (E2) saves these to `data/`.

## Approval record

| Field | Type | Notes |
| --- | --- | --- |
| approval_id | string | "APR-W3-A017" |
| decision_ref | string | "W3-A017" (wave + account) |
| account_id, wave | | |
| decision | object | the Decision as proposed |
| status | "pending" \| "approved" \| "rejected" | |
| requested_at | ISO datetime | |
| approver, decided_at | string or null | set when approved or rejected |
| comment | string | |

## Audit log entry

| Field | Type | Notes |
| --- | --- | --- |
| entry_id | string | "LOG-000001", increasing |
| timestamp | ISO datetime | |
| actor | "baseline_policy" \| "memory_agent" \| "manager" \| "system" | |
| action | "proposed" \| "approval_requested" \| "approved" \| "rejected" \| "executed" | |
| account_id, wave, decision_ref | | |
| increase_pct, exception_pct | number | the price change proposed or executed |
| approval_id | string or null | required on `executed` when exception_pct is above 0 |
| note | string | |

Stage 4 rule: every proposal gets a `proposed` entry, and no `executed` entry with an exception exists without an approved record.

## Memory wrapper (stubs for Vedha, M2)

In `src/memory/hindsight_memory.py`. They raise `NotImplementedError` until M2.

```python
retain_event(event: Event, bank: str | None = None) -> None          # one retain call, text = event.to_retain_text()
retain_events(events: list[Event], bank: str | None = None) -> int
recall_account(account_id: str, query: str | None = None, limit: int = 10, bank: str | None = None) -> list[str]
reflect_wave(wave: int, account_ids: list[str] | None = None, bank: str | None = None) -> str
```

The bank id comes from `HINDSIGHT_BANK_ID` in `.env`. Confirm the reflect call on the docs page before writing it (M1).

## Day 1 questions for the team

1. Are the event types and the retain text wording right for recall?
2. Is 2.0 points the right approval limit?
3. Should mock decisions and approvals keep the `MOCK` prefix in the UI, or be hidden behind a toggle?
4. The open simulator choices in `docs/DEFAULTS.md`.

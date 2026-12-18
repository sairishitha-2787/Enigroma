# Instructions for AI coding assistants (and people)

Before writing any code in this repo:

1. Read `docs/CONTRACTS.md` and `src/contracts.py`. Use those shapes. Do not add, rename or drop fields in the
   Decision JSON; it is fixed. Propose other contract changes to the team instead of making them alone.
2. Find your role's task IDs in the team tracker and work only on those:
   - Rishitha: S1 to S5, E1, E2 (simulator, metrics, evaluation)
   - Vedha: K3, M1 to M5, X2 (memory, `src/memory/`)
   - Karthik: K4, A1 to A5 (agent, `src/agent/`)
   - Samith: K1, K2, B1 to B5, I1, P1, X1 (backend, approval, repo)
   - Snehitha: K5, F1 to F5, P2, P3, P7 (interface, demo)
3. Read `docs/DEFAULTS.md` before changing the simulator.

Rules:

- Python 3.11+. Keep to the standard library plus the packages in `requirements.txt`; ask the team before adding one.
- Never put an API key, token or promo code in any file. Keys come from `.env` (see `.env.example`).
- All data is synthetic. Never claim real customers, real users or measured real-world results.
- Do not guess the Hindsight reflect call signature; confirm it on the Hindsight docs Reflect page (M1).
- The agent never sees `planted_behavior`. Pass `Account.public_dict()` only.
- Every price change is logged, and no exception executes without an approval record.
- Do not state results in advance. Report what the evaluation run produces.
- Run `pytest` before you push. Stage gates: do not start the next stage until its check passes.

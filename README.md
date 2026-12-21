# Price Realization Memory

Built by team **Artemis 1896**.

An agent that runs a price-increase wave account by account and remembers how each customer reacted to past
increases and exceptions, so it can decide per account whether to **hold**, offer a **trade**, or grant a
**bounded exception** with an expiry. A manager approves exceptions above a limit, and every price change is logged.

All data is synthetic. The customer behaviors in the simulator are illustrative, not measured. No real customers,
real users, or real-world results are represented.

**Live demo:** https://enigroma.vercel.app/ (web interface showing the saved wave 3 evaluation; synthetic data, and the memory results come from the local stand-in, not Hindsight).

## Status

| Stage | What | Owner | State |
| --- | --- | --- | --- |
| Day 1 | Contracts (K1), repo starter (K2), mock data (K5) | Samith, Snehitha | In repo (`docs/CONTRACTS.md`, `src/contracts.py`, `data/mock/`) |
| 1 | Simulator and metrics (S1 to S5) | Rishitha | Implemented; `scripts/stage1_check.py` passes |
| 2 | Memory layer, Hindsight + local fallback (M1 to M5) | Vedha | Implemented in `src/memory/`; `scripts/stage2_check.py` available |
| 3 | Agent (A1 to A5) | Karthik | Implemented in `src/agent/`; `scripts/stage3_check.py` available |
| 4 | Approval queue, audit log, ledger, feedback (B1 to B5) | Samith | Implemented in `src/approval/`; `scripts/stage4_check.py` passes |
| 5 | Interface (F1 to F5) | Snehitha | Streamlit app in `src/app/` and web interface in `web/`; `scripts/stage5_check.py` available |
| 5 / I1 | End-to-end integration runner (I1) | Samith | Implemented in `scripts/run_integration.py` |
| 6 | Evaluation (E1, E2) | Rishitha | `scripts/run_eval.py` implemented; `data/eval_wave3.json` committed |

## Setup

Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then fill in your own keys; .env is never committed
```

All required and optional environment variable names are listed with empty values in `.env.example`.

## Run

### Tests
```bash
pytest
```

### Stage checks
```bash
python scripts/stage1_check.py                  # Stage 1: baseline metrics, same seed gives same numbers
python scripts/stage1_check.py --seed 7 --json
python scripts/stage2_check.py --backend local  # Stage 2: memory retain/recall/reflect (local fallback)
python scripts/stage2_check.py --backend hindsight  # Stage 2: real Hindsight (requires .env)
python scripts/stage3_check.py                  # Stage 3: agent prompt/loop/schema (offline deterministic check)
python scripts/stage4_check.py                  # Stage 4: approval queue, audit log, ledger, feedback
python scripts/stage5_check.py                  # Stage 5: Streamlit interface screens & eval file check
```

### End-to-end integration run (I1)
Runs history waves into memory, recalls per pushback, gates exceptions above the approval limit as `pending`,
writes `approvals.json`, `audit_log.jsonl`, `concession_ledger.json`, and `metrics.json` to `--output-dir`
(defaults to `data/integration_run/`; never overwrites `data/mock/`):

```bash
python scripts/run_integration.py --seed 1896 --policy memory_agent --wave 3 --use-local-memory
```

Add `--auto-approve-for-demo` only for headless dry runs; by default it is off so exceptions wait for human approval.

### Interfaces & mock data
```bash
streamlit run src/app/streamlit_app.py --server.address 127.0.0.1   # Streamlit interface
cd web && npm install && npm run dev                                # Web interface (reads data/eval_wave3.json)
python scripts/make_mock_data.py                                    # Rewrite data/mock/ from the simulator
```

## Memory layer

Set `HINDSIGHT_API_KEY`, `HINDSIGHT_BASE_URL`, and `HINDSIGHT_BANK_ID` in `.env` (from `.env.example`).
Optional variables: `MEMORY_BACKEND` (`hindsight` or `local`) and `MEMORY_RETAIN_DELAY_SECONDS`.
When `MEMORY_BACKEND` is unset, `HindsightBackend` is active if `HINDSIGHT_API_KEY` or `HINDSIGHT_BASE_URL`
is set and `hindsight-client` is installed; otherwise `LocalBackend` (`local fallback, not Hindsight`) is used.

```bash
python scripts/retain_waves.py --backend local      # retain waves 1 and 2
python scripts/stage2_check.py --backend local      # stage 2 check (local fallback)
python scripts/stage2_check.py --backend hindsight  # stage 2 check (real Hindsight, requires .env)
```

`account_profile(account_id, bank=None) -> str` builds a deterministic plain-text profile from
`recall_account` (no LLM call) summarizing pushbacks, concessions, trades, and outcomes by wave.
With `LocalBackend` it is labeled `local fallback, not Hindsight`; with Hindsight it is labeled `from Hindsight`.

### Known limitations
- Hindsight Cloud credits were unavailable, so the real Hindsight run used a self-hosted server with Groq's free tier.
- The free tier limits the number of retains, so 10 accounts (54 events) are retained on real Hindsight and the other 50 accounts are not.
- The full 60-account evaluation uses the local backend, labeled `"local fallback, not Hindsight"`.
- `reflect_wave` is implemented but was not verified on real Hindsight and is not used in the live agent path.
- The real Hindsight bank lives only on the author's machine, and the server must not be exposed to a network because it has no login.

## Evaluation (E1, E2)

`scripts/run_eval.py` runs the baseline and the memory agent on the same wave 3 accounts with the same
announced increase, retaining only waves 1 and 2 into memory first, and saves `data/eval_wave3.json`,
which the wave chart reads. Model keys come from `.env`.

```bash
python scripts/run_eval.py --agent src.agent.loop:make_memory_agent_policy   # seed 1896, saves data/eval_wave3.json
python scripts/run_eval.py --agent src.agent.loop:make_memory_agent_policy --seed 1896 --seed 7 --seed 42
python scripts/run_eval.py --agent src.agent.loop:make_memory_agent_policy --no-save   # print, write nothing
```

The results file records the memory backend (Hindsight or local fallback). If the agent raises or returns an
invalid decision, the run stops and nothing is saved.

## Layout

```
src/
  contracts.py   # shared data shapes (K1): Account, Event, Decision, metrics, approval, audit log
  simulator/     # accounts, planted behaviors, customer response model, wave runner, baseline policy
  memory/        # Hindsight wrapper & local fallback: retain_event, recall_account, reflect_wave, account_profile
  agent/         # prompts, schema validation, resistance advice, memory agent loop
  approval/      # ApprovalQueue (B1), AuditLog (B2), ConcessionLedger (B3), feedback (B4), check_stage4 (B5), ApprovalService
  metrics/       # realization rate and the other wave/run measures
  app/           # Streamlit interface
web/             # Web interface reading data/eval_wave3.json
scripts/         # stage1..5_check.py, run_integration.py, run_eval.py, retain_waves.py, make_mock_data.py, hindsight_demo*.py
tests/           # unit, contract, stage-gate, UI, and integration tests
data/            # synthetic data only; data/mock/ and data/eval_wave3.json are committed; runtime outputs are git-ignored
docs/            # CONTRACTS.md, DEFAULTS.md, APPROVAL.md, MEMORY_NOTES.md
```

## Read first

- `docs/CONTRACTS.md`: the shapes every module shares.
- `docs/DEFAULTS.md`: the simulator choices the brief left open.
- `docs/APPROVAL.md`: the agent prompt, approval workflow, and app shell notes.
- `docs/MEMORY_NOTES.md`: Hindsight client notes and confirmed signatures.
- `AGENTS.md`: rules for anyone (person or AI assistant) writing code here.

## Rules

- No API keys, tokens, or promo codes in the repo. Keys live in `.env` (git-ignored). `.env.example` has empty values only.
- Synthetic data only. Never claim real customers, real users, or measured real-world results.
- Report only what the evaluation run produces. The memory-agent numbers in `data/mock/` are placeholders.
- The agent never sees `planted_behavior`. Pass `Account.public_dict()` only.
- Every proposed or executed price change is logged; no exception executes without an approval record.

## Team

| Role | Member |
| --- | --- |
| Simulator and metrics | Rishitha |
| Memory layer (Hindsight) | Vedha |
| Agent (LLM and prompts) | Karthik |
| Backend: approval and audit | Samith |
| Frontend and demo | Snehitha |

## License

MIT. See `LICENSE`.

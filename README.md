# Price Realization Memory

Built by team **Artemis 1896**.

An agent that runs a price-increase wave account by account and remembers how each customer reacted to past
increases and exceptions, so it can decide per account whether to **hold**, offer a **trade**, or grant a
**bounded exception** with an expiry. A manager approves exceptions above a limit, and every price change is logged.

All data is synthetic. The customer behaviors in the simulator are illustrative, not measured.

## Status

| Stage | What | Owner | State |
| --- | --- | --- | --- |
| Day 1 | Contracts (K1), repo starter (K2), mock data (K5) | Samith, Snehitha | Draft ready, confirm on day 1 |
| 1 | Simulator and metrics (S1 to S5) | Rishitha | Check passes |
| 2 | Memory layer, Hindsight (M1 to M5) | Vedha | Stubs in `src/memory/` |
| 3 | Agent (A1 to A5) | Karthik | A1 prompt and schema in review |
| 4 | Approval and audit log (B1 to B5) | Samith | B1 to B3 and B5 in review, check passes |
| 5 | Interface (F1 to F5) | Snehitha | F1 to F5 built and tested; `scripts/stage5_check.py` passes; web interface in `web/` |
| 6 | Evaluation (E1, E2) | Rishitha | `scripts/run_eval.py` built and tested; waits on the agent loop (A2) for real results |

## Setup

Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then fill in your own keys; .env is never committed
```

## Run

```bash
pytest                              # all tests
python scripts/stage1_check.py      # stage 1 check: baseline metrics, same seed gives same numbers
python scripts/stage1_check.py --seed 7 --json
python scripts/stage4_check.py      # stage 4 check: approvals and audit log
python scripts/stage5_check.py      # stage 5 check: every interface screen, and whether results are loaded
streamlit run src/app/streamlit_app.py --server.address 127.0.0.1   # interface
cd web && npm install && npm run dev       # web interface (reads data/eval_wave3.json)
python scripts/make_mock_data.py    # rewrite data/mock/ from the simulator
```

## Memory layer

Set `HINDSIGHT_API_KEY`, `HINDSIGHT_BASE_URL`, and `HINDSIGHT_BANK_ID` in `.env` (from `.env.example`).
When `MEMORY_BACKEND` is unset, `HindsightBackend` is active if `HINDSIGHT_API_KEY` or `HINDSIGHT_BASE_URL`
is set and `hindsight-client` is installed; otherwise `LocalBackend` (`local fallback, not Hindsight`) is used.

```bash
python scripts/retain_waves.py --backend local          # retain waves 1 and 2
python scripts/stage2_check.py --backend local          # stage 2 check (local fallback)
python scripts/stage2_check.py --backend hindsight      # stage 2 check (real Hindsight, requires .env)
```
`account_profile(account_id, bank=None) -> str` builds a deterministic plain-text profile from
`recall_account` (no LLM call) summarizing pushbacks, concessions, trades, and outcomes by wave.
With `LocalBackend` it is labeled `local fallback, not Hindsight`; with Hindsight it is labeled `from Hindsight`.

### Known limitations
- Hindsight Cloud credits were unavailable, so the real Hindsight run used a self-hosted server with Groq's free tier.
- The free tier limits the number of retains, so 10 accounts (54 events) are retained on real Hindsight and the other 50 accounts are not.
- The full 60-account evaluation uses the local backend, labelled `"local fallback, not Hindsight"`.
- `reflect_wave` is implemented but was not verified on real Hindsight and is not used in the live agent path.
- The real Hindsight bank lives only on the author's machine, and the server must not be exposed to a network because it has no login.

## Evaluation (E1, E2)

`scripts/run_eval.py` runs the baseline and the memory agent on the same wave 3 accounts with the same
announced increase, retaining only waves 1 and 2 into memory first, and saves `data/eval_wave3.json`,
which the wave chart reads. The agent is passed in: a Policy, or a no-argument function that returns one.

```bash
python scripts/run_eval.py --agent src.agent.loop:make_agent                 # seed 1896, saves data/eval_wave3.json
python scripts/run_eval.py --agent src.agent.loop:make_agent --seed 1896 --seed 7 --seed 42   # local fallback only
python scripts/run_eval.py --agent src.agent.loop:make_agent --no-save       # print, write nothing
```

Use the module and name of the agent loop as built (`src.agent.loop:make_agent` above is a placeholder).
Model keys come from `.env`. The results file records the memory backend (Hindsight or local fallback).
If the agent raises or returns an invalid decision, the run stops and nothing is saved.

## Layout

```
src/
  contracts.py   # shared data shapes (K1): Account, Event, Decision, metrics, approval, audit log
  simulator/     # accounts, planted behaviors, customer response model, wave runner, baseline policy
  memory/        # Hindsight wrapper: retain_event, recall_account, reflect_wave (stubs until M2)
  agent/         # decision logic, prompts, structured output
  approval/      # approval queue and audit log
  metrics/       # realization rate and the other measures
  app/           # interface
scripts/         # stage1_check.py, make_mock_data.py
tests/
data/            # generated synthetic data only; data/mock/ is for building the UI
docs/            # CONTRACTS.md, DEFAULTS.md, later the demo script and drafts
```

## Read first

- `docs/CONTRACTS.md`: the shapes every module shares. Draft until the team confirms it.
- `docs/DEFAULTS.md`: the simulator choices the brief left open.
- `docs/APPROVAL.md`: the agent prompt, approval workflow and app shell, with open choices.
- `AGENTS.md`: rules for anyone, person or AI assistant, writing code here.

## Rules

- No API keys in the repo. Keys live in `.env`, which is git-ignored. `.env.example` has empty values.
- Synthetic data only. Never claim real customers or real-world results.
- Report only what the evaluation produces. The memory-agent numbers in `data/mock/` are placeholders.
- Every proposed or executed price change is logged; exceptions above the limit wait for manager approval.

## Team

| Role | Member |
| --- | --- |
| Simulator and metrics | Rishitha |
| Memory layer (Hindsight) | Vedha |
| Agent (LLM and prompts) | Karthik |
| Backend: approval and audit | Samith |
| Frontend and demo | Snehitha |

## Push to GitHub

This folder is already a git repo with one commit on `main`. Create an empty repo on GitHub
(no README, no license, no .gitignore, since these are here), then:

```bash
git remote add origin https://github.com/<owner>/<repo-name>.git
git push -u origin main
```

## License

MIT. See `LICENSE`.

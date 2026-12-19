# Hindsight Demo Artifacts (`data/hindsight_demo/`)

- **Server**: Self-hosted Hindsight (`hindsight-all==1.3.3` on `http://localhost:8888`, `pg0` embedded PostgreSQL)
- **Model**: `openai/gpt-oss-120b` (via Groq, `HINDSIGHT_API_LLM_GROQ_SERVICE_TIER=on_demand`)
- **Bank**: `artemis-demo-1`
- **Scope**: 10 accounts (`A003`, `A005`, `A012`, `A011`, `A034`, `A057`, `A017`, `A002`, `A004`, `A006`), 54 retained events from waves 1 and 2
- **Date**: 2026-12-19
- **Memory calls used**: `recall_account` and `account_profile` only (`reflect_wave` was not used)

Subset demo. The full 60-account evaluation ran on the local memory backend and is labeled 'local fallback, not Hindsight'.

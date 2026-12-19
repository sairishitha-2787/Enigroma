# Recording Guide: Self-Hosted Hindsight Demo

## Setup
- Terminal font size: **20pt or larger**, dark theme, full screen at **1920x1080**.
- Close notifications and extra tabs; hide `.env` and any window showing keys.
- Record with **Win+G** (Xbox Game Bar) or **OBS** with microphone **ON** (test 5 seconds of audio first).

## Commands
1. Start the local server (if not already running):
   ```powershell
   .\.venv-hindsight\Scripts\hindsight-api.exe --host 127.0.0.1 --port 8888
   ```
2. Run the demo script:
   ```powershell
   python scripts/hindsight_demo.py A003
   ```

## Narration Script (~110 words)
> "This is our self-hosted Hindsight memory server running locally on port 8888, and `/health` shows it is connected and healthy.
>
> Next, we query Hindsight for account A003. These are the exact wave 1 and wave 2 memories Hindsight returned for this account: in wave 1, A003 pushed back, we refused any concession, and it still accepted the full 8% increase after 1 day.
>
> From those recalled events, `account_profile` builds a deterministic summary—showing the refusal, the later exception, and the exact response times—so our agent can see how A003 reacted without guessing.
>
> This is a live subset demo of 10 accounts on a self-hosted Hindsight server; the full 60-account evaluation runs on the local fallback."

## Fallback (If Server Stalls)
```powershell
Get-Content data/hindsight_demo/A003.txt
```

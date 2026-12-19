"""Demo script for recording real self-hosted Hindsight memory recall and profile."""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.memory import account_profile, recall_account


def _heading(title: str) -> None:
    print()
    print("=" * 70)
    print(f"  {title}")
    print("=" * 70)
    print()


def _check_health(base_url: str) -> str:
    url = base_url.rstrip("/") + "/health"
    try:
        with urllib.request.urlopen(url, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        status = data.get("status", "unknown")
        db = data.get("database", "unknown")
        return f"status={status}, database={db}"
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(
            f"Hindsight server is not reachable at {url}: {exc}"
        ) from exc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run real Hindsight demo for one account.")
    parser.add_argument("account_id", help="Account ID (e.g. A003)")
    parser.add_argument(
        "--pause",
        type=float,
        default=1.5,
        help="Seconds to pause between sections (default: 1.5)",
    )
    args = parser.parse_args(argv)

    os.environ["MEMORY_BACKEND"] = "hindsight"
    base_url = os.environ.get("HINDSIGHT_BASE_URL", "http://127.0.0.1:8888").strip()

    try:
        health_line = _check_health(base_url)
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    try:
        version = importlib.metadata.version("hindsight-client")
    except importlib.metadata.PackageNotFoundError:
        version = "unknown"

    _heading("Server")
    print(f"Health: {health_line}")
    print(f"Hindsight client version: {version}")
    time.sleep(args.pause)

    _heading("Recalled memories (real Hindsight)")
    memories = recall_account(args.account_id, limit=50)
    for idx, line in enumerate(memories, 1):
        print(f"{idx}. {line}")
    time.sleep(args.pause)

    _heading("Account profile")
    print(account_profile(args.account_id))
    time.sleep(args.pause)

    _heading("Agent decision")
    decision_path = ROOT / "data" / "hindsight_demo" / f"{args.account_id}_decision.json"
    if decision_path.is_file():
        dec = json.loads(decision_path.read_text(encoding="utf-8"))
        print(f"Action: {dec.get('action')}")
        if dec.get("trade_offer") and dec.get("trade_offer") != "none":
            print(f"Trade offer: {dec.get('trade_offer')}")
        else:
            print(f"Exception: {dec.get('exception_pct')} points")
        print(f"Rationale: {dec.get('rationale')}")
        print(f"Cited memories: {dec.get('recalled_memories')}")
    else:
        print("No saved agent decision for this account")
    time.sleep(args.pause)

    print()
    print("Source: self-hosted Hindsight, subset of 10 accounts.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

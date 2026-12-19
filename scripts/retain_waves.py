"""Retain waves 1 and 2 simulator events into memory (task M3, owner: Vedha).

Waves 1 and 2 run the baseline policy and their events are retained before wave 3.
Wave 3 events must NEVER be retained before wave 3 decisions are made (that would
leak the answer). Use `retain_wave(events)` AFTER wave 3 finishes for the
learning-loop story.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.contracts import Event
from src.memory.hindsight_memory import bank_id, memory_status, retain_events
from src.simulator import config
from src.simulator.waves import run_simulation

# Fixed 10-account demo set: 3 refused-and-stayed, 3 refused-and-left, 4 conceded.
DEMO_SET_ACCOUNTS: tuple[str, ...] = (
    "A003", "A005", "A012",  # refused-and-stayed
    "A011", "A034", "A057",  # refused-and-left
    "A017", "A002", "A004", "A006",  # conceded
)


def retain_wave(events: list[Event], bank: str | None = None) -> int:
    """Retain events from a completed wave (e.g., AFTER wave 3 finishes).

    Call this only after wave 3 decisions are made so wave 3 outcomes are never
    leaked into memory ahead of time.
    """
    return retain_events(events, bank=bank)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Retain waves 1 and 2 events into memory.")
    parser.add_argument("--seed", type=int, default=config.DEFAULT_SEED, help="Simulator seed")
    parser.add_argument("--bank", type=str, default=None, help="Override HINDSIGHT_BANK_ID")
    parser.add_argument(
        "--backend",
        choices=["local", "hindsight"],
        default=None,
        help="Override MEMORY_BACKEND env var",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print counts and first 5 retain texts without calling memory",
    )
    parser.add_argument(
        "--accounts",
        type=str,
        default=None,
        help="Comma-separated account IDs to retain (default: all 60)",
    )
    parser.add_argument(
        "--demo-set",
        action="store_true",
        help="Use the fixed 10-account demo set",
    )
    args = parser.parse_args(argv)

    if args.backend is not None:
        os.environ["MEMORY_BACKEND"] = args.backend

    try:
        run = run_simulation(seed=args.seed)
        events = run.memory_events()
        if args.demo_set:
            wanted = set(DEMO_SET_ACCOUNTS)
            events = [ev for ev in events if ev.account_id in wanted]
            print(f"Demo set ({len(DEMO_SET_ACCOUNTS)}): {', '.join(DEMO_SET_ACCOUNTS)}")
        elif args.accounts:
            wanted = {a.strip() for a in args.accounts.split(",") if a.strip()}
            events = [ev for ev in events if ev.account_id in wanted]
        distinct_accounts = len({ev.account_id for ev in events})
        status = memory_status()
        resolved_bank = args.bank if args.bank is not None else (status["bank_id"] or bank_id())

        if args.dry_run:
            print(f"[dry-run] backend={status['backend']} bank_id={resolved_bank or '(unset)'}")
            print(f"[dry-run] events={len(events)} distinct_accounts={distinct_accounts}")
            for ev in events[:5]:
                print(f"  {ev.to_retain_text()}")
            return 0

        retained = retain_events(events, bank=args.bank)
        print(
            f"backend={status['backend']} bank_id={resolved_bank or '(unset)'} "
            f"events_retained={retained} distinct_accounts={distinct_accounts}"
        )
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

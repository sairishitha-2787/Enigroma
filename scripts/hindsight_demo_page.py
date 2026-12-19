"""Generate a self-contained HTML demo page from real self-hosted Hindsight."""

from __future__ import annotations

import argparse
import html
import importlib.metadata
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.memory import account_profile, recall_account


def _check_health(base_url: str) -> str:
    url = base_url.rstrip("/") + "/health"
    try:
        with urllib.request.urlopen(url, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return f"status={data.get('status', 'unknown')}, database={data.get('database', 'unknown')}"
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(f"Hindsight server is not reachable at {url}: {exc}") from exc


def build_html(
    account_id: str,
    health_line: str,
    version: str,
    memories: list[str],
    profile_lines: list[str],
    decision_lines: list[str],
) -> str:
    esc = html.escape
    mem_items = "\n".join(
        f'<div class="line fade" data-delay="{8000 + i * 2000}">{i + 1}. {esc(line)}</div>'
        for i, line in enumerate(memories)
    )
    prof_start = 8000 + len(memories) * 2000 + 5000
    prof_items = "\n".join(
        f'<div class="line fade" data-delay="{prof_start + i * 1500}">{esc(line)}</div>'
        for i, line in enumerate(profile_lines)
    )
    dec_start = prof_start + len(profile_lines) * 1500 + 2000
    dec_items = "\n".join(
        f'<div class="line fade" data-delay="{dec_start + i * 1000}">{esc(line)}</div>'
        for i, line in enumerate(decision_lines)
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Hindsight memory for the pricing agent - Account {esc(account_id)}</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1920px;
    height: 1080px;
    overflow: hidden;
    background: #0d1117;
    color: #e6edf3;
    font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
    font-size: 28px;
    line-height: 1.35;
  }}
  .page {{
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    height: 100%;
    padding: 36px 56px;
  }}
  header h1 {{ font-size: 46px; color: #58a6ff; font-weight: 700; }}
  header .sub {{ font-size: 32px; color: #8b949e; margin-top: 4px; }}
  .grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 28px 40px;
    flex: 1;
    margin: 20px 0;
  }}
  .card {{
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 12px;
    padding: 20px 26px;
  }}
  .card h2 {{
    font-size: 44px;
    color: #79c0ff;
    margin-bottom: 12px;
    border-bottom: 1px solid #30363d;
    padding-bottom: 6px;
  }}
  .line {{ margin-bottom: 8px; font-size: 28px; }}
  .fade {{ opacity: 0; transition: opacity 0.6s ease-in; }}
  .fade.visible {{ opacity: 1; }}
  footer {{
    font-size: 28px;
    color: #8b949e;
    border-top: 1px solid #30363d;
    padding-top: 12px;
  }}
</style>
</head>
<body>
<div class="page">
  <header>
    <h1>Hindsight memory for the pricing agent</h1>
    <div class="sub">Account {esc(account_id)}</div>
  </header>
  <main class="grid">
    <section class="card">
      <h2>Server</h2>
      <div class="line">Health: {esc(health_line)}</div>
      <div class="line">Hindsight client version: {esc(version)}</div>
    </section>
    <section class="card fade" data-delay="{dec_start - 500}">
      <h2>Agent decision</h2>
      {dec_items}
    </section>
    <section class="card fade" data-delay="7500">
      <h2>Recalled memories (real Hindsight)</h2>
      {mem_items}
    </section>
    <section class="card fade" data-delay="{prof_start - 500}">
      <h2>Account profile</h2>
      {prof_items}
    </section>
  </main>
  <footer>Source: self-hosted Hindsight, subset of 10 accounts.</footer>
</div>
<script>
  const params = new URLSearchParams(window.location.search);
  const speed = parseFloat(params.get("speed") || "1") || 1;
  document.querySelectorAll(".fade").forEach((el) => {{
    const delay = parseFloat(el.dataset.delay || "0") / speed;
    setTimeout(() => el.classList.add("visible"), delay);
  }});
</script>
</body>
</html>
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build self-contained HTML demo page.")
    parser.add_argument("account_id", nargs="?", default="A003", help="Account ID (default: A003)")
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

    memories = recall_account(args.account_id, limit=50)
    profile_lines = [ln for ln in account_profile(args.account_id).splitlines() if ln.strip()]

    decision_path = ROOT / "data" / "hindsight_demo" / f"{args.account_id}_decision.json"
    if decision_path.is_file():
        dec = json.loads(decision_path.read_text(encoding="utf-8"))
        offer = (
            f"Trade offer: {dec.get('trade_offer')}"
            if dec.get("trade_offer") and dec.get("trade_offer") != "none"
            else f"Exception: {dec.get('exception_pct')} points"
        )
        decision_lines = [
            f"Action: {dec.get('action')}",
            offer,
            f"Rationale: {dec.get('rationale')}",
        ]
    else:
        decision_lines = ["No saved agent decision for this account"]

    out_path = ROOT / "data" / "hindsight_demo" / f"demo_{args.account_id}.html"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        build_html(args.account_id, health_line, version, memories, profile_lines, decision_lines),
        encoding="utf-8",
    )
    print(f"WROTE: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

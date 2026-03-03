#!/usr/bin/env python3
"""
Agentic SAST remediation pipeline runner.

  Git Push → Scan Agent (Semgrep) → Triage Agent → Context Builder Agent
  → Fix Generation Agent (Claude) → Patch Agent → Validation Agent → PR Agent

Run from repo root: python3 run_pipeline.py
Set ANTHROPIC_API_KEY or OPENAI_API_KEY; have gh installed and authenticated for PR.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent


def run_cmd(args: list[str], cwd: Path) -> bool:
    r = subprocess.run(args, cwd=cwd)
    return r.returncode == 0


def main() -> int:
    # Ensure we're in repo root and pipeline is importable
    sys.path.insert(0, str(REPO_ROOT))

    from pipeline.agents import scan_agent, triage_agent, context_builder_agent
    from pipeline.agents import fix_generation_agent, patch_agent, validation_agent, pr_agent

    print("=== 1. Git Push ===\n")
    ok = run_cmd(["bash", str(REPO_ROOT / "scripts" / "setup_and_push.sh")], cwd=REPO_ROOT)
    if not ok:
        print("Git push step failed; continuing anyway.\n")

    print("\n=== 2. Scan Agent (Semgrep) ===\n")
    from pipeline.config import RAW_FINDINGS_JSON, CONTEXT_JSON
    scan_data = scan_agent.run()
    n_scan = len(scan_data.get("results") or [])
    print(f"Scan Agent: {n_scan} findings → {RAW_FINDINGS_JSON}")

    print("\n=== 3. Triage Agent (Deduplicate + Filter) ===\n")
    triage_out = triage_agent.run()
    print(f"Triage Agent: {triage_out['raw_count']} raw → {triage_out['triaged_count']} auto-fixable")

    print("\n=== 4. Context Builder Agent ===\n")
    items = context_builder_agent.run()
    print(f"Context Builder Agent: {len(items)} file(s) → {CONTEXT_JSON}")
    if not items:
        print("No findings to fix; pipeline stopping.")
        return 0

    print("\n=== 5. Fix Generation Agent (Claude) ===\n")
    try:
        applied = fix_generation_agent.run()
        print(f"Fix Generation Agent: applied fixes to {len(applied)} file(s)")
    except Exception as e:
        print(f"Fix Generation Agent error: {e}", file=sys.stderr)
        return 1

    print("\n=== 6. Patch Agent ===\n")
    try:
        committed = patch_agent.run()
        if not committed:
            print("Patch Agent: no changes; skipping Validation and PR.")
            return 0
        print("Patch Agent: committed on fix/sast-auto-fixes")
    except subprocess.CalledProcessError as e:
        print(f"Patch Agent error: {e}", file=sys.stderr)
        return 1

    print("\n=== 7. Validation Agent (Semgrep + Tests) ===\n")
    report = validation_agent.run()
    print(f"Validation Agent: Semgrep findings after fix: {report['semgrep_after_fix']['finding_count']}; tests: {report['tests'].get('passed')}")

    print("\n=== 8. PR Agent ===\n")
    try:
        pr_agent.run()
        print("PR Agent: PR created.")
    except Exception as e:
        print(f"PR Agent error: {e}", file=sys.stderr)
        return 1

    print("\n=== Pipeline complete ===\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

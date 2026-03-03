#!/usr/bin/env python3
"""
Run Semgrep SAST, then use Claude/OpenAI to generate fixes and apply them.
Reads semgrep-findings.json (or runs semgrep), groups by file, calls LLM, writes fixed files.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
FINDINGS_JSON = REPO_ROOT / "semgrep-findings.json"
SCAN_TARGET = REPO_ROOT / "markitdown"


def run_semgrep(target: Path, out_json: Path) -> None:
    """Run semgrep and write JSON to out_json (via python -m so PATH not required)."""
    subprocess.run(
        [
            sys.executable, "-m", "semgrep", "scan",
            "--config", "p/python",
            "--config", "p/security-audit",
            "--json", "-o", str(out_json),
            str(target),
        ],
        check=False,
        capture_output=True,
    )


def load_findings(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data.get("results") or []


def group_by_path(results: list[dict], repo_root: Path) -> dict[str, list[dict]]:
    by_path: dict[str, list[dict]] = {}
    for r in results:
        p = r.get("path")
        if not p:
            continue
        try:
            rel = Path(p).resolve().relative_to(repo_root.resolve())
        except ValueError:
            rel = Path(p)
        key = str(rel)
        by_path.setdefault(key, []).append(r)
    return by_path


def call_llm_for_fixes(file_path: str, content: str, findings: list[dict], api: str) -> str:
    """Return fixed file content using Claude or OpenAI."""
    findings_text = "\n".join(
        f"- Line {f.get('start', {}).get('line', '?')}: [{f.get('check_id', '')}] {f.get('extra', {}).get('message', '')}"
        for f in findings
    )
    prompt = f"""Fix the following SAST issues in this file. Apply minimal, safe fixes only. Return ONLY the full corrected file content, no explanation.

File: {file_path}

Semgrep findings:
{findings_text}

Current file content:
```
{content}
```

Return the complete fixed file (same path, no markdown code fence):"""

    if api == "anthropic":
        return _call_anthropic(prompt)
    if api == "openai":
        return _call_openai(prompt)
    raise ValueError("Set ANTHROPIC_API_KEY or OPENAI_API_KEY (and use --api anthropic or openai)")


def _call_anthropic(prompt: str) -> str:
    try:
        import anthropic
    except ImportError:
        print("pip install anthropic", file=sys.stderr)
        sys.exit(1)
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("ANTHROPIC_API_KEY not set", file=sys.stderr)
        sys.exit(1)
    c = anthropic.Anthropic(api_key=api_key)
    m = c.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=8192,
        messages=[{"role": "user", "content": prompt}],
    )
    text = m.content[0].text if m.content else ""
    return _strip_code_fence(text)


def _call_openai(prompt: str) -> str:
    try:
        from openai import OpenAI
    except ImportError:
        print("pip install openai", file=sys.stderr)
        sys.exit(1)
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        print("OPENAI_API_KEY not set", file=sys.stderr)
        sys.exit(1)
    client = OpenAI(api_key=api_key)
    r = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=8192,
    )
    text = (r.choices[0].message.content or "").strip()
    return _strip_code_fence(text)


def _strip_code_fence(text: str) -> str:
    if text.startswith("```"):
        lines = text.split("\n")
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines)
    return text.strip()


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Run SAST and auto-fix with LLM")
    ap.add_argument("--no-scan", action="store_true", help="Skip semgrep, use existing JSON")
    ap.add_argument("--dry-run", action="store_true", help="Do not write files")
    ap.add_argument("--api", choices=("anthropic", "openai"), default=None, help="LLM provider")
    args = ap.parse_args()

    if not args.no_scan:
        if subprocess.run([sys.executable, "-m", "semgrep", "--help"], capture_output=True, check=False).returncode != 0:
            print("semgrep not found. Install: python3 -m pip install semgrep", file=sys.stderr)
            return 1
        run_semgrep(SCAN_TARGET, FINDINGS_JSON)

    if not FINDINGS_JSON.exists():
        print("No semgrep-findings.json. Run without --no-scan first.", file=sys.stderr)
        return 1

    results = load_findings(FINDINGS_JSON)
    if not results:
        print("No SAST findings to fix.")
        return 0

    api = args.api
    if not api:
        if os.environ.get("ANTHROPIC_API_KEY"):
            api = "anthropic"
        elif os.environ.get("OPENAI_API_KEY"):
            api = "openai"
    if not api:
        print("Set ANTHROPIC_API_KEY or OPENAI_API_KEY (or --api anthropic|openai)", file=sys.stderr)
        return 1

    by_path = group_by_path(results, REPO_ROOT)
    changed = 0
    for rel_path, file_findings in by_path.items():
        full = REPO_ROOT / rel_path
        if not full.exists():
            continue
        content = full.read_text(encoding="utf-8", errors="replace")
        try:
            fixed = call_llm_for_fixes(rel_path, content, file_findings, api)
        except Exception as e:
            print(f"LLM error for {rel_path}: {e}", file=sys.stderr)
            continue
        if fixed != content:
            if not args.dry_run:
                full.write_text(fixed, encoding="utf-8")
            print(f"Updated: {rel_path}")
            changed += 1
    print(f"Done. Files updated: {changed}")
    return 0


def shutil_which(cmd: str) -> bool:
    return subprocess.run(["which", cmd], capture_output=True, check=False).returncode == 0


if __name__ == "__main__":
    sys.exit(main())

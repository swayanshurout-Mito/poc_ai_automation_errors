"""
Fix Generation Agent: calls Claude (or OpenAI) with context prompts and produces fixed file content.
Input: .pipeline/context-for-fix.json
Output: writes fixed content to working tree (same paths); Patch Agent will commit.
Rate-limited; only fixes up to MAX_FILES_TO_FIX (default 1).
"""
import json
import os
import sys
import time
from pathlib import Path

from pipeline.config import CONTEXT_JSON, LLM_RATE_LIMIT_DELAY_SECONDS, MAX_FILES_TO_FIX, REPO_ROOT


def _strip_code_fence(text: str) -> str:
    t = text.strip()
    if t.startswith("```"):
        lines = t.split("\n")
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        t = "\n".join(lines)
    return t.strip()


def _call_anthropic(prompt: str) -> str:
    import anthropic
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY not set")
    c = anthropic.Anthropic(api_key=api_key)
    m = c.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=8192,
        messages=[{"role": "user", "content": prompt}],
    )
    text = m.content[0].text if m.content else ""
    return _strip_code_fence(text)


def _call_openai(prompt: str) -> str:
    from openai import OpenAI
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY not set")
    client = OpenAI(api_key=api_key)
    r = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=8192,
    )
    text = (r.choices[0].message.content or "").strip()
    return _strip_code_fence(text)


def run(api: str | None = None, dry_run: bool = False) -> list[dict]:
    if not CONTEXT_JSON.exists():
        return []

    data = json.loads(CONTEXT_JSON.read_text(encoding="utf-8"))
    items = data.get("items") or []
    # Only fix the first N (e.g. 1) to avoid rate limits and allow incremental rollout
    items = items[: MAX_FILES_TO_FIX]
    if not api:
        api = "anthropic" if os.environ.get("ANTHROPIC_API_KEY") else "openai"
    if not api or api not in ("anthropic", "openai"):
        raise RuntimeError("Set ANTHROPIC_API_KEY or OPENAI_API_KEY")

    applied = []
    for i, item in enumerate(items):
        rel_path = item["file"]
        prompt = item["prompt"]
        full_path = REPO_ROOT / rel_path
        if not full_path.exists():
            continue
        try:
            fixed = _call_anthropic(prompt) if api == "anthropic" else _call_openai(prompt)
        except Exception as e:
            print(f"Fix Generation Agent: LLM error for {rel_path}: {e}", file=sys.stderr)
            continue
        original = full_path.read_text(encoding="utf-8", errors="replace")
        if fixed != original:
            if not dry_run:
                full_path.write_text(fixed, encoding="utf-8")
            applied.append({"file": rel_path, "changed": True})
        # Rate limit: wait after each LLM call
        if LLM_RATE_LIMIT_DELAY_SECONDS > 0 and i < len(items) - 1:
            time.sleep(LLM_RATE_LIMIT_DELAY_SECONDS)
    return applied


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--api", choices=("anthropic", "openai"), default=None)
    args = ap.parse_args()
    try:
        applied = run(api=args.api, dry_run=args.dry_run)
        print(f"Fix Generation Agent: applied fixes to {len(applied)} file(s)")
        return 0
    except Exception as e:
        print(f"Fix Generation Agent error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

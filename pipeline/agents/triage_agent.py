"""
Triage Agent: deduplicate and filter to auto-fixable vulnerabilities only.
Input: .pipeline/semgrep-findings.json
Output: .pipeline/triaged-findings.json
"""
import json
import sys
from pathlib import Path

from pipeline.config import (
    ARTIFACTS_DIR,
    AUTOFIX_ALL,
    AUTOFIX_EXCLUDE_RULES,
    AUTOFIXABLE_RULE_PREFIXES,
    MAX_FINDINGS_TO_FIX,
    RAW_FINDINGS_JSON,
    REPO_ROOT,
    TRIAGED_FINDINGS_JSON,
)


def _is_autofixable(finding: dict) -> bool:
    check_id = (finding.get("check_id") or "").strip()
    if not check_id or check_id in AUTOFIX_EXCLUDE_RULES:
        return False
    if AUTOFIX_ALL:
        return True
    return any(check_id.startswith(prefix) for prefix in AUTOFIXABLE_RULE_PREFIXES)


def _dedupe_key(f: dict) -> tuple:
    """Same (path, line, rule) => duplicate."""
    path = f.get("path") or ""
    start = f.get("start") or {}
    line = start.get("line")
    return (path, line, f.get("check_id") or "")


def run() -> dict:
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    if not RAW_FINDINGS_JSON.exists():
        out = {"results": [], "triaged_count": 0, "deduped_count": 0, "filtered_out_count": 0, "raw_count": 0}
        TRIAGED_FINDINGS_JSON.write_text(json.dumps(out, indent=2), encoding="utf-8")
        return out

    data = json.loads(RAW_FINDINGS_JSON.read_text(encoding="utf-8"))
    raw = data.get("results") or []

    # Deduplicate
    seen: set = set()
    deduped: list[dict] = []
    for f in raw:
        k = _dedupe_key(f)
        if k in seen:
            continue
        seen.add(k)
        deduped.append(f)

    # Filter: only auto-fixable
    triaged = [f for f in deduped if _is_autofixable(f)]
    # Only pass through first N findings (1 = fix one error per run)
    triaged = triaged[:MAX_FINDINGS_TO_FIX]
    out = {
        "results": triaged,
        "triaged_count": len(triaged),
        "deduped_count": len(deduped),
        "filtered_out_count": len(deduped) - len(triaged),
        "raw_count": len(raw),
    }
    TRIAGED_FINDINGS_JSON.write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


def main() -> int:
    out = run()
    print(
        f"Triage Agent: {out['raw_count']} raw → {out['deduped_count']} after dedupe → "
        f"{out['triaged_count']} auto-fixable (filtered out: {out['filtered_out_count']})"
    )
    print(f"Output: {TRIAGED_FINDINGS_JSON}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

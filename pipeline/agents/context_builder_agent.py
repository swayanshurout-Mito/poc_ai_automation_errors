"""
Context Builder Agent: prepares secure, rule-aware prompts for the Fix Generation Agent.
Groups triaged findings by file and builds one prompt payload per file.
Input: .pipeline/triaged-findings.json
Output: .pipeline/context-for-fix.json (list of { file, prompt, findings }).
"""
import json
import sys
from pathlib import Path

from pipeline.config import ARTIFACTS_DIR, CONTEXT_JSON, REPO_ROOT, TRIAGED_FINDINGS_JSON


def _rel_path(absolute_path: str) -> str:
    try:
        return str(Path(absolute_path).resolve().relative_to(REPO_ROOT.resolve()))
    except ValueError:
        return absolute_path


def _build_prompt_for_file(rel_path: str, content: str, findings: list[dict]) -> str:
    """Secure, rule-aware prompt: include rule ID and message so the model knows the exact issue."""
    lines = []
    for f in findings:
        line = f.get("start") or {}
        line_num = line.get("line", "?")
        check_id = f.get("check_id", "")
        msg = (f.get("extra") or {}).get("message", "")
        lines.append(f"- Line {line_num}: [{check_id}] {msg}")
    findings_block = "\n".join(lines)

    return f"""Fix the following SAST issues in this file. Apply minimal, safe fixes only.
Preserve behavior. Return ONLY the full corrected file content—no explanation, no markdown fence.

File: {rel_path}

Semgrep findings (rule ID + message):
{findings_block}

Current file content:
```
{content}
```

Return the complete fixed file content (no ``` wrapper):"""


def run() -> list[dict]:
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    if not TRIAGED_FINDINGS_JSON.exists():
        payload = []
        CONTEXT_JSON.write_text(json.dumps({"items": payload}, indent=2), encoding="utf-8")
        return payload

    data = json.loads(TRIAGED_FINDINGS_JSON.read_text(encoding="utf-8"))
    results = data.get("results") or []

    # Group by file (relative path)
    by_file: dict[str, list[dict]] = {}
    for f in results:
        path = f.get("path") or ""
        rel = _rel_path(path)
        by_file.setdefault(rel, []).append(f)

    items = []
    for rel_path, file_findings in by_file.items():
        full_path = REPO_ROOT / rel_path
        if not full_path.exists():
            continue
        content = full_path.read_text(encoding="utf-8", errors="replace")
        prompt = _build_prompt_for_file(rel_path, content, file_findings)
        items.append({
            "file": rel_path,
            "findings": file_findings,
            "prompt": prompt,
        })
    out = {"items": items}
    CONTEXT_JSON.write_text(json.dumps(out, indent=2), encoding="utf-8")
    return items


def main() -> int:
    items = run()
    print(f"Context Builder Agent: {len(items)} file(s) with prompts → {CONTEXT_JSON}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

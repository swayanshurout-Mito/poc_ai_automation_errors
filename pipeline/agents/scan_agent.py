"""
Scan Agent: runs Semgrep and produces structured JSON findings.
Output: .pipeline/semgrep-findings.json (full Semgrep JSON with results, errors, paths).
"""
import json
import subprocess
import sys
from pathlib import Path

from pipeline.config import ARTIFACTS_DIR, RAW_FINDINGS_JSON, SCAN_TARGET


def run(repo_root: Path | None = None) -> dict:
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    target = SCAN_TARGET if repo_root is None else Path(repo_root) / "markitdown"
    if not target.exists():
        target = Path(repo_root or ".").resolve()

    proc = subprocess.run(
        [
            sys.executable, "-m", "semgrep", "scan",
            "--config", "p/python",
            "--config", "p/security-audit",
            "--json", "-o", str(RAW_FINDINGS_JSON),
            str(target),
        ],
        capture_output=True,
        text=True,
        cwd=repo_root or Path(__file__).resolve().parent.parent.parent,
    )
    # Semgrep exits 1 when findings exist; we still want the JSON
    if RAW_FINDINGS_JSON.exists():
        data = json.loads(RAW_FINDINGS_JSON.read_text(encoding="utf-8"))
    else:
        data = {"results": [], "errors": [], "paths": {"scanned": []}}
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    RAW_FINDINGS_JSON.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def main() -> int:
    data = run()
    n = len(data.get("results") or [])
    print(f"Scan Agent: {n} findings written to {RAW_FINDINGS_JSON}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

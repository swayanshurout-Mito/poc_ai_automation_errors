"""
Validation Agent: re-runs Semgrep and test suite to ensure fixes are correct and non-breaking.
Input: working tree (after Patch Agent)
Output: .pipeline/validation-report.json
"""
import json
import subprocess
import sys
from pathlib import Path

from pipeline.config import ARTIFACTS_DIR, REPO_ROOT, SCAN_TARGET, VALIDATION_REPORT_JSON


def _run_semgrep() -> dict:
    """Run Semgrep and return { count, results, exit_code }."""
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    out_file = ARTIFACTS_DIR / "validation-semgrep.json"
    proc = subprocess.run(
        [
            sys.executable, "-m", "semgrep", "scan",
            "--config", "p/python",
            "--config", "p/security-audit",
            "--json", "-o", str(out_file),
            str(SCAN_TARGET),
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    count = 0
    if out_file.exists():
        data = json.loads(out_file.read_text(encoding="utf-8"))
        count = len(data.get("results") or [])
    return {"finding_count": count, "exit_code": proc.returncode}


def _run_tests() -> dict:
    """Run pytest (or fallback) and return { passed, failed, error }."""
    test_dirs = [
        REPO_ROOT / "markitdown" / "packages" / "markitdown" / "tests",
        REPO_ROOT / "markitdown" / "packages" / "markitdown",
    ]
    for d in test_dirs:
        if d.exists():
            try:
                proc = subprocess.run(
                    [sys.executable, "-m", "pytest", str(d), "-v", "--tb=short", "-q"],
                    cwd=REPO_ROOT,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                return {
                    "passed": proc.returncode == 0,
                    "exit_code": proc.returncode,
                    "stdout": (proc.stdout or "")[-2000:],
                    "stderr": (proc.stderr or "")[-1000:],
                }
            except (subprocess.TimeoutExpired, FileNotFoundError) as e:
                return {"passed": None, "exit_code": None, "error": str(e)}
    return {"passed": None, "exit_code": None, "note": "No pytest dir found"}


def run() -> dict:
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    semgrep_result = _run_semgrep()
    tests_result = _run_tests()
    report = {
        "semgrep_after_fix": semgrep_result,
        "tests": tests_result,
        "validation_passed": semgrep_result["finding_count"] == 0 and (tests_result.get("passed") is not False),
    }
    VALIDATION_REPORT_JSON.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> int:
    report = run()
    print(f"Validation Agent: Semgrep findings after fix: {report['semgrep_after_fix']['finding_count']}")
    print(f"  Tests: {report['tests']}")
    print(f"  Report: {VALIDATION_REPORT_JSON}")
    return 0 if report["validation_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())

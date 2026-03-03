"""
Patch Agent: creates fix branch, stages and commits all changes (from Fix Generation Agent).
Does not push; PR Agent will push and create the PR.
"""
import subprocess
import sys
from pathlib import Path

from pipeline.config import REPO_ROOT


def run(branch: str = "fix/sast-auto-fixes") -> bool:
    """Create branch, add, commit. Returns True if commit was made."""
    try:
        subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=REPO_ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError:
        return False
    out = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    if not out.stdout.strip():
        return False
    subprocess.run(["git", "checkout", "-b", branch], cwd=REPO_ROOT, check=True, capture_output=True)
    subprocess.run(["git", "add", "-A"], cwd=REPO_ROOT, check=True, capture_output=True)
    subprocess.run(
        ["git", "commit", "-m", "fix: apply SAST auto-fixes (pipeline)"],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
    )
    return True


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--branch", default="fix/sast-auto-fixes")
    args = ap.parse_args()
    try:
        committed = run(branch=args.branch)
        print(f"Patch Agent: {'committed on ' + args.branch if committed else 'no changes to commit'}")
        return 0
    except subprocess.CalledProcessError as e:
        print(f"Patch Agent error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

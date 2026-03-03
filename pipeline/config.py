"""Pipeline config: paths, artifact names, auto-fixable rule allowlist."""
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS_DIR = REPO_ROOT / ".pipeline"
SCAN_TARGET = REPO_ROOT / "markitdown"

# Artifact paths (inputs/outputs between agents)
RAW_FINDINGS_JSON = ARTIFACTS_DIR / "semgrep-findings.json"
TRIAGED_FINDINGS_JSON = ARTIFACTS_DIR / "triaged-findings.json"
CONTEXT_JSON = ARTIFACTS_DIR / "context-for-fix.json"
VALIDATION_REPORT_JSON = ARTIFACTS_DIR / "validation-report.json"
PR_BODY_FILE = ARTIFACTS_DIR / "pr-body.md"

# Rule IDs we consider safe to auto-fix (subset of p/python, p/security-audit).
# Add more as you validate them. Use prefix match.
AUTOFIXABLE_RULE_PREFIXES = (
    "python.lang.security.audit",
    "python.lang.security.injection",
    "python.requests.security",
    "python.django.security",
    "generic.secrets.",
    "python.flask.security",
)
# Set to True to attempt auto-fix for all findings (PoC); otherwise use allowlist below.
AUTOFIX_ALL = True

# Exact rule IDs to exclude even if prefix matches (e.g. need human judgment)
AUTOFIX_EXCLUDE_RULES = frozenset(
    {
        # "python.lang.security.audit.some-rule",  # example
    }
)

# Triage: only pass through this many findings (1 = one error fixed per run; increase later)
MAX_FINDINGS_TO_FIX = 1

# Fix Generation: max files to fix (usually 1 when MAX_FINDINGS_TO_FIX is 1)
MAX_FILES_TO_FIX = 1

# Rate limiting: seconds to wait after each LLM call (avoids API rate limits)
LLM_RATE_LIMIT_DELAY_SECONDS = 2.0

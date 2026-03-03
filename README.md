# poc_ai_automation_errors

PoC: **Agentic SAST remediation** — Semgrep → triage → context → Claude fixes → validation → PR (human review before merge).

## Agentic pipeline (recommended)

```
Git Push
   ↓
Scan Agent (Semgrep)     →  .pipeline/semgrep-findings.json
   ↓
Triage Agent            →  Deduplicate + filter auto-fixable only  →  .pipeline/triaged-findings.json
   ↓
Context Builder Agent   →  Rule-aware prompts per file             →  .pipeline/context-for-fix.json
   ↓
Fix Generation Agent    →  Claude/OpenAI produces patches          →  applied to working tree
   ↓
Patch Agent             →  Branch fix/sast-auto-fixes, commit
   ↓
Validation Agent        →  Re-run Semgrep + tests                  →  .pipeline/validation-report.json
   ↓
PR Agent                →  Push + gh pr create (summary + validation in body)
```

**Run the full pipeline:**

```bash
python3 -m pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...
gh auth login   # for PR creation

python3 run_pipeline.py
```

**Note:** Semgrep is invoked as `python3 -m semgrep`, so it works even when `/Library/Frameworks/Python.framework/Versions/3.13/bin` is not on your PATH. To avoid dependency conflicts (e.g. protobuf with other tools), use a venv: `python3 -m venv .venv && source .venv/bin/activate` then `pip install -r requirements.txt`.

Artifacts live under `.pipeline/` (gitignored). Each agent can also be run standalone from `pipeline/agents/` (e.g. `python3 -m pipeline.agents.scan_agent`).

| Agent | Role |
|-------|------|
| **Scan** | Runs Semgrep (p/python, p/security-audit), outputs structured JSON. |
| **Triage** | Deduplicates by (path, line, rule); filters to auto-fixable rules (config: `pipeline/config.py`). |
| **Context Builder** | Groups findings by file; builds secure, rule-aware prompts for the LLM. |
| **Fix Generation** | Calls Claude (or OpenAI) to generate minimal fixes; writes corrected file content. |
| **Patch** | Creates branch `fix/sast-auto-fixes`, stages and commits all changes. |
| **Validation** | Re-runs Semgrep and pytest; records whether findings are resolved and tests pass. |
| **PR** | Pushes branch, creates PR with structured summary and validation results (human review before merge). |

---

## Repo

- **Target code:** `markitdown/` (Microsoft MarkItDown — converts files to Markdown).
- **Default GitHub repo:** `https://github.com/swayanshurout-Mito/poc_ai_automation_errors.git`

---

## Legacy: single-script flow (push → SAST → auto-fix → PR)

One command: push to GitHub, run SAST, generate fixes with an LLM, and open a PR.

### Prerequisites

1. **Python 3** and pip:
   ```bash
   python3 -m pip install -r requirements.txt
   ```
   (Installs `semgrep`, `anthropic`, `openai`.)

2. **API key** (one of):
   - `export ANTHROPIC_API_KEY=sk-ant-...` (Claude)
   - `export OPENAI_API_KEY=sk-...` (GPT-4o)

3. **GitHub CLI** (for creating the PR):
   ```bash
   brew install gh   # macOS
   gh auth login
   ```

### Run full automation

```bash
./scripts/full_automation.sh
```

This will:

1. **Push to GitHub** — init git (if needed), add README, commit, `git push -u origin main` to `poc_ai_automation_errors`.
2. **Run SAST** — Semgrep with `p/python` and `p/security-audit` on `markitdown/`, write `semgrep-findings.json`.
3. **Auto-fix** — For each finding, call Claude or OpenAI to generate a minimal fix and apply it to the repo.
4. **Create PR** — Branch `fix/sast-auto-fixes`, commit changes, push, then `gh pr create` so you get a PR with all fixes.

Override repo URL:

```bash
REPO_URL=https://github.com/your-org/your-repo.git ./scripts/full_automation.sh
```

Override LLM (default: Anthropic if `ANTHROPIC_API_KEY` set, else OpenAI):

```bash
# Use OpenAI instead
OPENAI_API_KEY=sk-... ./scripts/full_automation.sh
```

**First time:** Create an empty repo on GitHub named `poc_ai_automation_errors` (or set `REPO_URL` to your repo), then run the script. If the repo already has content, the script will push from the current branch.

---

## Quick start

### 1. Install Semgrep

If `pip` isn’t on your PATH, use Python’s module form:

```bash
python3 -m pip install semgrep
```

Or, if you use a venv, activate it first then: `pip install semgrep`.

### 2. Run SAST and get JSON findings

```bash
./scripts/run_semgrep.sh
```

This scans `markitdown/` with Semgrep rules `p/python` and `p/security-audit`, and writes:

- **`semgrep-findings.json`** — machine-readable results for Cursor/Claude.

### 3. Auto-fix with Cursor / Claude

1. Open this project in Cursor.
2. Open `semgrep-findings.json` (or paste the relevant findings).
3. In chat, ask Cursor to fix the reported issues, e.g.:

   > "Fix the SAST issues in this repo. Here are the Semgrep findings: [paste findings or reference semgrep-findings.json]"

4. Cursor/Claude will suggest (or apply) code changes for each finding.

### Manual Semgrep commands

```bash
# Human-readable scan
semgrep scan --config p/python --config p/security-audit markitdown/

# JSON output for tooling
semgrep scan --config p/python --config p/security-audit --json -o semgrep-findings.json markitdown/
```

## Flow

```
Semgrep scan → semgrep-findings.json → Cursor/Claude → suggested code fixes
```

## Files

| File | Purpose |
|------|--------|
| `scripts/run_semgrep.sh` | Run Semgrep and write `semgrep-findings.json` |
| `.semgrep.yaml` | Placeholder; CLI uses `--config p/python` |
| `semgrep-findings.json` | Generated by script; feed into Cursor for auto-fix |
| `CURSOR_AUTOFIX_PROMPT.md` | Ready-to-use Cursor chat prompt for auto-fix |

**Note:** Run `./scripts/run_semgrep.sh` locally (requires `pip install semgrep`) to populate `semgrep-findings.json`. Then use `CURSOR_AUTOFIX_PROMPT.md` in Cursor to fix the reported issues.

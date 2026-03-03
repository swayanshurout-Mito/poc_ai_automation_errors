# Cursor auto-fix prompt (Semgrep SAST)

After running `./scripts/run_semgrep.sh`, open **Cursor Chat** and use a prompt like:

---

**Copy-paste this (then attach or paste your findings):**

> Fix the SAST issues reported by Semgrep in this repo. The findings are in `semgrep-findings.json` (or paste the relevant `results` array below). For each finding, apply the suggested fix or a safe equivalent (parameterized queries for SQL, no `shell=True` for subprocess, no hardcoded secrets, etc.). Preserve behavior where possible.

---

**If you paste findings inline**, use this format so the model sees path, rule, message, and code:

- **path:** `markitdown/packages/.../file.py`
- **rule:** rule id from Semgrep
- **message:** Semgrep’s message
- **code snippet** (optional)

Then ask: “Fix the above SAST findings in the repo.”

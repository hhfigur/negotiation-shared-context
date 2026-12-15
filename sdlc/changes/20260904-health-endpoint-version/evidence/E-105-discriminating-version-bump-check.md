# AC-001 discriminating evidence: proves the value is read dynamically, not hardcoded

Producer: implement-change skill, session 2026-09-07
Purpose: `package.json`'s version happens to already equal the old hardcoded literal (`1.0.0`),
so a same-value check alone cannot distinguish "reads package.json" from "still hardcoded."
This check temporarily changes `package.json`'s version, observes the response change, then
reverts it exactly — this is the discriminating test recommended by
`.claude/rules/backend-tests.md` ("demonstrate that ... discriminates ... whenever safely
possible").

## Procedure and result

1. Baseline (dev server running, `package.json` at `"version": "1.0.0"`):
   `curl http://localhost:3001/api/health` → `"version":"1.0.0"`
2. Edited `package.json:3` to `"version": "1.0.0-verify-check"`.
3. Restarted the dev server (module-load-time read, so a restart is required to pick up the change
   — expected per BE-01's design, not a defect).
4. `curl http://localhost:3001/api/health` → `{"status":"ok","version":"1.0.0-verify-check","timestamp":"2026-09-07T09:48:02.277Z"}`
   — **response value changed to match the edited package.json, confirming dynamic resolution.**
5. Reverted `package.json:3` to `"version": "1.0.0"`.
6. `git diff --stat package.json` → empty (confirmed exact revert, no residual change).
7. Restarted the dev server again; `curl` → `"version":"1.0.0"` (confirmed restoration, see E-103).

## Result

PASS — the endpoint's `version` field is confirmed to genuinely track `package.json`'s
`"version"` field rather than a coincidentally-matching hardcoded literal. `package.json` was
left in its original, unmodified state (verified via empty `git diff --stat`).

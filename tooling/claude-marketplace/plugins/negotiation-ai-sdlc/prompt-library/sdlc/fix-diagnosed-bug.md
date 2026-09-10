---
template_id: fix-diagnosed-bug
version: "1.0.0"
stage_contract_revision: "26f4d1b0715389f0c73381f5c4e5b4e7f7c4c43e"
---

## Stage purpose

Apply the smallest effective, authorized remediation for a diagnosed bug: preserve or add the
regression test, apply the fix within the accepted boundary, and re-run the regression and
adjacent non-regression checks — no broader change than `debug-evidence.md` authorized.

## Selected embedded context

`debug-evidence.md` fix_authorized: {{context:debug-evidence.md:fix_authorized}}

## Referenced canonical paths

- `references/REPOSITORY_RESOLUTION.md`
- `references/DEBUG_PROTOCOL.md`
- `references/GATE_MODEL.md`
- `references/EVIDENCE_STANDARD.md`
- The accepted intent, specification, fix plan, and `debug-evidence.md` for this change
- The target repository's own `CLAUDE.md`/`AGENTS.md` and scoped `.claude/rules/`

## Constraints

Per `GATE_MODEL.md`'s Diagnosis gate having already passed (`fix_authorized: true`):
remediation is authorized only within the exact, bounded scope `debug-evidence.md` recorded.
Do not broaden the fix, and preserve the causal-mechanism-before-and-after comparison the
paired Skill's workflow requires.

## Required action

Invoke `/negotiation-ai-sdlc:fix-diagnosed-bug` with the change ID. This stage directly
reads/writes the target repository itself — no read-only agent is delegated to, per the
paired Skill's own workflow.

## Stop condition / human gate

Executes only the authorized, bounded remediation; still requires explicit human execution.

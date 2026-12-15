---
template_id: capture-intent
version: "1.0.0"
stage_contract_revision: "26f4d1b0715389f0c73381f5c4e5b4e7f7c4c43e"
---

## Stage purpose

Capture or update the problem/opportunity, desired outcome, scope, constraints, affected
users, and outcome measures for this change as an accepted `intent.md`, before any
Specification or Plan work begins. For a brand-new change, no upstream artifact is required.

## Selected embedded context

None declared for this stage.

## Referenced canonical paths

- `references/REPOSITORY_RESOLUTION.md`
- `references/ARTIFACT_CONTRACT.md`
- `references/GATE_MODEL.md`
- `sdlc/templates/intent.md` (canonical template)

## Constraints

Per `GATE_MODEL.md`'s Intent gate: pass only when the problem or opportunity, desired outcome,
scope, constraints, affected users, measures, assumptions, and unresolved questions are
explicit and a named owner accepts the artifact. Never infer acceptance from silence or a
chat statement without persistence.

## Required action

Invoke `/negotiation-ai-sdlc:capture-intent` with the change ID (or `NEW` for a new change)
and the source material for the problem/opportunity. Review the resulting draft `intent.md`
before deciding whether to accept it.

## Stop condition / human gate

Draft/update `intent.md` only; no `spec.md`, no implementation, no self-accept.

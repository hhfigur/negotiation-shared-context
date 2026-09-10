---
template_id: create-plan
version: "1.0.0"
stage_contract_revision: "26f4d1b0715389f0c73381f5c4e5b4e7f7c4c43e"
---

## Stage purpose

Produce an evidence-based implementation plan for the smallest architecture that satisfies
the accepted `intent.md` and `spec.md` — exact repository workstreams, sequence, tests,
risks, rollback, and rejected alternatives — reviewed independently by `plan-critic` before
this Plan is offered for owner acceptance.

## Selected embedded context

`intent.md` status: {{context:intent.md:status}}
`spec.md` status: {{context:spec.md:status}}

## Referenced canonical paths

- `references/REPOSITORY_RESOLUTION.md`
- `references/ARTIFACT_CONTRACT.md`
- `references/GATE_MODEL.md`
- `references/EVIDENCE_STANDARD.md`
- `references/TRACEABILITY.md`
- The accepted `intent.md` and `spec.md` for this change (full bodies)

## Constraints

Per `GATE_MODEL.md`'s Plan gate: pass only when the specification is accepted; current-state
evidence supports the approach; repository workstreams, sequence, exact paths or bounded
discovery, tests, risks, rollback, observability, and rejected options are explicit; and a
named owner accepts the artifact.

## Required action

Invoke `/negotiation-ai-sdlc:create-plan` with the change ID. The Skill delegates read-only
research to `codebase-researcher` for every affected repository and independent review to
`plan-critic` as part of its own workflow. Review the resulting draft `plan.md` and critic
findings before deciding whether to accept it.

## Stop condition / human gate

Draft `plan.md` only, run `plan-critic`; no implementation, no self-accept.

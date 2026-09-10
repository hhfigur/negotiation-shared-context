---
template_id: create-spec
version: "1.0.0"
stage_contract_revision: "26f4d1b0715389f0c73381f5c4e5b4e7f7c4c43e"
---

## Stage purpose

Translate the accepted `intent.md` into a testable Specification: functional and
non-functional requirements, interfaces, data ownership, AI behavior where relevant, policy
assessment, and acceptance criteria — reviewed independently by `spec-critic` before this
Specification is offered for owner acceptance.

## Selected embedded context

`intent.md` status: {{context:intent.md:status}}

## Referenced canonical paths

- `references/REPOSITORY_RESOLUTION.md`
- `references/ARTIFACT_CONTRACT.md`
- `references/GATE_MODEL.md`
- `references/POLICY_APPLICATION.md`
- The accepted `intent.md` for this change (full body)

## Constraints

Per `GATE_MODEL.md`'s Specification gate: pass only when intent is accepted; requirements and
acceptance criteria are testable; interfaces, data, authorization, errors, and relevant policy
implications are explicit; and a named owner accepts the artifact. Repository-context reads
during this stage are read-only and scoped to what `spec-critic`'s independent review requires.

## Required action

Invoke `/negotiation-ai-sdlc:create-spec` with the change ID. The Skill delegates read-only
codebase research to `codebase-researcher` and independent review to `spec-critic` as part of
its own workflow. Review the resulting draft `spec.md` and critic findings before deciding
whether to accept it.

## Stop condition / human gate

Draft `spec.md` only, run `spec-critic`; no `plan.md`, no implementation, no self-accept.

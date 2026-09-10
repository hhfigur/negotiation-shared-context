---
template_id: review-change
version: "1.0.0"
stage_contract_revision: "26f4d1b0715389f0c73381f5c4e5b4e7f7c4c43e"
---

## Stage purpose

Independently review the implemented, verified change: policy assessment, traceability
mapping, and a gate recommendation — recorded as `review.md`, without editing implementation,
tests, or any accepted upstream artifact.

## Selected embedded context

`verification.md` result: {{context:verification.md:result}}

## Referenced canonical paths

- `references/REPOSITORY_RESOLUTION.md`
- `references/ARTIFACT_CONTRACT.md`
- `references/GATE_MODEL.md`
- `references/ASSURANCE_BOUNDARY.md`
- `references/POLICY_APPLICATION.md`
- `references/EVIDENCE_STANDARD.md`
- `references/TRACEABILITY.md`
- The accepted artifacts, implementation revision, repository review contract, and
  applicable approved policies for this change

## Constraints

Per `GATE_MODEL.md`'s Review gate: pass only when an independent reviewer has no unresolved
blocker or high-severity issue unless a named owner explicitly accepts the risk according to
approved governance. This stage is read-only per `ASSURANCE_BOUNDARY.md`. A stale or
inconsistent *other* lifecycle artifact noticed during review is recorded as a finding here,
never corrected in this same invocation.

## Required action

Invoke `/negotiation-ai-sdlc:review-change` with the change ID. The Skill delegates
implementation review to the read-only `change-reviewer` agent and an end-to-end mapping
check to the read-only `traceability-auditor` agent as part of its own workflow.

## Stop condition / human gate

Read-only; `review.md` only.

---
template_id: verify-change
version: "1.0.0"
stage_contract_revision: "26f4d1b0715389f0c73381f5c4e5b4e7f7c4c43e"
---

## Stage purpose

Independently verify a defined implementation revision against the accepted `plan.md`,
acceptance criteria, tests, and relevant evidence — recorded as `verification.md`, without
altering the implementation or any accepted upstream artifact.

## Selected embedded context

`plan.md` status: {{context:plan.md:status}}

## Referenced canonical paths

- `references/REPOSITORY_RESOLUTION.md`
- `references/ARTIFACT_CONTRACT.md`
- `references/GATE_MODEL.md`
- `references/ASSURANCE_BOUNDARY.md`
- `references/EVIDENCE_STANDARD.md`
- `references/TRACEABILITY.md`
- The accepted artifacts, implementation reference, repository instructions, and evidence
  produced by implementation for this change

## Constraints

Per `GATE_MODEL.md`'s Verification gate: pass only when an independent verifier evaluates the
accepted criteria and relevant quality checks against a defined implementation revision and
records failures, unavailable checks, and limitations honestly. This stage is read-only per
`ASSURANCE_BOUNDARY.md` — the orchestrating session, not only the delegated agent, must not
change source, tests, implementation, dependencies, or any accepted upstream artifact while
performing this stage.

## Required action

Invoke `/negotiation-ai-sdlc:verify-change` with the change ID and the implementation
reference (branch, commit, or PR). The Skill delegates all implementation assessment and
command execution to the read-only `verifier` agent as part of its own workflow.

## Stop condition / human gate

Read-only; `verification.md` only, no fixes.

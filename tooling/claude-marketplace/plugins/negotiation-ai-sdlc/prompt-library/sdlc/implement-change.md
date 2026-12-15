---
template_id: implement-change
version: "1.0.0"
stage_contract_revision: "26f4d1b0715389f0c73381f5c4e5b4e7f7c4c43e"
---

## Stage purpose

Implement exactly the accepted `plan.md` in its target repository/repositories: the smallest
coherent change, discriminating tests at the appropriate level, and required evidence — no
broader scope than the accepted plan authorizes.

## Selected embedded context

`plan.md` status: {{context:plan.md:status}}

## Referenced canonical paths

- `references/REPOSITORY_RESOLUTION.md`
- `references/ARTIFACT_CONTRACT.md`
- `references/GATE_MODEL.md`
- `references/EVIDENCE_STANDARD.md`
- `references/TRACEABILITY.md`
- The accepted `plan.md` for this change (full body)
- The target repository's own `CLAUDE.md`/`AGENTS.md` and scoped `.claude/rules/`

## Constraints

Per `GATE_MODEL.md`'s Plan gate having already passed for this change: implementation is
authorized only within the accepted plan's scope. A material deviation (new repository,
interface, data store, dependency, migration, user journey, acceptance criterion, or policy
impact) must stop before proceeding and go back through Specification/Plan for acceptance,
not be implemented under this stage's authority.

## Required action

Invoke `/negotiation-ai-sdlc:implement-change` with the change ID. This is the one stage
where the executing session directly reads/writes the target repository itself — no read-only
agent is delegated to for this stage, per the paired Skill's own workflow.

## Stop condition / human gate

Executes only the approved plan's scope; still requires the human to explicitly run this
generated prompt — generation itself never implements.

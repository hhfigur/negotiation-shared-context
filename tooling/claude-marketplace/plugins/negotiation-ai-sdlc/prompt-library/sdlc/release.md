---
template_id: release
version: "1.0.0"
stage_contract_revision: "26f4d1b0715389f0c73381f5c4e5b4e7f7c4c43e"
---

## Stage purpose

Draft the release record — exact revisions, rollout, entry evidence, observability, rollback
procedure, residual risks, and a release decision — from the already-recorded review outcome.
This is a template-only stage: no dedicated `prepare-release` lifecycle Skill exists, and this
capability does not create one.

## Selected embedded context

`review.md` gate_recommendation: {{context:review.md:gate_recommendation}}

## Referenced canonical paths

- `references/REPOSITORY_RESOLUTION.md`
- `references/ARTIFACT_CONTRACT.md`
- `references/GATE_MODEL.md`
- The accepted `review.md` for this change (full body), and `sdlc/templates/release.md`
  (canonical release template)

## Constraints

Per `GATE_MODEL.md`'s Release gate: pass only when the exact revisions, verification and
review results, deployment and rollback procedure, observability, control bands, residual
risks, and decision owner are recorded. Drafting this record is not itself a release
decision — the named owner's decision remains a separate, explicit act. This stage never
deploys anything.

## Required action

Because no `prepare-release` Skill exists, draft `release.md` directly from the canonical
template and this change's accepted `review.md`, following the fields `GATE_MODEL.md`'s
Release gate requires. Present the draft to the owner for their explicit release decision.

## Stop condition / human gate

Drafts `release.md` only; never deploys, never a substitute for the Release gate's own owner
decision.

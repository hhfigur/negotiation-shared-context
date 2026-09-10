---
template_id: diagnose-bug
version: "1.0.0"
stage_contract_revision: "26f4d1b0715389f0c73381f5c4e5b4e7f7c4c43e"
---

## Stage purpose

Run an evidence-first diagnosis for a reported bug or incident: reproduction, competing
hypotheses, discriminating tests, causal chain, confidence, and a regression-test strategy —
recorded as `debug-evidence.md`, without modifying implementation code.

## Selected embedded context

None declared for this stage.

## Referenced canonical paths

- `references/REPOSITORY_RESOLUTION.md`
- `references/DEBUG_PROTOCOL.md`
- `references/EVIDENCE_STANDARD.md`
- `references/GATE_MODEL.md`
- The canonical `debug-evidence.md` template and any relevant accepted artifacts

## Constraints

Per `GATE_MODEL.md`'s Diagnosis gate (and its deterministic-remediation fast path, where every
listed criterion is satisfied and a named owner explicitly authorizes skipping full
hypothesis-driven diagnosis with rationale): reproduction was attempted, raw evidence exists,
competing hypotheses were evaluated (or the fast path's conditions are met), the root-cause
conclusion is supported or uncertainty is explicit, and a discriminating regression-test
strategy exists. This stage is read-only per `ASSURANCE_BOUNDARY.md` — it must not modify
implementation, tests, or configuration.

## Required action

Invoke `/negotiation-ai-sdlc:diagnose-bug` with the change ID and the symptom or evidence
path. The Skill delegates technical diagnosis to the read-only `root-cause-analyst` agent as
part of its own workflow.

## Stop condition / human gate

Read-only; produces `debug-evidence.md` only, never a fix.

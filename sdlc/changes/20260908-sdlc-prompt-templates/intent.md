---
artifact: intent
schema_version: 1
change_id: "20260908-sdlc-prompt-templates"
title: "SDLC Prompt Template Generation"
status: accepted
owner: "Maik"
originator: "Maik"
created: "2026-09-08"
updated: "2026-09-08"
accepted_by: "Maik"
accepted_at: "2026-09-08"
supersedes: []
tags: ["governance", "tooling", "negotiation-ai-sdlc"]
---

# Intent: SDLC Prompt Template Generation

## Problem or opportunity

**Observed (originator's account):** The AI-native SDLC lifecycle Skills (`negotiation-ai-sdlc`
plugin) correctly enforce gates and produce canonical artifacts, but each lifecycle-stage
invocation still requires the owner to manually assemble a detailed execution prompt from
scratch. During the pilot change (`20260904-health-endpoint-version`) and the shared-context
consolidation work, this manual assembly repeatedly required restating: change ID, accepted
upstream artifacts, scope, owner decisions, constraints, repository boundaries, canonical API
ownership, lifecycle stop conditions, and verification/review expectations.

**Interpretation (originator):** This produces repeated manual work, prompt inconsistency, risk
of omitting already-accepted decisions, risk of drawing on stale context, unnecessary reliance
on conversational history rather than canonical artifacts, and reduced reproducibility.

**Note on evidence confidence:** This account is the originator's direct, first-hand experience
of the pilot and consolidation sessions; it is not backed by an independent count or log of how
often reassembly happened or how much time it cost. Treated as Medium-confidence, self-reported
evidence — see E-001. Per owner decision (2026-09-08), this Intent does not require a
quantitative baseline to be accepted — see Success criteria below.

## Desired outcome

Given a change ID and a lifecycle stage, the SDLC should be able to deterministically generate
a ready-to-execute prompt from a version-controlled template, automatically incorporating the
accepted outputs of prior lifecycle stages for that change and the relevant repository/
governance context — so the owner no longer manually reconstructs this context by hand for
each stage. Generating a prompt and executing it remain two separate, explicit actions; nothing
here authorizes automatic execution of a generated prompt.

This is a capability description, not a design: the concrete file layout and generation
interface referenced by the originator (e.g. a `prompt-library/`-style structure, a
`generate_prompt(change_id, stage)`-style interface) remain illustrative material, not decided
here. Specification and Plan determine the actual design, subject to the packaging and scope
boundaries resolved below.

## Affected users and stakeholders

- `Maik (owner/originator)`: primary beneficiary — removes repeated manual prompt assembly and
  the risk of omitting accepted decisions or using stale context.
- `Future collaborators operating the shared-context SDLC`: benefit from consistent,
  reproducible, auditable stage prompts instead of ad hoc reconstruction.
- `negotiation-ai-sdlc lifecycle Skills and assurance agents`: not replaced or altered in their
  gate-enforcement behavior; this capability ships inside the same plugin, alongside them (see
  Packaging decision below).

## Current evidence and baseline

| Evidence ID | Observation | Source | Confidence |
|---|---|---|---|
| E-001 | During the pilot change and the shared-context consolidation, stage prompts had to repeatedly restate change ID, accepted upstream artifacts, scope, owner decisions, constraints, repo boundaries, canonical API ownership, stop conditions, and verification/review expectations by hand | Originator's direct account of this session's and the pilot's history (not independently logged/counted) | Medium |
| E-002 | Two pre-existing, non-SDLC-plugin static prompt-template documents already exist in this repository performing a related but narrower function: `docs/claude-code-prompt-templates.md` (Refactor Control Tower, Template 1/2 — manual `[PLACEHOLDER]` fields, no lifecycle-artifact integration) and `docs/delivery/claude-code-prompt-templates-dev.md` (Feature Delivery Controller, Template 1-DEV/2-DEV — extends the former with feature-specific fields, still manual placeholders) | Direct file read, this session | High |
| E-003 | The current `negotiation-ai-sdlc` plugin (v0.1.1) ships 10 lifecycle Skills (`capture-intent`, `create-spec`, `create-plan`, `implement-change`, `diagnose-bug`, `fix-diagnosed-bug`, `verify-change`, `review-change`, `close-change`, `incident-to-intent`) and 6 `assess-*` Skills; none of them is named `prepare-release`, and `registry.yaml`'s `stage_artifacts.release: release.md` has no corresponding Skill today | Direct inspection of `tooling/claude-marketplace/plugins/negotiation-ai-sdlc/skills/` and `sdlc/registry.yaml`, this session | High |

## Scope

### In scope

- A version-controlled Prompt Library, delivered **inside the existing `negotiation-ai-sdlc`
  plugin** (see Packaging decision), providing one template per lifecycle stage for:
  `capture-intent`, `create-spec`, `create-plan`, `implement-change`, `verify-change`,
  `review-change`, `diagnose-bug`, `fix-diagnosed-bug`, and the **Release stage** (a prompt
  template only — see prepare-release decision; this does not include creating or redesigning
  a Release lifecycle Skill).
- A deterministic generation mechanism that, given a change ID and stage, produces an
  executable prompt combining: the stage template, accepted canonical upstream lifecycle
  artifacts for that change, relevant repository context, and applicable governance/rules.
- Templates defining, per stage: purpose, required upstream artifacts, required repository
  context, required owner decisions, applicable lifecycle constraints, required output, the
  stop condition/human gate, and independent critic/assurance behavior where applicable.
- Refusal behavior when prerequisite artifacts or gates are missing or ambiguous.
- Bounded repository-context resolution: canonical shared-context governance/configuration and
  registered repository metadata by default; scoped live reads of `negotiation-buddy`/
  `negotiationcoach-backend` only when a stage's template explicitly declares that context
  class and the stage genuinely requires repository evidence (see Repository-context decision).
- Provenance sufficient to determine, at minimum: template used, template version/revision
  where practical, change ID, stage, upstream artifacts/revisions used, generation timestamp,
  and generator version.
- Keeping generated prompts explicitly non-canonical, disposable, and regenerable; canonical
  lifecycle state remains solely under `sdlc/changes/<change-id>/`.

### Out of scope

- Automatic execution of a generated prompt.
- Automatic gate acceptance or inferred owner acceptance.
- Autonomous progression through lifecycle stages.
- Replacing the existing lifecycle Skills or canonical SDLC artifacts.
- Creating or redesigning a dedicated `prepare-release` lifecycle Skill — remains a separate,
  future governance change (see Owner decision below).
- Deleting, rewriting, or migrating the two legacy static prompt-template documents
  (`docs/claude-code-prompt-templates.md`, `docs/delivery/claude-code-prompt-templates-dev.md`)
  — they are preserved as-is for historical/reference purposes (see Owner decision below).
  Migration is only revisited if Specification later demonstrates a safe, explicit need.
- A separate, parallel prompt-generation product or tooling architecture outside
  `negotiation-ai-sdlc`/shared-context governance (see Owner decision below).
- Broad, unscoped live reads of `negotiation-buddy` or `negotiationcoach-backend` on every
  prompt generation, and any scanning of unrelated sibling applications under
  `/Volumes/MF_extern/app-workspace`.
- Repairing the unrelated `sdlc/templates/traceability.yaml` schema gap discovered during
  Intent capture (missing `evidence`/`risks`/`findings`/`releases`/`outcomes` keys required by
  `validate_change.py`) — explicitly deferred, see Deferred governance defect below.
- Generating arbitrary, general-purpose (non-SDLC-stage) prompts.
- Supporting applications other than Negotiation AI.
- Full low-risk/lightweight lifecycle profiles, `record-outcome`, or any lifecycle workflow
  beyond the nine named stages, unless the Specification/Plan demonstrates architectural
  necessity.
- Deployment automation and outcome/measurement automation.
- Changes to `negotiation-buddy` or `negotiationcoach-backend` product code, unless
  Specification demonstrates a compelling, specific reason.

## Constraints

- Primary repository is `shared-context`; `negotiation-buddy` and `negotiationcoach-backend`
  may be read for context/compatibility analysis only, and only under the bounded
  repository-context rule above — never scanned broadly or by default.
- Generated prompts must never become a competing source of truth: canonical lifecycle state
  stays under `sdlc/changes/<change-id>/`; templates are canonical under the Prompt Library.
  Downstream generation must not modify already-accepted lifecycle artifacts.
- The generator must resolve the canonical change unambiguously (consistent with
  `REPOSITORY_RESOLUTION.md`'s active-change resolution order) and must not infer owner
  acceptance from silence, chat history, or a file's mere existence (`GATE_MODEL.md`).
- Must not use conversational history as the primary source of truth when canonical artifacts
  exist.
- Must preserve the existing read-only boundary during Verification/Review/diagnosis stages
  (`ASSURANCE_BOUNDARY.md`) — a template for those stages must not create a path around it.
- Context inclusion must be deliberate per stage (no blanket embedding of all available
  context); each stage template defines what it requires.
- **Packaging (owner decision):** this capability is delivered inside the existing
  `negotiation-ai-sdlc` plugin and the shared-context SDLC governance model — not as a
  separate, parallel product or tooling architecture. It is subject to the plugin's existing
  versioning and marketplace-release discipline (`plugin.json`/`marketplace.json` semver,
  validated via `claude plugin validate`), the same discipline already exercised during this
  session's shared-context consolidation. Implementation may still use deterministic
  scripts/resources inside the plugin/shared-context where appropriate; the exact mechanism is
  a Specification/Plan decision, not fixed here.

## Success criteria

Per owner decision (2026-09-08): v1 uses qualitative but testable success criteria instead of
an invented numeric baseline. A future quantitative baseline may be added after real-world use,
but is not required to accept this Intent. The capability is successful if, in controlled
validation:

- [ ] The generated prompt incorporates relevant accepted upstream lifecycle decisions without
  manual re-entry.
- [ ] The same canonical change state plus the same template revision produces functionally
  equivalent prompt content (determinism).
- [ ] No generated prompt bypasses lifecycle gates.
- [ ] No accepted owner decision must be manually restated merely because the generator failed
  to retrieve it from canonical artifacts.
- [ ] Generated prompts contain no competing lifecycle source of truth.
- [ ] Generated prompts can be regenerated or discarded without changing canonical SDLC state.
- [ ] Context remains bounded to stage-relevant information rather than dumping all prior
  artifacts.

These criteria are to be exercised, per the originator's own instruction, via at least one
`create-spec`, one `create-plan`, and one `verify-change` prompt generated for a controlled
test change and compared against their canonical inputs — at Verification time for this
capability, not during Intent creation.

## Outcome measures

| Measure | Baseline | Target | Measurement window | Source |
|---|---:|---:|---|---|
| Qualitative pass/fail against the seven Success criteria above | Not applicable — no numeric baseline required for v1 (owner decision, 2026-09-08) | All seven criteria pass in controlled validation | At Verification/Review of this change | Controlled validation exercise (create-spec, create-plan, verify-change prompts for a test change) |

A future quantitative baseline (e.g. manual-edit count per stage invocation) may be added after
real-world use, at the owner's discretion; not required for Intent acceptance.

## Risks and assumptions

| ID | Type | Statement | Validation or mitigation |
|---|---|---|---|
| R-001 | assumption | The generator can determine "accepted" status and gate-passage reliably from existing artifact frontmatter (`status`, `accepted_by`, `accepted_at`) as defined in `ARTIFACT_CONTRACT.md`/`registry.yaml` | Confirm against real artifacts (e.g. the pilot's own `intent.md`/`spec.md`/`plan.md`) at Specification time, including edge cases such as missing fields on legacy/pre-schema artifacts |
| R-002 | risk | Prompt-library templates could drift out of sync with the lifecycle Skills' own `SKILL.md` instructions (dual-maintenance risk), producing generated prompts that contradict what the Skill itself would do | Specification should define a single source of truth for stage purpose/constraints/gates, with the template referencing or deriving from the Skill definition rather than duplicating it independently |
| R-003 | risk | "Include only relevant context, avoid uncontrolled growth" and the repository-context boundary are directional rules without fully mechanical criteria yet | Specification must define concrete, testable per-stage context-inclusion rules and the exact declaration mechanism by which a stage template asserts it needs scoped repository evidence |
| R-004 | risk | A separate, pre-existing schema gap in the canonical `sdlc/templates/traceability.yaml` (missing `evidence`/`risks`/`findings`/`releases`/`outcomes` keys) was discovered during this Intent's drafting | **Explicitly out of scope for this change** — see Deferred governance defect below. This change's own change-local `traceability.yaml` already includes the required keys and is valid. |

**Resolved (owner decisions, 2026-09-08 — no longer open):**
- Legacy static prompt-template documents: disposition **LEGACY / SUPERSEDED_FOR_NEW_SDLC**,
  preserved as-is, not canonical for new SDLC-managed work. See Scope.
- Packaging: inside `negotiation-ai-sdlc` plugin, no parallel architecture. See Constraints.
- `prepare-release` Skill creation: out of scope for this change. See Scope.
- Repository-context scope: bounded to canonical shared-context metadata by default, scoped
  live reads only when a stage explicitly declares that need. See Scope/Constraints.
- Outcome measurement: qualitative testable criteria for v1, no invented numeric baseline
  required. See Success criteria.

## Deferred governance defect (explicitly out of scope for this change)

`sdlc/templates/traceability.yaml` (the canonical template used to seed every new change's
`traceability.yaml`) is missing the `evidence`, `risks`, `findings`, `releases`, and `outcomes`
top-level keys that `sdlc/scripts/validate_change.py` requires. This was discovered while
drafting this Intent's own `traceability.yaml`, which required adding those keys by hand to
pass structural validation.

Per owner decision (2026-09-08): this defect is **not** fixed as part of this change, and this
change does not expand scope into repairing it. It is recorded here, in this change's own risk
register (R-004 above), as the reference record of the defect pending a separate governance
backlog entry — no dedicated shared-context tooling/governance backlog currently exists (the
existing `docs/audits/refactor-backlog.md` / `product/audit/refactor-backlog.md` RFB/AR
registries are explicitly scoped to `negotiation-buddy`/`negotiationcoach-backend` product
refactors, not shared-context's own tooling). The owner should decide where this should be
formally tracked going forward.

## Open questions

None remaining — all five resolved by owner decision on 2026-09-08 (see Resolved list under
Risks and assumptions, and the corresponding Scope/Constraints/Success-criteria updates above).

## Intent acceptance checklist

- [x] Problem or opportunity is supported by evidence. *(qualitative, self-reported — see E-001; owner decision confirms this is sufficient for v1)*
- [x] Desired outcome is observable or measurable. *(qualitative, testable Success criteria — owner decision, 2026-09-08)*
- [x] Scope and non-scope are explicit.
- [x] Constraints and assumptions are separated.
- [x] Affected users and systems are identified at an appropriate level.
- [x] No unsupported implementation choice is embedded as intent. *(illustrative structure kept out of Scope; deferred to Specification/Plan)*
- [x] Open questions have owners or are accepted risks. *(all resolved, none remain open)*

## Decision record

| Date | Decision | Decider | Rationale |
|---|---|---|---|
| 2026-09-08 | ACCEPT | Maik | The Intent is sufficiently clear, bounded and testable. It establishes the need for deterministic, template-driven prompt generation from canonical lifecycle state, preserves human-gate semantics, avoids creating a parallel tooling architecture, and explicitly separates prompt generation from execution. The deferred traceability-template defect remains out of scope for this change. |

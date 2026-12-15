---
artifact: specification
schema_version: 1
change_id: "20260908-sdlc-prompt-templates"
title: "SDLC Prompt Template Generation"
status: accepted
owner: "Maik"
created: "2026-09-08"
updated: "2026-09-08"
intent_status_verified: true
accepted_by: "Maik"
accepted_at: "2026-09-08"
applicable_policies: []
---

# Specification: SDLC Prompt Template Generation

## Source intent

- Canonical intent: `./intent.md`
- Accepted intent version or commit: working-tree (uncommitted; no upstream/remote tracking
  configured for this repository — consistent with the pilot's own `release.md` finding),
  `status: accepted`, `accepted_by: "Maik"`, `accepted_at: "2026-09-08"`, `updated: "2026-09-08"`.
  Verified unchanged immediately before drafting this Specification.

## Context and system boundary

`negotiation-ai-sdlc` (plugin v0.1.1, marketplace `negotiation-ai-local`, currently resolving to
`shared-context/tooling/claude-marketplace`) ships 10 lifecycle Skills and 6 `assess-*` Skills as
Markdown `SKILL.md` files under `tooling/claude-marketplace/plugins/negotiation-ai-sdlc/skills/`,
each with a `## Read first` list of reference docs and a `## Workflow`. `sdlc/scripts/validate_change.py`
is the one existing generator-adjacent script in this repo: stdlib-only, with a hand-written
frontmatter parser (`parse_simple_frontmatter`) that deliberately does not implement full YAML —
this is the only artifact-parsing pattern in the repo and is reused by reference here rather than
duplicated. `sdlc/registry.yaml`'s `stage_artifacts` is the closest existing "one canonical thing
per lifecycle stage" manifest. The two legacy static prompt-template documents
(`docs/claude-code-prompt-templates.md`, `docs/delivery/claude-code-prompt-templates-dev.md`) sit
outside this plugin/registry model entirely (manual `[PLACEHOLDER]` fields, no artifact
integration). See `intent.md` for full problem/outcome framing; not repeated here.

**Boundary:** this capability lives inside `negotiation-ai-sdlc` (owner decision, `intent.md`
Constraints). It touches only `shared-context`. `negotiation-buddy` and `negotiationcoach-backend`
are read-only, scoped, and only when a stage contract (below) explicitly declares that need.

## Functional requirements

| ID | Requirement | Rationale | Priority | Source |
|---|---|---|---|---|
| FR-001 | The Prompt Library uses one canonical discovery manifest (`prompt-library/sdlc/manifest.yaml`, located inside `tooling/claude-marketplace/plugins/negotiation-ai-sdlc/` — see Packaging) mapping each supported stage name to its template file path and template-level metadata (template id, template revision, paired `SKILL.md` reference, declared context classes). The manifest indexes and points; it does not duplicate a template's full contract text. | Mirrors `registry.yaml`'s existing `stage_artifacts` flat-map pattern (research finding #3) rather than inventing a new discovery convention; avoids a second full-contract copy that would itself be a drift source | MUST | Intent Q1 (template registry model) |
| FR-002 | Exactly nine stage templates are supported in v1: `capture-intent`, `create-spec`, `create-plan`, `implement-change`, `verify-change`, `review-change`, `diagnose-bug`, `fix-diagnosed-bug`, and a Release-stage template (manifest key `release`, template-only — no `prepare-release` Skill is created or required). Each stage's required upstream artifacts, required gate state, allowed repository-context classes, required governance context, output prompt type, and stop condition are defined in the **Stage contract** table below and mirrored in the template's own frontmatter. | Establishes one canonical stage contract instead of nine ad hoc ones | MUST | Intent Q2, Non-goals |
| FR-002a | The manifest's stage keys (`capture-intent`, `create-spec`, `create-plan`, `implement-change`, `diagnose-bug`, `fix-diagnosed-bug`, `verify-change`, `review-change`, `release`) are Skill-based, not `registry.yaml`'s `stage_artifacts` keys (`capture`, `define`, `plan`, `diagnose`, `verify`, `review`, `release`, `learn`, `incident`), which use a different vocabulary for overlapping concepts. The explicit reconciliation is fixed in the Registry-key mapping table below; `implement-change` and `fix-diagnosed-bug` intentionally have no distinct `registry.yaml` key of their own, since they do not produce a new canonical artifact type — their state is captured by the `plan`/`diagnose` artifacts they act on. `registry.yaml` itself is not modified by this change. | Prevents the exact kind of second, drift-prone naming surface FR-001 warns against, just applied to keys instead of prose (spec-critic finding) | MUST | spec-critic review |
| FR-003 | Before producing any output, generation resolves the canonical change directory using the same active-change resolution order as `REPOSITORY_RESOLUTION.md` (explicit argument → session's unambiguous active change → `.sdlc/active-change.yaml`), then verifies every artifact the target stage's contract marks required exists and carries the gate-passing status/decision fields `GATE_MODEL.md` defines for that transition (e.g. `create-plan` requires `intent.md` **and** `spec.md` both `status: accepted`; full table below). Any failure produces one of the explicit refusal messages in the Error handling table and **no prompt file is written**. | Prevents generating on stale, missing, or unaccepted upstream state; central safety property from Intent | MUST | Intent Q8, Q12 |
| FR-004 | Generated prompts are written under `sdlc/changes/<change-id>/generated-prompts/<stage>-<generated_at>.md` and are **gitignored by default** (new `.gitignore` entry `sdlc/changes/*/generated-prompts/`, added alongside this capability). A generated prompt may be promoted to tracked evidence only by copying/referencing it through the existing `evidence/` mechanism already established by the pilot (`traceability.yaml`'s `evidence:` list: `id`, `type`, `path_or_url`, `produced_at`, `producer`, `result` — research finding #7) — no new evidence schema is introduced. | Keeps generated prompts inspectable locally immediately after generation, but never a default competing source of truth; makes "regenerate/discard without changing canonical state" literally true (discard costs nothing when gitignored) | MUST | Intent success criteria (regenerable/discardable, no competing source of truth) |
| FR-005 | Every generated prompt embeds a provenance header (in the generated file itself, not a separate side-file) containing: `change_id`, `stage`, `template_id`, `template_revision` (the template file's own `version` field — reusing the `plugin.json`/`marketplace.json` semver convention, not a new scheme), `generator_version` (the installed `negotiation-ai-sdlc` plugin version at generation time), `generated_at` (ISO 8601), and `upstream_artifacts` (a list of `{path, status, accepted_by, accepted_at}` for every artifact actually consulted — this list **is** the gate-state snapshot; no separate snapshot field is added). | Answers Intent's provenance requirement with only fields that have direct operational value; explicitly rejects a separate run-ID or full-artifact content hash for v1 as unneeded | MUST | Intent Q4 |
| FR-006 | Determinism requirement is **semantic/functionally-equivalent**, not byte-identical: regenerating the same stage prompt from unchanged canonical state and an unchanged template revision must produce output that references the identical set of upstream artifacts/sections and states identical constraint/stop-condition text, when compared with the `generated_at`/provenance-timestamp fields excluded from the comparison. Byte-identical equality is explicitly not required (a timestamp field alone would make it untestable, and it would foreclose any later legitimate bounded-summary phrasing variance). | Realistic and testable; matches Intent's own "functionally equivalent" wording rather than over-promising | MUST | Intent Q5 |
| FR-007 | Context inclusion follows three declared tiers, defined per stage in the template (not "include everything"): (a) **always embedded verbatim** — the consulted artifacts' own frontmatter/decision fields, and any single field a `GATE_MODEL.md` gate explicitly requires (e.g. `debug-evidence.md`'s `fix_authorized`/`root_cause_status` for `fix-diagnosed-bug`); (b) **referenced by canonical path, not embedded** — full artifact bodies and governance references (`GATE_MODEL.md`, `ASSURANCE_BOUNDARY.md`, `ARTIFACT_CONTRACT.md`, `POLICY_APPLICATION.md`, applicable policies, repo `CLAUDE.md`/`.claude/rules/`), mirroring the "Read first" pattern every existing `SKILL.md` already uses (research finding #1); (c) **bounded summary** — only when a stage's template explicitly declares a named source section to extract from (e.g. "one-paragraph restated Scope from `spec.md`"), never a free summary of an entire artifact. Full-body embedding of a prior-stage artifact is permitted only as a named, justified per-stage exception (e.g. `verify-change` embedding `spec.md`'s Acceptance Criteria verbatim, since that is the exact thing being verified against). | Directly operationalizes Intent's "do not copy every prior artifact in full" / "avoid uncontrolled growth" without resorting to an unworkable blanket rule | MUST | Intent Q6 |
| FR-008 | Live repository reads of `negotiation-buddy`/`negotiationcoach-backend` occur only when a stage's manifest entry/template declares `context_class: repository_evidence` **and** names the specific repository (and path scope, where practical) to read. Per the Stage contract table above (verified against each Skill's actual workflow, not assumed), only `capture-intent` and the `release` template declare no repository-evidence class; the other seven stages do declare it, but not for a uniform reason: `create-spec`, `create-plan`, `diagnose-bug`, `verify-change`, and `review-change` declare it because their `SKILL.md` workflows mandate delegating to a named read-only agent (`codebase-researcher`, `root-cause-analyst`, `verifier`, `change-reviewer` respectively) that inspects the target repository directly; `implement-change` and `fix-diagnosed-bug` declare it for a different reason — their workflows contain no delegation step at all, and instead instruct the orchestrating session itself to "inspect affected code" / "apply the smallest effective code... change" directly in the target repository. Both are real, existing access patterns this requirement scopes and makes explicit, not a new one it introduces. This distinction is about **generation-time** reads by the generator itself; it does not constrain what the *executed* prompt later instructs the running session to read (that remains governed by the Skill it invokes, unchanged by this capability). No stage, regardless of declaration, may read any sibling directory under `/Volumes/MF_extern/app-workspace` other than `negotiation-buddy`/`negotiationcoach-backend`. | Directly operationalizes the owner's repository-context boundary decision from Intent; corrects an earlier draft that named `create-spec` and `review-change` as examples of stages that never read either application repository, which direct inspection of those Skills' own workflows contradicts (spec-critic finding) | MUST | Intent Q7, Owner decision |
| FR-009 | Every stage template's frontmatter records the exact `SKILL.md` path it is paired with and the git commit hash of that `SKILL.md` file at the time the template was last authored/reviewed (obtained via `git log -1 --format=%H -- <path>`, a read-only, zero-dependency check — not a new frontmatter field added to the Skill file itself; no existing `SKILL.md` is modified, respecting Intent's out-of-scope protection of the lifecycle Skills). Before generating, the generator computes the paired `SKILL.md`'s **current** commit hash the same way; if it differs from the template's recorded hash, the generated prompt's provenance header carries an explicit, machine-detectable `drift_warning: true` field (plus both hash values) — generation is **not blocked**, to avoid false positives on benign edits, but the signal cannot be silently absent. This requires the repository to be a git checkout with history for the `SKILL.md` file, which is already true of `shared-context`. | Directly answers Intent's drift-control risk (R-002) with a mechanism that actually exists today — verified no `SKILL.md` has an `updated`/`version` frontmatter field (an earlier draft of this requirement assumed one that does not exist; spec-critic finding) | MUST | Intent Q10 |
| FR-010 | `docs/claude-code-prompt-templates.md` and `docs/delivery/claude-code-prompt-templates-dev.md` each receive a short, prominent label — `LEGACY / SUPERSEDED_FOR_NEW_SDLC` — added at the top of the file, without deleting either file or altering their substantive content. The label states that the Prompt Library (this capability) is canonical for new SDLC-managed work and that these documents remain for historical/reference use by the (still-active) Refactor Control Tower / Feature Delivery Controller workflows they already serve. | Satisfies the owner's explicit disposition decision without an undocumented, silent relationship between old and new systems | MUST | Intent Q11, Owner decision |
| FR-011 | Generation refuses explicitly (never falls back to conversational history, never emits a partial prompt) for each of: unknown `change_id`; unknown/unsupported stage; missing required upstream artifact; upstream artifact exists but required gate not passed; malformed artifact frontmatter (reusing `validate_change.py`'s existing frontmatter-parsing logic/error shape — no second parser is written); missing template for a supported stage; template manifest entry missing a required field; stage declares `repository_evidence` but no matching entry exists in `registry.yaml.repositories`; template declares an unrecognized context class. Each refusal states which specific check failed and why. | Directly operationalizes Intent's "refuse generation when prerequisites are unmet" / "never use conversational history as the primary source of truth" | MUST | Intent Q12 |
| FR-012 | Generated prompts reference existing traceability by citing `change_id` and the consulted upstream-artifact paths/status in their own provenance header (FR-005); they introduce **no new top-level key** into `traceability.yaml`. A generated prompt promoted to evidence follows the existing `evidence:` entry shape verbatim (FR-004). *(Note on `intent.md`'s R-004: direct re-inspection during this Specification found `sdlc/templates/traceability.yaml` already contains `evidence`/`risks`/`findings`/`releases`/`outcomes` as top-level keys — see the corrected finding below the Functional requirements table.)* | Keeps traceability single-sourced | MUST | Intent Q13, Owner decision |
| FR-013 | Generation never executes the generated prompt, never writes `accepted`/`accepted_by`/`accepted_at` (or any other decision field) into any canonical artifact, never advances any `traceability.yaml` stage pointer, and never treats the act of generation itself as evidence of human approval of anything. The generated file's own header states, in plain language, that running its content is a separate, explicit action the human must take. | Directly operationalizes Intent's human-control non-goals as testable behavior, not aspiration | MUST | Intent Q9 |
| FR-014 | A generated prompt is **valid** when: generation did not refuse; its provenance header (FR-005) is complete; it references every artifact its stage contract requires, embedding only what FR-007's tiers designate as always-embedded; it states its stage's stop-condition/human-gate verbatim or by unambiguous reference; and — for the three controlled-validation prompts named in Intent (one `create-spec`, one `create-plan`, one `verify-change` for a test change) — manual comparison against that test change's actual canonical inputs confirms every accepted decision is surfaced without manual re-entry and nothing contradicts the canonical inputs. | Gives Verification of this capability an unambiguous pass/fail definition | MUST | Intent Q14 / pilot-for-this-capability |

## Correction: `intent.md` R-004 / traceability-template defect is stale

`intent.md` (accepted) records risk `R-004` and a "Deferred governance defect" section stating
`sdlc/templates/traceability.yaml` is missing the `evidence`/`risks`/`findings`/`releases`/
`outcomes` top-level keys `validate_change.py` requires. That was true when Intent was drafted,
against the `migration/ai-native-sdlc` branch state at the time. It is **no longer true**: this
session's shared-context consolidation (a separate, prior change) replaced shared-context's
working tree with `origin/main`'s hardened v0.1.1 content, whose `sdlc/templates/traceability.yaml`
already contains all five keys as unindented top-level lines (`evidence: []`, `risks: []`,
`findings: []`, `releases: []`, `outcomes: []`), satisfying `validate_change.py`'s
`TRACEABILITY_TOP_LEVEL_KEYS` check exactly. Verified by direct read of the current file, not
assumed (spec-critic finding, cross-checked here).

This Specification does not silently edit the accepted `intent.md` to correct this — a material
change to an accepted artifact reopens its gate (`GATE_MODEL.md`), and that decision belongs to
the owner, not to this stage. This is recorded here as a finding for the owner's attention: the
practical effect is that R-004 and the associated out-of-scope carve-out in `intent.md` describe
a defect that does not currently exist in `shared-context`; this change's own `traceability.yaml`
risk entry for R-004 is updated below to reflect the corrected, current-state finding rather than
repeat the now-stale claim.

## Stage contract

Verified against each stage's actual `SKILL.md` workflow (not assumed) — specifically, whether
the Skill delegates to an agent that inspects `negotiation-buddy`/`negotiationcoach-backend`
directly. `context_class: repository_evidence` is declared only where that verification found a
real delegation; this corrects an earlier draft of this table that asserted several stages never
need repository reads without checking (spec-critic finding).

| Stage | Required upstream artifacts (status) | Governance context | Context class | Output type | Stop condition |
|---|---|---|---|---|---|
| `capture-intent` | none required (`NEW`), or existing `intent.md` (any status, for updates) | `GATE_MODEL.md` Intent gate, `ARTIFACT_CONTRACT.md` | none — no repository delegation exists in `capture-intent/SKILL.md` | Intent-drafting prompt | Draft/update `intent.md` only; no `spec.md`, no implementation, no self-accept |
| `create-spec` | `intent.md` (`accepted`) | Intent gate passed, Specification gate criteria, `POLICY_APPLICATION.md` | `repository_evidence` — Skill step 2 mandates delegating to `codebase-researcher` ("do not use repository guesses as requirements") | Specification-drafting prompt | Draft `spec.md` only, run `spec-critic`; no `plan.md`, no implementation, no self-accept |
| `create-plan` | `intent.md` + `spec.md` (both `accepted`) | Specification gate passed, Plan gate criteria | `repository_evidence` — Skill step 1 delegates to `codebase-researcher` "for every affected repository" | Plan-drafting prompt | Draft `plan.md` only, run `plan-critic`; no implementation, no self-accept |
| `implement-change` | `plan.md` (`accepted`) | Plan gate passed | `repository_evidence` — implementation is written in the repository/paths `plan.md` names | Implementation-execution prompt | Executes only the approved plan's scope; still requires the human to explicitly run the generated prompt — generation itself never implements |
| `diagnose-bug` | a bug report or reproduction evidence exists (no formal upstream gate to start diagnosis) | `ASSURANCE_BOUNDARY.md` (read-only), `GATE_MODEL.md` Diagnosis gate criteria | `repository_evidence` — Skill step 4 delegates to `root-cause-analyst`, scoped to the repository the bug report implicates | Diagnosis prompt | Read-only; produces `debug-evidence.md` only, never a fix |
| `fix-diagnosed-bug` | `debug-evidence.md` with `fix_authorized: true` (Diagnosis gate passed) | Diagnosis gate passed | `repository_evidence` — fix is written at the location `debug-evidence.md` names | Fix-execution prompt | Executes only the authorized, bounded remediation; still requires explicit human execution |
| `verify-change` | a defined implementation revision + `plan.md` (`accepted`) | `ASSURANCE_BOUNDARY.md` (read-only), Verification gate criteria | `repository_evidence` — Skill step 2 delegates to `verifier`, which "must inspect the target directly" | Verification prompt | Read-only; `verification.md` only, no fixes |
| `review-change` | `verification.md` (result recorded) | `ASSURANCE_BOUNDARY.md` (read-only), Review gate criteria | `repository_evidence` — Skill step 2 delegates to `change-reviewer` | Review prompt | Read-only; `review.md` only |
| `release` (template only, no Skill) | `review.md` (`gate_recommendation: APPROVE`, or an explicitly accepted risk per governance) | Release gate criteria | none by default — drafts `release.md` from already-recorded verification/review outcomes, not a fresh code inspection | Release-preparation prompt | Drafts `release.md` only; never deploys, never a substitute for the Release gate's own owner decision |

Gate enforcement for `release` does not require a dedicated Skill: the generator checks
`review.md`'s recorded gate state directly against `GATE_MODEL.md`'s Release-gate criteria,
which is a property of reading canonical artifacts, not of having a Skill own the stage.

## Registry-key mapping

| `registry.yaml` `stage_artifacts` key | Prompt Library stage(s) | Note |
|---|---|---|
| `capture` | `capture-intent` | 1:1 |
| `define` | `create-spec` | 1:1 (different name, same artifact: `spec.md`) |
| `plan` | `create-plan` | 1:1 (different name, same artifact: `plan.md`) |
| `diagnose` | `diagnose-bug`, `fix-diagnosed-bug` | Both act on the same `debug-evidence.md`; `fix-diagnosed-bug` has no separate registry key |
| `verify` | `verify-change` | 1:1 (different name, same artifact: `verification.md`) |
| `review` | `review-change` | 1:1 (different name, same artifact: `review.md`) |
| `release` | `release` | 1:1 |
| `learn` | *(deferred — see below)* | `close-change`/`outcome.md` exists today but is deferred from v1 |
| `incident` | *(deferred — see below)* | `incident-to-intent`/`incident.md` exists today but is deferred from v1 |

**Why `learn`/`incident` are deferred while `release` (which has no existing Skill at all) is
included:** `intent.md`'s Scope already enumerates exactly nine named stages (never including
`close-change`/`incident-to-intent`), and its Out-of-scope section is explicit: "any lifecycle
workflow beyond the nine named stages, unless the Specification/Plan demonstrates architectural
necessity" is out of scope. That Intent-level constraint is dispositive — this Specification has
no real discretion to add `learn`/`incident` to v1 without such a demonstrated necessity, and
none is demonstrated here. As a secondary, reinforcing observation: both are also lower-frequency,
end-of-lifecycle stages not exercised by the validation path Intent names (one `create-spec`, one
`create-plan`, one `verify-change` prompt for a test change), so deferring them costs no
validation coverage. `release` is included despite having no Skill because Intent explicitly
named it as an in-scope target stage (Intent Scope, Owner decision on `prepare-release`).
Extending to `learn`/`incident` remains available as a low-risk follow-up change once v1 is
validated (spec-critic finding).

## Non-functional requirements

| ID | Category | Requirement | Measure or threshold | Source |
|---|---|---|---|---|
| NFR-001 | reliability | Generation is deterministic per FR-006's semantic-equivalence definition for a fixed canonical state and fixed template revision | Two regenerations of the same unchanged state are identical except for provenance-timestamp fields (diff excluding that block) | Intent Q5 |
| NFR-002 | security/governance | Generation never reads any filesystem path outside `shared-context`, and only reads `negotiation-buddy`/`negotiationcoach-backend` under FR-008's bounded condition; no other sibling under `/Volumes/MF_extern/app-workspace` is ever accessed | No file-access attempt outside the three named repositories occurs in any generation run, observable via the Plan-stage implementation's own logging/tracing | Intent constraints, Owner decision |
| NFR-003 | operability | Any script introduced by Plan for this capability uses only the runtime already available in this repository (no new third-party runtime dependency), matching `validate_change.py`'s "zero-dependency by design" precedent | `claude plugin validate` continues to pass after this capability ships; no new dependency appears in any manifest | Research finding #2, plugin release discipline |
| NFR-004 | performance / context-efficiency | A generated prompt's *embedded* (non-referenced) content stays bounded to FR-007's always-embedded tier plus at most one named full-body exception per stage | No generated prompt embeds more than one full prior-stage artifact body verbatim | Intent "avoid uncontrolled growth" |
| NFR-005 | maintainability | Template/Skill drift is surfaced, never silently absorbed | Committing a change to a paired `SKILL.md` (changing its git commit hash) and regenerating that stage's prompt without updating the template's recorded hash produces `drift_warning: true` in the next generated file | Intent Q10, FR-009 |

## User journeys and behavior

### Journey 1: Owner generates a stage prompt for an in-flight change

1. Owner requests generation for a `change_id` and `stage`.
2. Generator resolves the change directory and the stage's manifest entry.
3. Generator verifies every required upstream artifact exists and its gate is passed.
4. Generator assembles the prompt per FR-007's context tiers and FR-005's provenance header,
   checks FR-009's drift condition, and writes the file under `generated-prompts/`.
5. Owner reads the generated file and, as a separate explicit action, executes its content.

Expected errors, empty states, retries, permissions, and recovery:

- Any FR-011 refusal condition halts at step 3/4 with an explicit message; no file is written;
  the owner corrects the missing/unaccepted upstream state (through the normal lifecycle Skill
  for that artifact) and retries generation — generation itself never fixes or advances state.
- Regenerating for the same stage simply overwrites/adds a new timestamped file under
  `generated-prompts/`; no permission model beyond normal filesystem access is introduced,
  since this is a local, single-operator tool with no new authorization surface.

### Journey 2: Owner requests generation when a required gate is not satisfied

1. Owner requests a `create-plan` prompt for a change whose `spec.md` is still `status: draft`.
2. Generator's FR-003 check finds the required gate unmet.
3. Generator refuses with the FR-011 message naming the exact artifact and required status; no
   prompt file is written; canonical state is untouched.
4. Owner must accept `spec.md` (via the existing `create-spec` Skill's own gate) before retrying.

## Interfaces and contracts

| Interface | Producer | Consumer | Contract or schema | Compatibility requirement |
|---|---|---|---|---|
| Prompt Library manifest (`prompt-library/sdlc/manifest.yaml`) | This capability, inside `negotiation-ai-sdlc` | The generation mechanism (Plan decides script/Skill/hybrid) | FR-001's stage → template pointer + metadata shape | Must validate under `claude plugin validate` once packaged in the plugin; must not require any existing Skill to change |
| Generated-prompt provenance header | Generation mechanism | Human operator, and optionally the `evidence/` mechanism if promoted | FR-005's field set | Must remain a strict superset-safe addition — no existing artifact schema changes |
| Refusal output | Generation mechanism | Human operator | FR-011's explicit-message contract | Must never be silently swallowed or converted into a best-effort prompt |

## Data and Supabase impact

- Owning Supabase instance: **NONE** — this capability makes no Supabase calls and stores no
  product data; it only reads/writes local Markdown/YAML files under `shared-context`.
- Tables, views, functions, storage, auth, RLS, edge functions, or generated types affected:
  **none**.
- Cross-project data flow: **none**.
- Migration and rollback expectations: **none** (no schema migration; rollback is "stop using
  the capability / remove the generated-prompts directory," which is safe by construction since
  generated output is gitignored and non-canonical).
- Data classification and retention: generated prompts may reference but never duplicate
  personal/negotiation product data — they cite canonical shared-context governance artifacts
  only; no negotiation-buddy/negotiationcoach-backend user data is read or embedded by this
  capability under the v1 stage set.

## AI behavior and evaluation

This section is completed because the artifacts this capability produces are prompts intended
for later execution by an AI coding assistant (Claude Code), even though generation itself makes
no model call.

- Intended behavior: deterministic, non-executing text assembly from a template plus canonical
  artifacts; no inference step in the generation path itself.
- Failure modes: stale-context inclusion if an upstream artifact changed after generation and
  before execution (mitigated by the provenance header letting a human notice staleness, not by
  automatic re-check at execution time — out of scope for v1); over-inclusion inflating the
  executed session's context if FR-007's tiers are not respected by a future template author;
  a template/Skill drift slipping through as a warning rather than a block (accepted residual
  risk, FR-009).
- Evaluation set and metrics: the three controlled-validation prompts named in FR-014, compared
  against their test change's canonical inputs at Verification time for this capability.
- Human oversight and fallback: every generated prompt requires explicit human execution
  (FR-013); no autonomous progression exists; if generation refuses, the fallback is the
  existing, already-gated lifecycle Skills — never conversational-history reconstruction.
- Model or provider constraints: none imposed by generation itself; the *executed* prompt's
  behavior once run is governed by whichever Skill/agent it invokes, unchanged by this
  capability.

## Acceptance criteria

### AC-001: Refusal on unmet gate

- Given a change whose `spec.md` is `status: draft`
- When a `create-plan` prompt is requested for that change
- Then generation refuses with an explicit gate-not-satisfied message naming `spec.md` and the
  required status, and no file is written under `generated-prompts/`
- Evidence required: captured refusal output; directory listing showing no new file

### AC-002: Complete provenance header

- Given a change with `intent.md` and `spec.md` both `status: accepted`
- When a `create-plan` prompt is generated
- Then the output's provenance header contains `change_id`, `stage`, `template_id`,
  `template_revision`, `generator_version`, `generated_at`, and a non-empty `upstream_artifacts`
  list with `status`/`accepted_by`/`accepted_at` per entry
- Evidence required: inspection of the generated file's header

### AC-003: Non-canonical, gitignored by default

- Given a successfully generated prompt
- When `git status --short` is run in `shared-context` immediately after
- Then the generated file does not appear as trackable/staged, and every canonical artifact
  under `sdlc/changes/<change-id>/` is byte-identical to its pre-generation state
- Evidence required: `git status --short` output before/after; diff of canonical artifacts

### AC-004: Semantic determinism

- Given the same unchanged canonical change state and template revision
- When the same stage prompt is generated twice
- Then the two outputs are identical after excluding the provenance timestamp fields
- Evidence required: diff of the two generated files with the provenance block excluded

### AC-005: Bounded repository context

- Given a stage template that does not declare `context_class: repository_evidence`
- When its prompt is generated
- Then no read of `negotiation-buddy` or `negotiationcoach-backend` occurs during generation
- Evidence required: file-access trace/log captured during generation

### AC-006: Drift warning surfaces

- Given a stage template paired with a `SKILL.md` whose current git commit hash differs from
  the hash the template recorded at authoring time
- When that stage's prompt is generated
- Then the output's provenance header contains `drift_warning: true` and both hash values
- Evidence required: inspection of the generated file after a deliberate, reverted-afterward
  edit + commit to the paired `SKILL.md`

### AC-007: Legacy templates labeled, not deleted

- Given `docs/claude-code-prompt-templates.md` and `docs/delivery/claude-code-prompt-templates-dev.md`
- When this capability ships
- Then each file exists unchanged except for the added `LEGACY / SUPERSEDED_FOR_NEW_SDLC` label,
  and neither has been deleted
- Evidence required: file-existence check; diff showing label-only change

### AC-008: Controlled validation

- Given a controlled test change
- When one `create-spec`, one `create-plan`, and one `verify-change` prompt are generated for it
- Then each is manually compared against the test change's canonical inputs and confirmed to
  surface every accepted decision without manual re-entry and without contradicting canonical
  content
- Evidence required: the comparison record produced during Verification of this capability

## Policy assessment

| Policy | Status | Applicability | Requirement IDs | Gaps or exception |
|---|---|---|---|---|
| `sdlc/policies/ai-quality.md` | draft | Applicable (scope: "Prompts, models, retrieval, agents, tools, and AI-generated product behavior") | FR-013, AI behavior section | Gap — no approved AI-quality policy exists; this Specification proceeds on Intent-derived behavioral constraints only (human control, no autonomous execution), not a policy-compliance claim |
| `sdlc/policies/architecture.md` | draft | Applicable at a general level (plugin-boundary/packaging decision) | Packaging constraint (Intent) | Gap — no approved architecture policy exists; the Packaging decision is an explicit owner decision, not policy-derived |
| `sdlc/policies/security.md` | draft | Applicable (repository-read boundary) | FR-008, NFR-002 | Gap — no approved security policy exists; the repository-scope boundary is a specification-level control, not a claimed compliance outcome |
| `sdlc/policies/supabase.md` | draft | Not applicable — no Supabase impact (see Data and Supabase impact) | — | — |
| `sdlc/policies/privacy.md` | draft | Not applicable — no personal/confidential data handled | — | — |
| `sdlc/policies/ux.md` | draft | Not applicable — no frontend/user-facing behavior | — | — |

## Alternatives and decisions

| Option | Benefits | Costs or risks | Decision |
|---|---|---|---|
| Byte-identical determinism | Strongest, simplest-sounding guarantee | Untestable in practice (timestamp fields alone break it); forecloses any future bounded-summary phrasing | Rejected — semantic/functionally-equivalent determinism selected (FR-006) |
| Always commit generated prompts as canonical evidence | Full audit trail by default | Contradicts "regenerable/discardable without changing canonical state"; would make routine discards look like repo churn | Rejected — gitignored by default, opt-in promotion via existing `evidence/` mechanism (FR-004) |
| Single manifest file duplicating each stage's full contract text | One file to read | Second, harder-to-keep-in-sync copy of every `SKILL.md`'s contract — itself a drift source | Rejected — hybrid manifest (pointers + metadata only) plus per-template files (FR-001) |
| Hard-block generation on any Skill/template drift | Guarantees no stale template is ever used silently | High false-positive risk on benign `SKILL.md` edits; disruptive to routine maintenance | Rejected — visible, machine-detectable warning instead of a block (FR-009); recorded as an accepted residual risk (a real drift could still be missed if the warning is ignored) |

## Open questions

- [ ] Should the FR-009 drift warning ever escalate to a hard block (e.g. after N consecutive
  unacknowledged warnings, or under a future owner-configurable policy)? Not required for v1;
  accepted as a residual risk for now. - owner: `Maik`

## Specification acceptance checklist

- [x] Intent is accepted and unchanged or differences are approved. *(verified `status: accepted`, unchanged, immediately before drafting)*
- [x] Functional and non-functional requirements are testable.
- [x] Interfaces, data ownership, permissions, errors, and recovery are covered.
- [x] Relevant approved policies were applied; draft or missing policies are visible. *(none approved; all relevant ones recorded as gaps, not compliance claims)*
- [x] Acceptance criteria cover the intended outcome and material failure modes.
- [x] Alternatives and consequential trade-offs are recorded.
- [x] Open questions are resolved or explicitly accepted as risk. *(one open question remains, explicitly framed as an accepted-for-now residual risk — see Open questions)*

## Decision record

| Date | Decision | Decider | Rationale |
|---|---|---|---|
| 2026-09-08 | ACCEPT | Maik | The Specification defines a sufficiently precise and bounded contract for deterministic, version-controlled prompt generation from canonical SDLC state. It establishes one hybrid manifest/discovery model; defines stage-specific contracts for all supported v1 stages; keeps generated prompts derived, disposable and non-canonical; defines explicit provenance; defines bounded context-selection rules; enforces upstream lifecycle gates before prompt generation; preserves explicit human execution and gate control; defines explicit refusal behavior instead of conversational fallback; addresses Template/Skill drift without creating a competing lifecycle contract; and incorporates and resolves all material spec-critic findings. The residual question about whether repeated drift warnings should later escalate to a hard block is accepted as a v1 residual risk and does not block this Specification. |

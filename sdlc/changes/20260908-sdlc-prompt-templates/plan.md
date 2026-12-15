---
artifact: implementation_plan
schema_version: 1
change_id: "20260908-sdlc-prompt-templates"
title: "SDLC Prompt Template Generation"
status: accepted
owner: "Maik"
created: "2026-09-08"
updated: "2026-09-08"
spec_status_verified: true
accepted_by: "Maik"
accepted_at: "2026-09-08"
repositories: ["shared_context"]
---

# Implementation Plan: SDLC Prompt Template Generation

## Source artifacts

- Intent: `./intent.md` (accepted 2026-09-08 by Maik)
- Specification: `./spec.md` (accepted 2026-09-08 by Maik)
- Accepted versions or commits: both working-tree, uncommitted (no upstream/remote tracking
  configured for `sdlc/changes/` artifacts in this repository); verified unchanged immediately
  before drafting this Plan (`intent.md` still `accepted`/`Maik`/`2026-09-08`; `spec.md` still
  `accepted`/`Maik`/`2026-09-08`).

## Current-state findings

| ID | Finding | Evidence | Implication |
|---|---|---|---|
| E-001 | `plugin.json` declares only `name`/`description`/`version`/`author` — no directory/glob fields for `skills`, `agents`, `scripts`, or `references` | `tooling/claude-marketplace/plugins/negotiation-ai-sdlc/.claude-plugin/plugin.json` (full content read) | A new `prompt-library/`, `scripts/`, and one more `references/*.md` file can be added inside the plugin directory with **no manifest schema change** — they're picked up by convention, same as the existing `references/` directory is today |
| E-002 | No `scripts/`/`tests/` directory exists anywhere under the plugin; no test runner (pytest, unittest config, `package.json`) exists anywhere in `shared-context` at all | Repo-wide `find` for test-runner files returned nothing; root listing has no `package.json`/`pytest.ini` | This capability introduces the repo's *first* automated test convention; must pick something zero-dependency (stdlib `unittest`) rather than assume an existing one |
| E-003 | No Python/Node version is pinned anywhere in `shared-context`; `sdlc/scripts/validate_change.py` simply invokes `python3` | Root listing has no `.python-version`/`requirements.txt`; `validate_change.py` docstring: "Zero-dependency by design" | Continue the existing, only precedent — bare `python3`, stdlib only, no version pin introduced |
| E-004 | Current `.gitignore` (shared-context root) is exactly 3 lines: `.DS_Store`, `.claude/worktrees/`, `.claude/settings.local.json` | Direct read | Two new lines needed: one for generated prompts, one for the new local repository-path config (below) |
| E-005 | `shared-context` has **no** `.sdlc/` directory today (unlike `negotiation-buddy` and `negotiationcoach-backend`, which each already have a 151-byte `.sdlc/config.local.yaml`, gitignored via an identical `.sdlc/config.local.yaml` line in each repo's own `.gitignore`) | `ls`/`find` in shared-context found nothing under `.sdlc/`; existence-only `ls` in both sibling repos confirmed their files exist; `grep` of both siblings' `.gitignore` confirmed the identical line | `sdlc/registry.yaml`'s own comment says real repo paths belong in "each repo's gitignored `.sdlc/config.local.yaml`" — this file already exists for resolving *into* shared-context from the siblings, but shared-context has no equivalent for resolving *out to* the siblings. This is the actual gap "repository-path resolution" (Spec FR-008) must fill — not a new mechanism, the same one, populated at the other end |
| E-006 | `AGENTS.md`'s "Repo Pointers" table hardcodes `/Users/maikfigur/app-workspace/negotiation-buddy/` and `.../negotiationcoach-backend/` — the actual current path (confirmed throughout this session) is `/Volumes/MF_extern/app-workspace/...`. `.claude/settings.local.json`'s `additionalDirectories` already lists the *correct, current* absolute paths for both siblings. | Direct comparison of `AGENTS.md` (committed) vs. this session's actual working paths vs. `settings.local.json` content (read earlier this session) | Confirms a hardcoded-path approach (mirroring `AGENTS.md`) would already be stale; do **not** hardcode sibling paths in the generator or in any committed file — the fix is exactly the local, gitignored config file described in E-005, not a doc correction (out of scope for this change) |
| E-007 | `CHANGELOG.md` format: `# Changelog` H1, reverse-chronological `## <version>` H2 sections, flat bullet lists, no Keep-a-Changelog subheadings | Direct read | New entry: `## 0.2.0` (see Versioning), flat bullets describing the new capability, matching existing style exactly |
| E-008 | `tooling/claude-marketplace/README.md` (58 lines) is installation-instructions only (validate → register → install → reload sequence); not a capability list | Direct read | No change needed here — adding one Skill doesn't alter installation steps; avoids unrelated-doc scope creep |
| E-009 | Every existing lifecycle `SKILL.md` frontmatter uses `disable-model-invocation: true` and a narrow `allowed-tools` list; none delegates prompt-generation duties to another Skill today | Confirmed across `create-spec`/`verify-change`/`diagnose-bug`/etc. frontmatter, this and prior sessions' research | The new Skill must follow the identical convention — explicit-invocation-only, minimal tool grants |
| E-010 | 5 of the Spec's 7 `repository_evidence` stages delegate to a named read-only agent (`codebase-researcher`, `root-cause-analyst`, `verifier`, `change-reviewer`); 2 (`implement-change`, `fix-diagnosed-bug`) have no delegation step and instruct the orchestrating session to read/write the target repo directly | `spec.md` Stage contract table + FR-008 (already verified against real `SKILL.md` content during Specification) | The new capability's generator never itself performs a live repo read for any stage — per Spec, that's the *executed* prompt's job, not generation's. Generation only needs read access to `registry.yaml` and the new local path-config file to populate the "referenced repository path" text in the output; it never opens a file inside `negotiation-buddy`/`negotiationcoach-backend` |

## Delivery strategy

Smallest coherent approach: **one new, narrow Skill (`generate-prompt`) that is a thin orchestration wrapper around one new, 100%-deterministic Python stdlib script**, plus a Prompt Library of 9 template files and one small manifest, all added *inside* the existing plugin directory — no existing file is modified except `plugin.json` (version bump), `CHANGELOG.md` (append), `.gitignore` (two lines), and the two legacy-template docs (a label banner each). No existing `SKILL.md` is edited. No product code in `negotiation-buddy`/`negotiationcoach-backend` changes.

This satisfies the Specification with the least new moving parts because:
- Every operation the Specification requires (FR-003 gate-check, FR-005 provenance, FR-006 determinism, FR-007 context tiers, FR-009 drift check, FR-011 refusals) is deterministically computable from files already on disk — **no stage in v1 needs the Specification's optional "bounded summary" tier**, so the generator never needs any LLM/semantic step. This keeps the entire generator pure, stdlib Python, and unit-testable without a model in the loop (directly satisfies NFR-001's determinism requirement by construction, not by discipline).
- The new Skill only shells out to the script and relays its stdout/exit code; it makes no generation decisions itself, so "generator must not depend on conversational history" (Spec) holds structurally, not just by instruction.

## Repository workstreams

### Frontend: `negotiation-Buddy`

Not applicable — no product-code change is planned or required. Per repository scope, the only
touch on this repository is a **bounded discovery step** (SC-01 below) to read the actual key
name inside its own `.sdlc/config.local.yaml` (existence and gitignore pattern already confirmed
during Plan research; the file's internal key schema was not read, per the research task's
narrow scope, and is not guessed here).

### Backend: `NegotiationCoach-backend`

Not applicable — same as Frontend; covered by the same SC-01 discovery step (its
`.sdlc/config.local.yaml` also exists, same gitignore pattern).

### Shared context and contracts

| Step | Path | Change | Reason | Validation |
|---:|---|---|---|---|
| SC-01 | `negotiation-buddy/.sdlc/config.local.yaml`, `negotiationcoach-backend/.sdlc/config.local.yaml` | **Read-only discovery, no edit.** Read both files' actual content to confirm the exact YAML key name used for the shared-context path they record. | Bounded discovery — do not guess the schema of a file this Plan doesn't own; needed before SC-02 can define the mirror-image file's schema precisely | Manual read; record the confirmed key name in the implementation handoff before SC-02 |
| SC-02 | `shared-context/.sdlc/config.local.yaml` (new) | Create shared-context's own local, gitignored repository-path config, using the key schema confirmed in SC-01, mapping `registry.yaml`'s logical names (`frontend`, `backend`) to their current absolute paths (`/Volumes/MF_extern/app-workspace/negotiation-buddy`, `/Volumes/MF_extern/app-workspace/negotiationcoach-backend`) | Fills the actual gap identified in E-005/E-006 using the *existing* mechanism (same filename, same purpose, opposite direction), not a new one — "do not invent parallel governance roots" | Generator's repository-path resolution step reads this file successfully in a unit test with a fixture copy |
| SC-03 | `.gitignore` | Add two lines: `.sdlc/config.local.yaml` (matching both siblings' exact existing pattern) and `sdlc/changes/*/generated-prompts/` | Local path config and disposable generated output must never be committed (Spec FR-004, and consistency with sibling repos' own pattern) | `git check-ignore` on a sample path under each new pattern |
| SC-03a | `tooling/claude-marketplace/plugins/negotiation-ai-sdlc/references/STAGE_CONTRACT.yaml` (new) | **The one permanent, machine-readable Stage Contract** — added per owner architecture direction, replacing `spec.md` as the runtime authority (see "Permanent Stage Contract architecture" below, which fully supersedes the old "Canonical stage-contract ownership" section). `schema_version`, then `stages:` → one block per stage with exactly six fields: `paired_skill`, `paired_skill_revision`, `required_artifacts` (flow-sequence of `path:field:value` triples), `context_class`, `output_artifact`, `assurance_agents` (flow-sequence, 0–2 entries — some stages delegate to more than one independent agent) | Owner architecture correction | Unit test loads all 9 stage entries, validates all six fields present and every `required_artifacts`/`assurance_agents` entry parses correctly |
| SC-04 | `tooling/claude-marketplace/plugins/negotiation-ai-sdlc/prompt-library/sdlc/manifest.yaml` (new) | **Template discovery only** (owner direction, Section 3) — `schema_version`, then `stages:` → one block per stage with exactly four fields: `template` (path), `template_id`, `template_revision`, `paired_skill` (informational pointer only — not used for drift, which now lives entirely in SC-03a). No `context_class`, no `required_artifacts`, no `paired_skill_revision` here — those are eligibility/source-selection facts and belong solely in the Stage Contract | FR-001, FR-002a (both now satisfied by SC-03a + SC-04 together, not SC-04 alone) | Unit test loads and validates all 9 stage keys resolve to an existing template file, with all four fields present |
| SC-05 | `tooling/claude-marketplace/plugins/negotiation-ai-sdlc/prompt-library/sdlc/{capture-intent,create-spec,create-plan,implement-change,diagnose-bug,fix-diagnosed-bug,verify-change,review-change,release}.md` (9 new files) | **Presentation only** (owner direction, Section 4) — one template file per stage, frontmatter limited to `template_id`, `version: "1.0.0"`, `stage_contract_revision` (git hash of SC-03a at authoring time — see Drift control), and body sections (human-authored prose, named context slots) matching the Generated-prompt format below. No `required_artifacts`, `always_embedded`, or `context_class` in frontmatter — removed per owner direction; those now live solely in SC-03a | FR-002, FR-002a, FR-007, Stage Contract (SC-03a) per-stage row | Each template's body prose is reviewed against SC-03a's matching stage entry, not against `spec.md` (design-time only — see Permanent Stage Contract architecture) |
| SC-06 | `tooling/claude-marketplace/plugins/negotiation-ai-sdlc/scripts/generate_prompt.py` (new) | The deterministic generator — see Generator architecture below | FR-003, FR-005, FR-006, FR-007, FR-008, FR-009, FR-011, FR-012, FR-013, all NFRs | Full unit-test suite (Test and evidence plan below) |
| SC-07 | `tooling/claude-marketplace/plugins/negotiation-ai-sdlc/skills/generate-prompt/SKILL.md` (new) | New, narrow Skill: thin wrapper invoking SC-06's script; `disable-model-invocation: true`; `allowed-tools: Read, Grep, Glob` (matches the uniform pattern across all 16 existing Skills and the plugin's own documented policy — see Skill/invocation design below; no `Write`/`Edit` either way — it must never construct output itself) | FR-013, Spec "Human control", Skill/invocation design below | Manual invocation for one valid and one refused case; confirms no file is written on refusal |
| SC-08 | `tooling/claude-marketplace/plugins/negotiation-ai-sdlc/references/PROMPT_LIBRARY.md` (new) | Contract reference doc (manifest shape, provenance fields, refusal list, drift mechanism) — mirrors the existing `references/*.md` pattern; linked from `generate-prompt/SKILL.md`'s "Read first" | FR-001, FR-005, FR-009, FR-011 | Cross-checked against `manifest.yaml` and `generate_prompt.py` for consistency during review |
| SC-09 | `tooling/claude-marketplace/plugins/negotiation-ai-sdlc/scripts/tests/test_generate_prompt.py` + `scripts/tests/fixtures/**` (new) | stdlib `unittest` suite against synthetic fixture change directories (never real entries under `sdlc/changes/`) | All 13 Spec-named test scenarios | `python3 -m unittest discover -s tooling/claude-marketplace/plugins/negotiation-ai-sdlc/scripts/tests` exits 0 |
| SC-10 | `tooling/claude-marketplace/plugins/negotiation-ai-sdlc/.claude-plugin/plugin.json`, `tooling/claude-marketplace/.claude-plugin/marketplace.json` | Version bump `0.1.1` → `0.2.0` in both (kept in agreement, matching this session's own repeated `claude plugin validate`/`tag` precedent) | Versioning below | `claude plugin validate` and `claude plugin validate --strict` both pass |
| SC-11 | `tooling/claude-marketplace/plugins/negotiation-ai-sdlc/CHANGELOG.md` | Append `## 0.2.0` entry, flat bullets, matching existing style | Release hygiene | Manual diff review |
| SC-12 | `docs/claude-code-prompt-templates.md`, `docs/delivery/claude-code-prompt-templates-dev.md` | Insert a short banner (3-4 lines) at the top of each: `LEGACY / SUPERSEDED_FOR_NEW_SDLC`, pointing to the new Prompt Library, no other content changed | Spec FR-010 | Diff shows only the inserted banner; rest of file byte-identical |

## Sequence and dependencies

1. SC-01 (discovery) → unblocks SC-02 (needs the confirmed key schema).
2. SC-03a (Stage Contract) is authored first among the new plugin content — it is the one file
   every other new artifact depends on: SC-04 (manifest) and SC-05 (templates) both need SC-03a
   finalized before their own drift-tracking fields (`template_revision`'s authoring baseline,
   `stage_contract_revision`) can be recorded correctly.
3. SC-02, SC-03 can run in parallel with SC-03a/SC-04/SC-05 (repository-path config doesn't
   depend on the Stage Contract, and vice versa).
4. SC-06 (generator script) depends on SC-02 (path resolution target), SC-03a (Stage Contract
   shape — the eligibility/gate/context-class authority), SC-04 (manifest shape), and SC-05
   (template frontmatter shape) all being finalized — it reads all four.
5. SC-07 (Skill) depends on SC-06 existing and working.
6. SC-08 (reference doc) can be written any time after SC-03a/SC-04/SC-05/SC-06 stabilize; best
   written last so it documents the actual shipped shape rather than an earlier draft of it.
7. SC-09 (tests) is written alongside SC-06 (test-first per step, not after the fact), and must
   all pass before SC-10.
8. SC-10 (version bump) and SC-11 (CHANGELOG) happen last, once SC-01–SC-09 are complete and
   `claude plugin validate`/`--strict` pass.
9. SC-12 (legacy labels) has no dependency on anything else and can run at any point; sequenced
   last here only for review convenience (all-in-one diff at the end).

Parallelizable work: SC-02/SC-03 alongside SC-03a/SC-04/SC-05; SC-12 at any time.

Cross-repository integration point: none for implementation (SC-01 is read-only discovery in
the two sibling repos; nothing there is modified). The only future cross-repository *runtime*
touch is when a generated `implement-change`/`fix-diagnosed-bug` prompt is later executed by a
human against the target repo — that execution is explicitly outside this capability's own
scope (Spec/Intent: generation and execution are separate operations).

## Permanent Stage Contract architecture (Plan item 2 — revised per owner architecture direction)

**This section replaces the Plan's original "Canonical stage-contract ownership" section**,
which made `spec.md`'s Stage contract table the runtime authority. That is correct for *this
change's own design process* but unacceptable as a permanent runtime dependency: `spec.md` is
this change's own design-time artifact, not a durable operational file, and a future prompt
generation must not require re-reading it. The corrected architecture below fixes this.

### Where the permanent Stage Contract lives, and why

`sdlc/registry.yaml` was evaluated first, per owner instruction, as the preferred "extend
rather than create" candidate. Evidence against extending it: it is a small, cross-cutting file
consulted by `validate_change.py` for **every** SDLC change regardless of subject matter — its
existing schema (`schema_version`, `project_id`, `artifact_home`, `change_id_pattern`,
`status_vocabulary`, `required_at_creation`, `stage_artifacts`, `repositories`, `policies`,
`plugin`) has no existing concept of "prompt template," "manifest," or "context class," and its
`stage_artifacts` map uses a different, narrower vocabulary (`capture`/`define`/`plan`/etc.)
that two of this capability's nine stages (`implement-change`, `fix-diagnosed-bug`) don't map
to 1:1 at all. Adding prompt-generation-specific fields to it would couple a file every future
change of any kind depends on to one plugin capability's internal needs — the opposite of
"exactly one... authority" free of incidental coupling. No plugin-local equivalent already
exists either (confirmed: no `scripts/`, no data file under `references/` today — all existing
`references/*.md` are prose).

**Decision: a new, plugin-local, machine-readable file — not an extension of `registry.yaml`.**
`tooling/claude-marketplace/plugins/negotiation-ai-sdlc/references/STAGE_CONTRACT.yaml` (SC-03a)
is the **one** permanent runtime source. It is versioned and shipped with the plugin (consistent
with the Packaging decision already fixed in `intent.md`), lives alongside the plugin's other
`references/*.md` governance material without merging into any of it, and depends on nothing
this change's own `sdlc/changes/` directory contains — once this change closes, `intent.md`,
`spec.md`, `plan.md`, and this change's own `traceability.yaml` become pure historical design
record, never read by the generator.

### Disclosed staleness in `spec.md`'s literal requirement text

`spec.md` FR-001's literal wording says the manifest carries "declared context classes"; FR-002
says stage facts are "mirrored in the template's own frontmatter." Both are now **false**
against this corrected architecture — `context_class` moved entirely into `STAGE_CONTRACT.yaml`,
out of both the manifest and template frontmatter (Context-selection re-evaluation, below). A
plan-critic review pass flagged that this Plan discloses other such mismatches explicitly (the
Error-handling table's "Disclosed deviation" note; `intent.md`'s R-004, marked
`SUPERSEDED_STALE_CLAIM` in `traceability.yaml`) but had not done the same for FR-001/FR-002.
Disclosed here on the same terms: `spec.md` is not edited (accepted artifact; a material change
would reopen its Specification gate, and that decision belongs to the owner, not this Plan);
this Plan's own `traceability.yaml` records the correction (see R-006, Risks below) so a future
reader has an explicit pointer rather than discovering the mismatch unassisted.

### Responsibility matrix

| Information class | Canonical source | Consumers | Forbidden duplication |
|---|---|---|---|
| Lifecycle order, human-gate meaning, acceptance semantics, lifecycle invariants (prose) | `GATE_MODEL.md` | Human authors of `STAGE_CONTRACT.yaml` (at authoring time only); every existing lifecycle Skill (unchanged) | `STAGE_CONTRACT.yaml` must never restate gate *meaning* as prose — only the resulting mechanical fact (which artifact/field/value) |
| Stage identifier, paired lifecycle Skill, required upstream artifacts + field + value, allowed context class, output artifact, applicable assurance agent | `STAGE_CONTRACT.yaml` (SC-03a) | `generate_prompt.py` (SC-06) reads this and only this for every eligibility/gate/context-class decision | No other file may declare `required_artifacts`, `context_class`, or a required gate value — not `manifest.yaml`, not template frontmatter, not a script-internal structure |
| Template discovery (which file implements which stage, its own version) | `manifest.yaml` (SC-04) | `generate_prompt.py` (file-path + `template_revision` lookup only) | Must not declare `context_class`, `required_artifacts`, or any eligibility fact — `paired_skill` may appear here too, but only as an informational pointer, never as a drift-tracking source (that's `STAGE_CONTRACT.yaml`'s `paired_skill_revision`) |
| Prompt body content — purpose prose, constraints prose, named context slots, presentation ordering | Each template file's body (SC-05) | Human reader of the generated prompt | Must never grant itself a context class or artifact requirement the Stage Contract doesn't already authorize (see Context-selection re-evaluation) |
| Actual lifecycle-stage execution behavior (what happens when a Skill runs) | The existing `SKILL.md` files (unchanged) | The human/session executing a *generated* prompt later | Existing Skills are not edited by this change and do not gain any new authority over prompt generation; where a Skill needs to reference stage-contract facts in the future, it points at `STAGE_CONTRACT.yaml`, never re-derives its own copy |
| This change's own design rationale (why these facts were chosen) | `spec.md` (this change, design-time only) | Human readers researching *why* `STAGE_CONTRACT.yaml` looks the way it does | Never read by `generate_prompt.py`; not a runtime dependency once this change closes |

### `STAGE_CONTRACT.yaml` schema (SC-03a)

```yaml
schema_version: 1
stages:
  capture-intent:
    paired_skill: skills/capture-intent/SKILL.md
    paired_skill_revision: "<git commit hash at authoring time>"
    required_artifacts: []
    context_class: none
    output_artifact: intent.md
    assurance_agents: []
  create-spec:
    paired_skill: skills/create-spec/SKILL.md
    paired_skill_revision: "<hash>"
    required_artifacts: [intent.md:status:accepted]
    context_class: repository_evidence
    output_artifact: spec.md
    assurance_agents: [spec-critic]
  create-plan:
    paired_skill: skills/create-plan/SKILL.md
    paired_skill_revision: "<hash>"
    required_artifacts: [intent.md:status:accepted, spec.md:status:accepted]
    context_class: repository_evidence
    output_artifact: plan.md
    assurance_agents: [plan-critic]
  implement-change:
    paired_skill: skills/implement-change/SKILL.md
    paired_skill_revision: "<hash>"
    required_artifacts: [plan.md:status:accepted]
    context_class: repository_evidence
    output_artifact: none
    assurance_agents: []
  diagnose-bug:
    paired_skill: skills/diagnose-bug/SKILL.md
    paired_skill_revision: "<hash>"
    required_artifacts: []
    context_class: repository_evidence
    output_artifact: debug-evidence.md
    assurance_agents: [root-cause-analyst]
  fix-diagnosed-bug:
    paired_skill: skills/fix-diagnosed-bug/SKILL.md
    paired_skill_revision: "<hash>"
    required_artifacts: [debug-evidence.md:fix_authorized:true]
    context_class: repository_evidence
    output_artifact: none
    assurance_agents: []
  verify-change:
    paired_skill: skills/verify-change/SKILL.md
    paired_skill_revision: "<hash>"
    required_artifacts: [plan.md:status:accepted]
    context_class: repository_evidence
    output_artifact: verification.md
    assurance_agents: [verifier]
  review-change:
    paired_skill: skills/review-change/SKILL.md
    paired_skill_revision: "<hash>"
    required_artifacts: [verification.md:result:PASS]
    context_class: repository_evidence
    output_artifact: review.md
    assurance_agents: [change-reviewer, traceability-auditor]
  release:
    paired_skill: none
    paired_skill_revision: none
    required_artifacts: [review.md:gate_recommendation:APPROVE]
    context_class: none
    output_artifact: release.md
    assurance_agents: []
```

**Corrections from plan-critic review, verified by direct re-read of the cited `SKILL.md` files:**
`assurance_agent` (singular scalar) is renamed `assurance_agents` (flow-sequence, 0–2 entries)
— `create-spec/SKILL.md` step 10 delegates to `spec-critic` (an earlier draft of this schema
had `none`, which was simply wrong — corrected here); `review-change/SKILL.md` delegates to
*two* agents (step 2: `change-reviewer`; step 4: `traceability-auditor`), which a single-scalar
field couldn't represent at all. A flow-sequence stays within the exact same parsing capability
already used for `required_artifacts` — no new parser primitive.

Field values for `verification.md:result:PASS` and `review.md:gate_recommendation:APPROVE` are
evidenced from real usage (`sdlc/templates/verification.md`'s `result:` field, real value `PASS`
observed in the pilot's own evidence records; `sdlc/templates/review.md`'s
`gate_recommendation:` field, real value `APPROVE` observed identically) — not invented. Two
narrower nuances are flagged rather than silently resolved: `EVIDENCE_STANDARD.md`'s result
vocabulary also includes `PASS_WITH_LIMITATIONS`, and the original Stage contract table allowed
release to proceed on "an explicitly accepted risk per governance" as an alternative to a clean
`APPROVE`. Whether either widens the accepted-value check is an implementation-time decision,
not guessed here (see R-005).

`required_artifacts` triples are `path:field:value`, parsed by splitting on `:` — no new parser
capability beyond the single-level flow-sequence support `validate_change.py` already documents;
each element is a flat string, not a nested structure.

## Generator architecture (Plan item 3)

**Selected: Python stdlib-only script**, fully deterministic, no semantic/Claude-driven step.

| Option | Why rejected / selected |
|---|---|
| Python stdlib-only script | **Selected.** Matches the repo's only existing precedent (`validate_change.py`); zero new dependency (NFR-003); every operation the Specification requires (E-010, Deterministic/semantic split below) is mechanically computable from on-disk files — no case in the 9 v1 stages needs the optional bounded-summary tier, so there is no operation that would need a model call in the first place |
| Node script | Rejected — no Node runtime, toolchain, or convention exists anywhere in this repo (E-003); would introduce a second language/toolchain for one capability |
| Skill-only semantic generation | Rejected — cannot give FR-006's determinism guarantee or FR-011's exact, structured refusal contract without relying on model interpretation of gate state, which is exactly what Intent/Spec exclude ("never use conversational history... when canonical artifacts exist"); a Skill *reasoning* about whether a gate passed is not the same as code checking a frontmatter field |
| Deterministic script + Claude semantic summarization hybrid | Rejected **for v1 only** — the hybrid would exist solely to implement the Specification's optional "bounded summary" context tier, and no stage in the v1 set requires it (every stage's context need is met by "always embedded" small fields plus "referenced by path" full bodies, per the Stage contract table). Recorded as a deferred option (Rejected/deferred table below), not a permanent rejection — if a future stage genuinely needs a bounded summary, this is the natural place to add a scoped, human-reviewed exception |

## Deterministic vs. semantic responsibility split (Plan item 4)

All of the following are deterministic Python stdlib code in `generate_prompt.py` — **none uses
Claude/semantic processing in v1**:

| Operation | Deterministic mechanism |
|---|---|
| Shared-context root resolution | The **Skill** (SC-07), not the script, resolves the absolute `shared-context` root — reusing the exact `REPOSITORY_RESOLUTION.md` order every other lifecycle Skill's own step 1 already performs (a session invoking `generate-prompt` could have its cwd rooted in `negotiation-buddy`/`negotiationcoach-backend`, not `shared-context` — the script itself must never guess this). The Skill then invokes `generate_prompt.py --root <resolved-absolute-path> --change-id <id> --stage <stage>`; the script treats `--root` as a required, already-resolved argument, never re-deriving it from `__file__` or `cwd`. This is the missing mechanism a review pass flagged: without it, the script's own `import` of `validate_change.py`'s parser, its `git log`/`git status` calls against paired `SKILL.md` files, and its read of `.sdlc/config.local.yaml` (SC-02) would all be resolving against an unknown or wrong base path |
| Active-change resolution | Explicit `--change-id` argument (required by the script's CLI — no `.sdlc/active-change.yaml` fallback is needed for a script always invoked with explicit args from the Skill) |
| Artifact discovery | `pathlib.Path` existence checks against `sdlc/changes/<id>/<artifact>.md`, using each `required_artifacts` triple's `path` field read from `STAGE_CONTRACT.yaml` (SC-03a) — never `spec.md`'s Registry-key mapping, which is design-time-only documentation once this change closes |
| Gate-state validation | Read each required artifact's named frontmatter field (the triple's `field`, e.g. `status` or `fix_authorized`) via the reused frontmatter parser; compare against the triple's `value`, both sourced from `STAGE_CONTRACT.yaml` — never hard-coded in the script and never read from `spec.md` |
| Frontmatter parsing | **Reused, not duplicated**: import `parse_simple_frontmatter`/`parse_simple_scalar` from `sdlc/scripts/validate_change.py` (resolved via the shared-context root the script must locate anyway) |
| Stage Contract / manifest parsing | One shared, narrow, purpose-built parser (≈35 lines) for exactly the 3-level shape `schema_version` / `stages:` / `<stage>:` / `<field>: <value>`, reused for both `STAGE_CONTRACT.yaml` and `manifest.yaml` (same shape, different field sets) — plus the existing single-level flow-sequence support (already documented in `validate_change.py`) for `required_artifacts`' `path:field:value` triples. Same "hand-written, not general YAML" precedent, explicitly documented as not general-purpose; follows the same `from __future__ import annotations`/stdlib-typing style as `validate_change.py` for consistency |
| Context-source selection | Read directly from `STAGE_CONTRACT.yaml`'s per-stage `context_class`; not computed, not read from template frontmatter (removed per owner direction — see Context-selection re-evaluation below), and not a second, separately-maintained copy |
| Repository-path resolution | Read `shared-context/.sdlc/config.local.yaml` (SC-02); if absent, refuse with a clear message naming the missing file (never falls back to a guessed sibling path — see E-006) |
| Provenance construction | Pure computation: `change_id`/`stage` from CLI args, `template_id`/`template_revision` from the manifest entry, `generator_version` from `plugin.json`'s `version` field, `generated_at` from `datetime.now(timezone.utc).isoformat()`, `upstream_artifacts` from the artifact-discovery step's own results |
| Prompt assembly | String templating (Python f-strings / `str.format`) over the Generated-prompt format below — no free-text generation. This explicitly includes the "Stage purpose" and "Constraints" sections: their content is static, human-authored prose living in each template file's *body* (SC-05), substituted verbatim into the output — never generated, summarized, or paraphrased at generation time. A review pass asked for this to be stated explicitly rather than left implicit, since it's the specific claim that makes "zero semantic steps in v1" true |
| Bounded summarization | **Not implemented in v1** — no stage declares a need for it; deferred (Rejected/deferred options) |

## YAML handling (Plan item 5)

No YAML library is added. Two purpose-built, narrow parsers only:
1. **Frontmatter** (artifact `status`/decision fields, and each template file's own frontmatter)
   — reuse `validate_change.py`'s existing `parse_simple_frontmatter`/`parse_simple_scalar`
   functions directly (import, not duplicate), since both need the exact same "flat key: value,
   optional single-level flow sequence" subset. Imported via `importlib.util.spec_from_file_location`
   against `<--root>/sdlc/scripts/validate_change.py`, using the Skill-resolved `--root` argument
   (see "Shared-context root resolution" above) — not a bare `import` statement, since the
   script's own location (inside the plugin directory) has no guaranteed relative path to
   `sdlc/scripts/` without that resolved root.
2. **Stage Contract and manifest** (`STAGE_CONTRACT.yaml`, `manifest.yaml`) — one new, small,
   *shared* parser handling exactly 3 indentation levels (`schema_version` at column 0; stage
   name at column 2, no value; field: value at column 4), built on top of the same
   `parse_simple_scalar` leaf-value logic, reused for both files since they share the identical
   shape (only the field sets differ, and the parser doesn't care what the field names are).
   `STAGE_CONTRACT.yaml`'s `required_artifacts` values use the existing single-level
   flow-sequence support (`[a:b:c, d:e:f]`) already documented in `validate_change.py` — each
   element is split on `:` into `(path, field, value)` by the caller, not the parser itself, so
   no new parsing primitive is introduced beyond what's already used elsewhere in this repo.
   Documented with the same "not a general YAML parser" caveat `validate_change.py` already
   uses for its own functions.

`shared-context/.sdlc/config.local.yaml` (SC-02) uses the same flat frontmatter-style parser as
(1) — it is confirmed (SC-01) to be a small, flat file, matching the sibling repos' own 151-byte
files, so no new parsing logic is needed for it at all.

## Generated prompt format (Plan item 6)

```markdown
---
change_id: "<id>"
stage: "<stage>"
template_id: "<template_id>"
template_revision: "<template semver>"
generator_version: "<plugin.json version at generation time>"
generated_at: "<ISO 8601 UTC>"
upstream_artifacts:
  - path: "<artifact path>"
    status: "<status>"
    accepted_by: "<name or null>"
    accepted_at: "<date or null>"
drift_warning: false   # or true, plus up to two independent {link, recorded_hash, current_hash}
                        # entries (Stage-Contract-vs-Skill, Template-vs-Stage-Contract) — see
                        # Drift control
---

# DERIVED / NON-CANONICAL — generated prompt for stage "<stage>"

This file is a disposable, regenerable execution artifact. It is never canonical lifecycle
state. Canonical state remains under `sdlc/changes/<id>/`. Running this prompt's instructions
is a separate, explicit action you must take — generating this file does not execute, accept,
or advance anything.

## Stage purpose
<one paragraph, from the template body — not the manifest>

## Authoritative upstream references
<canonical paths to every consulted artifact, with their accepted/status metadata already
shown in the provenance header above — not restated in prose>

## Selected embedded context
<only the template's named context slots (SC-05 body) whose referenced artifact/field is
verified, at generation time, to already appear in `STAGE_CONTRACT.yaml`'s `required_artifacts`
for this stage — e.g. `debug-evidence.md`'s `fix_authorized` field for `fix-diagnosed-bug`;
empty section if the template declares none>

## Referenced canonical paths
<governance references, full artifact bodies, repository docs the executing session should
read itself — anything not rendered verbatim above>

## Constraints
<the stage's applicable lifecycle constraints, quoted/pointed from GATE_MODEL.md /
ASSURANCE_BOUNDARY.md as applicable>

## Required action
<what the human/executing session must do>

## Stop condition / human gate
<verbatim from the Stage contract table's "Stop condition" cell>
```

## Gitignore / retention (Plan item 7)

- `.gitignore` gains two lines (SC-03): `.sdlc/config.local.yaml` and
  `sdlc/changes/*/generated-prompts/`.
- Default: generated prompts are gitignored, written under
  `sdlc/changes/<id>/generated-prompts/<stage>-<generated_at>.md` (Spec FR-004, unchanged here).
- Promotion to evidence: a human copies/references the file into that change's `evidence/`
  directory and adds a matching entry to `traceability.yaml`'s `evidence:` list, using the exact
  shape already established by the pilot (`id`, `type`, `path_or_url`, `produced_at`,
  `producer`, `result`) — no new schema, no automation; this is a manual, deliberate act.
- Provenance survives regeneration: each generation writes a new, uniquely-timestamped file
  under `generated-prompts/`; nothing is overwritten in place, so an older generation's
  provenance is never destroyed by a newer one (only manual cleanup removes old files).

## Stage template set (Plan item 8)

All nine stages the Specification's Stage contract table named are implemented in v1 — that
table is where this set was *designed*; `STAGE_CONTRACT.yaml` (SC-03a) is where it *runs* from
going forward. The set: `capture-intent`, `create-spec`, `create-plan`, `implement-change`,
`verify-change`, `review-change`, `diagnose-bug`, `fix-diagnosed-bug`, and `release`
(template-only — no `prepare-release` Skill is created; confirmed no such Skill exists today,
E-001-adjacent finding from Specification stage, unchanged).

## Context-selection implementation (Plan item 9 — re-evaluated per owner architecture direction)

**This supersedes the Plan's prior "Context-selection implementation" section**, which had
already been revised once (during plan-critic review) to remove a hard-coded Python dict, but
still put `required_artifacts`/`always_embedded`/`context_class` into **template frontmatter**.
The owner's architecture direction requires a further, more fundamental split, distinguishing:

1. **Eligibility / source-selection context** — controls *what canonical information may or
   must be read at all*. This is exclusively `context_class` and `required_artifacts`, and it
   is now **exclusively machine-contract controlled**: both fields live only in
   `STAGE_CONTRACT.yaml` (SC-03a), never in `manifest.yaml`, never in template frontmatter. A
   template has no mechanism by which it could grant itself a context class or an artifact
   requirement the Stage Contract doesn't already declare — it simply has no field to put one
   in.
2. **Prompt-presentation context** — controls *how already-authorized information is rendered*
   once eligibility has already been decided. This is where "always embedded verbatim" vs.
   "referenced by path" belongs: it is a rendering choice about content the Stage Contract's
   `required_artifacts` already authorized reading, not a new access grant. This **may** live
   in the template (SC-05) — as named context slots in the template body (e.g. a placeholder
   the generator fills with a specific already-authorized artifact's specific field), not as a
   frontmatter field that could be mistaken for an eligibility control.

**Concrete slot syntax** (a plan-critic review pass flagged that "a placeholder the generator
fills in" was described only by outcome, not by a defined grammar a deterministic parser could
actually scan for): a named context slot is a literal token `{{context:<path>:<field>}}` in a
template's body — e.g. `{{context:debug-evidence.md:fix_authorized}}`. This is deliberately
**not** Python `str.format`'s named-substitution syntax (whose keys must be valid identifiers,
incompatible with a `path:field` string) — the generator instead scans the raw template text
with a narrow regex (`\{\{context:([^:}]+):([^:}]+)\}\}`) and replaces each match via a callback,
after validating the match against `STAGE_CONTRACT.yaml`'s `required_artifacts` for that stage.
Everything outside these tokens is plain, unprocessed text (the "Stage purpose"/"Constraints"
prose from Prompt assembly, above) — `str.format`/f-strings remain how the *provenance header*
and section scaffolding are assembled; the two mechanisms don't overlap.

**Enforced boundary**: `generate_prompt.py` validates, before ever rendering a template, that
every `{{context:...}}` token in that template's body refers only to an artifact/field already
present in `STAGE_CONTRACT.yaml`'s `required_artifacts` list for that stage. A template that
references an artifact the Stage Contract didn't authorize is a configuration error, refused
the same way a missing template is refused (Error handling, below) — **not** silently rendered
and **not** treated as the template "adding" a permission on its own. This is the concrete
mechanism satisfying "a template may declare presentation-specific context behavior only if it
cannot affect lifecycle eligibility or canonical source selection": it structurally cannot,
because the generator checks it against the one authority that can.

No hard-coded Python dict exists anywhere in the script (that fix from the prior review stands
unchanged); the only new element this round is *where* the eligibility facts live (moved fully
into `STAGE_CONTRACT.yaml`, out of template frontmatter entirely) and the explicit
slot-vs-Stage-Contract validation step.

The one duplication this cannot remove is the template's *body prose* (human-readable
restatement of purpose/constraints/stop-condition) versus `STAGE_CONTRACT.yaml`'s machine facts
— prose cannot be mechanically derived from structured data without reintroducing a semantic
step this Plan otherwise avoids entirely (Generator architecture above). That residual,
review-only-checked duplication is recorded as R-001 below, now correctly framed as
template-prose-vs-Stage-Contract (a permanent runtime file), not template-prose-vs-`spec.md`
(which stops being relevant once this change closes).

## Drift control implementation (Plan item 10 — re-evaluated per owner architecture direction)

**This supersedes the Plan's prior two-way drift design** (template vs. paired Skill only,
tracked via a `paired_skill_revision` field that lived in template frontmatter/manifest). The
owner's direction requires considering drift across three permanent artifacts —
`STAGE_CONTRACT.yaml`, the paired lifecycle Skill, and the manifest/template — **without**
`spec.md` ever being a runtime drift dependency, and **without circular authority** (no artifact
in this chain depends on something that depends back on it).

The corrected chain is a one-directional, acyclic dependency graph:

```
GATE_MODEL.md (prose, authored independently, informs but is never hashed/compared)
      │
      ▼  (informs authoring of; drift-checked against)
STAGE_CONTRACT.yaml  ──tracks──▶  paired_skill_revision (git hash of the paired SKILL.md,
      │                           recorded at Stage-Contract-authoring time)
      │
      ▼  (informs authoring of; drift-checked against)
Each template (SC-05)  ──tracks──▶  stage_contract_revision (git hash of STAGE_CONTRACT.yaml,
                                     recorded at template-authoring time)
```

Nothing in this chain reads anything "downstream" of itself — `STAGE_CONTRACT.yaml` never
reads a template, a Skill never reads `STAGE_CONTRACT.yaml` — so there is no cycle.

- **Link 1 — Stage Contract vs. paired Skill**: when a `STAGE_CONTRACT.yaml` stage entry (SC-03a)
  is authored or last reviewed, the implementer runs `git log -1 --format=%H --
  <path-to-paired-SKILL.md>` and writes the result into that entry's own `paired_skill_revision`
  field (not a template field — this drift check is the Stage Contract's own concern, since its
  `required_artifacts`/`context_class` facts are the ones actually derived from understanding
  that Skill's workflow). At generation time, `generate_prompt.py` re-runs the identical command
  (via `subprocess.run`, no shell interpolation, resolved absolutely via the Skill-supplied
  `--root`, `cwd=<--root>`) and compares.
- **Link 2 — Template vs. Stage Contract**: when a template file (SC-05) is authored or last
  reviewed, the implementer runs `git log -1 --format=%H --
  <path-to-STAGE_CONTRACT.yaml>` and writes the result into that template's frontmatter
  `stage_contract_revision` field. At generation time, the generator re-runs the same command
  against `STAGE_CONTRACT.yaml` itself and compares against the *rendering* template's recorded
  value. This is the mechanism that "surfaces incompatible revisions" the owner asked for: if a
  future change updates `STAGE_CONTRACT.yaml`'s facts for a stage without every template author
  re-reviewing their template against the new facts, generation still proceeds (non-blocking,
  same as before) but visibly flags it.
- **Dirty working tree behavior**: applies identically to both links — `git log -1` alone can't
  see uncommitted local edits to the file being hashed, so the generator additionally runs `git
  status --porcelain -- <path>` for that same file; any output is treated as a mismatch
  (`drift_warning: true`, reason `"uncommitted local changes to <STAGE_CONTRACT.yaml|paired
  SKILL.md>"`) rather than compared by hash.
- **Git metadata unavailable**: for either link, if `git` isn't found or there's no history for
  the path, the generator does not refuse and does not silently skip — `drift_warning: true`,
  reason `"git history unavailable for <path> — drift cannot be verified"`, the same fail-safe
  direction as a real detected drift (NFR-005: never silently absorbed).
- **Drift is non-blocking** in v1 for both links, per Spec FR-009 — generation proceeds in every
  case above; only the warning field/reason differs, and a generation can carry up to two
  independent drift warnings (one per link) simultaneously.
- **Renamed/moved files**: `git log -1 --format=%H -- <path>` without `--follow` would misreport
  drift if `STAGE_CONTRACT.yaml` or a paired `SKILL.md` were ever renamed/moved without updating
  the referencing pointer. Low likelihood for either (both are fixed, single, well-known paths)
  but noted rather than silently assumed away.
- **`release`'s `paired_skill: none`**: Link 1 is vacuous for this one stage — there is no
  `release/SKILL.md` (confirmed: no such file exists among the 16 real `SKILL.md` files) to hash
  against, since `release` is template-only per Intent/Spec. `generate_prompt.py` skips Link 1
  entirely when `paired_skill` is `none`, rather than attempting to hash a nonexistent path;
  Link 2 (template vs. `STAGE_CONTRACT.yaml`) still applies normally.
- **What is explicitly *not* a drift-tracked pair**: `GATE_MODEL.md` vs. `STAGE_CONTRACT.yaml`.
  `GATE_MODEL.md` is stable governance prose; hashing it and comparing against a machine-readable
  YAML file would only detect that the prose file changed at all, not whether the change is
  semantically compatible with the facts already encoded — a human authoring/reviewing
  `STAGE_CONTRACT.yaml` entries against `GATE_MODEL.md` is the intended control here, not an
  automated one. This matches the owner's "at minimum" framing (three artifacts named, not
  four) rather than inventing an additional check the owner didn't ask for.
- **`manifest.yaml`'s `template_revision` vs. template's own `version` field**: still two field
  names for the same semver value, manually kept in sync at authoring time (unchanged from the
  prior design) — this is authoring-discipline bookkeeping, not part of the eligibility-relevant
  drift chain above, since generation always reads `template_revision` from the manifest for
  provenance and never depends on the template file's own `version` field matching it.

## Error handling (Plan item 11)

| Spec refusal condition | Deterministic check | Exit code | Message shape |
|---|---|---|---|
| Unknown `change_id` | `sdlc/changes/<id>/` does not exist | 1 | `REFUSED: change '<id>' not found under sdlc/changes/` — **except** for `stage=capture-intent`, whose Stage contract row explicitly allows "none required (`NEW`)": when the change directory doesn't exist and stage is `capture-intent`, generation proceeds using only the manifest/template and governance context, with no upstream-artifact check (there is nothing to check). This is the one named exception to this row; a review pass flagged an earlier draft of this table as unconditional, which would have made `capture-intent`'s own Stage contract row unimplementable for a genuinely new change |
| Unknown/unsupported stage | stage not one of the 9 fixed keys | 1 | `REFUSED: stage '<x>' is not one of the nine supported v1 stages` |
| Missing upstream artifact | required path (per Stage contract) doesn't exist | 1 | `REFUSED: required artifact '<path>' does not exist for this change` |
| Upstream artifact exists, gate not passed | required `status` field doesn't match | 1 | `REFUSED: required gate not passed: '<path>' status is '<actual>', need '<required>'` |
| Malformed artifact frontmatter | reused parser raises `FrontmatterError` | 1 | `REFUSED: could not parse frontmatter of '<path>': <parser's own error text>` |
| Missing template | manifest (SC-04) has no entry, or `template:` file doesn't exist on disk | 1 | `REFUSED: no template registered for stage '<x>'` |
| Invalid template metadata | manifest entry missing a required field, **or** `STAGE_CONTRACT.yaml` has no entry for the stage at all (the Stage Contract, not the manifest, is checked first — a stage the Stage Contract doesn't know about can't be eligibility-checked regardless of whether a template exists) | 1 | `REFUSED: template '<x>' manifest entry is missing required field '<field>'` / `REFUSED: no Stage Contract entry for stage '<x>'` |
| Missing repository metadata | stage declares `repository_evidence` (per `STAGE_CONTRACT.yaml`, not the manifest/template) but `.sdlc/config.local.yaml` doesn't exist/doesn't have the needed logical-name key | 1 | `REFUSED: stage '<x>' needs repository context but 'shared-context/.sdlc/config.local.yaml' is missing or incomplete`. **Disclosed deviation**: `spec.md`'s FR-011 literally names this check as being against `registry.yaml.repositories` — a fixed 3-entry logical-name map that always contains all three names and could essentially never be "missing" an entry (E-005/E-006 already established the real gap is the *path* resolution file, not the logical-name registry). This Plan checks `.sdlc/config.local.yaml` instead, which is the check that actually has a failure mode worth refusing on. Flagged here for owner attention, the same way `spec.md` flagged `intent.md`'s R-004 staleness, rather than silently substituted without comment (plan-critic finding) |
| Unsupported context class | `STAGE_CONTRACT.yaml` declares a `context_class` value other than `none`/`repository_evidence` for the stage | 1 | `REFUSED: Stage Contract declares unknown context class '<y>' for stage '<x>'` |
| Template context slot not authorized | a template's body names a context slot referencing an artifact/field not present in `STAGE_CONTRACT.yaml`'s `required_artifacts` for that stage (the enforcement mechanism from Context-selection re-evaluation, above — new in this revision, not a Specification-named condition, since it exists only because the Stage-Contract/template split introduced this new failure mode) | 1 | `REFUSED: template '<x>' declares a context slot for '<artifact>:<field>', which the Stage Contract does not authorize for this stage` |

All refusals: exit code 1, message on stderr, **no file written** under `generated-prompts/`
(the script only opens the output file for writing after every check above has already passed —
this is a structural guarantee, not a try/except cleanup). Exit code 0 = success (stdout: the
written file's path). Exit code 2 reserved for genuine internal/usage errors (bad CLI args),
distinct from a governed refusal, matching `validate_change.py`'s own 0/1/2 convention.

## Existing lifecycle Skills / Skill-invocation design (Plan items 12-13)

**Selected: Option A — standalone capability.** A new Skill, `generate-prompt`, is invoked by
the human *before* the target lifecycle Skill, producing a file the human then reads and
separately, explicitly executes (e.g., by pasting/opening it in a fresh invocation of
`create-plan`). No existing `SKILL.md` is read, changed, or made aware this capability exists.

Rejected: **Option B** (integrate generation into all 9 existing Skills) — would require editing
every one of them, directly risking "must NOT silently alter lifecycle semantics" and Intent's
explicit protection of the existing Skills, for a much larger diff with no offsetting benefit.
Rejected: **Option C** (both) — adds Option B's risk on top of Option A for no stated v1 need.

**New Skill decision: YES**, `negotiation-ai-sdlc:generate-prompt` (SC-07):
- `disable-model-invocation: true` (matches every existing lifecycle Skill's convention —
  confirmed no conflict; this Skill is reachable only via explicit invocation, never
  auto-triggered by conversational context).
- `allowed-tools: Read, Grep, Glob` — matching the uniform pattern across all 16 existing Skills
  (none declares `Bash`). This is explicitly documented policy, not just an empirical pattern:
  `tooling/claude-marketplace/plugins/negotiation-ai-sdlc/README.md`'s "Safety" section states
  "Implementation Skills do not pre-authorize editing or shell execution through `allowed-tools`;
  normal Claude Code permissions remain in force," and `implement-change/SKILL.md` and
  `fix-diagnosed-bug/SKILL.md` each open with the near-identical sentence "Editing and shell
  execution are intentionally not pre-authorized by this Skill. Normal Claude Code permissions
  and repository constraints remain in force." *(Correction: an earlier draft of this Plan
  checked only the marketplace-level `tooling/claude-marketplace/README.md` — a different file
  — found no such sentence there, and incorrectly concluded the policy didn't exist anywhere.
  It does, in the plugin-level `README.md` and in the two Skills this design is modeled on. The
  design conclusion is unaffected — this statement confirms, rather than merely permits,
  dropping `Bash` from the declared list.)* The Skill's only job is: validate the two CLI-style
  arguments it was given (`change_id`, `stage`), invoke `scripts/generate_prompt.py` via the
  session's ordinary Bash access (not pre-authorized through `allowed-tools`, per the policy
  above), and read back the resulting file (or relay the refusal text) to the user. It contains
  **no generation logic of its own** — every decision Plan item 4 requires to be deterministic
  is deterministic precisely because it lives in the script, not in this Skill's own
  (model-driven) reasoning.
- Responsibility is narrow by construction: generates, never executes; never writes `accepted`/
  any decision field anywhere; never touches `traceability.yaml`.

## Test and evidence plan (Plan item 14)

All tests are `python3 -m unittest` (stdlib, zero-dependency — E-002/NFR-003) against synthetic
fixture change directories under `scripts/tests/fixtures/` (never real entries under
`sdlc/changes/` — keeps automated tests fully isolated from real lifecycle history).

| AC/NFR ID | Test level | Repository | Test / evidence to add | Failure expected before change? |
|---|---|---|---|---|
| AC-002, FR-005 | unit | shared_context | `test_generation_valid_create_spec` — fixture with accepted `intent.md`; asserts full provenance header present | N/A (new capability) |
| AC-001, FR-003, FR-011 | unit | shared_context | `test_generation_valid_create_plan` — fixture with accepted `intent.md`+`spec.md` | N/A |
| AC-008, FR-014 | unit | shared_context | `test_generation_valid_verify_change` — fixture with a recorded implementation revision + accepted `plan.md` | N/A |
| FR-011 | unit | shared_context | `test_refuse_unknown_change` | N/A |
| FR-003, FR-011 | unit | shared_context | `test_refuse_unaccepted_prerequisite` — fixture `spec.md` at `status: draft` | N/A |
| FR-011 | unit | shared_context | `test_refuse_missing_artifact` | N/A |
| FR-011 | unit | shared_context | `test_refuse_malformed_frontmatter` — fixture with a duplicate-key/indented frontmatter line | N/A |
| FR-011 | unit | shared_context | `test_refuse_missing_template` — fixture manifest missing a stage entry | N/A |
| FR-011 | unit | shared_context | `test_refuse_invalid_stage` | N/A |
| FR-011 | unit | shared_context | `test_refuse_unsupported_context_class` | N/A |
| FR-011 | unit | shared_context | `test_refuse_invalid_template_metadata` — fixture manifest entry missing a required field (`template_id` or `template`), **and** a separate case: fixture `STAGE_CONTRACT.yaml` missing an entry for the requested stage | N/A |
| FR-011 | unit | shared_context | `test_refuse_missing_repository_config` — fixture `.sdlc/config.local.yaml` absent for a stage whose `STAGE_CONTRACT.yaml` entry declares `repository_evidence` (the disclosed FR-011 substitution above) | N/A |
| FR-011 | unit | shared_context | `test_refuse_unauthorized_context_slot` — fixture template declares a context slot for an artifact/field not present in the fixture `STAGE_CONTRACT.yaml`'s `required_artifacts` (new refusal condition from Context-selection re-evaluation, above) | N/A |
| FR-011 | unit | shared_context | `test_generation_capture_intent_new` — `capture-intent` against a nonexistent change directory succeeds (the named exception to the "unknown change_id" refusal, above) | N/A |
| FR-009, NFR-005, AC-006 | unit | shared_context | `test_drift_warning_skill_vs_stage_contract_hash_mismatch`, `test_drift_warning_template_vs_stage_contract_hash_mismatch` (Link 1 and Link 2 independently — both re-evaluated per owner architecture direction, replacing the prior single-link test set), `test_drift_warning_on_dirty_tree` (both links), `test_drift_warning_on_missing_git_history` (both links), `test_drift_warning_two_independent_warnings` — both links mismatched simultaneously, asserts two distinct entries, not one merged/overwritten warning | N/A |
| — | unit | shared_context | `test_stage_contract_loads_all_nine_stages` — `STAGE_CONTRACT.yaml` parses successfully with all six fields present per stage and every `required_artifacts` triple splits cleanly into `(path, field, value)` | N/A |
| AC-004, NFR-001 | unit | shared_context | `test_deterministic_regeneration` — generate twice from an unchanged fixture, diff excluding the provenance block | N/A |
| AC-005, FR-008, NFR-002 | unit | shared_context | `test_repository_boundary_not_read` — assert, via a monkey-patched/instrumented file-open check, that no path under the fixture's fake `negotiation-buddy`/`negotiationcoach-backend` stand-ins is ever opened during a `capture-intent`/`release` generation, and that only `.sdlc/config.local.yaml` (never the sibling repos' own files) is opened for a `repository_evidence` stage | N/A |
| AC-003, FR-004, FR-013 | unit | shared_context | `test_no_canonical_mutation` — **redesigned during plan-critic review to avoid touching the real `sdlc/changes/` tree at all** (an earlier draft ran a real, non-fixture generation and relied on `tearDown` cleanup, which would leave a stray directory under canonical history if the test process crashed first). Corrected version: (a) snapshot every fixture artifact's mtime/hash before and after a fixture-only generation run, assert byte-identical — no real change directory is ever touched; (b) separately assert the `.gitignore` pattern itself is correct via `git -C <shared-context-root> check-ignore sdlc/changes/<any-placeholder-id>/generated-prompts/x.md` — `check-ignore` evaluates a hypothetical path against gitignore patterns without that path needing to exist, so this proves the pattern without creating anything real | N/A |
| AC-007, FR-010 | manual | shared_context | Diff review of the two legacy-doc banner insertions (SC-12) | N/A |

Every refusal condition FR-011 names (nine), plus AC-001/002/003/004/005/006/007/008 and
NFR-001/002/003/004/005, has a named test or evidence step above. One additional refusal
condition (`test_refuse_unauthorized_context_slot`) exists only because this revision's
Stage-Contract/template split introduced a new failure mode `spec.md` couldn't have named (it
predates the split) — noted here rather than silently folded into the FR-011 count, since it is
not one of the Specification's nine named conditions.

## Controlled validation change (Plan item 15)

Distinct from the unit-test fixtures above (which are synthetic and never touch
`sdlc/changes/`), Intent/Spec's own validation requirement (one `create-spec`, one
`create-plan`, one `verify-change` prompt, manually compared against a real test change's
canonical inputs) needs one real, disposable change directory. This Plan defines, but does not
create, the mechanism: at Verification time for this capability, create
`sdlc/changes/<YYYYMMDD>-prompt-library-validation-fixture/` with a minimal but real accepted
`intent.md`+`spec.md` (and a recorded implementation revision for the `verify-change` case),
generate the three named prompts against it, perform the manual comparison Spec AC-008
describes, then **delete the entire directory** once the comparison is recorded in this
capability's own `verification.md` — it is never registered as a real product change, never
referenced by `registry.yaml`, and is removed rather than archived, so it leaves no trace in
canonical lifecycle history. Not started now, per instruction.

## Legacy templates (Plan item 16)

SC-12 — for each of `docs/claude-code-prompt-templates.md` and
`docs/delivery/claude-code-prompt-templates-dev.md`, insert immediately after the existing
title/metadata block (not replacing anything):

```markdown
> **LEGACY / SUPERSEDED_FOR_NEW_SDLC** (as of change `20260908-sdlc-prompt-templates`): the
> `negotiation-ai-sdlc` Prompt Library is canonical for new SDLC-managed lifecycle prompts. This
> document remains for historical reference and for the still-active workflow it already
> describes; it is not modified or removed by this change.
```

No other line in either file changes.

## Versioning (Plan item 17)

**Recommendation: bump `negotiation-ai-sdlc` from `0.1.1` to `0.2.0`** (minor version) in both
`plugin.json` and `marketplace.json`'s plugin entry. Rationale: this is a backward-compatible
*addition* (new Skill, new templates, new script) — no existing Skill, agent, or artifact
contract changes — which is exactly a minor bump under semver, and matches this plugin's own
prior bump (`0.1.0` → `0.1.1` was a hardening/no-new-capability pass; this is the first
new-capability bump). Not implemented now, per instruction.

## Data, migration, and rollback plan

- Owning Supabase instance: none (unchanged from Specification — this capability has no data
  layer).
- Migration sequence: none.
- Backward compatibility: strictly additive; no existing file's *meaning* changes (only
  `plugin.json`/`marketplace.json` version numbers and `CHANGELOG.md` gain new content; the two
  legacy docs gain a banner but keep all existing content).
- Rollback trigger: any post-implementation finding that the generator or Skill violates a
  Specification requirement in a way not caught by tests/review.
- Rollback procedure: **file-level** — delete `prompt-library/`, `scripts/` (including
  `scripts/tests/`), `skills/generate-prompt/`, `references/PROMPT_LIBRARY.md`,
  `references/STAGE_CONTRACT.yaml`; revert the
  `plugin.json`/`marketplace.json` version bump and the `CHANGELOG.md` entry; revert the two
  `.gitignore` lines; revert the two legacy-doc banners; delete `.sdlc/config.local.yaml` (local,
  never committed, so "rollback" here just means "stop relying on it"). **Plugin-level** —
  `claude plugin marketplace update`/reinstall to a prior tag, matching this session's own
  established plugin-release mechanics. In both cases, no canonical lifecycle artifact of any
  existing or future change is touched by rollback, because this capability never writes to one
  in the first place (generated prompts are gitignored and disposable by construction).
- Data recovery or irreversible effects: none — nothing this capability produces is
  irreversible; the worst case is a stale or incorrect generated prompt, which the human reviews
  before ever executing it (the explicit human gate Intent/Spec both require).

## Observability and outcome instrumentation

- No new logs/metrics/traces are added — this is a local, single-operator CLI-style tool with
  no running service; `stdout`/`stderr`/exit code (Error handling table) are the entire
  observability surface, consistent with `validate_change.py`'s own precedent.
- How Intent's outcome measures will be obtained: via the qualitative Success criteria already
  defined in `intent.md`/`spec.md` — exercised at Verification time using the Controlled
  validation change (above), not via any new instrumentation.

## Risks

| ID | Risk | Likelihood | Impact | Mitigation | Owner |
|---|---|---|---|---|---|
| R-001 | Each template's *body prose* (purpose/constraints/stop-condition) is a hand-authored restatement of `STAGE_CONTRACT.yaml`'s machine facts for that stage; a future edit to the Stage Contract without every affected template being re-reviewed is a drift path caught only as a visible warning (Link 2, Drift control), not prevented outright — this is the one duplication the owner-directed architecture cannot remove without a semantic step | Low-Medium | Medium | SC-08's `PROMPT_LIBRARY.md` states explicitly that a template's body prose must be reviewed against `STAGE_CONTRACT.yaml`'s matching stage entry whenever that entry changes, and Link 2's drift warning (above) surfaces exactly this case at generation time — not silently assumed away | Maik |
| R-005 | `STAGE_CONTRACT.yaml`'s `required_artifacts` values for `review-change` (`verification.md:result:PASS`) and `release` (`review.md:gate_recommendation:APPROVE`) use the one evidenced value from real usage, but `sdlc/templates/verification.md`'s own "Verification conclusion" field lists `PASS_FAIL_BLOCKED_PASS_WITH_LIMITATIONS` as its value set *(corrected citation — a review pass had misattributed this to `EVIDENCE_STANDARD.md`, whose own vocabulary is actually `PASS`/`FAIL`/`BLOCKED`/`NOT_AVAILABLE`/`NOT_APPLICABLE`; re-verified directly against both files)*, and the original Stage contract table allowed release on "an explicitly accepted risk" as an alternative to a clean `APPROVE` — whether either widens the accepted-value check is not resolved here | Low | Medium | Flagged explicitly rather than guessed; Implementation must confirm against real `review-change`/`release` usage (and, if needed, extend the triple format to accept a value list) before treating either check as final | Maik |
| R-006 | `spec.md` FR-001/FR-002's literal text ("manifest carries declared context classes," "mirrored in the template's own frontmatter") is now stale against the corrected architecture — disclosed explicitly (Permanent Stage Contract architecture, above) rather than silently diverged from | Low | Low | `spec.md` is not edited (accepted artifact); this disclosure plus this risk entry are the pointer for a future reader | Maik |
| R-007 | `STAGE_CONTRACT.yaml`'s `output_artifact` field mirrors `registry.yaml`'s `stage_artifacts` map (a different vocabulary, same underlying filenames) with no drift check between them — unlikely to actually drift, since canonical artifact filenames (`intent.md`, `spec.md`, etc.) are effectively immutable, but not mechanically enforced | Low | Low | Accepted as a low-risk, undrift-tracked convenience mirror rather than adding a third drift link the owner's "at minimum" list didn't ask for; flagged here rather than left silently unaddressed (plan-critic finding) | Maik |
| R-002 | `shared-context/.sdlc/config.local.yaml`'s exact key schema is not yet confirmed (SC-01 is a discovery step, not yet executed) — if the sibling repos' actual key name differs materially from what's assumed here, SC-02/SC-06 need adjustment | Low | Low | SC-01 explicitly ordered before SC-02 in Sequence; no guessed schema is committed to code before SC-01 completes | Maik |
| R-003 | `git log -1`/`git status --porcelain` subprocess calls (drift control) add a runtime dependency on `git` being present and the working tree being an actual git repo — already true of `shared-context` today, but is a slightly heavier assumption than `validate_change.py`'s pure-stdlib, git-free design | Low | Low | Explicitly handled as a non-blocking `drift_warning` case (Drift control, "Git metadata unavailable"), not a hard failure | Maik |
| R-004 | No YAML library exists to validate `manifest.yaml`'s well-formedness beyond what the narrow custom parser checks — a hand-edit that's syntactically valid YAML but violates the narrow parser's assumptions (e.g. real nested lists) would fail unhelpfully | Low | Low | Narrow parser's error messages name the exact line/field it couldn't parse (mirroring `validate_change.py`'s `FrontmatterError` convention); documented in `PROMPT_LIBRARY.md` as an explicit constraint on manifest authoring | Maik |

## Rejected or deferred options

| Option | Reason not selected | Revisit trigger |
|---|---|---|
| Deterministic script + Claude semantic summarization hybrid | No v1 stage needs the optional bounded-summary tier | A future stage template genuinely needs a named-section summary that full-body-reference can't satisfy |
| Integrating generation into each existing lifecycle Skill (Option B) | Larger diff, direct risk to "must not silently alter lifecycle semantics," no offsetting v1 benefit | Never, unless a future Specification explicitly re-opens this choice |
| A general YAML library dependency | Violates NFR-003 and the repo's only existing precedent | Only if a future capability's manifest genuinely needs full YAML (deep nesting, anchors, multi-doc) that a narrow parser cannot reasonably support |
| Extending `registry.yaml`/`stage_artifacts` with the new stage names directly | Would touch a shared, multi-consumer file for one capability's naming convenience; the fixed mapping table already reconciles this without any edit | Only if a future, broader governance change decides to unify the two vocabularies repo-wide |
| Extending `registry.yaml` itself to *host* the full Stage Contract (owner-directed evaluation) | Evaluated per explicit owner instruction, not defaulted past. `registry.yaml` is consulted by `validate_change.py` for every SDLC change of any kind; its schema has no existing concept of templates/manifests/context classes, and two of the nine prompt-generation stages don't map to a distinct existing key at all. Coupling every future change's foundational registry to one plugin capability's internal needs is the opposite of "exactly one authority, no incidental coupling." No plugin-local equivalent already existed either, so *some* new file was unavoidable regardless of this choice | Only if a future, broader governance change explicitly decides `registry.yaml` should become the general home for all plugin-specific runtime contracts, not just this one |
| Reusing `.claude/settings.local.json`'s `additionalDirectories` as the repository-path source | Already accurate today, but mixes an unrelated Claude Code harness config with SDLC governance data — a layering smell; the dedicated `.sdlc/config.local.yaml` mirrors the sibling repos' own existing, purpose-built mechanism instead | None expected — this decision is considered settled |

## Plan-deviation protocol

Unchanged from the canonical template: stop before implementing any material deviation from
this Plan; update this Plan with the new path, rationale, affected requirements, risks, tests,
and decision; record the accepted revision in the Decision record before resuming.

## Plan acceptance checklist

- [x] Specification is accepted.
- [x] Relevant repositories, files, modules, and generated-code boundaries are named or bounded by a discovery step. *(SC-01 bounds the one genuine unknown; everything else is a named, exact path)*
- [x] Sequence, dependencies, tests, evidence, risks, observability, and rollback are explicit.
- [x] Cross-repository and Supabase boundaries are explicit. *(no Supabase impact; only cross-repo touch is the read-only SC-01 discovery step)*
- [x] Rejected options and material trade-offs are recorded.
- [x] No command, path, or capability is invented. *(git/python3 commands match this repo's own established conventions; SC-01 explicitly defers the one unconfirmed detail rather than guessing it)*

## Decision record

| Date | Decision | Decider | Rationale |
|---|---|---|---|
| 2026-09-08 | ACCEPT | Maik | The revised Plan now establishes a sufficiently clear and maintainable source-of-truth architecture. It cleanly separates: GATE_MODEL.md as lifecycle governance prose; STAGE_CONTRACT.yaml as the single permanent machine-readable authority for prompt-generation eligibility and stage-specific context permissions; manifest.yaml as template discovery only; template files as prompt presentation/content; existing lifecycle Skills as lifecycle execution behavior; generate_prompt.py as a deterministic consumer/compiler of canonical state. The accepted spec.md is explicitly design-time-only and must not become a runtime dependency. The Plan also resolves the previous source-of-truth concern by preventing manifest.yaml and template frontmatter from redefining lifecycle eligibility. Owner implementation invariant: generate_prompt.py must not derive lifecycle eligibility, required upstream artifacts, required gate states, or allowed context classes from lifecycle SKILL.md files — those decisions come exclusively from references/STAGE_CONTRACT.yaml; lifecycle Skills may still contain execution instructions for the actual lifecycle action; any detected mismatch between the Stage Contract and its paired Skill must be surfaced through the approved drift mechanism and never silently reconciled by the generator. |

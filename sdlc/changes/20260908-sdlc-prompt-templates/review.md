---
artifact: review
schema_version: 1
change_id: "20260908-sdlc-prompt-templates"
title: "SDLC Prompt Template Generation"
status: draft
reviewer: "Round 1: change-reviewer + traceability-auditor + assess-security + assess-architecture. Round 2 (2026-09-10): same four, freshly re-invoked, independent of Round 1 and of each other."
created: "2026-09-09"
updated: "2026-09-10"
implementation_reference: "b55ddb4752f80d05d88826f593fbf6d723f6589c -> 26f4d1b0715389f0c73381f5c4e5b4e7f7c4c43e -> a870c543aed473bdeacc2e2bff6eebcb65ead723, plus an uncommitted working-tree addition to scripts/tests/test_generate_prompt.py (AllStageCoverageTests, +243 lines) -- see Round 2 scope note on why this is disclosed rather than hidden"
gate_recommendation: conditional_approval
---

# Independent Review: SDLC Prompt Template Generation

## Review scope

- Repositories and revisions: `shared-context` @ `b55ddb4752f80d05d88826f593fbf6d723f6589c`
  (pinned; confirmed `git diff HEAD` is empty for tracked files at review time — no material
  working-tree delta beyond the committed revision).
- Artifacts reviewed: `intent.md`, `spec.md`, `plan.md` (all accepted), `verification.md`
  (`result: pass_with_limitations`; VF-002 `VERIFIED_FIXED`, VF-001 open/non-blocking),
  `traceability.yaml`, and the full committed implementation surface (21 files).
- Applicable approved policies: none — all six domain policies in `sdlc/policies/` are
  `status: draft`; treated as advisory only, per `POLICY_APPLICATION.md`.
- Review limitations: solo-mode session limitation (same session implemented, verified, and
  now reviews this change) — mitigated by delegating all substantive assessment to fresh,
  independent agent/Skill invocations, as Verification did: `negotiation-ai-sdlc:change-reviewer`
  (Agent), `negotiation-ai-sdlc:traceability-auditor` (Agent), `assess-security` (Skill),
  `assess-architecture` (Skill). None of the four had shell access in every case (`assess-security`
  and `assess-architecture` had Read/Grep/Glob only, no Bash), disclosed per-finding where it
  affects evidence strength.

## Summary

The implementation satisfies the accepted Intent, Specification, and Plan at the architectural
level: all four independent assessments confirm the source-of-truth separation
(`STAGE_CONTRACT.yaml` as sole eligibility authority; `manifest.yaml` and templates as
presentation/discovery-only) is intact and correctly enforced, the new `generate-prompt` Skill
is additive-only, no new package dependency was introduced, and the refusal/fail-closed
discipline is real and independently reproduced. However, Review — whose mandate is engineering
quality and residual risk, not re-litigating Verification's PASS_WITH_LIMITATIONS — surfaced two
independently corroborated HIGH-severity functional defects that Verification could not have
caught (one is a state-timing artifact only visible post-commit; the other stems from a
coverage gap in the very stages the defect lives in), plus five MEDIUM findings spanning
security, test design, and traceability completeness, plus a number of LOW/INFORMATIONAL
items. Per the governing rule that release approval requires no unresolved CRITICAL/HIGH/MEDIUM
correctness or security issue, **gate recommendation is CONDITIONAL_APPROVAL**, not APPROVE.

Severity-vocabulary note: this document uses the canonical template vocabulary
(BLOCKER/HIGH/MEDIUM/LOW/NOTE). No finding below reached BLOCKER. Mapped to the
CRITICAL/HIGH/MEDIUM/LOW/INFORMATIONAL vocabulary used in the review request: CRITICAL ≈
BLOCKER (none found), INFORMATIONAL ≈ NOTE.

## Findings

### RF-001: Self-referential stage-gate defect — `review-change`/`release` cannot process this change's own real Verification outcome

- Severity: `HIGH`
- Category: `CORRECTNESS`
- Requirement or policy: Plan risk R-005 (unresolved); `spec.md` FR-011 (error/refusal behavior)
- Evidence: `STAGE_CONTRACT.yaml:55` hardcodes `required_artifacts: [verification.md:result:PASS]`
  (exact match, uppercase); `release`'s entry hardcodes `review.md:gate_recommendation:APPROVE`
  with no accepted-alternative. This change's own real `verification.md` has
  `result: pass_with_limitations` (a value `sdlc/templates/verification.md` itself explicitly
  sanctions as canonical). Independently reproduced twice: `traceability-auditor` (AUD-1) via
  direct file inspection and `.git` metadata; `change-reviewer` (F-R02) by running
  `generate_prompt.py --stage review-change --change-id 20260908-sdlc-prompt-templates` against
  the real committed content in an isolated copy, reproducing verbatim: `REFUSED: required gate
  not passed: 'verification.md' result is 'pass_with_limitations', need 'PASS'`.
- Impact: the shipped tool refuses to generate a `review-change` prompt for exactly the kind of
  outcome this repository's own governance model treats as legitimate and release-eligible
  (`PASS_WITH_LIMITATIONS`, honestly disclosed limitations, non-blocking). This is not
  hypothetical or an edge case — it is this exact change, demonstrated against its own real
  artifacts. `EVIDENCE_STANDARD.md`'s result vocabulary doesn't list `pass_with_limitations`
  either, revealing a second, pre-existing governance-vocabulary gap this change inherited but
  did not resolve.
- Recommendation: widen `STAGE_CONTRACT.yaml`'s accepted values for `review-change`/`release` to
  a list (e.g. `[PASS, PASS_WITH_LIMITATIONS]` for verification; an accepted-risk alternative for
  release), requiring a minor `split_triple`/schema extension already anticipated by Plan's own
  R-005 language. Alternatively, explicit owner-accepted-risk disposition with a documented
  workaround if the narrower semantics are intentional — but R-005 must be explicitly closed
  either way, not left unresolved as shipped.
- Re-verification required: `YES`
- Disposition: `OPEN`
- Disposition owner and evidence: Maik — pending owner decision on remediation approach

### RF-002: All nine shipped templates permanently trigger Drift Link 2 (`stage_contract_revision: null`)

- Severity: `HIGH`
- Category: `CORRECTNESS`
- Requirement or policy: `spec.md` NFR-005 (drift must be surfaced, never silently absorbed —
  implying rare/meaningful, not universal noise); Plan's Link-2 drift design
- Evidence: every file in `prompt-library/sdlc/*.md` has `stage_contract_revision: null` in
  frontmatter (confirmed by both `change-reviewer` and `assess-architecture` independently via
  `Grep`). `check_drift_link()` treats a `null`/`"none"` recorded hash as an automatic mismatch
  against `STAGE_CONTRACT.yaml`'s current committed hash. `change-reviewer` reproduced this with
  a live generation run against the real commit: `drift_warning: true`, `recorded_hash: null`,
  `current_hash: "b55ddb4..."` for both `capture-intent` and `verify-change`. Root cause: all
  nine templates were committed in the *same* commit as `STAGE_CONTRACT.yaml`, so no template
  could have recorded that commit's own future hash at authoring time — a bootstrap sequencing
  problem the Plan's drift design never accounted for.
- Impact: until corrected, **every prompt generated by this feature, for every stage, reports
  `drift_warning: true` forever** — defeating NFR-005's intent by making the signal universal
  rather than a rare, meaningful flag (classic "boy who cried wolf"). Non-blocking by design
  (per FR-009), so not a gate-safety violation on its own, but a real, uncorrected implementation
  gap. `assess-architecture` independently identified the same underlying defect and rated it
  MEDIUM; this review adopts the higher severity given the demonstrated permanent, universal,
  NFR-005-defeating nature confirmed by live reproduction rather than static inspection alone.
- Recommendation: a follow-up commit that computes `STAGE_CONTRACT.yaml`'s real hash at (or
  after) `b55ddb4752f80d05d88826f593fbf6d723f6589c` and writes it into all nine templates'
  `stage_contract_revision` field, then commits. Mechanical, low-cost, no design change.
- Re-verification required: `YES`
- Disposition: `OPEN`
- Disposition owner and evidence: Maik — pending owner decision; re-run generation post-fix and
  confirm `drift_warning: false`

### RF-003: No path-containment check on manifest/Stage-Contract-sourced path segments — demonstrated escape via absolute path

- Severity: `MEDIUM`
- Category: `SECURITY`
- Requirement or policy: implicit filesystem-containment invariant already applied to
  `--change-id` (F-001's fix); `spec.md`'s "manifest is discovery-only/presentation-only" intent
- Evidence: `generate_prompt.py:328` (`template_path = root / TEMPLATES_DIR_REL /
  manifest_entry["template"]`) and `:268` (`artifact_file = change_dir / art_path`) — Python's
  `Path.__truediv__` silently discards all preceding segments when the right operand is
  absolute. `change-reviewer` set `manifest.yaml`'s `capture-intent.template` to
  `/tmp/secret_template.md` in an isolated copy and reran generation: succeeded (exit 0),
  rendering the arbitrary out-of-tree file's content into the output, bypassing
  `TEMPLATES_DIR_REL` containment entirely. `assess-security` independently flagged the same
  class of gap for both `art_path` and `manifest.template` (F-NEW-2) via static inspection.
- Impact: `manifest.yaml`/`STAGE_CONTRACT.yaml` are trusted, plugin-shipped, commit-gated files
  today, so this is not attacker-reachable without commit access — but it directly contradicts
  the design's own stated "presentation-only, discovery-only" invariant, is inconsistent with the
  containment rigor already applied to `--change-id`, and is real defense-in-depth exposure
  against future lower-trust contributions or accidental misconfiguration (a typo'd absolute
  path silently reading the wrong file rather than failing loudly).
- Recommendation: add an explicit containment check (`resolved.is_relative_to(intended_dir)`
  after `.resolve()`) for both the template path and each `required_artifacts` path component,
  refusing clearly on violation.
- Re-verification required: `YES`
- Disposition: `OPEN`
- Disposition owner and evidence: Maik — pending owner decision

### RF-004: `--stage` lacks the validation given to `--change-id` and is interpolated unsanitized into the output filename

- Severity: `MEDIUM`
- Category: `SECURITY`
- Requirement or policy: same containment invariant as F-001/RF-003
- Evidence: `generate_prompt.py:236-238` performs only a dict-membership check (`if args.stage
  not in stages`) — no `CHANGE_ID_RE`-equivalent regex, unlike `--change-id`'s validated path at
  `:219`. `:466` interpolates `args.stage` directly into
  `output_dir / f"{args.stage}-{generated_at_for_filename}.md"`.
- Impact: because `args.stage` must already match a key in `STAGE_CONTRACT.yaml`'s stage
  dictionary (a closed, trusted, plugin-defined set) before reaching the filename-construction
  line, this is not currently exploitable — but it is an inconsistency in the containment
  discipline the codebase otherwise applies rigorously, and would become exploitable if the
  stage set were ever made data-driven from a less trusted source.
- Recommendation: add the same regex-style validation applied to `--change-id`, or explicitly
  document why membership-in-a-closed-set is considered sufficient here.
- Re-verification required: `YES`
- Disposition: `OPEN`
- Disposition owner and evidence: Maik — pending owner decision

### RF-005: Four of nine supported stages have zero automated generation-test coverage — directly let RF-001 ship undetected

- Severity: `MEDIUM`
- Category: `TESTING`
- Requirement or policy: Plan SC-14 (validation design) *(corrected 2026-09-10, RF2-008 — no
  SC-14 step exists in `plan.md`; the intended reference is `plan.md`'s "## Test and evidence
  plan (Plan item 14)" section)*; VF-001 (related, narrower)
- Evidence: `test_generate_prompt.py`'s `FakeRootBuilder.STAGE_CONTRACT_TEMPLATE`/
  `MANIFEST_TEMPLATE` define only 5 of 9 stages (`capture-intent`, `create-spec`, `create-plan`,
  `verify-change`, `fix-diagnosed-bug`); zero matches for `diagnose-bug`, `implement-change`,
  `review-change`, `release` anywhere in the test file.
- Impact: none of the 27 passing tests could have caught RF-001, because `review-change` is
  never exercised by the harness at all. The harness quality for the 5 covered stages is
  genuinely good (refusals, drift, determinism, boundary all well-tested) — this looks like an
  oversight in fixture scope, not a structural limitation, but its consequence is now
  demonstrated, not theoretical.
- Recommendation: extend `FakeRootBuilder` to cover all 9 stages and add at least one
  successful-generation test per currently-uncovered stage before Release.
- Re-verification required: `YES`
- Disposition: `OPEN`
- Disposition owner and evidence: Maik — pending owner decision

### RF-006: VF-001 is entirely absent from `traceability.yaml`'s findings list

- Severity: `MEDIUM`
- Category: `TRACEABILITY`
- Requirement or policy: `TRACEABILITY.md`
- Evidence: `traceability-auditor` (AUD-2): `verification.md` records VF-001 with Impact "Low"
  and no standardized disposition tag (unlike F-001/F-002/F-003/VF-002, which all carry
  `FIXED`/`ACCEPTED_RISK`/`VERIFIED_FIXED`). `traceability.yaml.findings[]` contains F-001,
  F-002, F-003, VF-002 — VF-001 is not present at all.
- Impact: a reader of `traceability.yaml` alone would not know VF-001 exists or that it remains
  an accepted, non-blocking limitation. Per `ASSURANCE_BOUNDARY.md`'s rule, this stale/incomplete
  state in an *other* artifact is recorded here as a finding rather than silently corrected
  during this Review invocation.
- Recommendation: a subsequent, separately authorized step should backfill VF-001 into
  `traceability.yaml.findings[]` with an explicit disposition.
- Re-verification required: `NO`
- Disposition: `OPEN`
- Disposition owner and evidence: Maik — pending owner-authorized backfill

### RF-007: Plan risks R-001, R-002, R-003 never carried into `traceability.yaml`'s risk register

- Severity: `MEDIUM`
- Category: `TRACEABILITY`
- Requirement or policy: `TRACEABILITY.md`
- Evidence: `traceability-auditor` (AUD-3): `plan.md`'s Risks table lists R-001
  (template-prose-vs-Stage-Contract duplication, Medium impact), R-002 (`.sdlc/config.local.yaml`
  key-schema uncertainty at Plan time), R-003 (new `git` subprocess runtime dependency).
  `traceability.yaml.risks[]` only has R-004, R-006, R-007.
- Impact: R-002 and R-003 are functionally resolved by the implementation but that resolution is
  never recorded as a disposition. R-001 (Medium impact) is only mitigated by documentation
  instruction plus the (currently permanently-firing, see RF-002) Link-2 drift warning — a real,
  ongoing residual risk that should carry an explicit disposition in the canonical record but
  does not.
- Recommendation: a subsequent, separately authorized step should backfill R-001/R-002/R-003
  into `traceability.yaml.risks[]` with explicit dispositions.
- Re-verification required: `NO`
- Disposition: `OPEN`
- Disposition owner and evidence: Maik — pending owner-authorized backfill

### RF-008: Provenance header quoting inconsistency; risk of a bare, unquoted `None` YAML token

- Severity: `LOW`
- Category: `CORRECTNESS`
- Requirement or policy: same class of defect as VF-002 (not extended to this sibling field)
- Evidence: `generate_prompt.py:398-399` uses `{art["accepted_by"]!r}` / `{art["accepted_at"]!r}`
  — single-quoted, inconsistent with the double-quoted style used elsewhere in the same header.
  If an artifact lacks `accepted_by`/`accepted_at` (e.g. `verification.md`/`review.md`, which use
  `verifier`/`reviewer` instead), this renders the literal word `accepted_by: None` — read by a
  YAML parser as the string `"None"`, not a null value.
- Impact: low — nothing in this repo currently re-parses generated prompts as YAML (same
  mitigating factor cited for VF-002); does not block generation or corrupt canonical data.
- Recommendation: use `json.dumps(value)` or a consistent explicit-null helper, matching the
  double-quoted convention used elsewhere in the same block. Optional follow-up.
- Re-verification required: `NO`
- Disposition: `OPEN`
- Disposition owner and evidence: Maik — optional follow-up, not required before Release

### RF-009: Legacy docs retain "Status: Active" beside the new LEGACY/SUPERSEDED banner

- Severity: `LOW`
- Category: `MAINTAINABILITY`
- Requirement or policy: `spec.md` FR-010 (legacy-template disposition)
- Evidence: both `docs/claude-code-prompt-templates.md` and
  `docs/delivery/claude-code-prompt-templates-dev.md` retain `**Status:** Active` immediately
  above the new banner block.
- Impact: low — the banner text itself is unambiguous when read; this is a skim-risk, not a
  correctness defect. Matches Plan's own instruction (insert banner without altering other
  content) — a faithful, minimal implementation.
- Recommendation: optional follow-up; no action required for this Review.
- Re-verification required: `NO`
- Disposition: `OPEN`
- Disposition owner and evidence: Maik — optional follow-up, not required before Release

### RF-010: `plugin.json` JSON parse not wrapped in the `RefusalError` contract

- Severity: `LOW`
- Category: `MAINTAINABILITY`
- Requirement or policy: `spec.md` FR-011 (clean refusal for named error conditions)
- Evidence: `generate_prompt.py:378` (`json.loads(plugin_json_path.read_text(...))`) is not
  wrapped in the `RefusalError` contract used elsewhere; a malformed `plugin.json` would raise an
  unhandled `JSONDecodeError` rather than a clean, structured refusal.
- Impact: cosmetic/operability only — `plugin.json` is a plugin-owned, controlled file, not one
  of FR-011's nine named external-input refusal conditions, so not a contract violation; no
  partial output risk either way (failure occurs before the single `write_text` call).
- Recommendation: optional follow-up — wrap this (and remaining unwrapped parses) for full
  defensive consistency.
- Re-verification required: `NO`
- Disposition: `OPEN`
- Disposition owner and evidence: Maik — optional follow-up, not required before Release

### RF-011: `traceability.yaml` evidence prose uses non-canonical finding-ID format (`F-01` vs. `F-001`)

- Severity: `NOTE`
- Category: `TRACEABILITY`
- Requirement or policy: `TRACEABILITY.md`
- Evidence: `traceability-auditor` (AUD-4): evidence entry `E-106`'s prose reads "F-01/F-02/F-03"
  while the canonical `findings[]` IDs in the same file are zero-padded `F-001`/`F-002`/`F-003`.
- Impact: low — an exact-string cross-reference would fail to connect E-106 to the findings it
  describes, though the content is otherwise clearly the same.
- Recommendation: optional follow-up correction to `E-106`'s prose.
- Re-verification required: `NO`
- Disposition: `OPEN`
- Disposition owner and evidence: Maik — optional follow-up

### RF-012: `findings[].evidence` is free text, not a structured link to `evidence[].id`

- Severity: `NOTE`
- Category: `TRACEABILITY`
- Requirement or policy: `TRACEABILITY.md`
- Evidence: `traceability-auditor` (AUD-5): F-001/F-002/F-003/VF-002 all carry narrative evidence
  strings rather than referencing `E-xxx` IDs from the top-level evidence list.
- Impact: not a discovered contradiction, but a durability gap — a future edit removing
  E-106/E-201/E-210 would silently orphan these findings' evidentiary basis with no schema check.
- Recommendation: optional schema enhancement for future changes; not specific to this change.
- Re-verification required: `NO`
- Disposition: `OPEN`
- Disposition owner and evidence: Maik — optional follow-up, systemic not change-specific

### RF-013: NFR-003 has no acceptance criterion

- Severity: `NOTE`
- Category: `TRACEABILITY`
- Requirement or policy: `spec.md` NFR-003
- Evidence: `traceability-auditor` (AUD-6): `traceability.yaml`'s NFR-003 has
  `acceptance_criteria: []`; `spec.md`'s AC-001..AC-008 contains no NFR-003-specific criterion.
- Impact: honestly disclosed (empty list, not fabricated) and independently evidenced via
  E-102/E-103/E-209, but a real, small gap in `spec.md`'s own AC coverage of its NFRs.
- Recommendation: optional follow-up to add an explicit AC for NFR-003 in a future revision.
- Re-verification required: `NO`
- Disposition: `OPEN`
- Disposition owner and evidence: Maik — optional follow-up

### RF-014: SC-08 and SC-11 are real, executed plan steps never linked to any requirement

- Severity: `LOW`
- Category: `TRACEABILITY`
- Requirement or policy: `TRACEABILITY.md`
- Evidence: `traceability-auditor` (AUD-7): `references/PROMPT_LIBRARY.md` (SC-08) and the
  `CHANGELOG.md` 0.2.0 entry (SC-11) both confirmed present on disk; neither ID appears in any
  `requirements[].plan_steps` array.
- Impact: opposite direction from a fabricated/phantom reference — real, completed steps simply
  under-linked in the traceability record.
- Recommendation: optional follow-up to add SC-08/SC-11 to the relevant requirements'
  `plan_steps[]` arrays.
- Re-verification required: `NO`
- Disposition: `OPEN`
- Disposition owner and evidence: Maik — optional follow-up

### RF-015: Undisclosed deviation — test fixtures use `tempfile` instead of a checked-in fixtures directory

- Severity: `NOTE`
- Category: `TRACEABILITY`
- Requirement or policy: `plan.md` SC-09
- Evidence: `traceability-auditor` (AUD-8): Plan's SC-09 specifies
  `scripts/tests/fixtures/**` (checked-in); the shipped test file uses
  `tempfile.TemporaryDirectory()` throughout; no `scripts/tests/fixtures/` directory exists.
- Impact: functionally equivalent (isolation from real `sdlc/changes/` achieved, confirmed) but,
  unlike this change's otherwise unusually disciplined self-disclosure of deviations, this one
  deviation is not disclosed anywhere.
- Recommendation: optional — document the deviation in `plan.md`'s deviation record, or note it
  in a future revision. Not a functional concern.
- Re-verification required: `NO`
- Disposition: `OPEN`
- Disposition owner and evidence: Maik — optional follow-up

### Confirmatory note (no finding, no new risk)

Both `change-reviewer` and `assess-architecture` independently confirmed: `GATE_MODEL.md`
untouched by this commit; `STAGE_CONTRACT.yaml` is the sole file anywhere in the new surface
carrying `context_class`/`required_artifacts`; `manifest.yaml` and all 9 templates carry only
discovery/presentation fields; Link 1 (Stage Contract ↔ Skill) hashes correct for all 8 real
paired Skills; zero new package dependencies (stdlib only, `git` via `subprocess` disclosed and
non-blocking); `generate-prompt/SKILL.md` is narrow, additive-only, and consistent with sibling
Skill conventions; rollback is clean (only one write target exists in the script; no canonical
lifecycle artifact is ever a write target); malformed-YAML fuzzing (4 distinct cases) produced
clean, explicit refusals, never a silent mis-parse or uncaught traceback. This corroborates, and
does not contradict, `verification.md`'s `PASS_WITH_LIMITATIONS` result and VF-002's
`VERIFIED_FIXED` disposition.

## VF-001 — final Review disposition

**DEFERRED_TEST_DEBT.**

Rationale: VF-001 concerns `test_repository_boundary_not_read` being weaker than the Plan
originally specified (no file-open instrumentation) for AC-005/NFR-002. The underlying safety
property — that `generate_prompt.py` never reads repository content outside `shared-context`
beyond an authorized truthiness check on two config fields — has now been independently
reconfirmed true on **three** separate occasions by direct code inspection (implementation
session, the original `verifier` agent, and again by `change-reviewer` and `assess-architecture`
during this Review), so this is not treated as `REQUEST_REMEDIATION`. It is not treated as a
clean `ACCEPTED_RESIDUAL_RISK` either, because RF-005 demonstrates that the broader pattern this
finding belongs to (weak/absent test coverage for specific behaviors and stages) has a real,
demonstrated consequence elsewhere in this same change (RF-001 shipped undetected through a
27/27-passing suite). VF-001 itself remains low-priority, non-blocking test debt that should be
strengthened alongside RF-005's broader coverage fix, not addressed in isolation, and not
silently dropped — RF-006 already flags that it must also be correctly recorded in
`traceability.yaml`.

## VF-002 — reconfirmed

**VERIFIED_FIXED — unchanged.** No new evidence from any of the four Review-stage assessments
contradicts this disposition; `change-reviewer`'s confirmatory note and `assess-architecture`'s
independent code read both corroborate the fix is real, structurally valid, and confined to its
authorized surface.

## Policy assessments

| Policy | Status | Result | Findings | Notes |
|---|---|---|---|---|
| `sdlc/policies/architecture.md` | DRAFT | ADVISORY | RF-001, RF-002, RF-003, RF-004 | Not an approved gate per `POLICY_APPLICATION.md`; findings assessed against accepted `intent.md`/`spec.md`/`plan.md` and general architectural-integrity criteria instead |
| `sdlc/policies/security.md` (and all other domain policies) | DRAFT | ADVISORY | RF-003, RF-004 | Same as above — no approved policy exists to gate against for security in this repository at this time |

## Traceability review

| Check | Result | Gaps |
|---|---|---|
| Intent to requirements | PASS | All Intent scope items map to FR-001–FR-014/FR-002a/NFR-001–005; no orphaned scope item |
| Requirements to acceptance criteria | PASS except NFR-003 | RF-013: NFR-003 has `acceptance_criteria: []` in `spec.md`'s own AC coverage |
| Plan to implementation | PASS, spot-checked | Sampled FR-001, FR-002a, FR-004, FR-008, FR-010, FR-013 implementation paths all verified present and substantively correct |
| Acceptance criteria to evidence | PASS | Every cited test name exists verbatim in `test_generate_prompt.py`; every cited evidence ID exists in `traceability.yaml.evidence[]` |
| Findings to disposition | GAPS FOUND | RF-006 (VF-001 missing from `traceability.yaml.findings[]`); RF-007 (R-001/R-002/R-003 missing from `traceability.yaml.risks[]`); RF-011/RF-012 (ID-format and structured-link gaps, systemic/minor) |
| Release and outcome instrumentation | NOT_APPLICABLE | `releases: []` / `outcomes: []` are correctly empty — this change has not been released |

Confirmed: no finding from any prior stage disappeared without an explicit disposition in this
Review. F-001/F-002/F-003 (implementation-stage) and VF-002 (verification-stage) all retain
their prior dispositions, independently reconfirmed rather than merely carried forward. VF-001
receives its first explicit final disposition here (`DEFERRED_TEST_DEBT`, above) precisely
because RF-006 caught that it had none in the canonical record — nothing was allowed to remain
silently unaccounted for.

## Gate recommendation

- Recommendation: `CONDITIONAL_APPROVAL`
- Blocking findings (must be resolved, or explicitly owner-dispositioned as accepted risk with
  documented rationale, before `release`): `RF-001, RF-002, RF-005` (HIGH/MEDIUM-with-demonstrated-consequence,
  correctness), `RF-003, RF-004` (MEDIUM, security), `RF-006, RF-007` (MEDIUM, traceability
  completeness — required so the canonical record accurately reflects the change's true state
  before release)
- Required remediation: (1) widen or otherwise resolve `STAGE_CONTRACT.yaml`'s
  `review-change`/`release` accepted-value check (RF-001); (2) populate real
  `stage_contract_revision` hashes in all nine templates (RF-002); (3) extend test coverage to
  the four currently-untested stages, at minimum `review-change` (RF-005); (4) add path
  containment checks for manifest/Stage-Contract-sourced path segments (RF-003) and validate
  `--stage` consistently with `--change-id` (RF-004); (5) backfill VF-001 and R-001/R-002/R-003
  into `traceability.yaml` (RF-006, RF-007) as a separately authorized correction, per
  `ASSURANCE_BOUNDARY.md` — not performed in this Review invocation.
- Accepted residual risks: RF-008, RF-009, RF-010, RF-011, RF-012, RF-013, RF-014, RF-015 (all
  LOW/NOTE) — optional follow-ups, not required before release, consistent with how VF-001 was
  previously handled at Verification.

---

# Round 2 — Post-remediation Review (2026-09-10)

Round 1's content above is preserved unedited, per `ARTIFACT_CONTRACT.md` rule 8 (preserve
superseded revisions through explicit reference; do not erase history). This section is a
genuinely fresh, independent Review round — not an edit to Round 1's findings — triggered by
owner-authorized remediation of RF-001, RF-002, RF-003, RF-004, RF-005, RF-006, RF-007 since
Round 1.

## Round 2 scope

- Implementation reference: `b55ddb4752f80d05d88826f593fbf6d723f6589c` →
  `26f4d1b0715389f0c73381f5c4e5b4e7f7c4c43e` (RF-001/RF-003/RF-004 fixes + the
  `stamp_stage_contract_revision.py` mechanism) → `a870c543aed473bdeacc2e2bff6eebcb65ead723`
  (RF-002 template stamping), **plus an uncommitted working-tree addition** to
  `tooling/claude-marketplace/plugins/negotiation-ai-sdlc/scripts/tests/test_generate_prompt.py`
  (`AllStageCoverageTests`, +243 lines, RF-005). Disclosed explicitly rather than pinned to a
  single clean commit, because it isn't one yet — see RF2-002 below.
- Artifacts reviewed: the same as Round 1, plus `traceability.yaml`'s extensive updates across
  the RF-001–RF-007 remediation passes (evidence E-301 through E-308) and `verification.md`'s
  two further addenda (RF-001–RF-004 focused re-verification; RF-002 closure re-verification).
- Independence: four freshly-invoked assessments, each with no memory of the other or of
  Round 1's specific text — `negotiation-ai-sdlc:change-reviewer` (Agent),
  `negotiation-ai-sdlc:traceability-auditor` (Agent), `assess-security` (Skill),
  `assess-architecture` (Skill). Same tool-access limitation as Round 1 disclosed again by both
  Skills (Read/Grep/Glob only, no Bash) — where this affected evidence strength, each assessment
  said so explicitly rather than overclaiming.
- Applicable approved policies: unchanged — still none; all domain policies remain `draft`.

## RF-001–RF-007 independent re-confirmation

All four Round 2 assessments independently re-derived, from fresh evidence (not from trusting
`traceability.yaml`'s own prose), that RF-001 through RF-007 are genuinely fixed at the code
level:

- **RF-001**: `change-reviewer` regenerated `review-change`/`release` live against this real
  change's real `pass_with_limitations`/`conditional_approval` state — both now succeed.
  `assess-security` independently re-derived that `accepted_values()`/`normalize_value()` is
  exact, case-insensitive membership against named literals, never truthiness, and that
  `STAGE_CONTRACT.yaml` remains the sole eligibility authority (zero leakage into
  `manifest.yaml`/templates/`GATE_MODEL.md`).
- **RF-002**: all 9 templates independently confirmed stamped with `STAGE_CONTRACT.yaml`'s real
  committed hash by both `change-reviewer` and `assess-architecture`; live generation confirmed
  `drift_warning: false`/`drift_details: []` for a clean stage.
- **RF-003/RF-004**: `change-reviewer` and `assess-security` each independently reproduced live
  PoCs (absolute-path template override, `--stage` traversal/path-like values) and confirmed
  clean refusal in every case, with `resolve_contained()`/`STAGE_ID_RE` unchanged and unregressed
  by the later commits.
- **RF-005**: `change-reviewer`, `traceability-auditor`, and `assess-architecture` all
  independently confirmed `AllStageCoverageTests` genuinely copies the real, shipped
  `STAGE_CONTRACT.yaml`/`manifest.yaml`/templates (not a hand-typed duplicate) and drives
  positive/negative/special-state coverage for all 9 stages. `change-reviewer` went further and
  empirically mutated a disposable copy of `STAGE_CONTRACT.yaml` two ways (a bogus extra
  accepted value; the requirement removed entirely) and confirmed the suite fails loudly both
  times — direct proof, not an assumption, that the suite catches a weakened gate.
- **RF-006/RF-007**: both `change-reviewer` and `traceability-auditor` independently confirmed
  the `VF-001`/`R-001`/`R-002`/`R-003` backfills are present, evidenced, and not fabricated —
  but `traceability-auditor` also found the backfill **incomplete** (see RF2-004 below).

Regression, independently re-run by multiple assessments: full suite **56/56 passing**;
`claude plugin validate` pass; `--strict` marketplace validate pass; structural validator
PASSED for this change and the unaffected pilot change; `intent.md`/`spec.md`/`plan.md`
re-confirmed unchanged (`accepted`/`"Maik"`/`"2026-09-08"`).

## Round 2 findings

### RF2-001: `review.md` was never regenerated after RF-001–RF-007 closed, directly contradicting `traceability.yaml`

- Severity: `HIGH`
- Category: `TRACEABILITY`
- Requirement or policy: `GATE_MODEL.md`'s Review gate; `ASSURANCE_BOUNDARY.md`
- Evidence: independently and identically flagged by both `change-reviewer` (as `CR2-001`) and
  `traceability-auditor` (as `AUD2-3`). Before this Round 2 section was appended, this file's
  frontmatter still read `status: draft`, `updated: "2026-09-09"`,
  `implementation_reference: "b55ddb4752f80d05d88826f593fbf6d723f6589c"` (the original commit
  only), and every one of RF-001–RF-007's own `Disposition:` lines in Round 1 above still read
  `OPEN` — while `traceability.yaml` claimed all seven `VERIFIED_FIXED`, evidenced only through
  `verification.md` addenda and `traceability.yaml` prose, never through a fresh Review-stage
  artifact. Both agents note this closure evidence was attributed to `verify-change`/
  `fix-diagnosed-bug`-labeled work, not to a `review-change` re-run — a different stage's mandate
  under `ASSURANCE_BOUNDARY.md`.
- Impact: a reader opening only `review.md` (the canonical artifact whose `gate_recommendation`
  field the tool's own `release` gate check reads) would see a materially false, still-blocking
  picture. This is exactly the failure mode `GATE_MODEL.md`/`ASSURANCE_BOUNDARY.md` exist to
  prevent.
- Recommendation: this is being addressed by the existence of this very Round 2 section — a
  fresh `review-change` invocation, producing an updated `review.md` with a current
  `implementation_reference`, current findings, and a re-affirmed gate recommendation. Going
  forward, a finding's closure should not be considered fully recorded until the review-change
  stage itself re-affirms it, not only `traceability.yaml`.
- Re-verification required: `NO` (addressed by this Round 2 regeneration itself)
- Disposition: `FIXED` (by this Round 2 regeneration)
- Disposition owner and evidence: Maik — this section is the corrective action

### RF2-002: The remediation implementation is not fully committed; RF-005's test coverage exists only in the working tree

- Severity: `HIGH`
- Category: `TRACEABILITY` / `PROCESS`
- Requirement or policy: `GATE_MODEL.md` immutability expectations; release reconstructability
- Evidence: `change-reviewer` (`CR2-004`, partial) and `assess-architecture` (own MEDIUM finding)
  both independently flagged that `AllStageCoverageTests` — the artifact backing RF-005's
  `VERIFIED_FIXED` disposition — is working-tree-only. `repositories.shared_context.commits`
  lists only 3 hashes, none of which include this delta; a clean checkout of the current tip
  (`a870c543`) would show 46 tests passing, not the 56 `traceability.yaml` and `verification.md`
  both cite.
- Impact: the canonical record is not currently reproducible from committed history alone — a
  real evidentiary gap, though not evidence of fabrication (the working-tree content is real and
  was independently confirmed by all four Round 2 assessments).
- Recommendation: commit the RF-005 test-file delta as its own commit before this change is
  considered release-ready.
- Re-verification required: `YES` (after the commit lands)
- Disposition: `OPEN`
- Disposition owner and evidence: Maik — pending an explicitly authorized commit step (this
  Review invocation does not commit, per its own workflow)

### RF2-003: RF-001–RF-005's remediation evidence is labeled `producer: fix-diagnosed-bug` without the `debug-evidence.md` artifact that stage's gate requires

- Severity: `MEDIUM`
- Category: `PROCESS`
- Requirement or policy: `fix-diagnosed-bug/SKILL.md`'s entry gate; `GATE_MODEL.md`'s
  deterministic-remediation fast path (defined under the Diagnosis gate)
- Evidence: `change-reviewer` (`CR2-002`): no `debug-evidence.md` exists anywhere under this
  change's directory (`traceability.yaml`'s own header records `debug_evidence: null`); the
  `fix-diagnosed-bug` Skill's entry gate presupposes one even for the fast path ("for a
  fast-path diagnosis, `debug-evidence.md` states which deterministic-remediation criteria were
  satisfied"). Yet evidence entries E-301, E-302, E-303, E-306, E-307 all cite
  `producer: fix-diagnosed-bug`, and every RF-001–RF-005 disposition text invokes the fast-path
  criteria directly in prose rather than through that artifact. The owner's own chat messages
  served as the authorization record instead — real and explicit, but not persisted in the
  artifact the tool's own governance model names for this purpose.
- Impact: the remediation work itself is independently confirmed real and sound; this is a
  self-consistency/dogfooding gap in how it was attributed, not a defect in the fix.
- Recommendation: either retroactively create a `debug-evidence.md` documenting the fast-path
  authorization for RF-001–RF-005 (the six criteria were genuinely satisfied — this is a
  paperwork gap, not a substantive one), or relabel the affected evidence entries' `producer`
  field to avoid implying a lifecycle stage that was never actually run through the tool.
- Re-verification required: `NO`
- Disposition: `OPEN`
- Disposition owner and evidence: Maik — pending owner decision

### RF2-004: Plan risk R-005 — the risk that directly predicted RF-001 — is still missing from `traceability.yaml.risks[]`, even after RF-007's dedicated backfill

- Severity: `MEDIUM`
- Category: `TRACEABILITY`
- Requirement or policy: `TRACEABILITY.md`
- Evidence: independently and identically flagged by both `change-reviewer` (`CR2-003`) and
  `traceability-auditor` (`AUD2-2`). `plan.md`'s Risks table defines `R-005`
  (the exact ambiguity that materialized as RF-001, a HIGH finding); `traceability.yaml`'s own
  RF-001 entry says "Traces to unresolved Plan risk R-005" — yet RF-007's backfill added only
  R-001, R-002, R-003, leaving R-005 itself absent from `risks[]`.
- Impact: the risk most directly tied to this change's highest-severity finding has no
  disposition anywhere in the canonical record — the same class of gap RF-007 existed to close,
  recurring inside RF-007's own fix.
- Recommendation: backfill R-005 into `traceability.yaml.risks[]`, disposition likely
  `SUPERSEDED_STALE_CLAIM` or a similar "resolved by RF-001" framing, using the existing
  vocabulary already established for R-002/R-004/R-006.
- Re-verification required: `NO`
- Disposition: `OPEN`
- Disposition owner and evidence: Maik — pending owner-authorized backfill

### RF2-005: `R-001`/`R-002`/`R-003` IDs collide between `intent.md`'s and `plan.md`'s independent risk registers, disambiguated only by prose

- Severity: `MEDIUM`
- Category: `TRACEABILITY`
- Requirement or policy: `TRACEABILITY.md` (stable ID discipline)
- Evidence: `traceability-auditor` (`AUD2-1`): `intent.md`'s Risks table defines its own
  R-001/R-002/R-003 (different subjects entirely — generator reliability, template/Skill drift,
  bounded-context criteria) from `plan.md`'s R-001/R-002/R-003 (template-prose duplication,
  `.sdlc/config.local.yaml` schema, `git` subprocess dependency). `traceability.yaml`'s backfill
  (RF-007) uses `plan.md`'s versions, disambiguated only by a "plan.md Risks table — " prose
  prefix, not a structured, namespaced field.
- Impact: no current contradiction (only one of each ID is actually backfilled), but a real
  design fragility — a future editor backfilling `intent.md`'s R-001/R-002/R-003 would either
  collide with or silently overwrite the current, unrelated entries of the same ID.
- Recommendation: optional follow-up — namespace risk IDs by source artifact (e.g. `INTENT-R-001`
  vs `PLAN-R-001`) in a future schema revision, or explicitly document that `risks[]` entries are
  disambiguated by prose prefix only, by convention.
- Re-verification required: `NO`
- Disposition: `OPEN`
- Disposition owner and evidence: Maik — optional follow-up, systemic schema question

### RF2-006: No `CHANGELOG.md`/`plugin.json` version bump for the two hardening commits

- Severity: `LOW`
- Category: `MAINTAINABILITY`
- Requirement or policy: none specific; general release-hygiene expectation
- Evidence: `change-reviewer` (`CR2-005`): `CHANGELOG.md`'s latest entry (`0.2.0`) describes only
  the original feature commit; `26f4d1b`'s (gate-value grammar, path containment, stage-ID
  validation, stamping mechanism) and `a870c54`'s changes have no changelog entry, and
  `plugin.json` still reports `0.2.0`.
- Impact: low — the `|` grammar is documented in `PROMPT_LIBRARY.md`, so not undocumented, just
  unversioned.
- Recommendation: optional follow-up; add a `0.2.1` entry and bump `plugin.json` before or
  shortly after release.
- Re-verification required: `NO`
- Disposition: `OPEN`
- Disposition owner and evidence: Maik — optional follow-up

### RF2-007: `verification.md`'s frontmatter `updated` date predates its own latest addendum

- Severity: `NOTE`
- Category: `MAINTAINABILITY`
- Requirement or policy: `ARTIFACT_CONTRACT.md` rule 7 (update `updated` metadata when meaning
  changes)
- Evidence: `change-reviewer` (`CR2-006`): `verification.md` contains a
  "Focused re-verification addendum (2026-09-10)" section, but frontmatter `updated` still reads
  `"2026-09-09"`.
- Impact: cosmetic; same class of staleness as RF2-001 but far lower stakes (the body content
  itself is not contradicted, just the metadata timestamp).
- Recommendation: optional; bump `updated` when `verification.md` is next touched.
- Re-verification required: `NO`
- Disposition: `OPEN`
- Disposition owner and evidence: Maik — optional follow-up

### RF2-008: RF-005's own finding text (Round 1) cites a nonexistent "Plan SC-14"

- Severity: `NOTE`
- Category: `TRACEABILITY`
- Requirement or policy: none
- Evidence: `traceability-auditor` (`AUD2-4`): Round 1's RF-005 finding above cites
  "Plan SC-14 (validation design)"; `plan.md`'s actual step numbering runs only SC-01 through
  SC-12 (plus SC-03a) — the real citation should be "Plan item 14" (the Test-and-evidence
  table's section-numbering label, not an SC step code). Pre-existing citation error, newly
  caught this round.
- Impact: trivial; does not affect RF-005's substance or its now-`VERIFIED_FIXED` disposition.
- Recommendation: optional correction to the Round 1 RF-005 citation above.
- Re-verification required: `NO`
- Disposition: `OPEN`
- Disposition owner and evidence: Maik — optional follow-up

### RF2-009: `resolve_contained()`'s refusal message discloses the resolved absolute filesystem root

- Severity: `LOW`
- Category: `SECURITY`
- Requirement or policy: none specific; defense-in-depth / future-trust-model consideration
- Evidence: `assess-security` (`F-NEW-A`): `generate_prompt.py`'s `resolve_contained()` refusal
  message includes the resolved absolute base path, printed to stderr on any containment
  refusal and, per the `generate-prompt` Skill's own instruction, relayed verbatim to the
  invoking session.
- Impact: not exploitable under the current trust model (`manifest.yaml`/`STAGE_CONTRACT.yaml`
  are commit-gated, not attacker-reachable inputs — the same reasoning RF-003 already applied).
  Recorded because it is genuinely new, not named in any prior finding: if this tool's trust
  model ever changes (e.g. a future CI workflow posting this output to a shared/public log), the
  absolute local path would leak into that log.
- Recommendation: optional follow-up — print only the relative path, not the resolved absolute
  one.
- Re-verification required: `NO`
- Disposition: `OPEN`
- Disposition owner and evidence: Maik — optional follow-up, same trust-model reasoning as RF-003

### Confirmatory note (no finding, no new risk) — Round 2

`assess-architecture` independently noted, informationally: `STAGE_CONTRACT.yaml`'s
`output_artifact` and `assurance_agents` fields are validated for presence but never otherwise
read or rendered anywhere in `generate_prompt.py` — schema-complete but currently inert at
runtime. Not a defect (pre-existing since the original commit, not introduced by any
remediation); noted for a possible future cleanup pass. Both `change-reviewer` and
`assess-architecture` also independently re-confirmed rollback remains clean (all new files,
small isolated edits to shared files, zero canonical-artifact write targets) and that the whole
capability, including this Round 2's findings, could still be cleanly removed.

## VF-001 — reconfirmed (Round 2)

**DEFERRED_TEST_DEBT — unchanged.** `change-reviewer` independently re-examined VF-001 in Round
2 and confirmed RF-008 (the bare `None` YAML token risk) is "still present and live," and that
nothing in the RF-001–RF-007 remediation altered VF-001's underlying property or its
Round 1 disposition. No new evidence contradicts `DEFERRED_TEST_DEBT`.

## Traceability review — Round 2

| Check | Result | Gaps |
|---|---|---|
| RF-001–RF-007 disposition accuracy | GAPS FOUND | Code-level fixes independently confirmed real (see above); RF2-001 (this artifact was stale relative to `traceability.yaml`, now corrected by this section); RF2-002 (RF-005's evidence is uncommitted) |
| Risk register completeness | GAPS FOUND | RF2-004 (R-005 still missing); RF2-005 (ID-collision fragility between `intent.md`/`plan.md` risk registers) |
| Process/stage attribution | GAPS FOUND | RF2-003 (fast-path remediation lacks a `debug-evidence.md` artifact) |
| Regression to Round 1 / F-001 / VF-002 | PASS | Independently re-confirmed by multiple Round 2 assessments; full suite 56/56, all validators pass |
| RF-008–RF-015 (Round 1 accepted residual risks) | PASS, unchanged | Independently re-examined by `change-reviewer`; all remain accurately characterized as LOW/NOTE, non-blocking |

Confirmed: no finding from Round 1 disappeared without an explicit disposition in Round 2.
RF-001, RF-003, RF-004, RF-005, RF-006, RF-007 are `VERIFIED_FIXED` (per `traceability.yaml`,
independently re-confirmed above); RF-002 is `VERIFIED_FIXED` (its two-commit stamping sequence
completed and independently re-verified); RF-008–RF-015 remain `OPEN`/accepted residual risk,
unchanged. Five new findings (RF2-002 through RF2-006) plus two NOTE-level items (RF2-007,
RF2-008) and one LOW security item (RF2-009) are added; RF2-001 is resolved by this section's
own existence.

## Gate recommendation — Round 2 (supersedes Round 1's, per this file's frontmatter)

- Recommendation: `CONDITIONAL_APPROVAL`
- Blocking findings (must be resolved, or explicitly owner-dispositioned as accepted risk with
  documented rationale, before `release`): `RF2-002` (HIGH — commit the RF-005 test delta),
  `RF2-003` (MEDIUM — process/attribution gap for the fast-path remediation),
  `RF2-004` (MEDIUM — R-005 still missing from the risk register),
  `RF2-005` (MEDIUM — risk-ID collision fragility)
- Required remediation: (1) commit the uncommitted `test_generate_prompt.py` delta as its own
  commit; (2) either create a retroactive `debug-evidence.md` for the fast-path remediations or
  relabel the affected evidence entries; (3) backfill Plan risk R-005 into
  `traceability.yaml.risks[]`; (4) resolve or explicitly accept the R-001/R-002/R-003
  ID-namespace collision between `intent.md` and `plan.md`'s risk registers.
- Accepted residual risks: `RF2-006`, `RF2-007`, `RF2-008`, `RF2-009` (LOW/NOTE), plus all of
  Round 1's RF-008–RF-015 (unchanged, still LOW/NOTE, still non-blocking).
- Not `APPROVE`: per the governing rule (approval requires no unresolved blocker or high-severity
  issue unless a named owner explicitly accepts the risk), RF2-002 (HIGH) remains open.
- Not `REJECT`/`BLOCKED`: all four Round 2 assessments independently confirm the underlying
  engineering (RF-001–RF-007's actual code fixes) is sound, well-evidenced, and unregressed —
  the open items are process/traceability-completeness gaps, not defects requiring redesign or
  further diagnosis.

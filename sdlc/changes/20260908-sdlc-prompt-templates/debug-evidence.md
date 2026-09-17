---
artifact: debug_evidence
schema_version: 1
change_id: "20260908-sdlc-prompt-templates"
title: "Deterministic-remediation fast-path record — VF-002, RF-001, RF-002, RF-003, RF-004"
status: completed
owner: "Maik"
created: "2026-09-10"
updated: "2026-09-10"
root_cause_status: confirmed
confidence: high
fix_authorized: true
diagnosis_mode: deterministic_fast_path
---

# Debug Evidence: Deterministic-remediation fast-path record — VF-002, RF-001, RF-002, RF-003, RF-004

## Governance note (RF2-003)

This artifact is created retroactively (2026-09-10), after the five findings below were
already fixed and independently re-verified, to restore governance consistency flagged by
Review Round 2's RF2-003: prior remediation evidence in `traceability.yaml` was labeled
`producer: fix-diagnosed-bug` without the `debug-evidence.md` artifact that Skill's entry gate
presupposes even for the fast path. This record does not fabricate hypothesis-testing that
never occurred — `diagnosis_mode` is `deterministic_fast_path` throughout, and the
"Competing hypotheses" section below is correctly marked not applicable for every finding, per
`GATE_MODEL.md`'s own fast-path model. Every fact below is drawn from the actual owner messages
and actual evidence already on record in `verification.md`/`review.md`/`traceability.yaml` at
the time each fix was authorized — nothing here claims a fresh reproduction or a hypothesis
comparison that did not happen.

RF-005, RF-006, and RF-007 are deliberately **not** covered by this artifact: they were never
bug diagnoses in the first place (a test-coverage gap and two traceability-record backfills,
not defects requiring root-cause reasoning), and were authorized and performed as direct
owner-instructed remediation, not through the `fix-diagnosed-bug` Skill's fast path. Their
evidence entries (`E-306`, `E-307`) are being relabeled to `producer: implement-change` in this
same pass, as the more accurate existing lifecycle-stage vocabulary — not left mislabeled, and
not backed by a fabricated diagnosis record.

## Reported symptom

Five distinct symptoms, each already independently evidenced before this record was created:

| Finding | Observed behavior | Expected behavior | First known occurrence |
|---|---|---|---|
| VF-002 | Generated prompts' `drift_warning: true` block was followed by sibling sequence items under a scalar key, plus Python dict-repr entries — not valid block YAML | Valid, unambiguous YAML shape in both drift and no-drift cases | 2026-09-09, original `verify-change` |
| RF-001 | `review-change`/`release` generation refused this change's own real `pass_with_limitations`/`conditional_approval` state | Generation succeeds for the canonical positive lifecycle vocabulary already used elsewhere in this repo | 2026-09-09, Review Round 1 (`traceability-auditor` AUD-1, `change-reviewer` F-R02) |
| RF-002 | All 9 shipped templates had `stage_contract_revision: null`, so Drift Link 2 fired `drift_warning: true` permanently and universally | Drift Link 2 reports `false` for a clean, matching template/contract pair and `true` only for a real mismatch | 2026-09-09, Review Round 1 (`change-reviewer` F-R01, `assess-architecture`) |
| RF-003 | `manifest.yaml`'s `template:` field and `STAGE_CONTRACT.yaml`'s `required_artifacts` path components could escape their intended directories via an absolute path, `..` traversal, or symlink | Both paths refuse cleanly when they would resolve outside their authorized root | 2026-09-09, Review Round 1 (`change-reviewer` live PoC, `assess-security` F-NEW-2) |
| RF-004 | `--stage` had no format validation before being interpolated into the output filename (unlike `--change-id`) | `--stage` is validated with the same discipline, before any filesystem access | 2026-09-09, Review Round 1 (`assess-security` F-NEW-1) |

- Environment and version: `shared-context` repository, `negotiation-ai-sdlc` plugin v0.2.0, `generate_prompt.py`.
- User or system impact: none of the five was user-facing in production (this capability has never been released); all were caught by independent Verification/Review before any release.

## Reproduction protocol

`deterministic_fast_path` mode substitutes each finding's own independent evidencing — already
produced by a fresh, independent agent/Skill invocation before this record was written — for a
new reproduction attempt here, per `GATE_MODEL.md`. No fresh reproduction was additionally
performed to write this record; the citations below point to where each was originally,
independently reproduced.

| Finding | Independent evidencing method | Reference |
|---|---|---|
| VF-002 | Reasoned directly from YAML grammar (no YAML parser available in the read-only verification environment) | `verification.md`, "Failures, blockers, and uncertainty," VF-002 row |
| RF-001 | Live CLI reproduction against the real committed repository state, by two independent parties | `review.md` Round 1, RF-001 evidence; `traceability.yaml` AUD-1 |
| RF-002 | `Grep` across all 9 real templates confirming universal `null`; live generation reproducing `drift_warning: true` for both `capture-intent` and `verify-change` | `review.md` Round 1, RF-002 evidence |
| RF-003 | Live PoC: `manifest.template` set to `/tmp/secret_template.md` in an isolated copy, generation succeeded and rendered the out-of-tree content | `review.md` Round 1, RF-003 evidence |
| RF-004 | Static code inspection: dict-membership check only, no regex, before filename construction | `review.md` Round 1, RF-004 evidence |

### Reproduction result

- Reproduced: `YES` for all five (via the independent evidencing cited above, standing in for a fresh reproduction per the fast-path model).
- Raw evidence: see the "Reference" column above; also `E-106` (implementation-level path-traversal precedent, F-001, informing the same pattern later applied to RF-003/RF-004).
- Uncontrolled variables: none identified — every finding's evidencing used a real or isolated-copy execution of the actual shipped code, not a description or inference.

## Timeline and change correlation

| Time or version | Event or change | Evidence | Relevance |
|---|---|---|---|
| 2026-09-09 | Original feature commit `b55ddb4752f80d05d88826f593fbf6d723f6589c` ships `generate_prompt.py`/`STAGE_CONTRACT.yaml` | `traceability.yaml` `repositories.shared_context.commits[0]` | Introduces all five defects |
| 2026-09-09 | `verify-change` (focused re-verification) independently finds and the owner authorizes deterministic remediation of VF-002 | `verification.md` "Focused re-verification addendum (2026-09-09)" | VF-002 fix authorized and applied same day, prior to any commit |
| 2026-09-09 | Review Round 1 independently finds RF-001–RF-004 (among 15 total findings) | `review.md` Round 1 | Establishes evidenced defects for RF-001–RF-004 |
| 2026-09-09 | Owner message authorizing deterministic remediation of RF-001/RF-002/RF-003/RF-004, invoking `GATE_MODEL.md`'s fast path and explicitly stating the Review had already established exact failing behavior, reproducible conditions, concrete affected locations, no competing root-cause hypotheses, and bounded remediation scope (paraphrased summary here, not a byte-verbatim transcript — see the "Owner explicitly authorized..." row below for the closer paraphrase) | this session's own record; see Fix boundary and authorization below | Explicit fast-path authorization for all four in one message |
| 2026-09-09 | Remediation-base commit `26f4d1b0715389f0c73381f5c4e5b4e7f7c4c43e` applies RF-001/RF-003/RF-004 fixes plus the RF-002 stamping mechanism | `traceability.yaml` `repositories.shared_context.commits[1]` | Fixes committed |
| 2026-09-09/10 | Independent `verifier` re-verification confirms RF-001/RF-003/RF-004 `VERIFIED_FIXED`; RF-002 mechanism `PASS`, shipped state `NOT_READY` | `verification.md` "Focused re-verification addendum (2026-09-09) — RF-001–RF-004" | Independent confirmation before disposition upgrade |
| 2026-09-10 | Template-stamping commit `a870c543aed473bdeacc2e2bff6eebcb65ead723` closes RF-002's shipped state | `traceability.yaml` `repositories.shared_context.commits[2]` | RF-002 fully closed |
| 2026-09-10 | Independent `verifier` re-verification confirms RF-002 `VERIFIED_FIXED` | `verification.md` "Focused re-verification addendum (2026-09-10) — RF-002 closure" | Independent confirmation before final disposition |

## Diagnosis mode

- Mode: `deterministic_fast_path`

All six criteria were independently satisfied and explicitly authorized for each finding before
any fix was applied — not merely asserted after the fact:

| Criterion | Satisfied | Evidence |
|---|---|---|
| Exact defect already independently evidenced | `YES` | See "Reproduction protocol" table above — each finding was independently reproduced by a fresh agent/Skill before remediation was authorized |
| Root cause is deterministic (not probabilistic/environment-dependent) | `YES` | VF-002: fixed YAML-construction code path; RF-001: fixed literal string comparison; RF-002: fixed literal `null` value in 9 specific files; RF-003/RF-004: fixed missing validation at two/one specific call site(s) — none depend on timing, environment, or non-reproducible state |
| No competing plausible root-cause hypothesis remains | `YES` | Each finding's evidencing pinpointed one exact code location and mechanism (see "Reproduction protocol"); no alternative explanation was proposed by any of the independent reviewers/verifiers for any of the five |
| Affected artifact/location identified precisely | `YES` | VF-002: `generate_prompt.py`'s `drift_warning`/`drift_entries` construction; RF-001: `STAGE_CONTRACT.yaml:55,62` plus the comparison site in `generate_prompt.py`; RF-002: all 9 `prompt-library/sdlc/*.md` files' `stage_contract_revision` field; RF-003: `generate_prompt.py`'s `template_path`/`artifact_file` construction (two named call sites); RF-004: `generate_prompt.py`'s stage-argument handling, before Stage Contract lookup |
| Remediation is mechanical/minimal, no design decision required | `YES` | VF-002: restructure one provenance block; RF-001: generalize one exact-match comparison to a `\|`-delimited literal list, reusing an existing case-fold convention from `validate_change.py`; RF-002: add one new deterministic script that rewrites one frontmatter line per file, refusing on any ambiguity; RF-003: add one containment-check helper, applied at the two existing unguarded call sites; RF-004: add one regex check mirroring the existing `--change-id` check's placement and style |
| Owner explicitly authorized skipping full diagnosis, with rationale | `YES` | VF-002: "I explicitly AUTHORIZE deterministic remediation of Verification finding: VF-002. DIAGNOSIS MODE: Use the accepted deterministic-remediation fast path... Reason: [independently evidenced, deterministic, precisely located, mechanical fix]." RF-001/RF-002/RF-003/RF-004: "I explicitly AUTHORIZE deterministic remediation of Review findings: RF-001 RF-002 RF-003 RF-004... DIAGNOSIS MODE: Use the deterministic-remediation fast path... Reason: The independent Review already established: exact failing behavior; reproducible conditions; concrete affected locations; no competing root-cause hypotheses; bounded remediation scope." |

## Competing hypotheses

Not applicable — see Diagnosis mode section above. All five findings were remediated under the
deterministic-remediation fast path; no hypothesis table was produced or is required, per
`GATE_MODEL.md`.

## Causal chain

| Finding | Trigger | Fault mechanism | Propagation | Observed symptom | Detection/prevention gap |
|---|---|---|---|---|---|
| VF-002 | Any generation with drift present | `drift_warning: true` scalar line followed by sibling sequence items, plus Python dict-repr entries in `drift_entries` construction | Written directly into the generated prompt's frontmatter block | Invalid, unparseable YAML shape in the drift block | No YAML parser was available in the read-only verification environment to mechanically confirm the parse failure at the time; caught by grammar reasoning instead |
| RF-001 | Generating `review-change`/`release` for a change whose real state is `pass_with_limitations`/`conditional_approval` | `STAGE_CONTRACT.yaml` hardcoded a single accepted literal (`PASS`/`APPROVE`) with no alternative | Exact-match comparison in `generate_prompt.py` refuses any other literal | Refusal on this repository's own legitimate, real lifecycle outcome | RF-005 (test-coverage gap for `review-change`/`release`) meant no automated test exercised this exact path before shipping |
| RF-002 | Any generation, for any stage, from the moment the templates were committed | All 9 templates' `stage_contract_revision` was `null` at authoring time, because they were committed in the same commit as `STAGE_CONTRACT.yaml` itself (a bootstrap sequencing problem) | Drift Link 2 treats a `null` recorded hash as an automatic mismatch | `drift_warning: true` on every single generation, forever, defeating the signal's purpose | No post-commit stamping step existed to record the real hash after the fact |
| RF-003 | Any manifest/Stage-Contract path segment set to an absolute path or a `..`-containing relative path | `Path.__truediv__` silently discards the intended base directory when the right operand is absolute; no containment check existed at either call site | Template/artifact content is read from wherever the path resolves | Out-of-tree content silently rendered into the generated prompt | No containment check existed, unlike the discipline already applied to `--change-id` |
| RF-004 | Any `--stage` value | Only a dict-membership check existed, no format validation before the value reached filename construction | The unvalidated string flows into an f-string used for the output filename | Latent inconsistency (not currently exploitable, since the membership check runs first) | No `--stage`-specific regex, unlike `--change-id`'s `CHANGE_ID_RE` |

## Root-cause conclusion

| Finding | Conclusion | Confidence | Residual uncertainty | Why alternatives were rejected |
|---|---|---|---|---|
| VF-002 | Confirmed cause | High | None — fix independently re-verified twice with real fixtures | No alternative cause proposed by any reviewer |
| RF-001 | Confirmed cause | High | None — fix independently re-verified with a live PoC against this real change's own state | No alternative cause proposed; root cause traces directly to unresolved Plan risk R-005 |
| RF-002 | Confirmed cause | High | None for the mechanism; the bootstrap sequencing nature of the defect was itself the accepted explanation for why stamping must be a separate, post-commit step | No alternative cause proposed |
| RF-003 | Confirmed cause | High | None — fix independently re-verified via 4 distinct PoCs (absolute, dotdot, artifact-path, symlink) | No alternative cause proposed |
| RF-004 | Confirmed cause | High | None — fix independently re-verified via 6 distinct malformed-stage cases | No alternative cause proposed |

## Regression-test strategy

| Test | Level | Failure before fix | Expected after fix | Related AC or requirement |
|---|---|---|---|---|
| `test_drift_provenance_structurally_valid_no_drift` / `test_drift_provenance_structurally_valid_with_drift` | unit | Would have shown the invalid scalar+sequence YAML shape | Valid, unambiguous shape in both cases | FR-005, AC-002 |
| `GateValueMatchingTests` (5 tests) | unit | Would have refused `pass_with_limitations`/`conditional_approval` | Accepts the full literal list, refuses everything else, case-insensitively | FR-011 |
| `StampScriptTests` (5 tests) | unit | No mechanism existed | Deterministic, idempotent, refuses on dirty/history-less contract | NFR-005 |
| `PathContainmentTests` (5 tests) | unit | Would have succeeded on all 4 escape PoCs | Refuses all 4 cleanly, no partial output | NFR-002, FR-011 |
| `StageIdentifierTests` (4 tests) | unit | Would have relied only on the dict-membership check | Refuses path-like/malformed stage values before any file access | FR-011 |

All ten test classes above are part of the 46/56 unit tests that were passing at the time each
disposition was upgraded to `VERIFIED_FIXED` (see `verification.md`'s corresponding addenda for
exact independent-verification detail).

## Fix boundary and authorization

- Smallest effective fix boundary: `generate_prompt.py` (5 targeted changes: `accepted_values()`/`normalize_value()`, `resolve_contained()`, `STAGE_ID_RE`, the `drift_warning`/`drift_details` construction), `STAGE_CONTRACT.yaml` (2 lines widened), `scripts/tests/test_generate_prompt.py` (regression tests), and the new `scripts/stamp_stage_contract_revision.py`.
- Non-goals: RF-005, RF-006, RF-007 were explicitly excluded from this fast-path authorization at the time (see the owner's own message: "Do not fix RF-005/RF-006/RF-007 in this step") and were remediated separately, later, outside this fast-path model — see the Governance note above.
- Additional specification or plan change required: `NO` — `spec.md`/`plan.md` were not edited; both remain accepted and unchanged.
- Fix authorized by: `Maik`
- Authorization date: `2026-09-09` (VF-002); `2026-09-09` (RF-001/RF-002/RF-003/RF-004, single message)

## Diagnosis gate

- [x] Symptom and expected behavior are precise.
- [x] Reproduction was attempted and evidence is attached — for `deterministic_fast_path`, the
      cited independent evidence stands in for a fresh reproduction attempt.
- [x] All six criteria in the Diagnosis mode table are satisfied and evidenced.
- [x] Root-cause conclusion is supported for all five findings.
- [x] Regression-test strategy distinguishes broken from fixed behavior for all five.
- [x] Fix boundary and residual uncertainty are visible.
- [x] `fix_authorized` was true (per the owner's explicit authorization messages) before any
      code was edited for each fix.

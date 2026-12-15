# Prompt Library Contract

## Source-of-truth architecture

- `references/STAGE_CONTRACT.yaml` is the **one** permanent, machine-readable authority for
  prompt-generation eligibility: stage identifier, paired lifecycle Skill, required upstream
  artifacts (`path:field:value` triples), allowed context class, output artifact, and
  applicable assurance agents. `generate_prompt.py` reads this file, and only this file, for
  every eligibility/gate/context-class decision.
- `GATE_MODEL.md` remains lifecycle governance prose. It informs how `STAGE_CONTRACT.yaml`
  entries are authored and reviewed; it is never parsed or hashed by the generator.
- `prompt-library/sdlc/manifest.yaml` is template discovery only: stage → template file path,
  `template_id`, `template_revision`, and an informational `paired_skill` pointer. It must
  never declare `context_class`, `required_artifacts`, or any other eligibility fact.
- Each template file (`prompt-library/sdlc/<stage>.md`) contains only identity/version
  frontmatter (`template_id`, `version`, `stage_contract_revision`) and a human-authored body:
  Stage purpose, Selected embedded context (named `{{context:<path>:<field>}}` slots),
  Referenced canonical paths, Constraints, Required action, and Stop condition / human gate.
  A template can never grant itself a context class or artifact requirement
  `STAGE_CONTRACT.yaml` doesn't already authorize — every `{{context:...}}` slot is validated
  against `STAGE_CONTRACT.yaml`'s `required_artifacts` before substitution; an unauthorized
  slot refuses generation.
- Existing lifecycle `SKILL.md` files are never edited by this capability and are consulted by
  the generator only for their git revision (drift detection), never their content.
- This change's own `spec.md` is design-time-only guidance. It is never read at runtime.

## `STAGE_CONTRACT.yaml` schema

```yaml
schema_version: 1
stages:
  <stage-name>:
    paired_skill: skills/<name>/SKILL.md   # or "none" for the template-only release stage
    paired_skill_revision: "<git commit hash>"  # or "none"
    required_artifacts: [path:field:value, ...]  # empty list if none required
    context_class: none | repository_evidence
    output_artifact: <filename>.md | none
    assurance_agents: [agent-name, ...]  # empty list if none
```

`required_artifacts` entries are flat `path:field:value` strings — no nested structures. `value`
may itself name more than one explicit, literal accepted value separated by `|` (e.g.
`pass|pass_with_limitations`) — this is a generalization of exact-match, never a truthiness
rule: the artifact's actual field value must still equal one of the named literals exactly
(compared case-insensitively, matching `sdlc/scripts/validate_change.py`'s own `normalized()`
convention for these same fields). `review-change` and `release` use this to accept the
canonical positive lifecycle vocabulary already established by `validate_change.py` itself
(`pass`/`pass_with_limitations` for verification results; `approve`/`conditional_approval` for
review recommendations) rather than a single hardcoded spelling — see RF-001 in this change's
`traceability.yaml`.

All `manifest.yaml`-sourced (`template`) and `STAGE_CONTRACT.yaml`-sourced (`required_artifacts`
path component) filesystem paths are resolved and checked for containment under their intended
root (`resolve_contained` in `generate_prompt.py`) before any read — an absolute-path override,
`..` traversal, or symlink escape refuses generation rather than silently reading outside the
authorized directory. See RF-003/RF-004 in this change's `traceability.yaml`.

## `manifest.yaml` schema

```yaml
schema_version: 1
stages:
  <stage-name>:
    template: <filename>.md
    template_id: <stage-name>
    template_revision: "<semver>"
    paired_skill: skills/<name>/SKILL.md | none
```

## Provenance fields (every generated prompt)

`change_id`, `stage`, `template_id`, `template_revision`, `generator_version` (the installed
plugin's version at generation time), `generated_at` (ISO 8601 UTC), `upstream_artifacts`
(list of consulted artifacts with their `status`/`accepted_by`/`accepted_at`), `drift_warning`
(`false`, or `true` plus up to two independent entries — see Drift below).

## Refusal conditions

Generation refuses (exit code 1, `REFUSED: ...` on stderr, no file written) for: unknown
change ID; unknown/unsupported stage (no `STAGE_CONTRACT.yaml` entry); missing required
upstream artifact; upstream artifact exists but the required field/value doesn't match;
malformed artifact or template frontmatter; missing template (no manifest entry or the file
doesn't exist on disk); invalid template/manifest metadata (a required field absent); missing
repository metadata (`.sdlc/config.local.yaml` absent/incomplete for a `repository_evidence`
stage); unsupported context class; and a template context slot referencing an
artifact/field `STAGE_CONTRACT.yaml` doesn't authorize for that stage. None of these ever
fall back to conversational history.

## Drift detection

Two independent, one-directional, acyclic links, both non-blocking in v1:

- **Link 1 (Stage Contract vs. paired Skill)**: `STAGE_CONTRACT.yaml`'s recorded
  `paired_skill_revision` compared against the paired `SKILL.md`'s current git revision.
  Skipped when `paired_skill: none`.
- **Link 2 (Template vs. Stage Contract)**: a template's recorded `stage_contract_revision`
  compared against `STAGE_CONTRACT.yaml`'s current git revision.

Both use `git log -1 --format=%H -- <path>` plus `git status --porcelain -- <path>` (dirty
working tree is treated as a mismatch). Unavailable git history is itself a visible,
non-blocking drift warning, never a silent pass. `GATE_MODEL.md` is deliberately not a
drift-tracked pair — hashing prose only detects that it changed, not whether the change is
still semantically compatible; that check is a human authoring/review responsibility.

## Maintenance note

A template's body prose (purpose/constraints/stop-condition) is the one duplication this
architecture cannot remove without a semantic step. Review a template's body against its
matching `STAGE_CONTRACT.yaml` entry whenever that entry changes — Link 2's drift warning
surfaces exactly this case at generation time, but does not by itself prove the prose still
matches.

## Required maintenance step: stamping Link 2 after a `STAGE_CONTRACT.yaml` change

A template's `stage_contract_revision` can only ever record the hash of a commit that has
already happened — it cannot predict the hash of a commit still being authored (which would
include the very template edit needed to record that hash). Because of this, whenever a commit
changes `STAGE_CONTRACT.yaml`, Link 2 will report drift for every template until a deterministic
**follow-up** step runs:

1. Commit the `STAGE_CONTRACT.yaml` change (with or without other non-template files).
2. Run `scripts/stamp_stage_contract_revision.py <shared-context-root>` — it reads
   `STAGE_CONTRACT.yaml`'s current committed hash (refusing if it is uncommitted or has no
   history yet) and rewrites every template's `stage_contract_revision` frontmatter line to
   match, in place. Idempotent: re-running with nothing to change reports so and edits nothing.
3. Commit the templates it changed, as a small, separate follow-up commit.

This is a deliberate maintainer action, not something `generate_prompt.py` or any lifecycle
Skill runs automatically — see RF-002 in this change's `traceability.yaml`.

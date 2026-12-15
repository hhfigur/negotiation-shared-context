---
name: generate-prompt
description: Deterministically generate a disposable, non-canonical stage-specific prompt for a Negotiation AI SDLC change from canonical lifecycle state, using the Stage Contract as the sole eligibility authority. Generates only — never executes a lifecycle action, never accepts a gate, never advances lifecycle state. Use only through explicit invocation before running the target lifecycle Skill.
argument-hint: "[change-id] [stage]"
disable-model-invocation: true
allowed-tools: Read, Grep, Glob
---

# Generate a Stage Prompt

Editing and shell execution are intentionally not pre-authorized by this Skill. Normal Claude
Code permissions remain in force — this Skill invokes `scripts/generate_prompt.py` via the
session's ordinary Bash access, not through a frontmatter grant, matching this plugin's own
documented convention (`README.md`'s Safety section).

## Read first

1. `${CLAUDE_PLUGIN_ROOT}/references/REPOSITORY_RESOLUTION.md`
2. `${CLAUDE_PLUGIN_ROOT}/references/STAGE_CONTRACT.yaml`
3. `${CLAUDE_PLUGIN_ROOT}/references/PROMPT_LIBRARY.md`

## Entry gate

Confirm a `change-id` and `stage` were supplied. Stop with `BLOCKED` if either is missing —
do not guess a stage or infer an active change from conversational history.

## Workflow

1. Resolve the absolute shared-context root using the same order `REPOSITORY_RESOLUTION.md`
   defines (explicit path in session context, sibling repo's `.sdlc/config.local.yaml`, or an
   already-open shared-context workspace). Never guess this path.
2. Invoke `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/generate_prompt.py --root <resolved-root>
   --change-id <change-id> --stage <stage>`.
3. On exit code `0`: read back the generated file at the path the script printed and report
   its path, provenance summary, and `drift_warning` state to the user.
4. On exit code `1`: relay the exact `REFUSED: ...` message from the script's stderr verbatim.
   Do not reinterpret, soften, or attempt to work around a refusal — a refusal means a
   prerequisite is genuinely unmet.
5. On exit code `2`: report the usage/internal error verbatim; this indicates malformed
   arguments, not a governed refusal.
6. Never open, execute, or paste the generated file's instructions into a running session as
   part of this Skill. Generating the file is this Skill's entire job.

## Prohibitions

- Do not derive lifecycle eligibility, required upstream artifacts, required gate state, or
  allowed context classes from any `SKILL.md` file — those decisions belong exclusively to
  `references/STAGE_CONTRACT.yaml`, applied by `generate_prompt.py`, never re-derived here.
- Do not write, edit, or otherwise modify any canonical lifecycle artifact, `traceability.yaml`,
  or any file under `sdlc/changes/<id>/` other than the generator's own disposable output under
  `generated-prompts/`.
- Do not accept a lifecycle gate, advance lifecycle status, or treat generation as evidence of
  owner approval of anything.
- Do not execute, or instruct execution of, the generated prompt's contents. Execution is a
  separate, explicit, later action by the human operator.
- Do not silently reconcile a reported `drift_warning` — surface it exactly as the generator
  reported it.

## Required result

Report: resolved root, change ID, stage, the generated file's path (or the exact refusal
message), its provenance fields, and its `drift_warning` state verbatim. State explicitly that
the file is derived, non-canonical, and requires separate, explicit human execution.

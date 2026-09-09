# Changelog

## 0.2.0

Add the Prompt Library: deterministic, template-driven generation of disposable, non-canonical
stage prompts from canonical SDLC state (change `20260908-sdlc-prompt-templates`).

- Add `references/STAGE_CONTRACT.yaml`: the one permanent, machine-readable authority for
  prompt-generation eligibility per stage (paired lifecycle Skill, required upstream artifacts,
  allowed context class, output artifact, applicable assurance agents). `GATE_MODEL.md` remains
  governance prose only; `manifest.yaml` and template frontmatter are structurally prevented from
  redefining eligibility.
- Add `prompt-library/sdlc/manifest.yaml` (template discovery only) and nine stage templates
  (`capture-intent`, `create-spec`, `create-plan`, `implement-change`, `diagnose-bug`,
  `fix-diagnosed-bug`, `verify-change`, `review-change`, `release` — the last is template-only,
  no dedicated Skill).
- Add `scripts/generate_prompt.py`: a stdlib-only, fully deterministic generator (no semantic
  step in v1) — gate/artifact validation, bounded `{{context:<path>:<field>}}` slot
  authorization, and two independent, non-blocking drift links (Stage Contract vs. paired
  Skill; template vs. Stage Contract). Never reads this change's own `spec.md` at runtime.
- Add `skills/generate-prompt/SKILL.md`: a narrow, explicitly-invoked Skill that generates but
  never executes, never accepts a gate, and never advances lifecycle state.
- Add `references/PROMPT_LIBRARY.md`: the contract reference for the schema, provenance,
  refusal conditions, and drift mechanism above.
- Add `scripts/tests/test_generate_prompt.py`: this plugin's first automated test suite
  (stdlib `unittest`, zero-dependency), run against synthetic fixtures only.
- Label `docs/claude-code-prompt-templates.md` and `docs/delivery/claude-code-prompt-templates-dev.md`
  (shared-context) `LEGACY / SUPERSEDED_FOR_NEW_SDLC`, without altering their historical content.

## 0.1.1

Post-pilot hardening, based on the `20260904-health-endpoint-version` pilot retrospective.

- Add `references/ASSURANCE_BOUNDARY.md`: the read-only boundary during Verification, Review, and
  diagnosis now explicitly binds the orchestrating session, not only a delegated agent. A stale or
  inconsistent artifact discovered mid-assurance must be recorded as a finding, not silently
  corrected in the same turn.
- Add a deterministic-remediation fast path to `diagnose-bug`/`fix-diagnosed-bug` and
  `GATE_MODEL.md`, for defects whose root cause is already independently evidenced and whose fix
  is mechanical — with six explicit, evidenced entry criteria, still requiring owner authorization
  and independent re-verification. Full hypothesis-driven diagnosis remains the default whenever
  any criterion is uncertain.
- Add `diagnosis_mode` and a "Diagnosis mode" criteria table to the `debug-evidence.md` template.
- Rewrite `sdlc/scripts/validate_change.py` to remove its undeclared PyYAML runtime dependency —
  it now uses a documented, zero-dependency, stdlib-only parser for artifact frontmatter and a
  structural (non-semantic) presence check for `traceability.yaml`, with its parsing limits
  stated explicitly rather than silently assumed away.
- Rewrite the marketplace `README.md`'s installation section as a mandatory, ordered sequence
  (validate → register marketplace → install → `/reload-plugins` → verify lifecycle commands are
  live in the current session) — installing the plugin does not hot-load it into an
  already-running session.
- Add lifecycle-command-availability and deterministic-fast-path guidance to
  `controllers/DEVELOPMENT_CONTROLLER.md`'s session-start and debugging-gate sections.

## 0.1.0

- Add ten explicitly invoked lifecycle Skills.
- Add six advisory policy assessment Skills.
- Add eight read-only specialist agents.
- Add repository resolution, artifact, gate, policy, evidence, debugging, and traceability contracts.
- Keep hooks and external integrations out of the initial version.

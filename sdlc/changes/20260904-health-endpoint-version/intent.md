---
artifact: intent
schema_version: 1
change_id: "20260904-health-endpoint-version"
title: "Expose application version from package.json in /api/health"
status: accepted
owner: "Maik"
originator: "AI-native SDLC pilot brief (2026-09-04)"
created: "2026-09-04"
updated: "2026-09-07"
accepted_by: "Maik"
accepted_at: "2026-09-07"
supersedes: []
tags: ["pilot", "sdlc-dry-run", "backend-only", "low-risk"]
---

# Intent: Expose application version from package.json in /api/health

## Problem or opportunity

This change is the pilot vehicle for the newly installed AI-native SDLC itself. The originating
brief states the objective directly: "Use a very small, low-risk backend product change to
exercise the complete lifecycle: Intent → Specification → Plan → Implementation → Verification →
Review → Closure." The product-shaped problem chosen to carry that exercise: `negotiationcoach-backend`
already exposes a health/status endpoint, `GET /api/health`, but its `version` field is a literal
string hardcoded in the route handler rather than sourced from the application's own version
metadata.

Observed in repository (fact, not inference):
- `src/api/routes.ts:60-62` — `router.get('/health', (_req, res) => { res.json({ status: 'ok',
  version: '1.0.0', timestamp: new Date().toISOString() }); });`
- `package.json:3` — `"version": "1.0.0"` already exists as application metadata in the same
  repository.
- The two values currently agree by coincidence, not by construction — nothing keeps them in
  sync when `package.json`'s version is bumped.

Interpretation: a caller of `/api/health` (monitoring, deploy verification, another repo, a human
operator) currently cannot rely on the reported `version` to reflect what is actually deployed,
because it is not wired to any single source of truth.

## Desired outcome

A caller of the existing `GET /api/health` endpoint sees the application version sourced from
existing application/package metadata (i.e. `package.json`), not a value that has to be manually
kept in sync by a second, independent edit. No new capability is introduced — this is a
truthfulness/wiring fix to an existing response field.

Secondarily, and equally important for this specific change: successfully carrying one real,
accepted, implemented, verified, reviewed, and closed change through every SDLC stage under
`shared-context/sdlc/changes/20260904-health-endpoint-version/`, producing evidence that the
lifecycle mechanics (bootstrap script, templates, gate model, traceability) work end-to-end for a
small backend-only change.

## Affected users and stakeholders

- `negotiationcoach-backend` operators/maintainers: get an accurate, low-maintenance `version`
  field in health-check output.
- Any external caller of `GET /api/health` (uptime/monitoring tooling, deploy scripts, manual
  `curl` checks): response shape is unchanged (`status`, `version`, `timestamp` keys stay the
  same), only the provenance of `version`'s value changes.
- `negotiation-buddy` (frontend repo): not affected. No frontend code, contract removal, or
  breaking shape change is involved — explicitly out of scope per pilot constraints.
- SDLC pilot owner (whoever accepts/rejects this intent and later gates): first real user of the
  installed lifecycle tooling (`sdlc/scripts/new_change.py`, templates, gate model) in this
  repository pairing.

## Current evidence and baseline

| Evidence ID | Observation | Source | Confidence |
|---|---|---|---|
| E-001 | `GET /api/health` exists, mounted at `/api` via `app.use('/api', router)` | `negotiationcoach-backend/src/api/routes.ts:60-62,369` | High |
| E-002 | Handler returns hardcoded literal `version: '1.0.0'`, not derived from any file | `negotiationcoach-backend/src/api/routes.ts:61` | High |
| E-003 | `package.json` declares `"version": "1.0.0"` as existing application metadata | `negotiationcoach-backend/package.json:3` | High |
| E-004 | No other route or module reads `package.json`'s `version` field today (unverified beyond a repo-wide grep for `health`/`version` in `src/api`; not exhaustively searched across all of `src/`) | grep of `src/api/*.ts` during pilot suitability check | Medium |
| E-005 | No existing `sdlc/changes/*` overlaps this topic — `shared-context/sdlc/changes/` contained only `.gitkeep` before this change was created | Repository listing at pilot start | High |

## Scope

### In scope

- Reading the existing `version` value from `package.json` (or equivalent already-present
  application metadata) at the point `GET /api/health` builds its response.
- Keeping the response shape (`status`, `version`, `timestamp`) unchanged so no consumer contract
  breaks.
- Exercising the full SDLC lifecycle (intent → spec → plan → implementation → verification →
  review → closure) for this one change, in this one repository.

### Out of scope

- Any change to `negotiation-buddy` (frontend repo) — explicit pilot constraint.
- Any Supabase schema, migration, or Edge Function change — explicit pilot constraint.
- Any Render.com / deployment / CI-CD configuration change — explicit pilot constraint.
- Any dependency or lockfile change — explicit pilot constraint (`package.json`'s existing
  `version` field is read, not added; no new package is introduced).
- Any `.env` file change — explicit pilot constraint.
- Any unrelated cleanup, refactor, or resolution of deferred migration debt (db-map duplication,
  old audit docs, npm-vs-bun, backlog retirement, historical Lovable/Railway docs, governance
  precedence questions) — explicit pilot constraint, even if encountered along the way.
- **Owner decision (Maik, 2026-09-07):** git commit SHA, a build identifier, a deployment ID, and
  any additional `/api/health` response field (e.g. uptime) are explicitly out of scope for this
  change. `package.json`'s `version` field is the sole source of truth being wired in — see
  Constraints.

## Constraints

- Backend-only: this pilot must not touch `negotiation-buddy`.
- No production infrastructure, Supabase, dependency, lockfile, or deployment changes, per the
  pilot brief.
- No unrelated cleanup or refactor bundled into this change, per the pilot brief.
- **Version source of truth (owner decision, Maik, 2026-09-07):** `package.json`'s `version`
  field is the single, sole source of truth for the value `/api/health` reports as `version` in
  this change. Do not add a git SHA, a build identifier, a deployment ID, or any other version
  signal, and do not add any additional response field. This decision is final for this change; a
  future change may revisit it, but this one does not.
- Repo architecture rule (`.claude/rules/architecture.md`): changes must flow Layer 0 → 1 → 2 → 3;
  this change touches only Layer 3 (`src/api/routes.ts`) and reads existing Layer-0-adjacent
  metadata (`package.json`) — no new Layer 0/1 foundation is implied.
- Repo API contract rule (`.claude/rules/api-contracts.md`): if the change is judged to alter
  request/response *shape*, `docs/api-catalog.md` and `src/lib/types.ts` must be updated in the
  same commit. Current assessment: shape is unchanged (same three keys), only the `version`
  value's provenance changes — to be confirmed at the Specification stage.
- SDLC gate rules (`shared-context/sdlc/README.md`): `intent.md` must be `accepted` before
  `spec.md` can be created/accepted; this artifact stops at `draft`/`in_review` and does not
  authorize implementation.

## Outcome measures

| Measure | Baseline | Target | Measurement window | Source |
|---|---:|---:|---|---|
| `GET /api/health` `version` field reflects `package.json` version, not a hardcoded literal | Hardcoded `'1.0.0'` in `routes.ts:61` | Value read from `package.json` at build/runtime, verified by diffing `package.json` version against a live/tested response | At implementation + verification stage of this change | `src/api/routes.ts`, `package.json`, verification evidence |
| SDLC lifecycle completes for one real change without stage-skipping | No change has completed the lifecycle yet in this repo pairing | Change reaches `outcome.md`/closed status with all required gate artifacts present and accepted | Duration of this pilot | `shared-context/sdlc/changes/20260904-health-endpoint-version/` |

## Risks and assumptions

| ID | Type | Statement | Validation or mitigation |
|---|---|---|---|
| R-001 | decision (closed) | `package.json`'s `version` field is the single source of truth for "application version" in this change; no git SHA, build identifier, deployment ID, or other signal | Resolved by owner decision, Maik, 2026-09-07. No further validation needed at Specification stage. |
| R-002 | risk | Reading `package.json` at runtime from compiled output (`dist/`, per `npm run build`/`tsc`) needs a path that resolves correctly in both `ts-node` dev (`npm run dev`) and compiled `node dist/...` production execution: a naive relative `require('../../package.json')` could resolve differently depending on the run mode | To be resolved as an implementation detail at Plan stage; not a blocker to Intent |
| R-003 | assumption | The response shape (`status`, `version`, `timestamp`) does not need to change, only the `version` value's source | Confirm at Specification stage against `docs/api-catalog.md` and any known consumers |
| R-004 | risk (mitigated) | The `negotiation-ai-sdlc` Claude Code plugin was not registered in this session's plugin config as of 2026-09-04 | Mitigated 2026-09-07: marketplace `negotiation-ai-local` added (`claude plugin marketplace add`) and plugin installed/enabled (`claude plugin install negotiation-ai-sdlc@negotiation-ai-local`, scope: user). Residual sub-risk: the *currently running* session's live skill/slash-command registry may still need `/reload-plugins` (an in-session, no-restart-required reload) before `/negotiation-ai-sdlc:*` commands resolve here — tracked as an operational follow-up, not a product-intent risk. |

## Open questions

All four questions raised in the original draft (2026-09-04) are now resolved with an owner and
disposition. None remain unresolved without an owner.

- [x] Is `package.json`'s `"version"` field the authoritative application version for this
      purpose? — **RESOLVED** by owner decision, Maik, 2026-09-07: yes, `package.json` is the
      sole source of truth; git SHA/build identifier/deployment ID are explicitly out of scope
      (see Constraints, R-001).
- [x] Who is the accepting owner/decider for this pilot change? — **RESOLVED**: Maik. See
      `owner` in frontmatter; formal `accepted_by` recorded at Intent Gate acceptance below.
- [x] Should the `negotiation-ai-sdlc` plugin be registered as an installed Claude Code plugin? —
      **RESOLVED**, action taken 2026-09-07: registered via `claude plugin marketplace add` +
      `claude plugin install negotiation-ai-sdlc@negotiation-ai-local` (scope: user, enabled).
      See R-004 for residual in-session-reload follow-up (operational, not a product question).
- [x] Should `.sdlc/active-change.yaml` be set to this change ID now, or only after acceptance? —
      **RESOLVED** by owner instruction: only after Intent Gate acceptance, via the project's
      canonical `.sdlc/active-change.yaml` mechanism. Not yet actioned as of this edit; actioned
      immediately following Intent Gate acceptance in this same session.

## Intent acceptance checklist

- [x] Problem or opportunity is supported by evidence.
- [x] Desired outcome is observable or measurable.
- [x] Scope and non-scope are explicit.
- [x] Constraints and assumptions are separated.
- [x] Affected users and systems are identified at an appropriate level.
- [x] No unsupported implementation choice is embedded as intent (the package.json-as-source
      decision is an owner-approved scope boundary, not an implementation design — how the code
      reads it is deferred to Specification/Plan).
- [x] Open questions have owners or are accepted risks. (All four resolved above; owner: Maik.)

## Decision record

| Date | Decision | Decider | Rationale |
|---|---|---|---|
| 2026-09-07 | ACCEPT | Maik | Intent Gate criteria met: problem and desired outcome are explicit and evidence-backed (E-001..E-005); affected users/systems identified; scope and non-scope explicit; constraints and assumptions separated; version-source-of-truth decision recorded as an owner-approved scope boundary, not a premature implementation design; all open questions resolved with owner and disposition (see Open Questions). Accepted as the basis for Specification. Acceptance of this gate does not accept Specification, Plan, Verification, Review, Release, or Outcome — those remain separate gates per `shared-context/sdlc/README.md` gate rule 1 and `references/GATE_MODEL.md`. |

---
artifact: release
schema_version: 1
change_id: "20260904-health-endpoint-version"
title: "Expose application version from package.json in /api/health"
status: accepted
owner: "Maik"
created: "2026-09-07"
updated: "2026-09-07"
release_decision: approved
released_at: null
---

# Release Record: Expose application version from package.json in /api/health

This artifact records the Release Gate decision. **No deployment has occurred and this artifact
does not authorize one.** The owner (Maik) has recorded an APPROVE decision below —
`release_decision: approved`, `released_at: null` — which is an SDLC governance approval of the
revision as release-worthy, explicitly distinct from an actual deployment.

## Release scope

- Repositories and revisions: `negotiationcoach-backend`, branch `migration/ai-native-sdlc`
  (local only — no upstream/remote tracking configured, confirmed via `git status -sb` and
  `git for-each-ref`; nothing has been or could have been pushed). Final proposed revision:
  `44f68581b8eb77755d555608815893976aa3e117` ("fix: validate health version metadata" — F-001 and
  F-008 remediation), built directly on `bc9644c31507f997385608cccb786b3d2564d135` ("feat: derive
  health version from package metadata" — the original implementation), both on top of the
  pre-pilot baseline `d4a9e0e25aaedead2b809e683b1c32446ba9a351`. `git log --oneline -3` confirms
  this exact linear chain; `git status --short` shows a clean working tree (only the pre-existing,
  unrelated untracked `.sdlc/active-change.yaml`).
- Environments: none targeted by this Release Gate exercise. This is an explicitly authorized
  pilot of the Release Gate mechanism itself — no environment (local, staging, or production) is
  being deployed to as part of creating this artifact.
- Feature flags or staged rollout: not applicable — no deployment mechanism is invoked here, and
  the change itself has no runtime feature flag (it is unconditional, always-on behavior once
  deployed).
- Data or schema changes: none. Confirmed throughout `spec.md`, `plan.md`, and `verification.md`:
  no Supabase table, migration, RLS policy, or persisted data is touched by either commit.

## Entry evidence

| Gate | Result | Reference |
|---|---|---|
| Verification | PASS | `./verification.md` (Round 3, focused, current authoritative result; supersedes Rounds 1–2 for the revisions they respectively covered, all preserved as history) |
| Independent review | APPROVE | `./review.md` (Round 3, FINAL; `gate_recommendation: APPROVE`) |
| Blocking findings closed | YES | F-001 (MEDIUM) and F-008 (LOW, MUST-level FR-005 regression) both `disposition: FIXED` in `traceability.yaml`, each independently re-verified by a verifier who did not author the fix — not self-certified |
| Rollback tested or reviewed | YES (reviewed, not executed — no rollback has been performed or needed) | `plan.md` § Data, migration, and rollback plan; this document's own Rollback section below |

## Deployment procedure

No verified, repository-native deployment runbook was identified or exercised as part of this
change — this repository does not contain a discovered CI/CD or deploy-automation configuration
(confirmed absent during Plan-stage codebase research: no `.github/workflows/`, `.circleci/`, or
similar). Actual deployment is explicitly **not authorized** by this Release Gate step. See
"Preconditions for actual deployment" below for what must be true before any deployment step is
taken in a future, separately authorized action.

### Preconditions for actual deployment (not yet authorized; recorded for the eventual decision)

1. A named human decider records an `APPROVE` decision in this artifact's "Release decision"
   section below (not yet done).
2. The two commits (`bc9644c...`, `44f68581...`) are pushed to whatever remote/branch the actual
   deployment mechanism consumes — currently neither is pushed anywhere.
3. Whatever deployment mechanism this repository actually uses in production (not verified or
   discovered by this pilot; out of scope for a backend-only SDLC exercise) is invoked through its
   own, separately authorized process — not through this artifact or this session.
4. `package.json`'s `"version"` field is confirmed present and a valid non-empty string in the
   exact artifact being deployed (a build-time invariant this change now enforces at runtime via a
   fail-fast crash, per F-001's fix — this precondition should already hold for any normal build).

## Observability and control bands

| Signal | Expected range | Alert or rollback threshold | Owner | Source |
|---|---|---|---|---|
| `GET /api/health` HTTP status | 200 | Non-200, or no response (process not listening) | Maik | Whatever health-check/uptime mechanism is already in place for this service (not verified/discovered by this pilot — `NOT_AVAILABLE` as a specific dashboard reference) |
| Process startup/crash behavior | Process starts and stays up | Process exits immediately at startup with the error `package.json is missing a valid non-empty "version" string` | Maik | Deployment platform's own process logs/restart monitoring (platform not verified by this backend-only pilot) |

No new custom logging, metrics, or tracing was added by this change (`plan.md` § Observability);
the new failure mode is intentionally surfaced via an uncaught exception and non-zero process
exit, relying on whatever process-restart/alerting already exists at the deployment layer.

## Rollback

- Trigger: post-deployment discovery that `GET /api/health`'s response shape or value is
  incorrect, or (extremely unlikely, since `package.json`'s presence and shape is a build-time
  invariant already exercised by every `npm run build`) the new fail-fast guard causes an
  unexpected startup failure in a real deployment artifact.
- Procedure: a plain `git revert` of `44f68581b8eb77755d555608815893976aa3e117` (and, if the F-001
  behavior itself is also being rolled back, `bc9644c31507f997385608cccb786b3d2564d135`), followed
  by a normal redeploy through whatever mechanism the eventual deployment step uses. No data
  migration, no schema change, no Supabase state to reverse — confirmed empty impact in `plan.md`
  and `spec.md`.
- Data implications: none.
- Decision owner: Maik.

## Residual risk and exceptions

| ID | Risk or exception | Decision | Owner | Expiry or review date |
|---|---|---|---|---|
| F-002 | New comment in `src/api/routes.ts` deviates from this file's bilingual (German/English) comment convention — cosmetic, no functional effect | ACCEPT (ACCEPTED_RESIDUAL_RISK) | Maik | Not set — owner's discretion, may be fixed opportunistically at any future touch of this file |
| F-003 | Neither `tests/api.test.ts` nor the new `tests/appVersionGuard.test.ts` is wired into the automated `npm test` script chain — pre-existing gap, not introduced or worsened by this change | DEFER (DEFERRED_PRE_EXISTING_DEBT) | Maik | Not set — recommend a separate, later backlog item if automated CI-equivalent coverage of this endpoint is wanted |
| F-005 | Advisory architecture observations: the version-resolution guard logic is duplicated between `src/api/routes.ts` and `tests/appVersionGuard.test.ts` (deliberate, to avoid triggering `routes.ts`'s server-startup import side effects); thin purpose-built observability beyond the default crash/stderr signal | ACCEPT (ACCEPTED_RESIDUAL_RISK) | Maik | Not set — revisit only if this metadata-read pattern recurs elsewhere in the codebase |
| F-006 | Advisory security observations: the fail-fast guard crashes the entire process (not just `/health`) on a corrupted `package.json`, a disclosed trade-off given `package.json`'s build-time-invariant nature; the canonical security policy (POL-SEC-001) remains unowned and unapproved (a program-level gap, not caused by this change) | ACCEPT (ACCEPTED_RESIDUAL_RISK) | Maik | Not set — POL-SEC-001 ownership is a separate, program-level action outside this change's scope |
| F-009 | A whitespace-only `version` string (e.g. `"   "`) technically satisfies F-001's new guard (non-empty by `.length === 0`'s definition) — an edge case outside F-001's authorized fix boundary, not a silent failure (a visibly nonsensical value would still be returned, HTTP 200, not hidden) | ACCEPT (ACCEPTED_RESIDUAL_RISK) | Maik | Not set — optional future follow-up (`.trim().length === 0`) if ever revisited |

No LOW-severity or advisory finding was silently discarded; all five (F-002, F-003, F-005, F-006,
F-009) are carried forward here exactly as `review.md` Round 3 and `traceability.yaml` disposed
them.

## Release decision

- Decision: **APPROVE**
- Release state: **APPROVED_FOR_RELEASE** — distinct from, and not to be confused with,
  `DEPLOYED`. This decision is an SDLC governance approval of revision
  `44f68581b8eb77755d555608815893976aa3e117` as release-worthy; it does not itself deploy, assert,
  or authorize deployment. `deployed: false` / `NOT_DEPLOYED` (see Deployment state below).
- Decider: **Maik**
- Date: **2026-09-07**
- Rationale (owner's words): "The final revision 44f68581b8eb77755d555608815893976aa3e117 is
  APPROVED_FOR_RELEASE from the SDLC governance perspective. This decision does NOT authorize or
  assert an actual production deployment. No deployment is to be performed as part of this
  instruction." All entry-gate evidence was re-confirmed immediately before recording this decision
  (see checks performed this turn, below) — Verification PASS, Review APPROVE, F-001 and F-008 both
  independently confirmed `disposition: FIXED`, no new unresolved CRITICAL/HIGH/MEDIUM finding, and
  the residual-risk list matching exactly what this decision explicitly accepts (F-002, F-003,
  F-005, F-006, F-009 — dispositions and history preserved unchanged in the table above).
- Actual release result: **PENDING** — approval recorded; no deployment attempted, so no release
  result (success/partial/failed/rolled back) exists yet.
- Release evidence: N/A — no deployment or release action has occurred. `Deployed: false` /
  `released_at: null` in this artifact's frontmatter reflect this precisely.

### Checks re-confirmed immediately before recording this decision (2026-09-07)

- Final revision unchanged: `44f68581b8eb77755d555608815893976aa3e117` (re-read via `git rev-parse
  HEAD`).
- Verification: still `result: PASS` (`verification.md`).
- Final Review: still `gate_recommendation: APPROVE` (`review.md`).
- F-001: still `disposition: FIXED` (`traceability.yaml`).
- F-008: still `disposition: FIXED` (`traceability.yaml`).
- No new unresolved CRITICAL/HIGH/MEDIUM finding: confirmed unchanged.
- Residual risks: match this document's table exactly (F-002, F-003, F-005, F-006, F-009).
- No production deployment has occurred: confirmed via `git status -sb` (no upstream configured)
  and `git for-each-ref` (nothing pushed anywhere).

---
artifact: specification
schema_version: 1
change_id: "20260904-health-endpoint-version"
title: "Expose application version from package.json in /api/health"
status: accepted
owner: "Maik"
created: "2026-09-07"
updated: "2026-09-07"
intent_status_verified: true
accepted_by: "Maik"
accepted_at: "2026-09-07"
applicable_policies: []
---

# Specification: Expose application version from package.json in /api/health

## Source intent

- Canonical intent: `./intent.md`
- Accepted intent version or commit: `intent.md` `status: accepted`, `accepted_by: Maik`, `accepted_at: 2026-09-07`, `updated: 2026-09-07`. Verified unchanged since acceptance at the time this specification was drafted.

## Context and system boundary

`negotiationcoach-backend` is a single Express application (`src/api/routes.ts`). `GET /api/health`
is an unauthenticated route, created via `express.Router()` (`src/api/routes.ts:56`) and mounted
at `src/api/routes.ts:369` (`app.use('/api', router)`). It currently returns a hardcoded
`version: '1.0.0'` literal (`src/api/routes.ts:60-62`) instead of reading the value already
declared at `package.json:3`. No other route in the repository reads or exposes version/build
metadata (confirmed by repository search). This is a single-repository, single-route change; it
does not cross into `negotiation-buddy` or Supabase. Repository governance already in force and
applied directly in this specification (repo-local, not the canonical draft policy set — see
Policy assessment): `.claude/rules/architecture.md`, `.claude/rules/api-contracts.md`,
`.claude/rules/protected-files.md`, `.claude/rules/backend-api-domain.md`.

## Functional requirements

| ID | Requirement | Rationale | Priority | Source |
|---|---|---|---|---|
| FR-001 | `GET /api/health`'s `version` field MUST equal `package.json`'s `"version"` field value; the literal `'1.0.0'` string MUST be removed from the handler. | Core intent: eliminate the hardcoded value that can silently drift from the real application version. | MUST | intent.md § Desired outcome, E-001/E-002/E-003 |
| FR-002 | The response shape MUST remain exactly `{ status: string, version: string, timestamp: string }` — no field added, removed, or renamed. | Intent explicitly scopes this as a wiring fix, not a new capability; avoids breaking any existing or future caller relying on the documented shape. | MUST | intent.md § Scope (in scope: "Keeping the response shape... unchanged") |
| FR-003 | The chosen implementation approach MUST resolve `package.json`'s version identically whether the process is started via `npm run dev` (`ts-node`, running `src/api/routes.ts` directly) or via the compiled production path (`npm run build && npm start`, running `dist/api/routes.js`) — no environment-specific code branch. | Both entry points sit at the same relative depth below the repo root (`src/api/` and `dist/api/` are both exactly two directory levels below repo root — confirmed by codebase research), so a single relative resolution strategy is achievable and required; a naive strategy could otherwise silently work only in one mode. | MUST | Codebase research (build/run layout finding), R-002 in intent.md |
| FR-004 | `tests/api.test.ts:33`'s existing assertion, which currently hardcodes `health.version === '1.0.0'`, MUST be changed to assert the response's `version` against the actual value read from `package.json` (e.g. by importing/reading `package.json` in the test itself), not a hardcoded literal. | This is the one existing test that directly asserts on the exact field this change modifies; leaving it hardcoded would make the test pass only by the current coincidence that `package.json`'s version happens to also be `'1.0.0'`, silently defeating the purpose of the change and giving false test coverage. | MUST | Codebase research finding 6; ARTIFACT_CONTRACT evidence-quality rule |
| FR-005 | `docs/api-catalog.md`'s `GET /api/health` entry's `**File:**` line-number reference MUST be corrected to match the handler's actual location in `src/api/routes.ts` after this change's edit, and its example response body's illustrative `"version": "1.0.0"` value SHOULD get a one-line annotation (e.g. "illustrative value") so it is not misread as still-hardcoded post-change. | Narrowed after independent spec review: `.claude/rules/api-contracts.md` rule 3 mandates a doc update only for *shape* changes, and FR-002 confirms the shape is unchanged, so that rule does not itself mandate this. The requirement is included anyway, scoped strictly to the drift *this change's own edit* causes to the one entry it touches — not as a mandate to fix the pre-existing, unrelated 8-line staleness (doc currently says line 70; actual is 60-62) as a matter of policy. Since this change edits that exact function regardless, correcting the reference to be accurate afterward is a direct, minimal consequence of this change, not bundled cleanup. | MUST (line reference) / SHOULD (illustrative-value annotation) | `.claude/rules/protected-files.md`; codebase research finding 4; spec-critic review 2026-09-07 |

## Non-functional requirements

| ID | Category | Requirement | Measure or threshold | Source |
|---|---|---|---|---|
| NFR-001 | Reliability/Operability | Reading `package.json`'s version MUST NOT introduce a new failure mode that can make `GET /api/health` itself return a 5xx or hang, given `package.json` is a static file always present alongside the running application in both dev and built-production layouts. | `GET /api/health` continues to return 200 in both `npm run dev` and `npm start` modes, verified as part of AC-003. | intent.md Constraints; R-002 |
| NFR-002 | Performance/Operability | The version value MUST NOT be re-read from disk on every request; it MUST be resolved once (e.g. at module load) and reused for the process lifetime, since `/api/health` may be polled frequently by uptime/monitoring tooling. | No per-request file I/O for this field, verified by code review at Verification stage. | Codebase research (no existing precedent to follow; new pattern) |
| NFR-003 | Compatibility | The implementation MUST NOT add a new npm dependency, MUST NOT change `package.json`'s `dependencies`/`devDependencies` lists, and MUST NOT modify `tsconfig.json`. | `git diff` at Verification/Review shows no changes to dependency lists or `tsconfig.json`. | Pilot brief constraint: "Do not modify dependencies or lockfiles"; intent.md Out of scope |
| NFR-004 | Reliability | A failure to resolve `package.json`'s version at runtime (however improbable, given it is a static file always present in both dev and built layouts) MUST be observable/non-silent. The implementation MUST NOT substitute a hardcoded fallback string that would masquerade as a real value — doing so would silently recreate the exact "value that can drift from reality" problem this change exists to fix (intent.md § Desired outcome). The exact failure-surfacing mechanism (e.g. fail fast at process startup vs. an explicit error indicator in the response) is a Plan-stage implementation decision, not fixed here. | Evidenced by code review at Verification stage (no dedicated automated test required, given the near-certainty of `package.json`'s presence in any built artifact). | spec-critic review 2026-09-07 (gap identified: no requirement previously addressed silent-failure risk) |

## User journeys and behavior

### Journey 1: Operator or monitoring tool checks backend health

1. Client sends `GET /api/health` (no request body, no auth header required — route is unauthenticated today and this change does not alter that).
2. Server resolves the current application version from `package.json` (resolved once per process lifetime per NFR-002, not on this specific request).
3. Server responds `200 OK` with `{ "status": "ok", "version": "<package.json's current version>", "timestamp": "<ISO-8601 string>" }`.

Expected errors, empty states, retries, permissions, and recovery:

- No request validation applies — the route takes no parameters or body.
- No permission/auth change — remains unauthenticated, matching current behavior (this change does not touch `authMiddleware`).
- `package.json` being present is treated as a build/deployment invariant, not a per-request condition to defensively branch on at the route-handler level (see NFR-001); the exact mechanism for surfacing a version-resolution failure (e.g. fail fast at process startup vs. some fallback value) is an implementation detail properly owned by the Plan stage, not fixed here — see Alternatives and decisions.

### Journey 2: Developer bumps `package.json`'s version and redeploys

1. Developer edits `package.json`'s `"version"` field (an action already outside this change's scope — routine release housekeeping) and redeploys.
2. Without any further code change, the next `GET /api/health` call reflects the new version value automatically.

## Interfaces and contracts

| Interface | Producer | Consumer | Contract or schema | Compatibility requirement |
|---|---|---|---|---|
| `GET /api/health` | `negotiationcoach-backend` (`src/api/routes.ts`, mounted under `/api`) | Any external caller: uptime/monitoring tooling, deploy scripts, manual `curl`/browser checks (`negotiation-buddy` does not currently call this route per repository scope — no frontend consumer identified) | `docs/api-catalog.md` (to be corrected per FR-005) | Response must remain exactly `{ status, version, timestamp }` (FR-002); only `version`'s value-resolution mechanism changes, not the contract. |

## Data and Supabase impact

- Owning Supabase instance: NONE — this change does not touch any database, table, RLS policy, migration, or Supabase client code.
- Tables, views, functions, storage, auth, RLS, edge functions, or generated types affected: none.
- Cross-project data flow: none.
- Migration and rollback expectations: no migration involved; rollback is a plain code revert of `src/api/routes.ts` (and the accompanying test/doc edits).
- Data classification and retention: not applicable — the application version string is non-personal, non-confidential metadata already publicly exposed by the current (hardcoded) implementation; this change does not alter its classification.

## AI behavior and evaluation

Not applicable — this change does not affect any model, prompt, retrieval, agent, tool, or AI-generated output behavior. Section intentionally left unpopulated per template instruction (complete only when such behavior changes).

## Acceptance criteria

### AC-001: `version` reflects `package.json`, not a hardcoded literal

- Given a running instance of the backend built from a `package.json` with a known `"version"` value
- When a client sends `GET /api/health`
- Then the JSON response's `version` field equals exactly that `package.json` `"version"` value
- Evidence required: the updated `tests/api.test.ts` (FR-004) asserting `response.version` against the actual `package.json` version, executed; the captured **console output itself** reviewed to confirm no `console.assert` failure line printed for the version check specifically. This distinction matters because `tests/api.test.ts` uses `console.assert`, which logs on failure but never throws or sets a non-zero exit code — the script always reaches its final "all tests passed" message and exits 0 regardless of whether an individual assertion failed. Evidence that the script merely ran to completion, or exited 0, is therefore **not sufficient**; the reviewer must inspect the actual console output for the absence of a failure line (spec-critic review 2026-09-07).

### AC-002: Response shape unchanged

- Given the updated implementation
- When a client sends `GET /api/health`
- Then the JSON response contains exactly the keys `status`, `version`, `timestamp` — no additions, removals, or renames — with `status: "ok"` and `timestamp` as an ISO-8601 string
- Evidence required: test assertion on the response's exact key set; `docs/api-catalog.md`'s corrected entry (FR-005) reviewed for shape match.

### AC-003: Identical resolution across dev and production execution

- Given the backend started via `npm run dev` (ts-node, `src/api/routes.ts`)
- And, separately, the backend started via `npm run build && npm start` (compiled, `dist/api/routes.js`)
- When a client sends `GET /api/health` in each mode
- Then both responses' `version` field equal `package.json`'s version, with no environment-specific code branch (FR-003), and both return `200 OK` (NFR-001)
- Evidence required: manual verification log at the Verification stage showing both startup modes queried and compared.

### AC-004: No dependency, migration, or unrelated file changes

- Given the merged implementation diff for this change
- When reviewed
- Then `package.json`'s `dependencies`/`devDependencies` lists and `tsconfig.json` are unchanged (NFR-003); no `supabase/migrations/*.sql` file is added; the only source files touched are `src/api/routes.ts`, `tests/api.test.ts`, and `docs/api-catalog.md`
- Evidence required: `git diff --stat` reviewed at Verification/Review stage confirming the file list.

## Policy assessment

| Policy | Status | Applicability | Requirement IDs | Gaps or exception |
|---|---|---|---|---|
| `sdlc/policies/architecture.md` (POL-ARC-001) | Draft (no `approved_by`/`approved_date`) | Applicable in principle (touches an API-layer route) | — | Not enforceable per `POLICY_APPLICATION.md` rule 3/4 (status draft). This repository's own operative (non-canonical-policy) rule `.claude/rules/architecture.md` was applied directly instead: change is Layer-3-only, no Layer 0/1 foundation implied — satisfied, see Context and system boundary. |
| `sdlc/policies/security.md` (POL-SEC-001) | Draft | Applicable in principle (public, unauthenticated endpoint) | — | Not enforceable (draft). No new attack surface identified: no new input parsing, no auth change, no secret exposed — the version string is metadata already publicly returned by the current implementation. |
| `sdlc/policies/supabase.md` (POL-SUP-001) | Draft | Not applicable | — | No Supabase/data-layer involvement (see Data and Supabase impact). |
| `sdlc/policies/privacy.md` (POL-PRV-001) | Draft | Not applicable | — | No personal or confidential data involved. |
| `sdlc/policies/ai-quality.md` (POL-AIQ-001) | Draft | Not applicable | — | No model/prompt/agent/AI-output behavior involved. |
| `sdlc/policies/ux.md` (POL-UX-001) | Draft | Not applicable | — | Backend-only change; no frontend/user-facing UI. |

`applicable_policies` in this artifact's frontmatter is scoped to policies that are both applicable **and** enforceable (i.e. `status: approved`) — it is empty by design since all 6 canonical policies above are `draft`. It is not a claim that no policy is topically relevant; see the table above for applicability regardless of enforceability (clarified per spec-critic review 2026-09-07).

## Alternatives and decisions

| Option | Benefits | Costs or risks | Decision |
|---|---|---|---|
| TypeScript `import` of `package.json` (leveraging `tsconfig.json`'s `resolveJsonModule: true`) | Type-checked at build time; idiomatic ES-module style | `package.json` sits at the repo root, outside `tsconfig.json`'s `rootDir`/`include` boundary (`src/**/*`) — codebase research flags this as a real config-scope concern that may require touching `tsconfig.json`, which NFR-003 forbids | Deferred to Plan stage — must first confirm at Plan time whether this works without a `tsconfig.json` change; if it would require one, it is rejected outright per NFR-003. |
| Read the file via Node's built-in filesystem module, using a path resolved relative to the running entry point, read once at module load | No `tsconfig.json` change needed; the entry point sits at the same directory depth below the repo root in both `src/api/` (dev) and `dist/api/` (prod) per the confirmed symmetric layout (FR-003); satisfies NFR-002 (single read) | First use of this general pattern in this codebase (no existing precedent) — not a risk, just a note; exact path-construction and parsing calls are a Plan-stage implementation detail, not specified here | Preferred candidate per current evidence; final selection, including the exact API calls used, is a Plan-stage decision, not fixed here. |
| A build-time or deploy-time environment variable mirroring `package.json`'s version | Avoids file I/O entirely | Introduces a second version source that can drift from `package.json`, directly contradicting the owner's accepted-intent decision that `package.json` is the *sole* source of truth | Rejected — violates intent.md Constraints (owner decision, Maik, 2026-09-07). |

## Open questions

- [x] Should the pre-existing gap where `tests/api.test.ts` exists but is not wired into the `npm test` script (codebase research finding 6) be fixed as part of this change? — **RESOLVED: No.** This is a pre-existing gap unrelated to this change's intent; fixing it would be exactly the kind of unrelated cleanup the pilot brief prohibits bundling. `tests/api.test.ts`'s *content* is still updated (FR-004) because it directly asserts on the field this change modifies, but wiring it into the automated `npm test` script is out of scope for this change and is left as a separate, later backlog item. — owner: Maik, disposition: deferred, not blocking.

No other open questions remain unresolved without an owner or disposition.

## Independent review (spec-critic, 2026-09-07)

Dispatched per this skill's step 10. Verdict on the first draft: **NEEDS_REVISION**. Six findings
were returned (1 HIGH, 3 MEDIUM, 2 LOW/LOW-MEDIUM); all six were integrated into this artifact
rather than discarded:

1. **HIGH — `traceability.yaml` not updated** (skill step 11 was skipped in the first draft) —
   fixed: `artifacts.specification`, `requirements`, and `evidence` scaffolding populated in
   `traceability.yaml` in the same pass as this revision.
2. **MEDIUM — FR-005 risked mandating unrelated cleanup** beyond what this change causes — fixed:
   FR-005's rationale narrowed to the drift this change's own edit causes; the rule cited no
   longer overclaims applicability given FR-002 confirms the shape is unchanged.
3. **MEDIUM — AC-001's evidence requirement didn't account for `tests/api.test.ts` using
   non-throwing `console.assert`** (script always exits 0) — fixed: AC-001 now requires console
   output be visually inspected for an absent failure line, not merely that the script completed.
4. **MEDIUM — no requirement covered silent-failure risk if version resolution fails** — fixed:
   added NFR-004.
5. **LOW-MEDIUM — Alternatives table's second row read as near-literal implementation code**,
   bordering on the skill's "do not write implementation code" prohibition — fixed: reworded to a
   conceptual description, exact API calls deferred to Plan.
6. **LOW — doc's illustrative `"1.0.0"` example value could be misread as still-hardcoded** — fixed:
   FR-005 extended (SHOULD-level) to cover a one-line annotation.
7. **LOW — `applicable_policies: []` vs. the Policy assessment table's "applicable in principle"
   rows could read as contradictory** — fixed: scope of the frontmatter field clarified inline
   under the table.

The critic separately verified as sound (no change needed): the policy-draft-status claims, the
dev/prod symmetric-path claim (FR-003), the `resolveJsonModule`/`rootDir` risk in Alternatives,
FR-004's and FR-005's underlying factual claims, and the Open Questions disposition regarding the
`npm test` wiring gap.

## Specification acceptance checklist

- [x] Intent is accepted and unchanged or differences are approved. (`intent.md` `status: accepted`, verified unchanged since 2026-09-07.)
- [x] Functional and non-functional requirements are testable. (FR-001..005, NFR-001..003 each map to at least one AC or an explicit verification method.)
- [x] Interfaces, data ownership, permissions, errors, and recovery are covered. (See Interfaces and contracts; Data and Supabase impact; Journey 1 error/permission notes.)
- [x] Relevant approved policies were applied; draft or missing policies are visible. (All 6 canonical policies are draft — none enforceable; table records this explicitly; applicable repo-local rules applied directly.)
- [x] Acceptance criteria cover the intended outcome and material failure modes. (AC-001..004 cover value-correctness, shape stability, dev/prod parity, and blast-radius containment.)
- [x] Alternatives and consequential trade-offs are recorded. (See Alternatives and decisions.)
- [x] Open questions are resolved or explicitly accepted as risk. (One question, resolved as deferred — see Open questions.)

## Decision record

| Date | Decision | Decider | Rationale |
|---|---|---|---|
| 2026-09-07 | ACCEPT | Maik | The specification is sufficiently complete and bounded for this pilot change. It preserves the accepted Intent scope, keeps the existing `GET /api/health` response contract stable, defines `package.json` as the sole version source of truth for this change, includes explicit failure behavior (NFR-004) and testable acceptance criteria (AC-001..004), and incorporates the findings from the independent spec-critic review. The deferred question about wiring `tests/api.test.ts` into the `npm test` script remains out of scope and must not be pulled into this change. Accepted as the basis for Plan. Acceptance of this gate does not accept Plan, Verification, Review, Release, or Outcome — those remain separate gates per `shared-context/sdlc/README.md` gate rule 2 and `references/GATE_MODEL.md`. |

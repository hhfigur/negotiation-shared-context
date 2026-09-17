---
artifact: implementation_plan
schema_version: 1
change_id: "20260904-health-endpoint-version"
title: "Expose application version from package.json in /api/health"
status: accepted
owner: "Maik"
created: "2026-09-07"
updated: "2026-09-07"
spec_status_verified: true
accepted_by: "Maik"
accepted_at: "2026-09-07"
repositories: ["NegotiationCoach-backend"]
---

# Implementation Plan: Expose application version from package.json in /api/health

## Source artifacts

- Intent: `./intent.md`
- Specification: `./spec.md`
- Accepted versions or commits: `intent.md` `status: accepted`, `accepted_by: Maik`, `accepted_at: 2026-09-07`. `spec.md` `status: accepted`, `accepted_by: Maik`, `accepted_at: 2026-09-07`. Both verified unchanged since acceptance at the time this plan was drafted.

## Current-state findings

| ID | Finding | Evidence | Implication |
|---|---|---|---|
| E-001 | Handler imports end at line 27; `dotenv.config()` at line 29; `const app = express()` at line 41. A version-resolution constant can be inserted cleanly after the imports (e.g. after line 29) without disturbing existing top-level code. | `src/api/routes.ts:1-41` | Names the exact insertion point for Step 1. |
| E-002 | `tests/api.test.ts` hits an **already-running** server (`const BASE = 'http://localhost:3001/api'`, line 7) — it does not start its own server instance. | `tests/api.test.ts:7` | Sequence must start a server (dev or built) before running this test file; it cannot be run standalone. |
| E-003 | `tests/api.test.ts:33` — `console.assert(health.version === '1.0.0', 'Health body.version should be 1.0.0');`. The file uses `console.assert` throughout, which logs on failure but never throws or sets a non-zero exit code; `run().catch(console.error)` (line 88) only catches thrown/rejected errors, not assertion failures. | `tests/api.test.ts:1-89` (full file read) | Confirms spec.md AC-001's evidence caveat: passing/exit-0 is not sufficient evidence; console output must be inspected. |
| E-004 | `tests/api.test.ts` is **not** part of the `npm test` script chain (10 other files are; this one is absent). No `.github/workflows/`, `.circleci/`, or `render.yaml` exists in this repo. | `package.json:10`; repo-root search for CI config | CI is `NOT_AVAILABLE` as an evidence source; all test/verification evidence in this plan is manual/local. |
| E-005 | `dist/` does not currently exist in the working tree; `npm run build` has not been run and left output. `dist/` is git-ignored (`.gitignore` line 2). | `ls dist/` (absent); `.gitignore:2` | AC-003's build-mode check requires a fresh `npm run build` as part of verification; no stale `dist/` risk. |
| E-006 | `docs/api-catalog.md:54`'s `**File:**` reference already says `src/api/routes.ts:70`, which is stale relative to the actual current handler location (lines 60-62) — independent of this change. | `docs/api-catalog.md:53-63` vs. `src/api/routes.ts:60-62` | Confirms spec.md FR-005's framing: this change corrects the reference as a direct consequence of editing that function, not as unrelated cleanup of a pre-existing, larger error. |
| E-007 | `tsconfig.json` sets `rootDir: "./src"`, `include: ["src/**/*"]` — the repo-root `package.json` is outside both, so a TypeScript `import` of it from `src/api/routes.ts` is not config-viable without modifying `tsconfig.json`, which NFR-003 forbids. `tsconfig.test.json` sets `rootDir: "."` (repo root) and `include: ["src/**/*", "tests/**/*"]` — its `rootDir` is the repo root itself, so it is **not** independently established that a `package.json` import from `tests/api.test.ts` would violate TypeScript's `rootDir` constraint (TS6059) the way it clearly does for `src/api/routes.ts`; only the `include` glob excludes it there, and `include`-exclusion vs. transitively-pulled-in imports is a narrower, less certain claim than a `rootDir` violation (revised per plan-critic review 2026-09-07 — the original draft overstated this uniformly). | `tsconfig.json:8-9,14,20`; `tsconfig.test.json` (full content, `rootDir: "."`) | For `src/api/routes.ts`, a TS `import` of `package.json` is confidently not config-viable without a forbidden `tsconfig.json` change. For `tests/api.test.ts`, the file-read approach (BE-03) is chosen for **consistency with BE-01's approach and dev/prod-symmetry reasoning**, not because TS-import is proven impossible there too — this is a deliberate consistency choice, not a forced one, and is recorded as such in Rejected or deferred options. |
| E-008 | `@types/node` is already a `devDependency` (`package.json`), so Node's built-in `fs`/`path` modules are already type-covered — no new dependency needed for a `fs`-based read. | `package.json` devDependencies | Confirms the file-read approach requires zero dependency changes (NFR-003). |

## Delivery strategy

The smallest coherent approach: read `package.json`'s `"version"` field once, at module load, via Node's built-in filesystem module (not a TypeScript `import`, which E-007 shows is not config-viable without touching `tsconfig.json`), store it in a single constant near the top of `src/api/routes.ts`, and reference that constant in the existing `/health` handler in place of the literal `'1.0.0'`. Apply the same file-read approach — not a hardcoded re-assertion — in `tests/api.test.ts` so its existing version check becomes a real dynamic comparison (FR-004). Correct the one stale doc reference this change's own edit causes to drift further (FR-005). No other file is touched. This satisfies every FR/NFR in spec.md with three file edits and zero dependency, config, or schema changes.

## Repository workstreams

### Frontend: `negotiation-Buddy`

Not applicable — out of scope per accepted intent.md and pilot constraints. No steps.

### Backend: `NegotiationCoach-backend`

| Step | File, module, or path | Change | Requirement and AC IDs | Validation |
|---:|---|---|---|---|
| BE-01 | `src/api/routes.ts` (new lines after line 29, per E-001) | Add two Node built-in imports (`fs`, `path`) to the existing import block; add a module-load-time constant that reads `package.json` once — resolving a path two directory levels up from the module's own location (illustrative technique, not a prescribed literal: e.g. `path.join(__dirname, '../../package.json')`), reads its contents, parses the JSON, and extracts the `version` field, explicitly typed/cast to `string` (not left as implicit `any` — see Risk R-001). The two-level-up path is correct for both `src/api/` (dev, ts-node) and `dist/api/` (prod, compiled) per the confirmed symmetric directory depth (spec.md FR-003; codebase research). **Failure behavior (closes spec.md NFR-004's deferred decision):** the read and parse are left unguarded — no `try`/`catch`, no fallback value. A failure (missing/unreadable/malformed `package.json`) throws at module load, uncaught, crashing the process at startup via Node's default uncaught-exception handler (which prints a stack trace to stderr). This satisfies NFR-004's "MUST be observable/non-silent" and "MUST NOT substitute a hardcoded fallback" by construction — a crash is maximally observable and impossible to confuse with a real value, whereas a caught-and-logged fallback would risk exactly the silent-masking NFR-004 forbids. | FR-001, FR-003, NFR-001, NFR-002, NFR-003, NFR-004 | `npm run typecheck` (tsc --noEmit) passes; manual dev/prod comparison (see Test and evidence plan) |
| BE-02 | `src/api/routes.ts:60-62` (current line numbers; will shift by however many lines BE-01 adds — exact final numbers confirmed during implementation, not guessed here) | Replace the hardcoded `version: '1.0.0'` literal in the `/health` handler's `res.json(...)` call with the constant from BE-01. Response shape (`status`, `version`, `timestamp` keys) is otherwise unchanged. | FR-001, FR-002, NFR-001 | Same as BE-01 plus AC-002 key-set check |
| BE-03 | `tests/api.test.ts:33` (and its own top-of-file, for the same `fs`-based read as BE-01 — not a TS `import`, per E-007) | Replace the hardcoded comparison `health.version === '1.0.0'` with a comparison against the value read from `package.json` via the same file-read approach as BE-01 (kept independent/duplicated rather than importing from `src/`, since this is a black-box HTTP test hitting a running server, not a unit test with access to the app's internal module). | FR-004, AC-001 | Manual run against a running server (see Sequence); console output inspected per spec.md's AC-001 evidence caveat (E-003) |
| BE-04 | `docs/api-catalog.md:54` (`**File:**` reference) and `docs/api-catalog.md:60` (example `"version": "1.0.0"` value) | Sequenced strictly after BE-02: update the `**File:**` line reference to the handler's actual post-edit line number (read from the file after BE-02, not guessed here per E-006). Add a one-line "(illustrative value)" annotation near the example response's `"version"` field per spec.md FR-005's SHOULD-level requirement. | FR-005, AC-002 | Manual review: reference matches actual file; example annotated |

Generated-code handling: not applicable — this repository contains no Lovable-origin or other generated-code boundary in `src/api/` or `tests/`; verified by this change touching only hand-authored TypeScript files already covered by the existing codebase-researcher findings from Specification stage (no generation tooling references found in `src/api/*.ts`).

### Shared context and contracts

| Step | Path | Change | Reason | Validation |
|---:|---|---|---|---|
| SC-01 | `shared-context/sdlc/changes/20260904-health-endpoint-version/traceability.yaml` | Add `plan_steps` (`BE-01`..`BE-04`) to each existing `requirements` entry's mapping; set `artifacts.plan: plan.md`. | Lifecycle bookkeeping only — not a code contract change; `negotiation-buddy` does not consume `/api/health` today (spec.md Interfaces table), so no cross-repo contract file changes. | `traceability.yaml` reviewed for completeness at Plan acceptance |

## Sequence and dependencies

1. **BE-01** (add version-resolution constant) — no precondition. Can run in parallel with BE-03's test-file scaffolding, but BE-02 depends on BE-01 existing first.
2. **BE-02** (wire the constant into the `/health` handler) — depends on BE-01.
3. **BE-03** (update the test assertion) — depends only on BE-01's chosen approach existing conceptually (both use the same file-read pattern), not on BE-02's exact line numbers; can be done in parallel with BE-01/BE-02.
4. **BE-04** (correct the doc reference) — depends on BE-02 being finalized, since it needs the actual post-edit line number (E-006/R-003).
5. **Verification sequence** (not a plan step — named here because E-002 makes ordering load-bearing): start the server in one mode (`npm run dev`, or `npm run build && npm start`) **before** running `tests/api.test.ts`, since it targets an already-running server and does not start its own (E-002). Repeat for the other mode per AC-003.

Parallelizable work: BE-01/BE-03 can start together; BE-02 and BE-04 are each gated by one prior step as noted above.

Cross-repository integration point: none. This change is fully contained within `NegotiationCoach-backend`; `negotiation-Buddy` and Supabase are untouched (confirmed in spec.md's Interfaces and Data/Supabase impact sections).

## Test and evidence plan

| AC or NFR ID | Test level | Repository | Test or evidence to add or run | Failure expected before change? |
|---|---|---|---|---|
| AC-001 | Manual (existing script, not in `npm test` per E-004) | backend | Start a server (either mode), run `ts-node --project tsconfig.test.json tests/api.test.ts` manually, and **visually inspect the captured console output** for the absence of the version-assertion failure line — exit code/completion alone is not sufficient (E-003, spec.md AC-001) | Yes — pre-change, the same-named assertion only "passes" by hardcoded-literal coincidence; post-BE-03 it becomes a real dynamic check |
| AC-002 | Manual (same script) | backend | Same run; inspect the response's JSON key set (`status`, `version`, `timestamp` only) in the test output or a direct `curl` | No — shape is already correct today; this guards against regression |
| AC-003 | Manual, two-mode comparison | backend | (a) `npm run dev`, `curl http://localhost:<port>/api/health`, record `version`; (b) fresh `npm run build && npm start` (E-005: `dist/` does not yet exist, so this is a clean build), `curl` again, record `version`; compare both to `package.json`'s `"version"` and to each other | Yes — this exact dual-mode comparison has not been performed for this endpoint before |
| AC-004 | Manual | backend | `git diff --stat` after implementation; confirm only `src/api/routes.ts`, `tests/api.test.ts`, `docs/api-catalog.md` are changed (any `dist/` output is git-ignored per E-005, not a tracked diff) | No — this is a containment check, not a behavior test |
| NFR-001 | Manual, folded into AC-003's runs | backend | The same `curl` calls performed for AC-003 (both dev and built-production modes) confirm `GET /api/health` returns `200 OK` in both modes, not a 5xx or hang — explicitly named here so `traceability.yaml` can map a step to NFR-001 rather than leaving it implicit inside AC-003's prose | No — this is a non-regression guard on existing behavior |
| NFR-002 | Manual code review | backend | Reviewer confirms BE-01's constant is read once at module load (not inside the `/health` handler or any per-request code path) — a structural code-review check, not a runnable test | Not applicable — a review, not a runnable test |
| NFR-004 | Manual code review | backend | Reviewer confirms BE-01's implementation has no `try`/`catch` and no fallback value around the read/parse (per BE-01's closed failure-behavior decision above) — a resolution failure must crash the process, not silently substitute a value | Not applicable — a review, not a runnable test |
| `npm run typecheck` | Static/compiler | backend | `tsc --noEmit` run after BE-01/BE-02/BE-03, confirming no TypeScript error (including the `any`-typing concern in R-001) | Yes, if the version constant is left as implicit `any` without an explicit cast — this is exactly what typecheck is meant to catch |

## Data, migration, and rollback plan

- Owning Supabase instance: NONE — confirmed in spec.md; this plan introduces no Supabase or database touchpoint.
- Migration sequence: none.
- Backward compatibility: full — response shape is byte-identical (AC-002); only the `version` value's provenance changes.
- Rollback trigger: AC-001/AC-002/AC-003 verification finds an incorrect value, a broken shape, or dev/prod divergence.
- Rollback procedure: `git revert` of the single implementation commit (BE-01 through BE-04 touch exactly 3 tracked files); no data to restore, no migration to reverse.
- Data recovery or irreversible effects: none.

## Observability and outcome instrumentation

- No new custom logs, metrics, traces, or analytics events are added or required — `GET /api/health`'s observable behavior (a 200 JSON response) is unchanged in kind, only the `version` value's source changes. This is consistent with, not in tension with, NFR-004's observability requirement: per BE-01's closed failure-behavior decision, a version-resolution failure is surfaced via an uncaught exception at process startup, which Node's default handler already prints to stderr — no purpose-built logging is needed to make that failure mode observable (revised per plan-critic review 2026-09-07, which flagged the original wording as an unexplained tension).
- How outcome measures in `intent.md` will be obtained: the first outcome measure ("`version` field reflects `package.json` version, not a hardcoded literal") is obtained directly from the AC-003 dual-mode manual check above, recorded as evidence in `verification.md` at the Verification stage. The second outcome measure ("SDLC lifecycle completes for one real change without stage-skipping") is obtained by this change reaching an accepted `outcome.md`/closed status with every required gate artifact present and accepted — tracked structurally by this artifact set itself, not by application instrumentation.

## Risks

| ID | Risk | Likelihood | Impact | Mitigation | Owner |
|---|---|---|---|---|---|
| R-001 | `JSON.parse`'s return type is implicit `any`; extracting `.version` from it without an explicit type/cast would leave an untyped value flowing into a `res.json(...)` call, conflicting with this repo's global convention ("TypeScript strict mode — kein `any` ohne explizite Begründung"). | Medium | Low (a type-safety/lint concern, not a functional one — `tsc --noEmit` would likely still pass since strict mode alone doesn't forbid `any` without `noImplicitAny`-triggering contexts, but the repo convention is stricter than the compiler) | BE-01 must explicitly type or cast the extracted version value as `string` (e.g. a minimal local interface or a justified inline cast), not leave it as bare `JSON.parse(...).version`. | Implementer |
| R-002 | `tests/api.test.ts` requires an already-running server (E-002); if the verifier forgets to start one first, evidence collection fails with a connection error that could be misread as a functional regression rather than a process-ordering mistake. | Medium | Low (verification-process risk, not an implementation defect) | Sequence section explicitly calls out starting the server before running the test file; `verification.md` must record which server mode was running for each evidence entry. | Verifier |
| R-003 | `docs/api-catalog.md`'s exact new line number for the health handler is unknown until BE-02 is finalized, since BE-01's new lines shift everything after them. | High (certain, not really uncertain — it's a scheduling fact) | Low | BE-04 is sequenced strictly after BE-02 and reads the actual post-edit file rather than a number guessed in this plan. | Implementer |
| R-004 (resolved, kept for traceability) | Originally flagged in intent.md (R-002) and spec.md's Alternatives table: whether `package.json` resolves correctly in both dev (`ts-node`) and compiled (`dist/`) execution. | N/A — closed | N/A — closed | Resolved by codebase research (Specification stage): `src/api/` and `dist/api/` sit at the identical two-directory-level depth below the repo root, so a single relative path works in both modes without branching (E-001 lineage; spec.md FR-003). No residual action. | — |

## Rejected or deferred options

| Option | Reason not selected | Revisit trigger |
|---|---|---|
| TypeScript `import` of `package.json` (leveraging `resolveJsonModule: true`) | E-007: `package.json` sits outside both `tsconfig.json`'s and `tsconfig.test.json`'s declared `include`/`rootDir` boundaries; using it would require modifying one or both config files, which NFR-003 forbids, or would fail to compile. | Only if a future, separately authorized change restructures `tsconfig.json`'s `rootDir`/`include` — out of scope here. |
| Build-time or deploy-time environment variable mirroring `package.json`'s version | Already rejected at Specification stage — violates the owner's sole-source-of-truth decision (intent.md Constraints, R-001). | Not revisited within this change. |
| Wiring `tests/api.test.ts` into the `npm test` script | Already explicitly deferred at Specification stage as unrelated pre-existing cleanup (spec.md Open Questions). | A separate, later change, if the owner wants this endpoint under automated CI-equivalent coverage. |
| Having `tests/api.test.ts` `import` the version constant directly from `src/api/routes.ts` (single source within the test) | Rejected: the test is a black-box HTTP client hitting a running server on `localhost:3001` (E-002), not a unit test with in-process access to the app module; importing app internals into an HTTP-level test would blur that boundary for a marginal DRY benefit. | Not revisited within this change; a small, independent duplication of the same file-read pattern is preferred (BE-03). |

## Independent review (plan-critic, 2026-09-07)

Dispatched per this skill's step 11, with instructions to independently re-verify the plan's
codebase-grounding claims against the actual repository files rather than trusting the plan.
Verdict on the first draft: **NEEDS_REVISION**. Four findings were returned (2 MEDIUM, 1
LOW-MEDIUM, 1 LOW); all four were integrated:

1. **MEDIUM — NFR-004's failure-surfacing mechanism was never actually decided**, despite spec.md
   explicitly deferring that decision to Plan stage — fixed: BE-01 now states explicitly that the
   read/parse is unguarded (no `try`/`catch`, no fallback), so a failure crashes the process at
   startup via Node's default uncaught-exception handler; Observability section's "no new logs"
   claim reconciled with this.
2. **MEDIUM — NFR-001 and NFR-002 were missing from the workstream "Requirement and AC IDs"
   columns and had no standalone Test and evidence plan row** — fixed: NFR-001 added to BE-01/BE-02;
   explicit NFR-001 and NFR-002 rows added to the Test and evidence plan table.
3. **LOW-MEDIUM — E-007 overstated that `tsconfig.test.json` shares the same `rootDir` exclusion
   as `tsconfig.json`** (its `rootDir` is actually the repo root, so only `include` — a narrower,
   less certain claim — excludes `package.json` there) — fixed: E-007 and the file-read choice for
   `tests/api.test.ts` reworded to cite consistency with BE-01 rather than an equally-certain
   config-viability block.
4. **LOW — BE-01's snippet read as near-literal, ready-to-paste code** — fixed: reframed as an
   illustrative technique description, not a prescribed literal.

The critic independently re-verified (by reading the actual repository files, not trusting the
plan) and confirmed accurate: all E-001–E-006, E-008 line numbers and claims; the CI-absence and
`dist/`-absence findings; the sequence/dependency logic; the rollback, cross-repo, and Supabase
boundary claims; and the Rejected-options table (aside from the E-007 nuance above). No invented
command, path, or capability was found.

## Plan-deviation protocol

Stop before implementing a material deviation. Update this plan with the new path, rationale, affected requirements, risks, tests, and decision. Record the accepted revision in the decision log.

## Plan acceptance checklist

- [x] Specification is accepted. (`spec.md` `status: accepted`, `accepted_by: Maik`, `accepted_at: 2026-09-07`, verified unchanged.)
- [x] Relevant repositories, files, modules, and generated-code boundaries are named or bounded by a discovery step. (BE-01..04 name exact files; BE-04's exact line number is explicitly bounded as a post-BE-02 discovery step, not guessed.)
- [x] Sequence, dependencies, tests, evidence, risks, observability, and rollback are explicit. (See respective sections above.)
- [x] Cross-repository and Supabase boundaries are explicit. (None — stated in Sequence and Data/Supabase sections.)
- [x] Rejected options and material trade-offs are recorded. (See Rejected or deferred options.)
- [x] No command, path, or capability is invented. (All paths and commands are grounded in codebase-researcher findings E-001..E-008, cross-referenced against `package.json` and `tsconfig*.json`.)

## Decision record

| Date | Decision | Decider | Rationale |
|---|---|---|---|
| 2026-09-07 | ACCEPT | Maik | The plan is sufficiently specific, evidence-based, and bounded for implementation. It preserves the accepted Intent and Specification scope, resolves the development/compiled-runtime version-resolution uncertainty before coding, defines exact backend-only workstreams, includes test and verification evidence, includes failure behavior for version-resolution failure, includes documentation impact, and incorporates all material findings from the independent plan-critic review. The deferred `npm test`-script issue remains explicitly out of scope. Accepted as the basis for Implementation. Acceptance of this gate does not accept Verification, Review, Release, or Outcome — those remain separate gates per `shared-context/sdlc/README.md` gate rule 3 and `references/GATE_MODEL.md`. |

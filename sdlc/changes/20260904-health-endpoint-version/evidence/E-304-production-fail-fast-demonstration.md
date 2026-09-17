# Production-level before/after demonstration for F-001's fix

Producer: fix-diagnosed-bug skill, session 2026-09-07
Purpose: DEBUG_PROTOCOL step 5 ("compare the observed causal mechanism before and after").
Note on "before": the diagnosed revision (commit bc9644c31507f997385608cccb786b3d2564d135) was
already reproduced with identical evidence during diagnosis (debug-evidence.md reproduction
section, evidence timestamp 2026-09-07) — nothing changed in that code path between diagnosis and
this fix session, so that reproduction is cited as the "before" evidence rather than mechanically
repeated. Summary of that "before" result: with "version" removed from package.json, the dev
server started cleanly and `GET /api/health` returned `HTTP 200` with body
`{"status":"ok","timestamp":"..."}` — the version key silently absent, no error, no crash.

## After (this session, post-fix)

### Case A: missing "version" field

```
$ npx ts-node src/api/routes.ts     # package.json temporarily had "version" removed
exit code: 1

/Volumes/MF_extern/app-workspace/negotiationcoach-backend/src/api/routes.ts:40
  throw new Error('package.json is missing a valid non-empty "version" string');
        ^
Error: package.json is missing a valid non-empty "version" string
    at Object.<anonymous> (.../src/api/routes.ts:40:9)
    ...
```
`lsof -i :3001` confirmed the server never bound to the port — it crashed before `app.listen`.

### Case B: non-string "version" field (temporarily set to the number 123)

```
$ npx ts-node src/api/routes.ts
exit code: 1

/Volumes/MF_extern/app-workspace/negotiationcoach-backend/src/api/routes.ts:40
  throw new Error('package.json is missing a valid non-empty "version" string');
        ^
Error: package.json is missing a valid non-empty "version" string
```
Same result — process crashes at startup, never binds the port.

### Revert confirmation

After both cases, `package.json` was restored via `git checkout -- package.json`.
`git diff --stat package.json` produced empty output — confirmed byte-identical to the original.

## Comparison

| | Before fix (diagnosed revision bc9644c3) | After fix (this session) |
|---|---|---|
| Missing "version" field | HTTP 200, `version` key silently absent, no error | Process crashes at module load, exit 1, clear error message, never binds port |
| Non-string "version" field | (not separately tested during diagnosis, but same code path — same mechanism applies) | Process crashes at module load, exit 1, identical error message |
| Valid "version" field | HTTP 200, correct version | HTTP 200, correct version (unchanged) — see E-303 |

Result: PASS — the causal mechanism is confirmed changed from "silent, incomplete response" to
"loud, unambiguous startup failure," exactly per the authorized objective and NFR-004.

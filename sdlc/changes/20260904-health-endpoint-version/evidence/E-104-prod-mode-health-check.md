# AC-003 evidence (b): compiled production mode

Producer: implement-change skill, session 2026-09-07
Method: fresh `npm run build` (tsc; dist/ did not exist before this run), then `npm start` (`node dist/api/routes.js`), then `curl http://localhost:3001/api/health`
Environment: negotiationcoach-backend, branch migration/ai-native-sdlc, port 3001

## Command and result

```
$ curl -s http://localhost:3001/api/health
{"status":"ok","version":"1.0.0","timestamp":"2026-09-07T09:48:57.737Z"}
```

## Result

PASS — identical `version` value (`1.0.0`) to the dev-mode run (E-103), confirming FR-003's
requirement that the compiled `dist/api/routes.js` entry point resolves `package.json` via the
same relative path depth as `src/api/routes.ts` in dev mode, with no environment-specific code
branch. HTTP 200 (NFR-001).

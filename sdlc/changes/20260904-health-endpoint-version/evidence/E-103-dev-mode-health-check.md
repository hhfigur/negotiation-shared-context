# AC-003 evidence (a): dev mode

Producer: implement-change skill, session 2026-09-07
Method: `nohup npx ts-node src/api/routes.ts &` (i.e. `npm run dev`'s underlying command, without nodemon's watch wrapper), then `curl http://localhost:3001/api/health`
Environment: negotiationcoach-backend, branch migration/ai-native-sdlc, port 3001 (default, no PORT env override)

## Command and result

```
$ curl -s http://localhost:3001/api/health
{"status":"ok","version":"1.0.0","timestamp":"2026-09-07T09:48:28.800Z"}
```

`package.json`'s `"version"` field at the time of this run: `1.0.0` (`package.json:3`).

## Result

PASS — response `version` field (`1.0.0`) matches `package.json`'s `"version"` field exactly.
`status: "ok"`, HTTP 200. Response contains exactly the three keys `status`, `version`,
`timestamp` (AC-002).

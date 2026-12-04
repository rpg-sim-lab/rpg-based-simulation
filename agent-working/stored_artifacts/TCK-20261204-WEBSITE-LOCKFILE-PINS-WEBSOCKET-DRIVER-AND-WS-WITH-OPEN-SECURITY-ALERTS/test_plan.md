---
status: historical
layer: website
authority: P2
audience: agent
ticket_id: TCK-20261204-WEBSITE-LOCKFILE-PINS-WEBSOCKET-DRIVER-AND-WS-WITH-OPEN-SECURITY-ALERTS
artifact_type: test_plan
---
# Test plan: website lockfile fix
Written by rpg-implementer-3 on 2026-12-04, before any npm run. Website has no test script (package.json scripts: generate, start, build, serve, clear), so "any website test" is the build plus the smoke below.

| id | check | pass | AC |
|---|---|---|---|
| T1 | `npm ls websocket-driver websocket-extensions ws http-proxy-middleware terser --all` | only websocket-driver >= 0.8.2, ws 7.x >= 7.5.14 and 8.x >= 8.23.0, http-proxy-middleware >= 2.0.12, terser >= 5.51.3; websocket-extensions >= 0.2.0 | 1 |
| T2 | `npm audit` | none of the four packages listed (baseline on main's lock recorded in stage 1 for comparison) | 1 |
| T3 | `npm run build` with deploy-docs.yml's env | rc 0, "[SUCCESS] Generated static files" | 2 |
| T4 | sockjs_ws_smoke.js (7a140f41): a sockjs echo server and a faye-websocket client on 127.0.0.1, one message echoed | "SMOKE PASS" on main's lock (stage 1) and on the fix (stage 2) | 2 (the dev-server path the build does not touch) |
| T5 | lock diff (lock_diff.py) | only the target entries and websocket-extensions move; anything else named | 3 |
| T6 | package.json diff | one overrides line plus the "//" comment line | 3 |
Every output: rc, bytes, lines, last line; a 0-byte or summary-less output is not a pass.

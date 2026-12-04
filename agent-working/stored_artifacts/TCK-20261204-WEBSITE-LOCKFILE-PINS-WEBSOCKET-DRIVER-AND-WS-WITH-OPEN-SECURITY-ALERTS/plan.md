---
status: historical
layer: website
authority: P2
audience: agent
ticket_id: TCK-20261204-WEBSITE-LOCKFILE-PINS-WEBSOCKET-DRIVER-AND-WS-WITH-OPEN-SECURITY-ALERTS
artifact_type: plan
---
# Plan: website lockfile fix for alerts #258 to #267
Written by rpg-implementer-3 on 2026-12-04, before any npm run. Inputs: the ticket (rpg-planner, owner #1045 7372634744), investigation.md, the #1050 rulings (splice; lint).

## Change
1. website/package.json: add `"websocket-driver": "^0.8.2"` to `overrides` (top level, so both sockjs and faye-websocket resolve the patched version) and a top-level `"//"` line naming alerts #260 #261 #262 #265 #266 #267, this ticket, and why (sockjs's latest asks ^0.7.4). No other package.json change.
2. `npm update ws http-proxy-middleware terser websocket-driver websocket-extensions --package-lock-only` in website/.
3. Read the lock diff (lock_diff.py). Expected moves: websocket-driver 0.7.5 to 0.8.x, websocket-extensions 0.1.4 to >=0.2.0, ws 7.5.11 to 7.5.14, ws 8.21.0 to 8.23.x, http-proxy-middleware 2.0.11 to 2.0.12, terser 5.48.0 to 5.51.x. Any other version move, add or remove is named with its reason. If npm 11.6.1 churns unrelated metadata (as in #1050), splice only the target entries from npm's own output onto main's lock (script copy, not hand-typed), and send the planner both diffs before stage 2.

## Commands (scripts in /mnt/data2/rpg-measure/website_bump/, copies in versions/)
- Stage 1 (HOST GO): `stage1_baseline_and_update.sh <head sha>` (6b395486): main-lock `npm ci`, smoke, `npm audit` (baseline), the package.json edit, the lock-only update, the diff report.
- Splice if needed (no npm): python copy of the target entries; the lock sha is fixed then.
- Stage 2 (HOST GO): `stage2_checks.sh <lock sha256>` (d0c3a99d): `npm ci`, `npm ls ... --all`, `npm audit`, the smoke, `npm run build` with deploy-docs.yml's env.
All npm under `systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0`, TMPDIR and npm cache under /mnt/data2/rpg-measure/website_bump/. The earlier website builds passed at 3G (TCK-20261201-WEBSITE-LOCKFILE-PINS-CROSS-SPAWN-AND-WEBPACK-DEV-MIDDLEWARE-WITH-OPEN-ALERTS). If the build is OOM-killed at 3G, STOP and ask; no cap change without the planner.

## Close
Ticket and artifacts to done/stored, record_hand_orchestrated_closure (standard), REGISTRY regenerated, shards staged, pr_render (no session URL), head and body shas to the planner for the lead's S10; plain push after it.

## Revert
Revert the one commit (package.json and lock).

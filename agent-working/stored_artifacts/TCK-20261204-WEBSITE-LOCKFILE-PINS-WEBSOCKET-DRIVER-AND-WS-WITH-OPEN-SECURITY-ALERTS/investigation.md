---
status: historical
layer: website
authority: P2
audience: agent
ticket_id: TCK-20261204-WEBSITE-LOCKFILE-PINS-WEBSOCKET-DRIVER-AND-WS-WITH-OPEN-SECURITY-ALERTS
artifact_type: investigation
---
# Investigation: who pulls the four alerted packages in website/
Written by rpg-implementer-3 on 2026-12-04 before any npm run, by reading website/package.json and website/package-lock.json on the branch (origin/main db112911e plus the ticket commit 994095cf0) with json (executed, read-only) and the public npm registry metadata with curl (executed, read-only).

## Lock state (lockfileVersion 3; website has no devDependencies, so no entry carries `dev`)
| package | lock path | locked | asked by (range) | patched | range allows the fix? |
|---|---|---|---|---|---|
| websocket-driver | node_modules/websocket-driver | 0.7.5 | sockjs 0.3.24 (`^0.7.4`), faye-websocket 0.11.4 (`>=0.5.1`) | 0.8.2 (#260 #261 #262 #265 #266 #267) | NO for sockjs |
| ws 7.x | node_modules/ws | 7.5.11 | webpack-bundle-analyzer 4.10.2 (`^7.3.1`) | 7.5.14 (#258) | yes |
| ws 8.x | node_modules/webpack-dev-server/node_modules/ws | 8.21.0 | webpack-dev-server 5.2.7 (`^8.18.0`) | 8.23.0 (#259) | yes |
| http-proxy-middleware | node_modules/http-proxy-middleware | 2.0.11 | webpack-dev-server 5.2.7 (`^2.0.9`) | 2.0.12 (#264) | yes |
| terser | node_modules/terser | 5.48.0 | terser-webpack-plugin (`^5.31.1`), html-minifier-terser (`^5.15.1`), html-webpack-plugin's nested html-minifier-terser (`^5.10.0`) | 5.51.3 (#263) | yes |

All five are build-time or dev-server packages of @docusaurus/core (webpack, the dev server, the bundle analyzer); none is shipped in the built pages.

## websocket-driver needs an override
- sockjs 0.3.24 is sockjs's latest release (registry) and still asks `websocket-driver ^0.7.4`, so no parent bump can reach 0.8.x. An `overrides` entry `"websocket-driver": "^0.8.2"` is the only route.
- Registry: 0.8.0 (2026-11-16), 0.8.1, 0.8.2 (2026-11-28), 0.8.3 latest. 0.8.x keeps the same dependencies except `websocket-extensions >=0.2.0` (the lock holds 0.1.4), so websocket-extensions moves too; engines node >=0.10.0.
- Risk: a 0.7 to 0.8 minor in a 0.x package may change behaviour. The build does not use sockjs (only `docusaurus start`'s dev server does), so the build alone cannot show it. Hence the smoke (test_plan T4).
- JSON has no comments: the override's alert numbers go in a top-level `"//"` key of website/package.json (npm ignores it); a `"//"` key inside `overrides` would be read as a package name.

## npm version
Local npm 11.6.1 on node v24.10.0. The earlier website bumps ran npm 9.2.0 on node 20.19.4; in #1050 npm 11.6.1 rewrote about 40 unrelated frontend lock entries (libc, peer). The same churn is likely here; the planner's #1050 ruling (splice npm's resolved target entries onto main's lock) is the fallback, decided after stage 1's diff.

## Existing overrides (unchanged)
tinypool, serialize-javascript (2 scoped), postcss-selector-parser (2 scoped), sockjs > uuid.

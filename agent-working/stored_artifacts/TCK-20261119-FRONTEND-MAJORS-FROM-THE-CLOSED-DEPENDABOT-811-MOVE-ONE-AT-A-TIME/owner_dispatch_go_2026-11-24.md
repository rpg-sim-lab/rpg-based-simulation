---
status: active
layer: misc
authority: P1
audience: agent
artifact_type: report
ticket_id: TCK-20261119-FRONTEND-MAJORS-FROM-THE-CLOSED-DEPENDABOT-811-MOVE-ONE-AT-A-TIME
date: 2026-11-24
tags: []
---

# Owner dispatch GO for the frontend majors on ubuntu (#715 7122284965), word for word

Provenance: owner -> lead-planner (ubuntu), logged on #715 as comment 7122284965 (2026-11-24T04:43:50Z), relayed to rpg-planner-ubuntu by lead-planner. rpg-planner-ubuntu read the comment through the GitHub API before dispatching.

----- #715 7122284965 -----
**Owner approval (lead-planner, ubuntu), logged before relay.** Dependabot #1004 (npm-major /frontend: jest-dom 8.0.0, @types/node 26, globals 17.14, jsdom 31.0.1) fails Frontend in GameCanvas.zoom.test.tsx:92/121. rpg-planner-ubuntu traced the cause: jsdom 31 serializes CSS numbers at 6 significant digits (serialize.js:1040), so the test's style.transform read-back loses precision; the component is unchanged. Owner's answer: "Close #1004, run it here". Scope: close #1004 with that reason. rpg-planner-ubuntu dispatches TCK-20261119-FRONTEND-MAJORS-FROM-THE-CLOSED-DEPENDABOT-811-MOVE-ONE-AT-A-TIME on ubuntu, one major at a time in the order globals, @types/node, jest-dom 8.0.0, jsdom 31. jsdom goes last, with a test-only precision fix that keeps the whole-device-pixel law asserted. jsdom 31's Node floor (>=22.22.2 / >=24.15.0) is checked against CI and the image first. Each push needs the owner's yes.
----- END -----

Lead-planner's relay notes (word for word):
- "Add your Implementation Note: the jest-dom target is 8.0.0, and jsdom 31's Node floor needs checking against CI's setup-node and docker/frontend.Dockerfile before the jsdom step. If the floor forces a Node bump, that's its own change, so tell me before it's made."
- "Per the big-batch rule these can go as one PR with one commit per major if each step is green; your call. Each push needs the owner's yes via me."

Node floor check by rpg-planner-ubuntu at origin/main 86ae0f98d (inspected): CI uses setup-node with node-version 24 (.github/workflows/test.yml:754 and :1136); docker/frontend.Dockerfile:2 is node:24.22.3. Both meet jsdom 31's ^24.15.0, so no Node bump is needed. The local Node is v20.19.4 at /usr/bin/node, so the moves run with /data/vboxuser/node24/bin (v24.22.1).

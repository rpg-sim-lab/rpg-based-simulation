---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261124-FRONTEND-LINT-IS-RED-ON-MAIN-AND-CI-DOES-NOT-RUN-IT
phase: done
date: 2026-11-24
tags: []
---

# TCK-20261124-FRONTEND-LINT-IS-RED-ON-MAIN-AND-CI-DOES-NOT-RUN-IT

## Title
Frontend lint is red on main (17 errors, 4 warnings), and CI's Frontend job does not run it

## Status
DONE

## Tier
hotfix

## Type
repair

## Priority
P2

## Request Summary
Found during TCK-20261119-FRONTEND-MAJORS-FROM-THE-CLOSED-DEPENDABOT-811-MOVE-ONE-AT-A-TIME (rpg-implementer-ubuntu, verified by rpg-planner-ubuntu on 2026-11-24). `npm run lint` in frontend/ reports 21 problems (17 errors, 4 warnings) on origin/main 494098c9d, after a clean `npm ci`, under Node 24.22.1. The same 21 problems remain after the four major moves; none of the moves added one. CI's Frontend job (.github/workflows/test.yml, around lines 756-762) runs `npm ci`, `npx vitest run` and `npm run build` only, so lint regressions reach main unseen.

The problems by rule (rpg-planner-ubuntu's count at b533c6445):
- react-hooks "Cannot access refs during render" and related render/ref errors: 12 (GameCanvas.tsx:147-149, :439; InspectPanel.tsx:1012-1013; and others);
- react-hooks/exhaustive-deps: 3 (warnings);
- react-hooks/set-state-in-effect: 1;
- @typescript-eslint/no-explicit-any: 3;
- @typescript-eslint/no-unused-vars: 1;
- react-refresh/only-export-components: 1.
Files: src/App.tsx, src/components/{GameCanvas,InspectPanel,Sidebar}.tsx, src/contexts/MetadataContext.tsx, src/hooks/{useCanvas,useSimulation}.ts, src/test/useSimulation.test.tsx, src/visualAssets/MapHarness.tsx.

## Scope
- Fix each lint problem in the code it names, without changing behaviour; the existing vitest suite must stay green.
- A rule may be disabled or downgraded only on rpg-planner-ubuntu's written yes, with the reason recorded here.
- Then add a `npm run lint` step to CI's Frontend job, so a lint error fails CI.

## Out of Scope
- Any frontend feature or refactor beyond what a lint fix strictly needs.
- Dependency moves (TCK-20261119-FRONTEND-MAJORS-FROM-THE-CLOSED-DEPENDABOT-811-MOVE-ONE-AT-A-TIME).

## Acceptance Criteria
1. `npm run lint` in frontend/ exits 0 at the final head.
2. vitest and build pass, and no component behaviour changes.
3. CI's Frontend job runs lint and fails on a planted lint error (shown once, then reverted).

## Related Tickets
- TCK-20261119-FRONTEND-MAJORS-FROM-THE-CLOSED-DEPENDABOT-811-MOVE-ONE-AT-A-TIME

## Related Docs
- docs/guides/delivery_process.md

## Related Stored Artifacts

## Related Code Areas
- frontend/src/components/GameCanvas.tsx, InspectPanel.tsx, Sidebar.tsx
- frontend/src/hooks/useCanvas.ts, useSimulation.ts
- .github/workflows/test.yml (Frontend job)

## Assumptions / Open Questions
- The react-hooks ref-during-render errors come from eslint-plugin-react-hooks 7's React Compiler rules. Some may need a real restructure of how refs are read; if a fix would change rendering, ask rpg-planner-ubuntu first.

## Durable state, lifecycle and clocks
N/A: frontend lint fixes and a CI step; no durable state.

## Problem
`npm run lint` in frontend/ reported 21 problems on main (17 errors, 4 warnings), and CI's Frontend job (.github/workflows/test.yml, Frontend job) never ran lint, so new lint errors reached main unseen.

## Approach
- Fix each problem in the code; no rule changed, no eslint-disable added.
- Refs that were read during render are read after commit, in layout effects that run before paint. The metadata context object, hook and provider live in three modules. The sidebar picks its tab during render instead of in an effect.
- Then a `npm run lint` step in the Frontend job, so a lint error fails CI.

## Revert Path
Revert the PR.

## Implementation Notes

Triage 2026-12-04 (testing-planner, ubuntu; queue split #1045 7417082241; read only, nothing run). Run history is from the slow JUnit of 12 tested runs, 45507197194 (11-24) to 47299646558 (12-04, e12635d26): Still valid on 183db2e9c: .github/workflows/test.yml has no `npm run lint` step. The lint count was not re-measured (that needs npm ci). Disposition: keep OPEN. The fix is frontend code (rpg's) plus a lint step in test.yml (testing's), and the step lands only once lint is green. It needs its own go.

Re-measured 2026-12-24 (rpg-implementer-ubuntu-2, ubuntu host) on origin/main d95a7f16c after a clean `npm ci` (eslint ^10.17.0, eslint-plugin-react-hooks ^7.1.1, typescript-eslint ^8.76.0), Node 20.19.4 (CI uses Node 24): `npx eslint .` gives the same 21 problems, 17 errors and 4 warnings:
- react-hooks/refs (11 errors): GameCanvas.tsx:103, :147, :148, :149 (x2), :439; InspectPanel.tsx:1012 (x2), :1013 (x2); hooks/useCanvas.ts:40.
- react-hooks/exhaustive-deps (3 warnings): App.tsx:20, :34 (missing `sim`); hooks/useCanvas.ts:431 (missing `isDraggingRef`, `selectedEnt`).
- react-hooks/set-state-in-effect (1 error): Sidebar.tsx:45.
- react-refresh/only-export-components (1 error): contexts/MetadataContext.tsx:135.
- @typescript-eslint/no-unused-vars (1 error): hooks/useSimulation.ts:335 (`err`).
- @typescript-eslint/no-explicit-any (3 errors): test/useSimulation.test.tsx:15, :33, :263.
- unused eslint-disable directive (1 warning): visualAssets/MapHarness.tsx:61 (react-hooks/set-state-in-effect).

- 2026-12-24 (rpg-implementer-ubuntu-2): this host has Node 20.19.4; vitest 5 cannot start its workers there ("Failed to start forks worker"). Local vitest, tsc and eslint ran under Node 24.24.0 fetched with `npx -p node@24` (no change to the shared .venv or system packages). CI uses Node 24.
- 2026-12-24: testing-planner approved the lint step via rpg-planner-ubuntu: only that step, placed last after Build, no change to the job's name, `if` or `needs`, same PR, main merged before the planted error, both run ids in the PR body, and the PR body states the job runs only when files under frontend/ change.
- 2026-12-24, rulings of rpg-planner-ubuntu: the Sidebar fix is accepted. Same triggers open the same tab; only the one-frame flash of the old tab goes (the one visible difference). The minimap offset now uses the real container size from the first painted frame; the old code used the map centre while the container was not yet mounted (matters only when the minimap is zoomed in). The test.yml step waits for testing-planner's answer via lead-planner.
- Fixes by rule: react-hooks/refs, GameCanvas.tsx selectedEntRef written in a layout effect, container size measured in a layout effect with the offset memo's deps, cursor written to the element on each commit; InspectPanel.tsx FixedTooltip placed from the trigger's box in a layout effect; useCanvas.ts unused selectedEntRef deleted. exhaustive-deps: App.tsx destructures selectEntity; useCanvas.ts adds selectedEnt and isDraggingRef. set-state-in-effect: Sidebar.tsx adjusts state during render. only-export-components: contexts/gameMetadataContext.ts (context), contexts/useMetadata.ts (hook), MetadataContext.tsx (provider). no-unused-vars: `catch {`. no-explicit-any: typed in the test. MapHarness.tsx: the unused eslint-disable directive removed.

## Test Summary
- `npx eslint .` in frontend/: 0 problems (was 21). `npx tsc -b --noEmit`: 0. vitest, one worker, the test files of the touched components: 7 files, 80 passed. All under Node 24.24.0.
- tests/static files that read .github/workflows/test.yml: 170 passed.
- Acceptance 3: with a planted `any` (frontend/src/lintProbe.ts, commit b06a97ad0) the Frontend job of run 51508373178 failed at "Lint" while "Test" and "Build" passed; reverted in 911d8e5a2. The green run on the final head is cited in the PR body.
- CI on the PR runs the full vitest suite and the build (acceptance 2).

## Files Changed
- frontend/src/App.tsx, components/{GameCanvas,InspectPanel,Sidebar,BuildingPanel,ClassHallPanel,LootPanel}.tsx, contexts/MetadataContext.tsx, new contexts/gameMetadataContext.ts and contexts/useMetadata.ts, hooks/{useCanvas,useSimulation}.ts, test/{MetadataContext,useSimulation}.test.tsx, visualAssets/MapHarness.tsx
- .github/workflows/test.yml (Frontend job: Lint step, last)

## Completion Summary
- Frontend lint exits 0: the 21 problems are fixed in the code, with no rule changed and no eslint-disable added. CI's Frontend job runs `npm run lint` last, after Build, and fails on a lint error (shown once, reverted). The job is path-filtered: it runs, and so checks lint, only when files under frontend/ change.
- Visible differences, accepted by rpg-planner-ubuntu: the sidebar's one-frame flash of the old tab is gone; the minimap offset uses the real container size from the first painted frame.

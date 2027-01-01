---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20270101-THE-ROUTE-WALK-OF-THE-API-TESTS-USES-THE-PUBLIC-FASTAPI-FUNCTION
phase: done
date: 2027-01-01
tags: []
---

# TCK-20270101-THE-ROUTE-WALK-OF-THE-API-TESTS-USES-THE-PUBLIC-FASTAPI-FUNCTION

## Title
The route walk of the API tests uses the public FastAPI function

## Status
DONE

## Tier
hotfix

## Type
repair

## Priority
P2

## Route
R1

## Estimate
files 5; src none; layers 1

## Request Summary
Dependabot PR #1522 (fastapi 0.170.1, hypothesis 6.179.0, coverage 7.18.1) turns 6 tests in tests/api red, because the shared route walker reads a private FastAPI method. Use the public function and take the three version bumps.

## Scope
- `tests/helpers/api_routes.py`: walk with `fastapi.routing.iter_route_contexts`.
- `tests/api/test_all_routes_require_auth.py`: a HEAD request without a key is refused on every protected GET route.
- `tests/fixtures/api_server_http_surface.json`: two fields of the 3 WebSocket routes.
- `docs/architecture/http_api_key_authentication.md` section 4.
- `uv.lock`: the three packages of #1522, nothing else.

## Out of Scope
Any change to `src/` or `pyproject.toml`; loosening an auth or coverage test.

## Acceptance Criteria
- tests/api and tests/observability/test_metrics_export.py pass on fastapi 0.168.4 and 0.170.1.
- An unauthenticated HTTP or WebSocket route planted in the app is caught on both versions.
- The lock change equals that of #1522.

## Related Tickets
TCK-20261018-STARLETTE-1X-ROUTES-STAY-AUTHENTICATED-AND-THE-ROUTE-WALK-SEES-THEM-580 (wrote the walker)

## Related Docs
docs/architecture/http_api_key_authentication.md (section 4)

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
tests/helpers/api_routes.py; tests/api; tests/fixtures/api_server_http_surface.json; uv.lock

## Assumptions / Open Questions
Decided by lead-planner, 2027-01-01: regenerate the recorded HTTP surface only for `include_in_schema` (true -> null) and `response_class` (JSONResponse -> null) on the 3 WebSocket routes. The old values were defaults of FastAPI's private context object, not facts of the routes.

## Durable state, lifecycle and clocks
None.

## Problem
`walk_routes` (tests/helpers/api_routes.py:19 at e05455a2b) used the private `effective_candidates`, whose items changed in fastapi 0.170.

## Approach
Walk with the public `iter_route_contexts`, present in both versions.

## Revert Path
Revert the commit; no data or runtime change.

## Implementation Notes
The regenerated fixture was compared with the old one field by field: 12 differences, the two fields on /api/v1/ws, /api/v1/ws/observe and /api/v1/ws/observability/events in both profiles, nothing else. From fastapi 0.170 HEAD on a GET route runs the same dependencies as GET (401 without a key, 429 when throttled). The app has no mounted sub-app; the walker yields a mount as one route and does not look inside it, as before.

## Test Summary
tests/api and tests/observability/test_metrics_export.py: 211 passed on fastapi 0.168.4 and 211 passed on 0.170.1. Throwaway checks: an open route planted in an included router, a nested router, at the top level and as a WebSocket fails the all-routes auth test and the admission coverage test on both versions; a planted open GET route fails the new HEAD test on 0.170.1 (on 0.168.4 HEAD answers 405, so it passes there).

## Files Changed
tests/helpers/api_routes.py; tests/api/test_all_routes_require_auth.py; tests/fixtures/api_server_http_surface.json; docs/architecture/http_api_key_authentication.md; uv.lock

## Completion Summary
The route walk uses the public function, HEAD is covered by the auth test, and the lock carries the three bumps of #1522.

---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-A-BODY-TELLS-ANOTHER-OF-A-PLACE-IT-KNOWS
artifact_type: test_plan
tags: [cognition]
---

# Test Plan — TCK-20261226-A-BODY-TELLS-ANOTHER-OF-A-PLACE-IT-KNOWS

| Id | Test |
|---|---|
| T1 | `told` omitted from the canonical dict when None; own sight clears it; a told place never overwrites a remembered one; `_worth_by_age` is true for a told place whose tick the teller saw a moment ago, and false once the body's own sight has cleared `told` (perception and arrival, inside `known_place_refresh_ticks`) |
| T2 | checkpoint round trip keeps `source_id` and `tick` as a record; an older save loads |
| T3 | `can_understand`: two speakers of different kinds; animal with person refused both ways; same cooperating species; different species |
| T4 | errand step: existing look and explore tests pass unchanged with `ErrandWorld` |
| T5 | `tell_candidate`: one place, fixed order, skips told and already known and would-be-evicted; no refusals copied |
| T6 | ask ends: learned `ARRIVED`; nothing to tell `REFUSED` and rests; out of sight, asleep, lodged or in a fight `PLACE_GONE`; time `TIME_SPENT`; after `REFUSED` every body rests for `ask` for `rest_ticks`, after `ARRIVED` only the asked body |
| T7 | scorer: no drive, no body in sight, hostile, no shared language, asleep, lodged, in a fight, resting (that body, or the act after a refusal) -> no ask bid; a told place in reach wins over asking; scoring does not read the other's memory |
| T8 | real kernel, default flags, two kinds. Row 1: told of a place the teller saw a moment ago, then walks there; control arm without shared language learns nothing. Row 2: the teller's place is gone (removed, the teller out of sight of it): told, walks there, forgets it and gives it up on arrival. Also: a hungry asker eats first; same seed, same result |

Also: tests/architecture (one-writer and one-reader guards), mypy, code health, import contracts. New test files under tests/unit/{core,engine,strategy,ai} and tests/mechanic_scenarios.

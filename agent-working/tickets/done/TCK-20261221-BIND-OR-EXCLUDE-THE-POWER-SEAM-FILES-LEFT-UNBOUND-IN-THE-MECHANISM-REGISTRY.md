---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261221-BIND-OR-EXCLUDE-THE-POWER-SEAM-FILES-LEFT-UNBOUND-IN-THE-MECHANISM-REGISTRY
phase: done
date: 2026-12-21
tags: [registry]
---

# TCK-20261221-BIND-OR-EXCLUDE-THE-POWER-SEAM-FILES-LEFT-UNBOUND-IN-THE-MECHANISM-REGISTRY

## Title
Bind or exclude the power-seam files left unbound in the mechanism registry

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 2; src 0; layers 1

## Request Summary
Filed by rpg-planner 2026-12-21 from the ubuntu lead's question, relayed by lead-planner-u24. Lane A PR1 (#1172, TCK-20261217-M1-POWER-BANDS-IN-DATA-AND-THE-JUDGE-POWER-SEAM) raised `test_wider_scope_numbers_pinned` with unbound files and named no retiring ticket. #715 6785100551 requires a raise to name one, and repeated raises get flagged. This is that retiring ticket: later raises for these files cite it. The files: src/engine/region_trauma.py and src/content/power_settings.py (PR1), plus PR2's src/engine/power_judgement.py (PR2 binds judge_power under `combat_engagement`; confirm) and PR2's judgement_context module, if it lands unbound.

## Scope
- For each file: bind it under its parent mechanism in registries/mechanisms.yaml (implemented_by), or record a wider-scope exclusion with a reason (config shapes and data loaders are not mechanisms).
- Lower the unbound_files pin in the same change, with a dated comment naming this ticket.

## Out of Scope
- New mechanism entries beyond these files; the canonical_strata helper (8b, ruled unbound by rpg-planner).

## Acceptance Criteria
- No file above stays unbound without a recorded reason; tests/unit/tools/test_mechanism_registry*.py pass.

## Related Tickets
TCK-20261217-M1-POWER-BANDS-IN-DATA-AND-THE-JUDGE-POWER-SEAM, TCK-20261122-EVERY-CAN-I-WIN-JUDGEMENT-GOES-THROUGH-ONE-POWER-SEAM

## Related Docs
registries/mechanisms.yaml

## Related Stored Artifacts

## Related Code Areas
registries/mechanisms.yaml, tests/unit/tools/test_mechanism_registry_completeness_check.py

## Assumptions / Open Questions
Runs after PR2 merges, so judgement_context's final name is known.

## Durable state, lifecycle and clocks
None.

## Problem
Two pin raises in a row left power-seam files unbound with no retiring ticket.

## Approach
Bind each file or exclude it with a reason, then lower the pin.

## Revert Path
Revert the registry and pin commit.

## Implementation Notes
rpg-planner rulings (2026-12-22):
- src/engine/region_trauma.py: bound by path under `regional_trauma` (it holds that mechanism's hazard-growth line).
- src/engine/power_judgement.py: already bound under `combat_engagement`; no change.
- src/content/power_settings.py: stays unbound (a settings loader, like pursuit_settings).
- src/engine/judgement_context.py: stays unbound (a typing Protocol plus a guard, no behaviour).
unbound_files pin 285 -> 284, the check's own number. Later raises for these two unbound files cite this ticket.

## Test Summary
tests/unit/tools/test_mechanism_registry*.py before the pin change: 154 passed, 1 failed (the pin, "284 == 285"); the completeness file after it: 14 passed. mechanism-registry-validate, -html-check, atlas-check and wiring-map-classdef-check pass. ruff on the test file: 23 findings, the same count as main's copy.

## Files Changed
registries/mechanisms.yaml, tests/unit/tools/test_mechanism_registry_completeness_check.py

## Completion Summary
Each power-seam file is now bound or left unbound with a recorded reason. No src change, so no parity or Bible update.

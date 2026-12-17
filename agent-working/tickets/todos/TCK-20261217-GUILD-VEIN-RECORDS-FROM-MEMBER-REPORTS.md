---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261217-GUILD-VEIN-RECORDS-FROM-MEMBER-REPORTS
phase: open
date: 2026-12-17
tags: []
---

# TCK-20261217-GUILD-VEIN-RECORDS-FROM-MEMBER-REPORTS

## Title
A guild knows of a vein's region only because a member reported it

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 10; src 120-250; layers 2

## Request Summary
Owner decision #1093 7791882043 (2026-12-17) is a stopgap exception to Q3(a) (#715 6937049127). Until guilds keep real records, a guild
knows every vein in the world by region only, read from the true map. This ticket builds those records and removes the exception.
A guild's vein knowledge comes only from members' reports, as organizations.md requires ("Organizational/institutional knowledge
is distinct from any individual member's own knowledge": a declared information path is needed).
Drafted by rpg-designer (draft sha256 f50ff691137121f5); filed by rpg-planner, which added Route, Estimate, Durable state, Problem, Approach and Revert Path. Scope check owed at dispatch: veins must be perceivable known_places (S2).

## Scope
1. **Typed record.** Each guild gets a `GuildVeinRecord` entry per (region_id, material), holding first_reported_tick,
   last_reported_tick and state (REPORTED | REPORTED_DEPLETED). It holds no tile. It is bounded per guild (K in data), and the
   oldest last_reported entry goes first. It lives in world/registry state and is visible in inspect/debug.
2. **Writer: a report at the guild.** When a member visits its guild (GuildAction.visit), it hands over the vein places in its own
   SpatialMemory.known_places (written by perception or arrival, KNOW-05). The guild stores each one's region and material, never
   its position. A vein the member remembers as depleted sets REPORTED_DEPLETED. A later report of it seen with ore sets it back to
   REPORTED. There is no write on sight, at a distance, or from the true map.
3. **Reader.** GuildAction.visit gives region-only VAGUE leads from REPORTED entries only. It replaces the true-map read added for
   owner decision 7791882043 (`_region_vein_leads` and whatever S3 added on top of it).
4. **Starting record:** see Open Questions. The default is empty, unless the world declares one.
5. **Docs and parity.** Spec item 4 text, KNOW-05 and the parity ledger entry for guild leads. Mark owner exception 7791882043
   as ended in the ticket and PR body; the lead logs the closure on #1093.

## Out of Scope
- Exact or approximate (area) leads from guilds. The area band is the S3 follow-up.
- Records of things other than veins (beasts, bounties, buildings).
- A member learning the guild's whole record except through a visit lead. Organizations.md's "both directions" rule is kept:
  members get leads, not the record.
- Rumour between bodies outside the guild.

## Acceptance Criteria
- **G1:** a guild lead naming a region with no REPORTED record entry for that material: 0 (spy at visit).
- **G2:** a record entry with no member report behind it, other than a declared starting entry: 0 (each entry carries its
  reporter id and tick for the spy).
- **G3:** a record entry or guild lead carrying x,y: 0.
- **G4:** true-map vein reads in the guild path: 0 (the F1 static allowlist test loses the stopgap's entry).
- **G5:** record size over K: 0.
- Behaviour test: a member that perceived a vein in region R and then visits writes (R, material). A second member visiting then
  gets a VAGUE lead for R. A member that never saw a vein writes nothing.
- Depletion test: a report marked depleted stops new leads for that entry, and a later report with ore brings them back.
- **Reported, not a pass condition:** information events per world and the INFORMATION pillar in the 6 SimQ cells (seed 42),
  compared with the head that runs owner decision 7791882043 (record that run's id before the change). If INFORMATION has no
  data in any cell, the result is a finding for rpg-planner and the owner, not a reason to loosen G1-G5.

## Related Tickets
TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES (S3; the stopgap lives there);
TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY (M1 item 4).

## Related Docs
docs/plans/systemic_world/m1_kernel_spec_items_2_6.md item 4 (spec 4, 5);
docs/world_rules/institutions-politics/organizations.md (ORG-05, organizational knowledge);
KNOW-05 in knowledge-information.md; owner #1093 7791882043, #715 6937049127.

## Related Stored Artifacts
None yet. q70 run (rpg-planner) is the measurement that led to the owner decision.

## Related Code Areas
src/town/guild.py (`visit`, `_region_vein_leads`); SpatialMemory.known_places; LeadState (area_region_id from S3).

## Assumptions / Open Questions
- **Starting record (an owner question if the empty start leaves no information):** under Q3(a) a guild starts knowing only what
  is declared. Recommended: start empty and measure. Members who forage or roam see veins, so records fill from play. If the
  measurement shows no vein information in the gate worlds within the measured window, ask the owner whether each world should
  declare a starting record (content), rather than bringing the true-map read back.
- Assumes known_places holds vein places (resource nodes) once S2 lands. If veins are not perceivable places, this ticket waits on
  that.
- Whether a member reports at every visit or once per known place: engineering. Recommended: each visit, idempotent.

## Durable state, lifecycle and clocks
New durable state: GuildVeinRecord per guild, keyed (region_id, material), with first/last_reported_tick, state and reporter id. It lives in world/registry state and is written only through a typed update on the apply path, at a guild visit. It is bounded at K (data); the oldest last_reported entry is evicted first. It is visible in inspect/debug. Tick clock only.

## Problem
Owner decision #1093 7791882043 lets a guild read every vein from the true map (region only) as a stopgap. That is an exception to Q3(a): institutional knowledge must come from a declared information path.

## Approach
Members report remembered vein places at guild visits into a typed, bounded record with no tiles. Visits give region-only VAGUE leads from that record, and the stopgap true-map read is removed (details in Scope).

## Revert Path
Revert the record and reader commits. The S3 stopgap read (7791882043) comes back with them, and the record state is dropped. Saved worlds carry no record before this change.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary

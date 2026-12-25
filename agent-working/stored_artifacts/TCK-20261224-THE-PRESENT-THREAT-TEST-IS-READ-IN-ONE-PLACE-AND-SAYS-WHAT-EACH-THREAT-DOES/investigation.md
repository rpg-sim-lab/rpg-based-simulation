---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261224-THE-PRESENT-THREAT-TEST-IS-READ-IN-ONE-PLACE-AND-SAYS-WHAT-EACH-THREAT-DOES
date: 2026-12-24
tags: [cognition]
---

# Investigation

Written at close. The design was planned beforehand in the parent ticket's plan, section "Pre-core PR (b)".

Callers of `present_threat_terms` / `present_threats`: tactical (panic flight, safety retreat), tactical_rest (`in_danger`), work_wake, ai/goals/present_threat. Each passes its own hostile list. An empty list with a wounded subject yields the WOUNDED term and no present threat; `is_present` keeps that.

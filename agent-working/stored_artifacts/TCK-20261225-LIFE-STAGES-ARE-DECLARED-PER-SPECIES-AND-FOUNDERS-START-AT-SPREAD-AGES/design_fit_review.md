---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261225-LIFE-STAGES-ARE-DECLARED-PER-SPECIES-AND-FOUNDERS-START-AT-SPREAD-AGES
artifact_type: design_review
date: 2026-12-25
tags: [lifecycle]
---

# Design-fit reply

DESIGN-FIT TCK-20261225-LIFE-STAGES-ARE-DECLARED-PER-SPECIES-AND-FOUNDERS-START-AT-SPREAD-AGES
(architecture-reviewer, 2026-12-25, on main 1937b1fd5)

Identity: declaration = species id (entity.kind); death age = per body, LifecycleComponent.max_age_ticks (drawn from seed + entity id); life pace = one per world, on state
Lifecycle: set at body creation, ends with the body, never redrawn; pace set from the world definition and checkpointed (missing reads 1.0)
Consumers: PARENTS-DEFEND-AND-STAY stage_for unchanged yes, is_young unchanged no (it means child, not young adult). No second found: BASIC-WILD-BIRTHS is done, and no other epic child read stages.
Coupling: none
Accepted coupling: none
Seams: none tied to one use (stage_for, is_young, start_of_life, builder.life)
Principles: P3, P5, P6, P7 met; P8 concern (finding 2)
Verdict: FIT
Reason: Keys, lifecycle and seam names are neutral per species, body and world; the points below are plan fixes, not coupling.

Plan fixes (all applied to the plan):
1. get_age_bracket calls a child "young" (cohort.py:82-83); delete it and the literals at ai/life_stage.py:53-56 and cohort.py:19-20.
2. A body whose kind is not a species id silently gets no stages; the test must assert every living body's kind resolves.
3. Give signatures for builder.life, the content reader, compute_elder_attribute_update; name the settings record.
4. Drop origin GROWN; say what stage a risen body gets.
5. Say whether the pregnancy-shorter-than-childhood refusal applies the life pace.

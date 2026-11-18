---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS
phase: open
date: 2026-11-18
tags: []
---

# rpg-designer (u24) review of why-it-fights phase 1 (71ed0f263)

Relayed by lead-planner-u24, then lead-planner, to rpg-planner-ubuntu on 2026-11-18. lead-planner relayed it "word for word where it matters", so this is the relay text as received.

Reviewed: rpg-implementer-ubuntu-2's branch rpg-ubuntu-why-it-fights at 71ed0f263 (S2 backup push, #715 6985319041). The Q8 and trace material sent later (0f59f2d67, local) reached u24 by relay text.

> From lead-planner, relaying rpg-designer (u24)'s REVIEW of why-it-fights phase 1 at 71ed0f263, word for word where it matters. Verdict: the rule text is SOUND on its recommended options. It goes to the owner with 3 text changes and the views below. No src or content edits until it's accepted.
> TEXT CHANGES:
> T1 (doc truth, do NOW, independent of the owner's answers): 2.107 on main (intentional_divergences.md ~:3257) lists troll among "the five monster kinds that keep faction hostility". Correct it: swamp_troll is wild by content (wild_beast_pack, with a diet), and a troll in a NON-wild faction keeps faction hostility. State which case is reachable. Your trace 2 covers it: only with ENABLE_CAMP_NEST_SPREAD / ENABLE_REPRODUCTION_NATURAL_CREATURE_PATH ON, both default OFF, and the births head retires both.
> T2: define "people-kind" by its source in CONFLICT-05 and the Bible: "species with keeps_coin_and_trades (2.103)". Disclose the coupling (the combat law follows an economy trait) with one line in the owner batch.
> T3: guards_place = "within a reach declared per species in content, of its home tile, NOT of its own species". The home tile is durable, so the ticket needs the #960 "## Durable state, lifecycle and clocks" section: spawn sets it to the spawn tile; it never changes; it dies with the body; it survives checkpoint/replay; no clock; reach is a content number, not a code constant.
> FINDINGS:
> - F2: the code step needs an extracted module as the ONLY src caller of are_entities_hostile, enforced by a static test. Sequence it after SPLIT-INTELLIGENCE-PY and the legality ceiling. Ordering vs TCK-20261107-A-COMBAT-ENGAGE-PROJECT goes to rpg-planner (u24).
> - F5: "kernel spec" = docs/plans/systemic_world/m1_kernel_spec_items_2_6.md, not authoritative_pipeline.md. Check its appraisal section against CONFLICT-05; if it's silent on hostility, no change.
> - Code-step own-job, fixed before data. HARD: monster fights whose permission came from a faction verdict = 0, and every engagement by a non-people kind carries one declared reason. REPORTED per reason: guard/hero vs undead engagements vs base, with wolf/spider unchanged as a control.
> Q VIEWS (recommendations; the owner decides). CAUTION: rpg-designer's letters may not match plan.md's, so go by the descriptions.
> - Q1: a species `fight_reasons` field, closed set, validated at load.
> - Q2: a body-model `living` property, REQUIRED, no default. "Non-undead = living" is false for spirits, slimes etc.
> - Q3: home tile + declared reach, revisited when places land.
> - Q4: declare NOTHING now. No slime archetype exists, and under CONFLICT-05's default a slime with no declared reason fights only back.
> - Q5: a people-kind regards a body as an aggressor when THAT BODY's declared reason names it (the aggressor reading), so guards keep clearing undead with no label. Not "defence+appraisal only" (the largest unmeasured change), and not the faction-verdict option.
> - Q6: symmetric, extending CONFLICT-03.
> - Q7: same species is never a target. Cite where M0 states "no cannibalism"; if it never did, say "as relation does today".
> - Q8: REPLACE, stated as a rule. For any pair where EITHER side is a non-people kind, the declared reason is the ONLY hostility source. species_relations keeps people-people pairs only; a load-time check refuses an entry naming a non-people kind; and the existing monster entries are removed in the same change, each listed in the ticket with its current effect.
> Also name the present-day 13-sites-vs-legality disagreement in the owner batch as a known current inconsistency.
> NEXT: have implementer-2 apply T1-T3 and F5 to the drafts, docs only. Then send me ONE owner batch: Q1-Q8 with the options as plan.md words them, the recommended option first, rpg-designer's view per question, the T2 coupling line, and the current-inconsistency line. I'll put it to the owner as multiple-choice questions. Your call on whether T1 rides why-it-fights' own PR or an earlier docs PR. I'd keep it in why-it-fights' PR, since it's docs on the same divergence entry.

rpg-planner-ubuntu: T1 rides why-it-fights' own PR, as lead-planner recommends.

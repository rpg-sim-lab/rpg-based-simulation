---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: report
ticket_id: TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH
phase: open
date: 2026-12-25
tags: []
---

# Design-fit review: TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH

Plan reviewed: commit 7256601204, Partner part in detail. Source was read at that commit. Nothing was run.

```
DESIGN-FIT TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH
Identity: target entity id (one dict, one use)
Lifecycle: created with an offer; ends at its tick; cooperation phase clears it (death writer unclear, see 2)
Consumers: 0 found in the milestone epic scope; outside it: marriage/loan/team-up offers, unchanged no; recruitment fatigue window, unchanged no
Coupling: the name `asked_for_help`, and a key with no kind of ask
Accepted coupling: none
Seams: not listed in plan.md
Principles: P6 broken (name, key); P7 met (numbers in data); P3, P5 met; P2, P8 met by commit 2
Verdict: none. NOT REVIEWABLE: no seam list. Planner: add each added function or seam called from outside its module, with its signature, and rerun.
Reason: the key and lifecycle are stated, but a triggered plan must also list its seams ("None" is valid if stated).
```

The missing list is a formal gap. The findings below are complete, so one plan edit and a short rerun should settle it. Seams likely to belong in the list:
- the new `StrategicUpdate` fields
- the candidate filter, if it goes in the provider (finding A)
- the inspector field
- the settings reader

## Required plan changes

**A. Filter asked bodies before the five-candidate cap.** `PartnerCandidateProvider.get_candidates` sorts, then returns `candidates[:max_candidates]`, and the phase passes 5. The plan skips asked bodies later, in `_best_partner_report`. Once the top five have been asked, a sixth body in range is never considered, which breaks "ask somebody new".
- Put the filter in the provider, before the cap.
- TCK-20261223-A-RECRUITMENT-OFFER-PASSES-ONLY-BETWEEN-BODIES-THAT-UNDERSTAND-EACH-OTHER (scope item 6) needs its filter at the same place.
- Add a test with six bodies in range.

**B. Give the record a neutral name and key.** See 1.

**C. Name the component.** "On the entity" is not a home. Checkpoints accept a new field only if it is the last field of its class and has a `FIELD_RULES` row. The plan mentions neither.

**D. Resolve "only writer" against "cleared at death".** See 2.

## 1. Is a new field the right home?

Yes, a new field is needed. No existing record fits:

| candidate | why not |
|---|---|
| `lifecycle.reproduction_cooldowns` | Same shape, but it means the birth interval: `_past_interval` takes the maximum over all entries, so an asked entry would block births |
| `identity.cooldowns` | Skill id to ready tick; no pruning in its patch. It is absent from the identity canonical dict, so today's `cooperation_offer_retry` steers behaviour without being in that dict. A good reason to retire it |
| `cognition.subjective.time.cooldowns` (`CooldownEntry`: target id, ready tick) | The closest general one, and the investigation does not mention it. No src code writes it. `TemporalPressureService` turns each entry into a stored urgency (0.0, then 0.5 when ready), so using it brings side effects |
| `social.last_offer_tick`, `social.rejection_count` | Also not mentioned. Both sit on the body that was asked; the tick is one per body, not per pair |
| The offer or contract itself | Expired offers are removed. Keeping them for a day would lower the asker's availability as a partner (any contract costs 0.3) |
| `SocialBond.last_interaction_tick` | The plan's reason holds: its meaning is wider than "asked" |

**One general cooldown, or one dict per use?** Neither a new framework nor a help-only dict. Recommended:
- `StrategicComponent.ask_again_at: Dict[str, int]`, with key `"<ContractKind value>:<target id>"`.
- Write only `RECRUITMENT` now.

This adds no machinery for an absent user: `ContractKind` exists and the offer already carries it. A later marriage or loan ask adds a key, not a checkpoint migration. It follows the P6 precedent, where `AreaSearch` was re-keyed with its intent kind. Do not merge births or skills into it.

**Why the strategic component:** the offer is there. Written in the same `StrategicUpdate`, the offer and its memory cannot be separated if a later phase drops that update (the blacksmith case the investigation noticed).

The fatigue ticket (TCK-20261109-RECRUITMENT-FATIGUE-HAS-NO-RECENT-WINDOW) wants a per-offerer window on the asked body. That is a different owner and meaning, so do not stretch this field to cover it. Name it in the plan as a non-user.

## 2. Owner, update, bound, expiry, death, visibility

- **Writer:** `CooperationIntentBridge.map_decision`, in the branch that creates the offer. One writer is right.
- **Typed update:** add and remove fields on `StrategicUpdate`, included in its `merge` and `is_noop`, applied in the strategic patch. The local `merge_dict` there takes records with an `.id`, so an id-to-tick map needs its own small merge, as `reproduction_cooldowns` has.
- **Expiry:** the phase skips a body with no need, group or pending offer, so "dropped past their tick" is not true every tick. Use the births pattern: readers compare ticks, and the writer prunes on its next write. State that.
- **Death:** the phase skips dead bodies, so it cannot clear them; clearing would need a second writer in lifecycle. The death path does not clear `reproduction_cooldowns` either. Recommend dropping "cleared at death" from the plan and test plan: a dead body's entries are inert. An entry about a dead target simply expires.
- **Bound:** dropping the oldest entry lets that person be asked again early, which breaks the one-day ruling. With offers living about 10 ticks and a 2400-tick day, one body could make 240 or more asks a day. Set the cap well above the measured maximum, treat it as a safety limit, and make a drop visible (`GiveUpDropCounts` is the precedent).
- **Data:** hold the wait in days and multiply by `TICKS_PER_DAY`. Remove `COOPERATION_OFFER_COOLDOWN_TICKS` with its rows in `tuning_literal_allowlist.yaml` and `tuning_literal_baseline.yaml`.
- **Hashes and views:** add it to `strategic_canonical_dict` and the replay fingerprint, both only while non-empty, and to the state presenter and inspector.
- **Checkpoint:** last field of `StrategicComponent`, with a `FIELD_RULES` row that fills `{}`. An old `cooperation_offer_retry` entry becomes unread and harmless.

## 3. Old partner blockers in checkpoints

**Recommendation: leave them. No drop on load.**
- The restore step only fills missing fields. Its stated contract is that a checkpoint carrying every field is not touched. A drop would add a new kind of restore step for one retired record.
- After commit 2 they produce no goal.
- I found no tracked checkpoint file (searched by extension only).

Remaining cost on a restored body: they still count as open in the inspector, and two fast paths in `intelligence.py` stay skipped. Say so in the PR. If a long-lived saved world ever matters, remove them through `blockers_remove` in the strategic pass, not at load.

## 4. Fit with the help plan (commit 9ee007ecf5)

The two records do not duplicate each other:

| record | on | answers | lives |
|---|---|---|---|
| ask memory | asker | whom did I ask lately | 1 day |
| RECRUITMENT agreement | asker | what is agreed and live | 100 ticks |
| `agreed_tasks` | helper | what was I told to do | until the agreement's end |

Points to align:
1. **Order of the place rule.** The help plan makes no offer without a place, inside `map_decision`. If the choice has already been made, the body picks REQUEST_HELP every tick and offers nothing. Decide the place before choosing a partner, and write the ask memory only when an offer is really created.
2. **One filter, two reasons.** The day memory already stops a repeat in the same direction. The help plan's live-record check is still needed for the reverse direction. Put both in one candidate filter.
3. **Gap in both plans: one need can recruit everyone nearby.** Only an OFFERED record counts as a live own offer; an accepted one does not. Today the asker tends to re-ask the same helper. After both changes it moves on to a new body after each acceptance, and each helper then walks to the task. Ruling needed: does a live agreement for this need stop further asking? This is the planner's or designer's call and should be settled before either PR.
4. **Stale text in the help plan.** Its lifecycle table keeps the retry cooldown that this plan removes. It also names `StrategicState`; the class is `StrategicComponent`.
5. Both plans append to the same class. Whichever lands second appends after the first.

## 5. Two species kinds

Nothing in the new record is person-only: it uses entity ids, and the phase runs for every active, living body. Test it with an animal asker as well as a person. Which pairs may ask each other is the SOC-06 ticket's question, not this one's.

Existing behaviour, not caused here: a body trusted above 0.7 is a candidate at any distance, so "on meeting somebody" is not strictly true.

## Commits 2 and 3, Need, Material

- **Commit 2 (no town-centre walk):** fits P2 and P8. Taking the first blocker that has a place is right.
- **Commit 3 (readiness):** correct, but `src/views/readiness.py` has no caller in src, only a unit test. The "x2" moves no live score, so correct the plan and PR text.
- **Need:** direction fits. The 0.15 belongs in data (P7). Waiting for the count is right.
- **Material:** direction fits, reusing give-up records instead of a new one. `GiveUpRecord` is anchored to a tile that could not be reached and is written by movement. A failed harvest is a different cause, so plan that as its own step.

## What was verified

**In source:**
- the fallthrough to DEFER, the per-tick blocker id, and the 15-tick cooldown's writer and reader
- the cap of 5 and the trust rule
- every row of the table in 1 except the bond's writers
- the strategic patch, death path, `FIELD_RULES` and schema check
- the town-centre fallback, and that the readiness view has no src caller

**Taken from the plans or investigations:**
- no writer for `near_death`, and the bond's writers
- the `TOWN_RETURN` formula and the blacksmith overwrite
- the 10-tick offer life (a source comment agrees)
- the work-queue tier effect
- everything about the help plan's behaviour
- all rulings

## Rerun (plan version 3, commit 4aef95ba2c, diffed against 7256601204)

```
DESIGN-FIT TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH
Identity: ask_again_at: "<ContractKind>:<target id>"; ContractTask: (objective kind, objective target)
Lifecycle: ask entry: written with the offer, ends at its tick, dropped by its only writer; task: lives and ends with its contract
Consumers: 0 found in the milestone epic scope; outside it: marriage/loan/team-up asks, unchanged yes; help plan's agreement, unchanged no (it adds `place`)
Coupling: none
Accepted coupling: none
Seams: none tied to one use
Principles: P2, P3, P5, P6, P7, P8 met
Verdict: FIT
Reason: both records have neutral names and keys, one writer and a stated end, and the seam list is present.
```

**Earlier points**
- A (filter before the cap of five), B (neutral name and key), C (component and `FIELD_RULES` row) and D (one writer, no death cleanup) are met.
- Bound, data, hashes, old blockers, readiness, failed harvest and "one need recruits everyone" are met or settled by ruling.

**Required changes (two lines of plan text, no new review)**
1. **Compare tasks by key, not by record equality.** The plan says "same task = equal (kind, target)" and that the help plan later appends `place`, "never part of the key". A dataclass `==` compares every field, so adding `place` would silently change what counts as the same task. State that the comparison uses an explicit key (kind, target), or that any later field is declared `field(compare=False)`.
2. **Omit `task` from the canonical dict while it is None.** `strategic_canonical_dict` writes contracts with `asdict`, so the new field would add `"task": None` to every contract and move the hash of states that hold contracts without a task. The plan states "only while non-empty" for `ask_again_at`, but not for `task`. Do the same in the replay fingerprint.

**Judgement on `ContractTask`**
- A typed record is right; `terms` is a free-form dict. It belongs on the contract, because it says what was agreed, and it ends with the contract.
- The objective targets I read are ids or fixed names, not live positions. A moving quarry therefore keeps the same key, and asking does not restart as it moves.
- `ask_again_at` and `task` do not overlap: one says whom not to ask today, the other whether this task already has its helper.

**Notes (no change required)**
- **Shared ids:** the generic goal branch defaults to `REACH_LOCATION` with a bare id as target. Node 12 and building 12 can then give the same key. The effect is mild: one missed ask while the agreement lives (100 ticks). Say so in the docstring.
- **Same task taken up again:** if a body finishes a task and restarts the same one while the agreement is live, it still counts as covered. This fits the ruling's intent.
- **No task:** `HelpNeedEvaluator` can report a need when the objective record itself is not found. Say what happens then. "No task, no offer" matches the help plan's place rule. Contracts from an old checkpoint also have no task, so they should match nothing.
- **Fights:** a new opponent is a new task, so a long fight against several can gather one helper per opponent. That follows from "per task"; watch it in the count.
- **Filter:** the coming "perceives or can hear the asker" check fits the same place. `get_candidates` keeps its signature, so its ask-memory check is fixed to RECRUITMENT. That is fine while cooperation is its only src caller.
- **Seam list:** `AskDropCounts` also needs `reset()`, as `GiveUpDropCounts` has, or counts carry over between runs. Name the module for `ask_key` and `ask_settings`; the `src/content/*_settings.py` files are the pattern for the latter.
- **Test to add:** two contracts whose tasks differ only in a non-key field count as the same task, once such a field exists.

**Verified in source (at 4aef95ba2c):** the `ContractState` fields, `create_recruitment_contract`, the contract lines in the canonical dict and fingerprint, where objective targets are set in the scorers and the strategic pass, and the src callers of the changed functions. **Taken from the plan or the message:** all rulings, the help plan's later `place`, and the settlement with rpg-implementer-ubuntu. Adventure-route and detour targets were not traced to their origin. Nothing was run.

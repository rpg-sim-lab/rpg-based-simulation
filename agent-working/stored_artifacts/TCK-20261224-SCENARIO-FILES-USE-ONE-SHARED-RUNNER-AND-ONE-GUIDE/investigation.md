---
status: active
layer: testing
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261224-SCENARIO-FILES-USE-ONE-SHARED-RUNNER-AND-ONE-GUIDE
date: 2026-12-24
tags: [testing]
---

# One pattern for the small scripted runs (mechanic scenarios): design

testing-planner, 2026-12-24, for owner decision #1093 8030177117. Agreed with rpg-planner. The owner answered "yes" in the testing-planner window on 2026-12-24; read as yes to both questions at the end. Facts were read on main fc6d30bc4; nothing was run.

## The problem
44 of 54 scenario files start the engine themselves, although a shared runner has existed since September. Two causes:
- **The runner lacks one setting.** By default the engine's load control reads how busy the machine is, so a slow test machine can change a result. 22 files turn this off by hand, among them all 5 self-built files added since 13 December. The runner cannot do it.
- **Many files are older.** 18 of the 44 were written before the runner, and 22 more before it could record each tick or stop early.

Copying has a cost: 19 files carry the same world-loading function, although a shared one exists.

## The proposal
**1. Complete the existing runner.** Four changes, no second framework:
- **Steady by default:** results do not depend on the machine's speed. A test can still choose another load control or executor.
- **Rule switched off:** the control run may differ by a missing condition (possible today) or by one rule switched off (new).
- **Setup check:** the two-run form requires a check of the staged scene before the first tick. The shared part must hold in both runs; the condition under test must be present in the main run and absent in the control. If the control switches a rule off instead, the whole check is the same in both.
- **Several kinds or seeds:** these use pytest's normal parameters. The runner needs nothing new.

**2. A one-page guide** next to the scenario files. It is the only home of these rules; the test taxonomy points to it.
1. Real engine and the game's default feature flags. Another flag needs a reason in the file.
2. Stage before the first tick only. Nothing is forced during the run.
3. Check in both runs that the scene is really there, and that the control lacks only the condition under test.
4. Check what the rule promises, for example that the strike lands. If the next step belongs to another rule, name that rule and stop.
5. A control with exactly one difference is required for a behaviour PR. For a rule that forbids something, the control shows the forbidden thing happening.
6. A rule for every kind is run with at least two kinds, normally a human and a wolf, plus an orc where hostility matters. The two must differ in the property the rule reads. Two kinds of people do not count. A rule about one property needs a body with it and one without.
7. "Nothing happened" counts only if the same file shows that the scene can produce it.
8. One seed, unless chance decides the result. Then three fixed seeds, and each must pass.
9. If the wait is long, stage closer to the result. Do not raise the tick limit until it passes.

**3. A check that stops new copies.** A new scenario file that starts its own engine fails CI unless it is listed with a reason. Today's files are listed as known, and that list may only get shorter. The check covers the scenario folder only. It cannot judge whether a scenario proves its rule; that stays with the reviewer.

**4. One worked example:** a hungry orc eats when there is food in reach, and does not when the food is gone. This comes from the open ticket below.

## What we leave out
- **No hook to change the state during a run.** It would break rule 2. The up to four files that rely on one stay as they are.
- **No bulk conversion.** Old files move when they are next edited. By reading, about 40 of the 44 could then use the runner; none has been converted yet.
- **No change to the game, the arena or the full-world runs.**

## What it replaces
- The ticket "each behaviour claim gets a scenario first" (TCK-20261213) is closed into this work: its guide section, example and list of gaps are all here.
- The older scenario proposal is marked historical, with a note of what was built.

## Work and risk
- One PR with tests and docs only, by testing-implementer after its two open PRs. The lead can merge it.
- **Main risk:** the new default could change a test that already uses the runner. Few do: one real scenario, one inheritance test, and the runner's own tests and examples. All are rerun in the PR.
- **Open branches:** the check could turn a waiting PR red. rpg-planner hears the day before the merge offer, so that each open branch adds its own row or uses the runner.
- **Undo:** revert the PR. No scenario file is converted in it.

## For the owner
1. Do the nine rules match what you want a small run to prove?
2. Do old files move only when next edited? The alternative is to convert them all now: more work, and no new test coverage. testing-planner and rpg-planner both recommend waiting.

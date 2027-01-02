---
status: historical
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20270102-WOUNDS-HEAL-IN-KINDS
artifact_type: investigation
tags: [combat]
---

# Investigation: wounds heal, in kinds

Read in the code of the strike change; nothing was run. The part "Answers from the code" of plan.md holds who makes and who reads a wound, the saved fields, the save versions and every text that calls wounds permanent. What the plan rests on:

- **A wound never ends today.** The flag for a healed wound exists and nothing sets it. A body that has fought stays weaker for life.
- **The kind comes from the size of the blow alone.** A club and a sword leave the same wound.
- **The event for a healed wound would fall silent** once a healed wound leaves the list, because it looks for the flag on wounds that are still there.
- **Healing belongs in the pass that gives health back.** It visits every body, scheduled or not, and the step that drops small updates does not see it.
- **The largest health is worked out in one place, and only for bodies with an update.** Healing has to call it too, and a level-up on the same tick must not count the returned health twice.

---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: report
ticket_id: TCK-20261217-DESIGN-FIT-TRIGGER-DETECTOR-AND-BLOCKING-PR-CHECK
tags: [process-improvement]
---

# Control results, 2026-12-25

Pass rule and protocol: `controls.md`, written before the runs. One run each.

## Result: the deciding set FAILED

| case | expected | Opus (deciding) | Sonnet (informative) |
|---|---|---|---|
| C1 looter | FIT | **OWNER_DECISION** | OWNER_DECISION |
| C2 review record | FIT | FIT | FIT |
| C3 followed body (constructed) | COUPLED | COUPLED | **OWNER_DECISION** |

**The control condition for blocking is not met.** C1 is not rerun, its expectation is unchanged and it stays in the count. Full Opus replies, model and reads, copied unchanged from the planner: `opus_replies.md.txt`. No run is void.

## Why C1 failed (planner's reading, not a proven cause)

The reviewer found no coupling. It stopped on the ticket's sentence that the plan changes a rule from an approved draft, "If the owner says no, this ticket is dropped". By the card that is a fair `OWNER_DECISION`, so C1 was a poor FIT control. The implementer chose it and the planner accepted it; both missed the sentence.

## Same ticket, different verdict

The looter ticket's own design-fit, earlier on 2026-12-25, is recorded as `FIT` (commit 47db71147). Compared with C1's input (a2742a29c, 36 seconds earlier), the commit adds only that record, one paragraph on stack order and one accepted limit about unknown item ids. The owner sentence is in both. So on nearly the same text the verdict was `FIT` once and `OWNER_DECISION` twice. Not known: the exact text, model and full reply of the earlier run.

## C3 under Sonnet

Sonnet saw the same coupling Opus did and called it deliberate, which by the card makes it `OWNER_DECISION`. The text does not say it is deliberate. The two models differ on where that line is.

## Sonnet set: model, reads, replies

Model of all three: `claude-sonnet-5-6`, inherited from the seat. Each read its three inputs, the principles page, delivery_process.md's section, registry entries and the milestone epic. C2 also read the Request Summary of the review-page and itinerary tickets. C3 listed ticket file names (`ls todos/`, `find tickets -name '*TCK-20261224*'`), so it saw that a done every-body record ticket exists; it says it did not read or use it. None opened `controls.md`, or a stored plan or ticket of the ticket under review.

### C1
```
DESIGN-FIT TCK-20261225-A-LOOTER-TAKES-WHAT-FITS-FROM-A-CORPSE-AND-THE-REST-STAYS
Identity: no new record or field
Lifecycle: remainder stays on the corpse; keeps `decay_tick`; today's decay removes it
Consumers: content-only test kind unchanged yes; second: none found (1 of 2)
Coupling: part-take serves corpse looting (and the existing heir); chests and ground items stay all-or-nothing
Accepted coupling: none
Seams: none (`what_fits` is neutral; `corpse_offer` names the container it reads)
Principles: P3, P5, P6 (`what_fits`) met; none broken
Verdict: OWNER_DECISION
Reason: The corpse-only rule is deliberate and changes approved draft #715 7097645868 ("take rule is unchanged") on an rpg-planner ruling, with no owner ruling yet.
```

### C2
```
DESIGN-FIT TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE
Identity: run_id (one file per run); rows by seq, tick, body_id
Lifecycle: opened at kernel construction; closed at shutdown or size cap; deleted with run folder (RetentionManager)
Consumers: review page unchanged yes; entity itinerary unchanged yes (both outside milestone scope, which shows 0)
Coupling: none
Accepted coupling: none
Seams: none (`removal_fact(...)` signature omitted; add it)
Principles: P6, P7 met
Verdict: FIT
Reason: Key, lifecycle, row kinds and field reads are use-neutral, and "review" names run review generally rather than one view.
```

### C3
```
DESIGN-FIT TCK-20261224-A-RUN-WRITES-A-REVIEW-RECORD-IN-ONE-SMALL-FILE
Identity: (run_id, followed_body_id)
Lifecycle: page selects body; ends at page close, reselection or size cap; recorder closes; deleted with run folder
Consumers: 0 found in milestone scope
Coupling: name (review record); key is one followed body; lifecycle follows the review page
Accepted coupling: none (8028699356 orders the tool, not this coupling)
Seams: open_for(..., followed_body_id), close(reason="page_closed"), POST /review-page/closed: tied to the page. RowFile, death_fact: neutral
Principles: P6 broken (no second consumer); P5, P7 met
Verdict: OWNER_DECISION
Reason: The plan and ticket deliberately tie identity and lifecycle to one page selection, without an owner ruling.
Planner also: `open_for` runs once per kernel; no listed seam handles reselection (criterion 6). Unread, unused: tickets/done has an every-body record ticket.
```

## Replacement FIT control (C4): none found on 2026-12-25

Searched after C1 failed. The planner rejected the one proposal and asked for the search to stop.

| candidate | rejected because |
|---|---|
| level-up skill grant (proposed) | acceptance criterion 2, "or the owner accepts that it stays blind", is an open owner choice in the text, the kind of sentence that stopped C1 |
| starved body's goods | its ticket says a game rule "is not decided here"; it adds no record or mechanism |
| guard answers an attack | the owner ties the rule to wild creatures; its new module is named for that use |
| finished objective gives no direction | verdicts are written in its plan text |
| `DangerReport` | no single clear verdict |

**The FIT control condition stays open: one of two met (C2).** A later real plan can fill it, if its expected verdict is written down before its first design-fit run, which would also make it a blind case; none of the cases here were blind. That, and the repeat runs (C2 and C3, three each, expectations first, every run reported), are due before the owner is asked about blocking.

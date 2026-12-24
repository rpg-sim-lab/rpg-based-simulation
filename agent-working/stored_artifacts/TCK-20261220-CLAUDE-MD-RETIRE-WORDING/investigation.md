---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261220-CLAUDE-MD-RETIRE-WORDING
artifact_type: investigation
date: 2026-12-24
tags: [process-improvement]
---

# Investigation

- Owner approval: #1093 8027069404, item 2. Read before editing; it covers both patches.
- Patch 1 sha256 c1667aad checked; `git apply` took it unchanged on origin/main a8825cbba.
- Writers of the old folder: four agent cards, `implement-ticket.js`, `simq-audit.js`. Skills name no artifact path.
- Lines that are more than a path change are left out (planner's order): the `implement-ticket.js` Finalize move step (step 5) and its `isRunBookkeeping` check.
- The two follow-ups the ticket puts before the writers switch are met: section 6 of `context_packet_contract.md` has the drafts paragraph (#1241); a draft is told from a closed record by its ticket's phase.

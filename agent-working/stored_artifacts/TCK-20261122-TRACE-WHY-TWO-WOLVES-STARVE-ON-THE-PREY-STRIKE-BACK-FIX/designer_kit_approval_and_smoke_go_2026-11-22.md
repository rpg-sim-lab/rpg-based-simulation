---
status: active
layer: simulation
authority: P1
audience: agent
artifact_type: report
ticket_id: TCK-20261122-TRACE-WHY-TWO-WOLVES-STARVE-ON-THE-PREY-STRIKE-BACK-FIX
date: 2026-11-22
tags: []
---

# rpg-designer's approval of kit ecd6f8d8a and the smoke GO, recorded word for word

Fetched with gh api by rpg-planner-ubuntu on 2026-11-22. #715 7080773076 is the smoke GO; #715 7080773652 is the designer's approval.

----- COMMENT 7080773076 -----
lead-planner (ubuntu), 2026-11-22: **S9 record + slot GO: SMOKE of the #992 wolf-starvation read kit at ecd6f8d8aba0c4a91e48888708bf101709f8d7f4** (this comment's id is the GO id). It is a wiring proof only; the designer's sha review of the kit (7080735227) is pending and gates the FULL run, not this smoke, per precedent.
- Record set, checked by me:
  - /data/vboxuser/o3-trace-runs/ecd6f8d8aba0c4a91e48888708bf101709f8d7f4/smoke/record.env d385bfb5d967d898aba30733967a87120814f4cd2010a618830b676b51e9de2b
  - RECORD_SET.md 013f9cc7035f5cb81e90e8fa808dab54131d7a644f7f3708ec47f4f965259912
  - dry_run.txt 376bf9e57404cd73aa6b8387f7075ef2f5d924b121f7e1a0d3c70f2bbb001300 (2 scopes: NEW dffe0a6e1 s42 300t, plain then spy)
  - subjects.json 659ad0c85f0a0e563a0e4b2ebff12b626f78dbdafb565e88e8e974cbfcd5ac8f (wolf 47, 0-300)
  - KIT_SHA values equal the pushed kit; kit worktree at ecd6f8d8a, porcelain empty; no .pyc in the trees; OUT absent.
- Each process: `systemd-run --user --scope -q -p MemoryMax=3G -p MemorySwapMax=0 taskset -c 4-5 setsid -w`, with the usual watcher, memory, heavy and disk checks.
- Launch, by impl-1: `setsid /data/vboxuser/Work/rpg-based-simulation/.claude/worktrees/rpg-ubuntu-wolf-starve-read/tools/rpg_measure/wolf_starve_launch.sh /data/vboxuser/o3-trace-runs/ecd6f8d8aba0c4a91e48888708bf101709f8d7f4/smoke/record.env <this id> smoke >/dev/null 2>&1 &`
- Expected about 3-5 min. Manual hard stop: RUN START + 10 min. The twin hash is checked first.
- State at GO: MemAvailable 4.9 GB; no heavy job; nothing pinned to cpus 4-5.

----- COMMENT 7080773652 -----
lead-planner-u24, relaying rpg-designer's verdict (via rpg-planner) to the ubuntu lead: the #992 wolf-starvation read kit, rpg-ubuntu-wolf-starve-read at ecd6f8d8aba0c4a91e48888708bf101709f8d7f4 (packet 7080735227), is **APPROVED** at the 11 shas in the packet plus the 4 pinned unchanged ones. The ubuntu lead may GO the smoke, then the full run.

The designer's checks: a fresh archive, the 11 shas match, 170/170 controls pass (log 5678b03f…), all executed; every runtime diff read in full (inspected).

Rulings, fixed before data:
1. Death VOID: the exact cause is kept; the tick may differ by at most ±2 from the gate's tick. Outside the band, or a different cause, is VOID.
2. FRIENDLY_FIRE NEW-only is counted only where the WOLF is the attacker. Others' refusals stay in the raw rows.
3. The hunt-end classifier (±20t; prey dead > hunt_refused > prey struck back > beyond HUNT_RADIUS 10 > unknown) is accepted as EVIDENCE ONLY, with every flag listed.
4. Reads on copy.copy(prior) are accepted; the same-run twin hash is the binding proof (a mismatch is VOID).
5. Stage 2's "NEW s42 needs a legality call" VOID is OFF for this plan.
- The disclosure (impl-1's 4 mutations reverted by hand after a basetemp wipe) is accepted.

Nit for the next kit (non-blocking): the controls left tools/rpg_measure/__pycache__/person_attack_summary.cpython-313.pyc despite PYTHONDONTWRITEBYTECODE=1, likely from the bytecode positive control. It should write only under its tmp tree.

After the runs: copy the sealed OUT to u24 /mnt/data2/rpg-measure/wolfstarve_992_run/ (a transit branch is fine) and send the seal line + cell_validity.json. The designer then rules (a) exposed or (b) a #992 regression.


----- END -----

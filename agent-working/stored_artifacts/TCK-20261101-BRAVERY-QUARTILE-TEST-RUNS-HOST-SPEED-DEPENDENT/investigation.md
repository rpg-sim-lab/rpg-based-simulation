---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261101-BRAVERY-QUARTILE-TEST-RUNS-HOST-SPEED-DEPENDENT
phase: open
date: 2026-12-16
tags: []
artifact_type: investigation
---

# Investigation (written at close, 2026-12-16)

Cause as the ticket states it: the test built `Kernel(...)` with the default governor, so the per-phase budgets read live wall-clock signals. The helper `PinnedNormalGovernor` pins the mode and sets `zeroes_signals`, which the Kernel turns into `_signals_zeroed` (`signals_are_zeroed` in src/engine/kernel.py); the same pattern is used in other scenario tests.

Measured (kit q62, bravery_pin_v1.sh, head 201f03dd5, host 6 cores; outputs /mnt/data2/rpg-measure/bravery-pin/bravery_pin_v1):
- Ratio 1.6316486254964566 (bottom 0.1114670138888889, top 0.181875, 24 of 24 seeds qualify); digest of the per-seed counts eabe21223900fb884e4a63b67657dce55e0ea671a4e8a573011c28c6335d864b.
- The same digest idle, under six CPU burners (loadavg 7.3), and with PYTHONHASHSEED=7: no hash-seed ordering fix is needed.
- Unpinned main 9e5e06b1d, idle, gives the same digest and ratio. So the 1.48x (11-01) and 1.44x (12-15) CI reds were not a deterministic change; they came from a loaded runner. The kit has no unpinned run under load, so the 1.44x itself was not reproduced here.

Limits: the 1.63x is the value on this host and fixture at these seeds; the floor 1.5x is unchanged. The pin removes host-speed dependence for this test only; the wider sweep of kernel tests without the pin stays with testing-planner.

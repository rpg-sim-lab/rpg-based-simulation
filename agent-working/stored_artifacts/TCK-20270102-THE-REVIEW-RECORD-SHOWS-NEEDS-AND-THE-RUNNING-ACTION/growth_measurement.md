---
status: active
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20270102-THE-REVIEW-RECORD-SHOWS-NEEDS-AND-THE-RUNNING-ACTION
artifact_type: investigation
tags: []
---
# File growth: not measured yet

Writing `/mnt/data2/rpg-measure/planner-kits/` was refused (read-only), so the script is kept here for the planner to run from a checkout of the branch.

```python
import json, os, shutil, sys, uuid
from pathlib import Path

sys.path.insert(0, os.getcwd())
os.environ["OBS_REVIEW_RECORD"] = "1"

from src.observability.reporting.artifact_repository import RunArtifactRepository
from tools.test_architecture.rpg_gate_run import build_kernel

NEW = ("hunger", "sleep_debt", "action", "occupation", "readiness")


def size(row):
    return len(json.dumps(row, sort_keys=True, separators=(",", ":"))) + 1


def without(row, names):
    if row["type"] not in ("key", "tick"):
        return row
    bodies = {}
    for eid, fields in row["bodies"].items():
        kept = {k: v for k, v in fields.items() if k not in names}
        if kept or row["type"] == "key":
            bodies[eid] = kept
    return {**row, "bodies": bodies}


run_id = f"record_growth_{uuid.uuid4().hex[:8]}"
kernel = build_kernel("frontier_living_world", 42, run_id)
try:
    for _ in range(2000):
        kernel.tick_once()
finally:
    kernel.shutdown()
path = Path(RunArtifactRepository().resolve_path(run_id, "review_record"))
rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
full = sum(size(r) for r in rows)
old = sum(size(without(r, NEW)) for r in rows)
no_bar = sum(size(without(r, ("readiness",))) for r in rows)
print(f"file_bytes={path.stat().st_size} footer={rows[-1]['reason']} last_tick={rows[-1]['t']}")
print(f"rows_with={full} rows_without={old} growth={(full - old) / old:.3f} bar_share_of_file={(full - no_bar) / full:.3f}")
shutil.rmtree(path.parent, ignore_errors=True)
```

If `bar_share_of_file` is over 0.333, the bar's gain is to be written in coarse steps.

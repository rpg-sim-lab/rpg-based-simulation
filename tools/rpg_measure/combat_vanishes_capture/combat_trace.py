"""Combat records and the fighters' other scored records in the kept runs, before and after #1123.

TCK-20261214-COMBAT-VANISHES-FROM-SANDBOX-AND-FACTION-TENSION-WORLDS-AFTER-THE-DAY-NIGHT-CHANGE, step 1.
Stdlib only, no src import, no simulation. Reads kept quality_scores.jsonl and end_state.json; prints, writes nothing.
before = the 1213 stamp (f2c89cdaf), after = the 1214 stamp (5f3a0d0f1). k0 is the audit-mode rep 1.
"""

import collections
import json
from pathlib import Path

ROOT = Path("/mnt/data2/rpg-measure/simq-reanchor-kit")
RUNS = {"before": ROOT / "1213-002920", "after": ROOT / "1214-101356"}
KEYS = ("sandbox_world_seed42_1000t", "unit_faction_tension_seed42_1000t")
REST_WORDS = ("sleep", "collapse", "wake", "woke", "rest", "lodg", "body_died")
NOISY = ("SOCIAL",)


def jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def run_dir(run, key, k):
    if k == 0:
        return run / "pairs" / f"{key}__audit1"
    found = [p for p in run.glob(f"offsets_s*/{key}__k{k}") if p.is_dir()]
    if len(found) != 1:
        raise SystemExit(f"STOP: {run.name} {key} k{k}: {len(found)} dirs")
    return found[0]


def is_rest(record):
    return any(word in record["event_type"] for word in REST_WORDS)


def main():
    for key in KEYS:
        data = {(label, k): jsonl(run_dir(run, key, k) / "quality_scores.jsonl") for label, run in RUNS.items() for k in range(9)}
        print(f"######## {key}")

        print("== COMBAT records per run (tick entity type)")
        fighters = collections.defaultdict(set)
        for (label, k), recs in data.items():
            combat = [r for r in recs if r["pillar"] == "COMBAT"]
            fighters[k] |= {r["entity_id"] for r in combat if label == "before"}
            print(f"  {label:6} k{k} n={len(combat)}: " + "; ".join(f"{r['tick']} e{r['entity_id']} {r['event_type']}" for r in combat))

        print("== records per (pillar, event_type), summed over k0..k8: before after")
        totals = {label: collections.Counter() for label in RUNS}
        for (label, _), recs in data.items():
            totals[label].update((r["pillar"], r["event_type"]) for r in recs)
        for pair in sorted(set(totals["before"]) | set(totals["after"])):
            print(f"  {pair[0]:12} {pair[1]:40} {totals['before'][pair]:6} {totals['after'][pair]:6}")

        print("== rest and death records per run (type: tick/entity)")
        for (label, k), recs in data.items():
            by_type = collections.defaultdict(list)
            for r in recs:
                if is_rest(r):
                    by_type[r["event_type"]].append(f"{r['tick']}/e{r['entity_id']}")
            print(f"  {label:6} k{k}: " + ("; ".join(f"{t} n={len(v)} [{' '.join(v[:30])}]" for t, v in sorted(by_type.items())) or "none"))

        print("== the before-run fighters of the same k: their non-SOCIAL records from tick 500, both sides")
        for k in (0, 1, 2):
            for eid in sorted(fighters[k], key=str):
                for label in RUNS:
                    own = [r for r in data[(label, k)] if r["entity_id"] == eid and r["tick"] >= 500 and r["pillar"] not in NOISY]
                    print(f"  k{k} e{eid} {label:6} n={len(own)}: " + " ".join(f"{r['tick']}:{r['event_type']}" for r in own[:60]))

        print("== end_state: tick, entities")
        for label, run in RUNS.items():
            out = []
            for k in range(9):
                path = run_dir(run, key, k) / "end_state.json"
                if path.exists():
                    state = json.loads(path.read_text(encoding="utf-8"))
                    out.append(f"k{k}={state['tick']}/{state['entities']}")
            print(f"  {label:6} " + (" ".join(out) or "no end_state.json"))


if __name__ == "__main__":
    main()

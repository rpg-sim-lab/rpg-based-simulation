"""Re-pin grade_anchors.json from run 51050927715 (owner option B, #1093 7950957676). Reads JSON only; limits and metadata keys are not touched.

TCK-20261221-SIMQ-ANCHOR-TOLERANCES-COME-FROM-THE-MEASURED-RUN-SPREAD-NOT-ONE-RUN. Rule per (run key, pillar), over offsets 0..8:
  nine ok           -> mean of k1..k8, grade of the mean; if offset 0 fails that pin, offset 0's own value (basis pair)
  ok and no-data    -> listed at_the_line cell: the at_the_line rule; otherwise offset 0's status and value (basis pair)
  nine no-data      -> a committed at_the_line cell stays; otherwise the no-data anchor
Usage: python3 -I repin.py <rows dir> <fixture> <at_the_line_cells.json> <out fixture> <table.tsv>
"""
import json
import statistics
import sys
from pathlib import Path

rows_dir, fixture_path, cells_path, out_path, table_path = map(Path, sys.argv[1:6])
SHA = "a166462ad22eef6055537e8d76e5d28b415a48f4"


def grade_of(x):
    for letter, limit in (("S", 2.0), ("A", 0.5), ("B", 0.0), ("C", -0.5), ("D", -1.0)):
        if x > limit:
            return letter
    return "F"


def fails(k0, pin):
    """compare_pillar's ok/ok cell: band +-1, then max(0.05, 20%)."""
    order = "FDCBAS"
    return abs(order.index(k0["grade"]) - order.index(pin["grade"])) > 1 or abs(k0["norm"] - pin["score"]) > max(0.05, 0.20 * abs(pin["score"]))


rows = {}
for k in range(9):
    for line in (rows_dir / f"spread-A-k{k}" / "rows.jsonl").read_text().splitlines():
        r = json.loads(line)
        assert r["sha"] == SHA and r["exit"] == 0 and r["audit_mode"] and r["signals_zeroed"], (r["key"], k)
        rows[(r["key"], k)] = r
text = fixture_path.read_text(encoding="utf-8")
fixture = json.loads(text)
assert json.dumps(fixture, indent=2) + "\n" == text, "fixture does not round-trip"
listed = {tuple(c) for c in json.loads(cells_path.read_text())["cells"]}
table = []
for key, pillars in fixture.items():
    if key.startswith("_"):
        continue
    for pillar, old in list(pillars.items()):
        v = [rows[(key, k)]["pillars"][pillar] for k in range(9)]
        ok = [d.get("status", "ok") == "ok" for d in v]
        k0 = v[0]
        k0_pin = {"grade": k0["grade"], "score": k0["norm"]} if ok[0] else {"status": "no-data", "reason": "below_min_events", "min_events": k0["min_events"]}
        scores = [d["norm"] for d, good in zip(v[1:], ok[1:]) if good]
        if all(ok):
            mean = statistics.fmean(scores)
            pin, basis = {"grade": grade_of(mean), "score": mean}, "mean"
            if fails(k0, pin):
                pin, basis = k0_pin, "pair"
        elif any(ok) and (key, pillar) in listed:
            score = statistics.fmean(scores or [k0["norm"]])
            floors = {d["min_events"] for d, good in zip(v, ok) if not good}
            assert len(floors) == 1
            events = [d["events"] for d in v]
            pin, basis = {"status": "at_the_line", "grade": grade_of(score), "score": score, "min_events": floors.pop(),
                          "events_min": min(events), "events_max": max(events)}, "at_the_line"
            if ok[0] and fails(k0, pin):
                pin.update(grade=k0["grade"], score=k0["norm"])
        elif any(ok):
            pin, basis = k0_pin, "pair"
        elif old.get("status") == "at_the_line":
            pin, basis = old, "kept_at_the_line"
        else:
            pin, basis = k0_pin, "no_data"
        pillars[pillar] = pin
        sd = statistics.stdev(scores) if len(scores) == 8 else None
        table.append((key, pillar, basis, pin != old, json.dumps(old), json.dumps(pin), sum(ok), k0["norm"] if ok[0] else "",
                      statistics.fmean(scores) if scores else "", "" if sd is None else sd,
                      len({rows[(key, k)]["end_state_hash"] for k in range(1, 9)})))
out_path.write_text(json.dumps(fixture, indent=2) + "\n", encoding="utf-8")
table_path.write_text("run_key\tpillar\tbasis\tchanged\told\tnew\tn_ok\tk0\tmean\tsd\tend_states\n"
                      + "".join("\t".join(map(str, r)) + "\n" for r in table), encoding="utf-8")

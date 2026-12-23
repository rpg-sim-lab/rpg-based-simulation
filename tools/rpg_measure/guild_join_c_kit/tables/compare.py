import json, sys
from tools.test_architecture.simq_pillar_compare import parse_anchor, parse_report_pillar, compare_pillar

D = "/data/vboxuser/guild-join-c-kit/simq"

def rows(arm):
    d = json.load(open(f"{D}/{arm}/rows.json"))
    assert not d["failures"], d["failures"]
    return {(r["key"], r["pillar"]): r for r in d["rows"]}

def anchor(r):
    if r["status"] == "ok":
        return parse_anchor("a", {"status": "ok", "grade": r["grade"], "score": r["score"]})
    return parse_anchor("a", {"status": "no-data", "reason": "below_min_events", "min_events": r["min_events"]})

def live(r):
    return parse_report_pillar("l", {"status": r["status"], "grade": r["grade"], "normalized_score": r["score"], "event_count": r["events"], "min_events": r["min_events"]})

base, head = rows("base"), rows("head")
assert set(base) == set(head)
raw = sum(1 for k in base if base[k] != head[k])
failed = [(k, v.code) for k in sorted(base) if not (v := compare_pillar(f"{k[0]}/{k[1]}", anchor(base[k]), live(head[k]))).ok]
print(f"cells {len(base)} keys {len({k for k, _ in base})}; rows differing at all {raw}; compare_pillar failures {len(failed)}")
for k, code in failed:
    b, h = base[k], head[k]
    print(f"{k[0]} {k[1]} {code}: {b['grade']} {b['score']} ({b['events']}) -> {h['grade']} {h['score']} ({h['events']})")

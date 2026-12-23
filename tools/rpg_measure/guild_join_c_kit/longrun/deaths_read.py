"""Guild join C with the sweep fix (new) against the sweep fix alone (ref): deaths by starting role, 8 seeds, 3 worlds.

deaths_read.py REF_DIR REF_SHA NEW_DIR NEW_SHA WORLD_TREE > table.md  (repo .venv python, -B). The rules are the planner's, fixed before any result was opened.
Role = the role at the start, by body id from the world file; a later change of occupation is not seen. Starting bodies only; born bodies have their own line.
Combat death = cause COMBAT or DEFEAT: both are terminal combat outcomes (docs/mechanics/02_combat_laws.md); COMBAT alone is printed beside it.
"""
import collections as C
import glob
import json
import re
import statistics
import sys

import yaml

DIRS = {"ref": sys.argv[1:3], "new": sys.argv[3:5]}
TREE = sys.argv[5]
WORLDS = ("urban_political", "crowded_frontier", "frontier_living_world")
SEEDS = range(42, 50)
MAIN = ("worker", "blacksmith", "merchant")
SPECIES = ("human", "goblin", "orc")


def roles(world):
    doc = yaml.safe_load(open(f"{TREE}/data/worlds/{world}/resolved/world.resolved.yaml"))
    return [(e["role"], e["faction"]) for e in doc["entities"] for _ in range(e["count"])]


def load(arm):
    path, sha = DIRS[arm]
    out = {}
    for f in glob.glob(f"{path}/*records*/*.jsonl"):
        w, s, h = re.search(r"rpg-gate-(\w+?)-s(\d+)-([0-9a-f]{8})", f).groups()
        assert h == sha[:8], (f, sha)
        rows = [json.loads(line) for line in open(f)]
        docs = [json.load(open(p)) for p in glob.glob(f"{path}/*docs*/{w}__s{s}.json")]
        assert len(docs) == 1 and docs[0]["sha"].startswith(sha[:8]) and docs[0]["ticks"] == 7200 and docs[0]["status"] == "ok", f
        out[w, int(s)] = cell(w, rows, docs[0]["metrics"][0])
    assert set(out) == {(w, s) for w in WORLDS for s in SEEDS}, (arm, sorted(out))
    return out


def cell(world, rows, doc):
    spec = roles(world)
    body = {r["eid"]: r for r in rows if r["type"] == "body"}
    start = {e: b for e, b in body.items() if b["tick"] == 1}
    assert sorted(start) == list(range(1, len(spec) + 1)) and all(start[i + 1]["culture"] == c for i, (_, c) in enumerate(spec)), (world, "ids do not match the world file")
    deaths = [r for r in rows if r["type"] == "death"]
    assert len({d["eid"] for d in deaths}) == len(deaths) == sum(n for *_, n in doc["deaths"]), (world, "deaths differ from the metrics doc")

    def who(eid):
        role = spec[eid - 1][0] if eid in start else "born"
        return role, body[eid]["culture"], body[eid]["species"]

    c = dict(kills=[], all=C.Counter(), born=C.Counter(), pairs=C.Counter(), hash=doc["final_hash"], faults=C.Counter(),
             checks=dict(hard_law=len(doc["hard_law"]), **{k: doc[k] for k in ("person_ate_person", "person_looted_person_food", "removed")}),
             rows=[{k: v for k, v in r.items() if k != "run_id"} for r in rows if r["type"] != "header"])
    for d in deaths:
        c["all"][who(d["eid"])[:2] + (d["cause"],)] += 1
        if d["cause"] in ("COMBAT", "DEFEAT"):
            c["kills"].append((who(d["eid"]), who(d["killer"]["eid"]), d["cause"]))
            if body[d["eid"]]["species"] in SPECIES and body[d["killer"]["eid"]]["species"] in SPECIES:
                c["pairs"][body[d["killer"]["eid"]]["species"] + "/" + body[d["killer"]["eid"]]["culture"], body[d["eid"]]["species"] + "/" + body[d["eid"]]["culture"]] += 1
    for b in body.values():
        if b["tick"] > 1:
            c["born"][b["species"] + "/" + b["culture"]] += 1
    foot = next(r for r in rows if r["type"] == "footer")
    c["faults"].update({k: foot[k] for k in ("dropped", "errors", "unknown_deaths", "unknown_killers", "removed_alive", "write_failures")})
    return c


X = {a: load(a) for a in DIRS}


def test(label, count):
    """The three-part test on 8 paired differences; count(cell) -> int."""
    a, b = ([count(X[g][w_now, s]) for s in SEEDS] for g in ("ref", "new"))
    d = [y - x for x, y in zip(a, b)]
    mean, sd = statistics.mean(d), statistics.stdev(d)
    t = mean / (sd / 8 ** 0.5) if sd else (0.0 if mean == 0 else float("inf") * mean)
    up, share = sum(x > 0 for x in d), (sum(b) - sum(a)) / sum(a) * 100 if sum(a) else float("nan")
    clear = mean > 0 and (t >= 2.4 or up >= 7) and sum(b) >= 1.25 * sum(a)
    print(f"| {label} | {a} | {b} | {d} | {sum(a)} / {sum(b)} | {mean:+.2f} | {sd:.2f} | {t:+.2f} | {up} | {share:+.0f}% | {'CLEARLY UP' if clear else 'not clearly up' if mean > 0 else 'not up'} |")


def kills(roles_, side=None, causes=("COMBAT", "DEFEAT")):
    return lambda c: sum(v[0] in roles_ and (side is None or v[1] == side) and cause in causes for v, _, cause in c["kills"])


print(f"# Deaths by starting role: ref {DIRS['ref'][1][:9]} against new {DIRS['new'][1][:9]}\n\n3 worlds, seeds 42-49, 7,200 ticks. Lists are in seed order. Body ids match the world file in all 48 cells.")
for w_now in WORLDS:
    spec = roles(w_now)
    have = [r for r in MAIN if any(x == r for x, _ in spec)]
    print(f"\n## {w_now}\n\nMain-count roles in this world: " + ", ".join(f"{sum(x == r for x, _ in spec)} {r}" for r in have) + ".")
    same = sum(X["ref"][w_now, s]["rows"] == X["new"][w_now, s]["rows"] for s in SEEDS)
    print(f"Equal records: {same}/8; equal final hashes: {sum(X['ref'][w_now, s]['hash'] == X['new'][w_now, s]['hash'] for s in SEEDS)}/8.\n")
    print("| count | ref | new | difference | total | mean | sd | mean/(sd/sqrt 8) | seeds up | total change | result |\n|" + "---|" * 11)
    test("**MAIN: combat deaths, worker+blacksmith+merchant**", kills(MAIN))
    test("**SECOND: the same, town_council only**", kills(MAIN, "town_council"))
    test("main, cause COMBAT alone", kills(MAIN, causes=("COMBAT",)))
    test("second, cause COMBAT alone", kills(MAIN, "town_council", ("COMBAT",)))
    test("main plus born town and merchant people", lambda c: kills(MAIN)(c) + sum(v[0] == "born" and v[1] in ("town_council", "merchant_league") for v, _, _ in c["kills"]))
    for role, side in sorted(set(spec)):
        test(f"{role}, {side}", kills((role,), side))
    test("born later, all sides", kills(("born",)))
    test("births", lambda c: sum(c["born"].values()))
    test("all deaths, every cause", lambda c: sum(c["all"].values()))
    print("\nBirths by kind: " + "; ".join(f"{g}: {dict(sum((X[g][w_now, s]['born'] for s in SEEDS), C.Counter()))}" for g in X))
    print("\nKillers of the main-count bodies (role, side, species): " + "; ".join(
        f"{g}: " + ", ".join(f"{'/'.join(k)} {n}" for k, n in C.Counter(k for s in SEEDS for v, k, _ in X[g][w_now, s]["kills"] if v[0] in MAIN).most_common()) for g in X))
    p = {g: sum((X[g][w_now, s]["pairs"] for s in SEEDS), C.Counter()) for g in X}
    print("\nPeople-on-people killing pairs, ref / new: " + ", ".join(f"{a} > {b} {p['ref'][a, b]}/{p['new'][a, b]}" for a, b in sorted(set(p["ref"]) | set(p["new"]))))
    print("Pairs the ref has 0 of: " + (", ".join(f"{a} > {b} ({p['new'][a, b]})" for a, b in sorted(p["new"]) if not p["ref"][a, b]) or "none"))
    print("Checks, summed over 8 seeds: " + "; ".join(f"{g}: {dict(sum((C.Counter(X[g][w_now, s]['checks']) for s in SEEDS), C.Counter())) or 'all 0'}, faults {dict(+sum((X[g][w_now, s]['faults'] for s in SEEDS), C.Counter())) or 'none'}" for g in X))
print("\nNot measured: joins and guild visits (no such rows in these records), so two stop rules cannot be read here: a body that keeps choosing a join and never arrives, and visits falling to zero.")

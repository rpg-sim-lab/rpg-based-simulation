"""Item 8 stage 8d long run, base against head. Started from r3b-trace/read_nightly.py (new paths, ref2 dropped).

Run from the folder that holds both downloads: python3 -I -B town_council_longrun_read.py [download_dir] > table.md
The trio is the eids that are hero_guild at tick 1 in the base records; they are labelled "trio" in both arms.
A hero_guild body born later on base keeps that culture name (on head such births read town_council).
A first strike is the first attack row between two bodies in a cell, in either direction.
"""
import collections as C
import glob
import json
import re
import statistics
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
G = {"base": "ref-51284656186/*records*/*.jsonl", "head": "nightly/*records*/*.jsonl"}
DOCS = {"base": "ref-51284656186/*docs*/*__s*.json", "head": "nightly/*docs*/*__s*.json"}
SHA = {"base": "1e60394d", "head": "cd5fac2f"}
W = ("crowded_frontier", "frontier_living_world", "urban_political")
A = ("base", "head")

D, DOC = {}, {}
for g in A:
    for f in glob.glob(f"{ROOT}/{G[g]}"):
        m = re.search(r"rpg-gate-(\w+?)-s(\d+)-([0-9a-f]{8})-", f)
        assert m[3] == SHA[g], f
        D[g, m[1], int(m[2])] = [json.loads(line) for line in open(f)]
    for f in glob.glob(f"{ROOT}/{DOCS[g]}"):
        if f.endswith(".cost.json"):
            continue
        d = json.load(open(f))
        assert d["sha"].startswith(SHA[g]) and d["status"] == "ok" and d["ticks"] == 7200, f
        assert len(d["metrics"]) == 1, f
        DOC[g, d["world"], d["seed"]] = d["metrics"][0]
assert len(D) == 48 and len(DOC) == 48 and set(D) == set(DOC), (len(D), len(DOC))

TRIO = {(w, s): {r["eid"] for r in R if r["type"] == "body" and r["culture"] == "hero_guild" and r["tick"] == 1}
        for (g, w, s), R in D.items() if g == "base"}


def cell(key):
    g, w, s = key
    bodies, deaths, attacks = {}, [], []
    c = dict(births=C.Counter(), hs=C.Counter(), lines=C.Counter(), meals=C.Counter(), eat=C.Counter(), faults=C.Counter())
    for r in D[key]:
        t = r["type"]
        if t == "body":
            bodies[r["eid"]] = r
            if r["tick"] > 1:
                c["births"][r["species"]] += 1
        elif t == "death":
            deaths.append(r)
        elif t == "attack":
            attacks.append(r)
    person = {r["species"] for a in attacks for r in (a["attacker"], a["victim"]) if r["person"]}

    def name(eid):
        b = bodies[eid]
        return f"{b['species']}/{'trio' if eid in TRIO[w, s] else b['culture']}"

    for r in D[key]:
        t = r["type"]
        if t == "line" and r["direction"] == "up" and r["eid"] in bodies:
            if bodies[r["eid"]]["species"] in ("human", "goblin", "orc"):
                c["lines"][r["line"]] += 1
        elif t == "hunger":
            for e, v in r["hunger"].items():
                b = bodies.get(int(e))
                if b and b["species"] in ("human", "goblin", "orc"):
                    c["hs"]["n"] += 1
                    c["hs"]["pressing"] += v >= 57
                    c["hs"]["starving"] += v >= 95
        elif t == "meal" and bodies[r["eid"]]["species"] in ("human", "goblin", "orc"):
            c["meals"]["meals"] += 1
            for a in r["ate"]:
                c["eat"][a["way"]] += 1
        elif t == "footer":
            for x in ("dropped", "errors", "removed_alive", "unknown_deaths", "unknown_killers",
                      "unresolved_eat_targets", "unsourced_meals", "write_failures", "unexplained_refusals"):
                c["faults"][x] += r[x]
    dead = {d["eid"] for d in deaths}
    assert len(dead) == len(deaths), ("a body died twice", key)
    c["dk"] = C.Counter((d["species"], d["cause"]) for d in deaths)
    c["starved"] = [(s, d["eid"], name(d["eid"]), d["tick"]) for d in deaths if d["cause"] == "STARVATION"]
    c["pairs"] = C.Counter((name(d["killer"]["eid"]), name(d["eid"])) for d in deaths if d.get("killer"))
    species = {b["species"] for b in bodies.values()}
    alive = C.Counter(b["species"] for e, b in bodies.items() if e not in dead)
    c["gone"] = sorted(k for k in species if not alive[k])
    town = [e for e, b in bodies.items() if b["tick"] == 1 and b["species"] == "human" and b["culture"] != "bandit_company"]
    c["town"] = (sum(e not in dead for e in town), len(town))

    # cross-check the records against the run's own metrics doc
    m = DOC[key]
    assert sum(n for *_, n in m["deaths"]) == len(deaths), ("deaths", key, len(deaths))
    for sp, v in m["species"].items():
        assert v["alive_end"] == alive[sp], ("alive_end", key, sp, v["alive_end"], alive[sp])
    t = m["townspeople"]
    c["town_doc"] = (t["end"], t["start"])

    atk, first, seen = C.Counter(), C.Counter(), set()
    for a in sorted(attacks, key=lambda a: a["tick"]):
        x, y = a["attacker"]["eid"], a["victim"]["eid"]
        atk[name(x), name(y)] += 1
        if frozenset((x, y)) not in seen:
            seen.add(frozenset((x, y)))
            first[name(x), name(y)] += 1
    c["atk"], c["first"], c["person"] = atk, first, person
    trio = TRIO[w, s]

    def how(d):
        k = d.get("killer")
        by = name(k["eid"]) + f" eid {k['eid']}" if k else "no killer"
        return f"eid {d['eid']} tick {d['tick']} {d['cause']} by {by}"

    c["trio_n"] = len(trio)
    c["trio_dead"] = [d for d in deaths if d["eid"] in trio]
    c["trio_killer"] = C.Counter(bodies[d["killer"]["eid"]]["culture"] if d.get("killer") else d["cause"] for d in c["trio_dead"])
    orcs = [e for e, b in bodies.items() if b["species"] == "orc"]
    c["orc_dead"] = sorted((d for d in deaths if d["species"] == "orc"), key=lambda d: d["tick"])
    c["orc_alive"] = sorted(set(orcs) - dead)
    c["last_orc"] = how(c["orc_dead"][-1]) if c["orc_dead"] else "none died"
    c["orc_how"] = {d["eid"]: how(d) for d in c["orc_dead"]}
    ex = {}
    for a in sorted(attacks, key=lambda a: a["tick"]):
        x, y = a["attacker"]["eid"], a["victim"]["eid"]
        if (x in trio and y in orcs) or (x in orcs and y in trio):
            t, o = (x, y) if x in trio else (y, x)
            v = ex.setdefault((t, o), dict(t=0, o=0, first=a["tick"], last=a["tick"]))
            v["t" if x == t else "o"] += 1
            v["last"] = a["tick"]
    c["exchanges"] = ex
    return c


X = {k: cell(k) for k in D}
SEEDS = list(range(42, 50))


def total(g, w, field):
    out = C.Counter()
    for s in SEEDS:
        out.update(X[g, w, s][field])
    return out


def table(head, rows):
    print("| " + " | ".join(head) + " |")
    print("|" + "---|" * len(head))
    for r in rows:
        print("| " + " | ".join(str(v) for v in r) + " |")
    print()


def pair(a):
    return f"{a[0]} > {a[1]}"


print("# 8d long run: head cd5fac2f3 (run 51291042786) against base 1e60394da (run 51284656186)")
print("\n3 worlds, seeds 42-49, 7,200 ticks. Cells are base / head. Shas confirmed from record file names and docs `sha`.")
print("Every cell's death count and alive-at-end per species match its metrics doc.\n")

def human(g, se):
    return sum(n for (sp, _), n in X[g, W[0], se]["dk"].items() if sp == "human")


diff = [human("head", se) - human("base", se) for se in SEEDS]
print("## Summary\n")
print(f"Human deaths, {W[0]}: not clearly up. The per-seed differences average {statistics.mean(diff):+.1f} with a spread of "
      f"about {statistics.stdev(diff):.1f} over 8 seeds (by seed 42-49: {', '.join(f'{d:+d}' for d in diff)}).\n")

persons = ("human/", "goblin/", "orc/")
new_pairs = [(w, k, total("head", w, "pairs")[k]) for w in W for k in sorted(total("head", w, "pairs"))
             if not total("base", w, "pairs")[k] and all(n.startswith(persons) for n in k)]
assert [(w, k) for w, k, _ in new_pairs] == [(W[0], ("orc/orc_clan", "human/trio"))], new_pairs
print(f"**NEW people-on-people pair, the only one: orc/orc_clan > human/trio** ({W[0]}, base 0 kills, head {new_pairs[0][2]}).\n")
print("Where orcs first strike heroes (in or beside the town, or far from it): not measured. "
      "The records hold no positions for attacks or bodies.\n")

print("## Alarms and hard checks\n")
s = json.load(open(f"{ROOT}/nightly/nightly-batch-other/summary.json"))
md = open(f"{ROOT}/nightly/nightly-batch-other/report.md").read()
print(f"Head run's own judge against the base run (summary.json and report.md): alarm={s['alarm']}, compared={s['compared']}; "
      f"report has an Alarms section: {'Alarms' in md}, a Not measured section: {'Not measured' in md}. The docs files hold no alarm field, only the checks below.\n")
table(["check, all 24 cells", "base", "head"], [
    [k] + [sum(len(DOC[g, w, se][k]) if k == "hard_law" else DOC[g, w, se][k] for w in W for se in SEEDS) for g in A]
    for k in ("hard_law", "person_ate_person", "person_looted_person_food", "removed")])
eq = [(w, se) for w in W for se in SEEDS if DOC["base", w, se]["final_hash"] == DOC["head", w, se]["final_hash"]]
print(f"Equal final hashes: {len(eq)} of 24.\n")
print("Records equal apart from run_id and header, cells per world: " + ", ".join(
    f"{w} {sum([r for r in D['base', w, se] if r['type'] != 'header'] == [r for r in D['head', w, se] if r['type'] != 'header'] for se in SEEDS)}/8"
    for w in W) + ".\n")

print("## testing-planner's reference facts, reproduced from base records\n")
table(["fact", "reader, base"], [
    ["goblin gone, frontier_living_world", f"{sum('goblin' in X['base', W[1], se]['gone'] for se in SEEDS)} of 8 (expected 4)"],
    ["goblin gone, crowded_frontier", f"{sum('goblin' in X['base', W[0], se]['gone'] for se in SEEDS)} of 8 (expected 3)"],
    ["small_plant_eater gone, frontier_living_world", f"{sum('small_plant_eater' in X['base', W[1], se]['gone'] for se in SEEDS)} of 8 (expected 8)"],
    ["human deaths per seed, crowded_frontier", f"{sum(n for (sp, _), n in total('base', W[0], 'dk').items() if sp == 'human') / 8:.3f} (expected 17.8)"],
    ["seeds below half, crowded_frontier", f"{sum(X['base', W[0], se]['town_doc'][0] * 2 < X['base', W[0], se]['town_doc'][1] for se in SEEDS)} of 8 (expected 6)"]])

for w in W:
    print(f"## {w}\n")
    d = {g: total(g, w, "dk") for g in A}
    print("### Deaths by kind and cause\n")
    table(["kind", "cause", "base", "head"], [[sp, c, d["base"][sp, c], d["head"][sp, c]] for sp, c in sorted(set(d["base"]) | set(d["head"]))]
          + [["all", "all", sum(d["base"].values()), sum(d["head"].values())]])
    print("### Per seed\n")

    def hd(g, se):
        return sum(n for (sp, _), n in X[g, w, se]["dk"].items() if sp == "human")

    table(["seed", "human deaths", "all deaths", "townspeople left (of start)", "below half", "starved", "births", "kinds gone base", "kinds gone head"], [
        [se, f"{hd('base', se)} / {hd('head', se)}",
         " / ".join(str(sum(X[g, w, se]["dk"].values())) for g in A),
         " / ".join("%d of %d" % X[g, w, se]["town_doc"] for g in A),
         " / ".join("yes" if X[g, w, se]["town_doc"][0] * 2 < X[g, w, se]["town_doc"][1] else "no" for g in A),
         " / ".join(str(len(X[g, w, se]["starved"])) for g in A),
         " / ".join(str(sum(X[g, w, se]["births"].values())) for g in A),
         ", ".join(X["base", w, se]["gone"]) or "none", ", ".join(X["head", w, se]["gone"]) or "none"] for se in SEEDS]
        + [["mean/total", f"{sum(hd('base', se) for se in SEEDS) / 8:.1f} / {sum(hd('head', se) for se in SEEDS) / 8:.1f}",
            " / ".join(str(sum(d[g].values())) for g in A), "",
            " / ".join(str(sum(X[g, w, se]["town_doc"][0] * 2 < X[g, w, se]["town_doc"][1] for se in SEEDS)) for g in A),
            " / ".join(str(sum(len(X[g, w, se]["starved"]) for se in SEEDS)) for g in A),
            " / ".join(str(sum(total(g, w, "births").values())) for g in A), "", ""]])
    print("Starved (seed, eid, kind, tick): " + "; ".join(f"{g}: {[v for se in SEEDS for v in X[g, w, se]['starved']]}" for g in A) + "\n")
    print("Births by kind: " + "; ".join(f"{g}: {dict(total(g, w, 'births'))}" for g in A) + "\n")
    print("### Hunger (human, goblin, orc)\n")
    h = {g: total(g, w, "hs") for g in A}
    table(["measure", "base", "head"], [
        ["samples"] + [h[g]["n"] for g in A],
        ["pressing (>=57)"] + [f"{100 * h[g]['pressing'] / h[g]['n']:.2f}%" for g in A],
        ["starving (>=95)"] + [f"{100 * h[g]['starving'] / h[g]['n']:.2f}%" for g in A],
        ["meals"] + [total(g, w, "meals")["meals"] for g in A]]
        + [[f"upward crossings: {k}"] + [total(g, w, "lines")[k] for g in A]
           for k in sorted(set(total("base", w, "lines")) | set(total("head", w, "lines")))]
        + [[f"eaten by way: {k}"] + [total(g, w, "eat")[k] for g in A]
           for k in sorted(set(total("base", w, "eat")) | set(total("head", w, "eat")))])
    print("### Who kills whom\n")
    p = {g: total(g, w, "pairs") for g in A}
    persons = {"human", "goblin", "orc"}
    rows = sorted(set(p["base"]) | set(p["head"]))
    table(["killer > victim", "people on people", "base", "head", "head seeds"], [
        [pair(k), "yes" if all(n.split("/")[0] in persons for n in k) else "", p["base"][k], p["head"][k],
         ",".join(str(se) for se in SEEDS if X["head", w, se]["pairs"][k])] for k in rows])
    new = [pair(k) for k in rows if not p["base"][k] and all(n.split("/")[0] in persons for n in k)]
    print(f"People-on-people pairs in head and not in base: {new or 'none'}\n")
    print("### Town people and the trio against bandits and orcs\n")
    foes = lambda n: n.startswith("orc/") or n.startswith("lizardfolk/") or n == "human/bandit_company"
    town = ("human/town_council", "human/merchant_league", "human/trio")
    a = {g: total(g, w, "atk") for g in A}
    f = {g: total(g, w, "first") for g in A}
    keys = sorted(k for k in set(a["base"]) | set(a["head"])
                  if (k[0] in town and foes(k[1])) or (k[1] in town and foes(k[0])))
    table(["attacker > victim", "attacks base", "attacks head", "first strikes base", "first strikes head"],
          [[pair(k), a["base"][k], a["head"][k], f["base"][k], f["head"][k]] for k in keys])

print("## Heroes (the trio)\n")
print("3 per seed, 24 per world and arm. frontier_living_world has no trio. Cells are base / head.\n")
for w in (W[0], W[2]):
    print(f"### {w}\n")
    rows = [[se, " / ".join(str(len(X[g, w, se]["trio_dead"])) for g in A),
             " / ".join(str(X[g, w, se]["trio_n"] - len(X[g, w, se]["trio_dead"])) for g in A)]
            + [", ".join(f"{k} {n}" for k, n in sorted(X[g, w, se]["trio_killer"].items())) or "none" for g in A] for se in SEEDS]
    t = {g: total(g, w, "trio_killer") for g in A}
    dead = {g: sum(t[g].values()) for g in A}
    rows.append(["total", f"{dead['base']} / {dead['head']}", f"{24 - dead['base']} / {24 - dead['head']}"]
                + [", ".join(f"{k} {n}" for k, n in sorted(t[g].items())) for g in A])
    table(["seed", "trio deaths, all causes", "heroes left alive", "killed by, base", "killed by, head"], rows)

born = sorted((w, se, e) for (g, w, se), R in D.items() if g == "base"
              for e in (r["eid"] for r in R if r["type"] == "body" and r["culture"] == "hero_guild" and r["tick"] > 1))
print("Not counted above: hero_guild bodies born later on base (world, seed, eid): "
      + "; ".join(f"{w} {se} {e}" for w, se, e in born) + ". Births of that culture on head: none.\n")
assert not any(r["type"] == "body" and r["culture"] == "hero_guild" for (g, *_), R in D.items() if g == "head" for r in R)

print(f"## Trio and orcs per seed, {W[0]}\n")


def side(c, i):
    return sum(v[i] for v in c["exchanges"].values())


rows = [[se] + [" / ".join(str(side(X[g, W[0], se], i)) for g in A) for i in ("t", "o")]
        + [" / ".join(str(len(X[g, W[0], se]["orc_dead"])) for g in A),
           " / ".join(str(len(X[g, W[0], se]["trio_dead"])) for g in A)] for se in SEEDS]
rows.append(["total"] + [" / ".join(str(sum(side(X[g, W[0], se], i) for se in SEEDS)) for g in A) for i in ("t", "o")]
            + [" / ".join(str(sum(len(X[g, W[0], se][f]) for se in SEEDS)) for g in A) for f in ("orc_dead", "trio_dead")])
table(["seed", "trio > orc attacks", "orc > trio attacks", "orc deaths", "trio deaths"], rows)
print("Exchanges of seed 43, one row per trio-and-orc pair:\n")
table(["arm", "trio eid", "orc eid", "trio attacks", "orc attacks", "first tick", "last tick"],
      [[g, t, o, v["t"], v["o"], v["first"], v["last"]] for g in A
       for (t, o), v in sorted(X[g, W[0], 43]["exchanges"].items(), key=lambda kv: kv[1]["first"])])
print("Reading: seed 43 on base holds 56 of the 87 trio > orc attacks, spread over several exchanges (ticks 2626-6410) "
      "in which the orc rarely attacks back; it is not one fight. On head seed 43, trio eids 31 and 32 are killed by orc "
      "eid 34 by tick 1068, so they make no later attacks. Why the head's trio and orcs meet earlier is cause not traced "
      "(the records hold no positions or decisions).\n")

print("## Last orc in seeds 43 and 44\n")
for se in (43, 44):
    b, h = X["base", W[0], se], X["head", W[0], se]
    print(f"Seed {se}: head's last orc: {h['last_orc']}. The same eid on base: "
          f"{b['orc_how'].get(h['orc_dead'][-1]['eid'], 'alive at end')}.")
    for e in b["orc_alive"]:
        print(f"- orc eid {e}, alive at end on base; on head: {h['orc_how'].get(e, 'alive at end')}")
    print()

print("## Record faults (footers, all 24 cells)\n")
for g in A:
    t = C.Counter()
    for w in W:
        t.update(total(g, w, "faults"))
    print(f"- {g}: {({k: v for k, v in t.items() if v}) or 'none'}")
print("\n`unsourced_meals` of plant eaters is a known recorder defect.")
print("\n## Not measured\n")
print("- Lizardfolk: no lizardfolk body in any of the 3 worlds, so who starts lizardfolk fights is not measured.")
print("- Diplomacy rows: not in these files.")
print("\nPerson flags seen in attack rows: " + ", ".join(sorted(set().union(*(c['person'] for c in X.values())))) + ".")

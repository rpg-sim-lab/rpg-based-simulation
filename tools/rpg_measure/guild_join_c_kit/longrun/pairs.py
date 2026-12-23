"""Roles by body id and people-on-people combat killing pairs of one long-run download. pairs.py DIR TREE (main .venv python, -B)."""
import collections as C, glob, json, re, sys, yaml
def spec(w):
    d = yaml.safe_load(open(f"{sys.argv[2]}/data/worlds/{w}/resolved/world.resolved.yaml"))
    return [(e["role"], e["faction"]) for e in d["entities"] for _ in range(e["count"])]
P, R, ok, sha, born = C.defaultdict(C.Counter), C.defaultdict(C.Counter), C.defaultdict(C.Counter), C.Counter(), C.defaultdict(C.Counter)
for f in sorted(glob.glob(sys.argv[1] + "/*records*/*.jsonl")):
    w, s, h = re.search(r"rpg-gate-(\w+?)-s(\d+)-([0-9a-f]{8})", f).groups(); sha[h] += 1
    rows = [json.loads(l) for l in open(f)]; S = spec(w)
    B = {r["eid"]: r for r in rows if r["type"] == "body"}
    first = {e: b for e, b in B.items() if b["tick"] == 1}
    ok[w][len(first) == len(S) and all(first[i + 1]["culture"] == S[i][1] for i in range(len(S)) if i + 1 in first)] += 1
    people = {x["eid"] for r in rows if r["type"] == "attack" for x in (r["attacker"], r["victim"]) if x["person"]}
    role = lambda e: S[e - 1][0] if e in first and e <= len(S) else "born"
    for r in rows:
        if r["type"] == "body" and r["tick"] > 1: born[w][r["species"] + "/" + r["culture"]] += 1
        if r["type"] == "death" and r["cause"] == "COMBAT" and r.get("killer") and r["eid"] in people and r["killer"]["eid"] in people:
            P[w][r["killer"]["culture"] + " > " + r["culture"]] += 1
            R[w][f"{role(r['killer']['eid'])}/{r['killer']['culture']} > {role(r['eid'])}/{r['culture']}"] += 1
print("sha", dict(sha))
for w in ok: print("==", w, "ids match the world file on both side and count:", dict(ok[w]), "| born later", dict(born[w])); print("  by side", P[w].most_common()); print("  by role", R[w].most_common(25))

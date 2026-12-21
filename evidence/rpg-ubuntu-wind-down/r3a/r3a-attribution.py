import glob, json, os, statistics, sys
def load(a):
    return {(d["key"], d["k"]): d for d in (json.load(open(p)) for p in glob.glob(f"/data/vboxuser/{a}/out/cells/*/cell.json"))}
C, R = load("r3a-control-2"), load("r3a-r3a-arm-2")
assert set(C) == set(R) and len(C) == 137
A = json.load(open("tests/simulation_quality/fixtures/grade_anchors.json"))
L = {tuple(x) for x in json.load(open("tests/simulation_quality/fixtures/at_the_line_cells.json"))["cells"]}
ORD = "FDCBAS"
full = sorted({k for k, o in C if o})
def tol(s): return max(0.05, 0.2 * abs(s))
def e(D, key, o, p): return D[(key, o)]["row"]["pillars"].get(p)
def fmt(x):
    if x is None: return "absent"
    return f"{x['grade']} {x['norm']:.4f} ev{x['events']}" if x.get("status") == "ok" else f"no-data ev{x.get('events')}"
def inband(x, a):
    if x is None: return False
    if a.get("status") == "no-data": return x.get("grade") is None
    return x.get("grade") is not None and x.get("norm") is not None and abs(ORD.index(x["grade"]) - ORD.index(a["grade"])) <= 1 and abs(x["norm"] - a["score"]) <= tol(a["score"])
def anc(a): return "no-data" if a.get("status") == "no-data" else f"{a['grade']} {a['score']:.4f}"
def med(D, key, p):
    xs = [e(D, key, o, p) for o in range(1, 9)]
    v = [x["norm"] for x in xs if x and x.get("status") == "ok"]
    return (statistics.median(v) if v else None), len(v), "".join((x.get("grade") or "-") if x else "?" for x in xs)
same = [k for k in sorted(C) if C[k]["row"]["end_state_hash"] == R[k]["row"]["end_state_hash"]]
fp = [k for k in sorted(C) if C[k]["row"]["fingerprint_hash"] == R[k]["row"]["fingerprint_hash"]]
pd = [k for k in sorted(C) if C[k]["row"]["pillars"] == R[k]["row"]["pillars"]]
print(f"cells 137: same end_state_hash {len(same)}, same fingerprint {len(fp)}, identical pillars {len(pd)}")
out = open("/data/vboxuser/r3a-attribution.tsv", "w")
out.write("key\tpillar\tanchor\tcontrol_k0\tr3a_k0\tcontrol_in\tr3a_in\tat_line\tcontrol_k18_med\tcontrol_k18_n\tcontrol_k18_grades\tr3a_k18_med\tr3a_k18_n\tr3a_k18_grades\tmove\n")
moved, offb, offone, diff = [], [], [], 0
for key in sorted({k for k, o in C}):
    assert key in A, key
    for p, a in A[key].items():
        c, r = e(C, key, 0, p), e(R, key, 0, p)
        ci, ri = inband(c, a), inband(r, a)
        move = []
        if (c or {}).get("status") != (r or {}).get("status"): move.append("status")
        elif c and c.get("status") == "ok":
            if c["grade"] != r["grade"]: move.append("grade")
            if abs(r["norm"] - c["norm"]) > tol(a.get("score", c["norm"])): move.append("score")
        if c != r: diff += 1
        cm = med(C, key, p) if key in full else (None, "", "")
        rm = med(R, key, p) if key in full else (None, "", "")
        if key in full and cm[0] is not None and rm[0] is not None and abs(rm[0] - cm[0]) > tol(a.get("score", cm[0])): move.append("median")
        line = (key, p) in L
        out.write("\t".join(map(str, [key, p, anc(a), fmt(c), fmt(r), int(ci), int(ri), int(line), cm[0], cm[1], cm[2], rm[0], rm[1], rm[2], ",".join(move)])) + "\n")
        row = f"{key} {p} anchor[{anc(a)}] C[{fmt(c)}] R[{fmt(r)}]" + (" at_line" if line else "") + (f" | k1-8 C {cm[0]} n{cm[1]} {cm[2]} / R {rm[0]} n{rm[1]} {rm[2]}" if key in full else "")
        if move: moved.append(row + " move=" + ",".join(move))
        if not ci and not ri: offb.append(row)
        elif ci != ri: offone.append(row + f" in C={int(ci)} R={int(ri)}")
print(f"k0 pillar rows differing at all: {diff}")
for n, l in (("MOVED R3A-CONTROL beyond tolerance", moved), ("off anchor in BOTH", offb), ("off anchor in ONE arm only", offone)):
    print(f"== {n}: {len(l)}"); print("\n".join(l))
print("== 7 flagged keys, rows off anchor / moved are above; k1-8 medians differing at all:")
for key in full:
    for p in A[key]:
        if med(C, key, p) != med(R, key, p): print(key, p, med(C, key, p), med(R, key, p))

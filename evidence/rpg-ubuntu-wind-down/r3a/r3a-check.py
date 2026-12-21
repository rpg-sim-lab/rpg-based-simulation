"""Arm check: r3a-check.py NAME OUTDIR EXPECTED_CELLS. Plan comes from the kit (env HRR_REPO, HRR_BASE, HRR_OFFSETS, HRR_FULL_KEYS). Exit 0 = PASS."""
import glob, json, os, sys
sys.path.insert(0, "/data/vboxuser/r3a-kit-build2/tools/rpg_measure/r3a_simq_repin")
import cells
name, out, expected = sys.argv[1], sys.argv[2], int(sys.argv[3])
bad = []
held = cells.load(os.environ["HRR_REPO"], os.environ["HRR_BASE"])[0]
plan = {cells.cell_id(k, off) for k, off in cells.all_cells(cells.distinct_keys(held))}
if len(plan) != expected: bad.append(f"kit plan has {len(plan)} cells, expected {expected}")
have = {os.path.basename(d) for d in glob.glob(out + "/cells/*") if os.path.isdir(d)}
if len(have) != expected: bad.append(f"{len(have)} cell dirs, expected {expected}")
if have != plan: bad.append(f"cells differ from the plan: missing {len(plan - have)} {sorted(plan - have)[:5]}, extra {len(have - plan)} {sorted(have - plan)[:5]}")
void = []
for c in sorted(have):
    try:
        d = json.load(open(f"{out}/cells/{c}/cell.json"))
        if d["cell"] != c or d["verdict"] != "OK": void.append(c)
    except Exception:
        void.append(c)
if void: bad.append(f"not OK: {void[:10]} ({len(void)})")
for f in ("SHA256SUMS", "STATUS"):
    if not os.path.isfile(f"{out}/{f}"): bad.append(f"missing {f}")
if os.path.exists(out + "/ABORT"): bad.append("ABORT marker")
try:
    t = json.load(open(out + "/tests.json"))
    if t["collect_rc"] != 0 or not t["collected"] or t["collected"] != t["ran_outcomes"]: bad.append(f"tests collect_rc {t['collect_rc']} collected {t['collected']} ran {t['ran_outcomes']}")
    if t["internal_error"]: bad.append("INTERNALERROR")
    if not (t["tree_ok_before"] and t["tree_ok_after"]): bad.append("tests tree changed")
    if any(not p.startswith("FAIL ") for p in t["problems"]): bad.append(f"non-FAIL test problem: {t['problems']}")
except Exception as e:
    bad.append(f"tests.json: {e!r}")
print(f"CHECK2 {name}: {'PASS' if not bad else 'STOP ' + '; '.join(bad)}")
sys.exit(1 if bad else 0)

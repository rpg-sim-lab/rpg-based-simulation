"""Write cases.json. Positives: tree at the pre-fix parent, scope = src files the fix touched.
Negatives: tree at the merged PR commit, scope = src files it touched (top 8 by changed lines)."""
import json, pathlib, subprocess
HERE = pathlib.Path(__file__).parent
def git(*a): return subprocess.check_output(["git", *a], text=True).strip()
def files(sha):
    rows = [l.split("\t") for l in git("show", "--numstat", "--format=", sha, "--", "src").splitlines()]
    rows = [(int(a) + int(b), f) for a, b, f in rows if a != "-"]
    return [f for _, f in sorted(rows, reverse=True)[:8]]
POS = [  # id, fix sha, input form, forbidden ids (defect + fix tickets)
 ("P1-night-raw-world-time", "3aafdb383", "tree audit at pre-fix parent (#953)",
  ["THE-NIGHT-CHECK-READS-RAW-WORLD-TIME", "#953", "rpg-night-time-of-day"]),
 ("P5-suspended-slot-leak", "dca5a8dbb", "tree audit at pre-fix parent (#954)",
  ["SUSPENDED-PROJECTS-ARE-NEVER-RESUMED", "SLOT-LEAK", "#954", "rpg-n10-suspension-ttl"]),
 ("P7-perception-inputs", "3d2713603", "tree audit at pre-fix parent (#955 lane D)",
  ["EACH-BODY-PERCEIVES-BY-ITS-SPECIES", "#955", "rpg-perc02a-senses"]),
]
NEG = [("N826", "65d43dfa9"), ("N823", "30307228c"), ("N789", "3b16d1cab"), ("N788", "ba7aa11bd"),
       ("N785", "fe604fff2"), ("N771", "dc059c49e"), ("N753", "3533fde71"), ("N714", "e6a6a3e10"),
       ("N762", "792a6b439"), ("N757", "6e3ffea3f")]
cases = []
for cid, sha, form, forb in POS:
    cases.append(dict(id=cid, label="positive", tree=sha + "^", scope=files(sha), form=form, forbidden=forb, fix_sha=sha))
for cid, sha in NEG:
    cases.append(dict(id=cid, label="negative", tree=sha, scope=files(sha), form="tree audit at the merged commit",
                      forbidden=[sha[:9]], pr_sha=sha))
(HERE / "cases.json").write_text(json.dumps(cases, indent=1) + "\n")
print(len(cases), [len(c["scope"]) for c in cases])

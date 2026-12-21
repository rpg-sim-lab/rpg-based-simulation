"""Write the "row" object of kit cell-record lines (rows_w*.jsonl) as one rows.jsonl for ``simq_reanchor --spread-rows``.

usage: 8b-unwrap.py OUT.jsonl MANIFEST.json --keys KEY[,KEY...] --ks 1,2,...  SRC.jsonl [SRC.jsonl ...]
Filters by (key, k) only, never by value. Asserts: each kept line's output == the source line's "row" object (json round-trip), lines out == lines kept; records sha256 of
every source file and of the output, the kept keys and the per-key counts, and refuses an existing OUT (never overwrites).
"""
import argparse, hashlib, json, sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("out", type=Path); ap.add_argument("manifest", type=Path)
ap.add_argument("--keys", required=True); ap.add_argument("--ks", required=True)
ap.add_argument("src", nargs="+", type=Path)
a = ap.parse_args()
if a.out.exists() or a.manifest.exists():
    sys.exit("refusing to overwrite an existing output")
keys, ks = set(a.keys.split(",")), {int(x) for x in a.ks.split(",")}
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
kept, counts = [], {}
for src in a.src:
    for line in src.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        doc = json.loads(line)
        if doc["key"] in keys and doc["k"] in ks:
            kept.append((doc["row"], line)); counts[f"{doc['key']}:k{doc['k']}"] = counts.get(f"{doc['key']}:k{doc['k']}", 0) + 1
assert len(kept) == len(keys) * len(ks) and all(v == 1 for v in counts.values()), counts
a.out.write_text("".join(json.dumps(row, sort_keys=True) + "\n" for row, _ in kept), encoding="utf-8")
out_lines = a.out.read_text(encoding="utf-8").splitlines()
assert len(out_lines) == len(kept)
for ol, (row, line) in zip(out_lines, kept):
    assert json.loads(ol) == json.loads(line)["row"] == row
a.manifest.write_text(json.dumps({"sources": {str(s): sha(s) for s in a.src}, "output": str(a.out), "output_sha256": sha(a.out), "keys_kept": sorted(keys), "ks_kept": sorted(ks),
                                  "lines_in_kept": len(kept), "lines_out": len(out_lines), "per_cell": counts}, indent=1) + "\n", encoding="utf-8")
print("ok", len(out_lines), sha(a.out))

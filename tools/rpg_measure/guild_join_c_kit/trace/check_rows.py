"""Exact check of an arm's quality_report.json against the GitHub rows; exit 1 on a difference. check_rows.py ARM_DIR ROWS_JSON KEY (stdlib only)."""
import json, sys
from pathlib import Path
pillars = json.loads((Path(sys.argv[1]) / "quality_report.json").read_text())["pillars"]
rows = {r["pillar"]: r for r in json.load(open(sys.argv[2]))["rows"] if r["key"] == sys.argv[3]}
bad = [] if rows and set(rows) == set(pillars) else [("pillar sets", sorted(rows), sorted(pillars))]
for p in set(rows) & set(pillars):
    x = (pillars[p]["event_count"], pillars[p]["grade"], pillars[p]["normalized_score"], pillars[p]["status"])
    y = (rows[p]["events"], rows[p]["grade"], rows[p]["score"], rows[p]["status"])
    if x != y: bad.append((p, x, y))
print(sys.argv[1].split("/")[-1], len(rows), "pillars", "EQUAL" if not bad else bad)
sys.exit(bool(bad))

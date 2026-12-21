"""Run k1..k8 of two keys with the kit's own run_cell, in one fresh git archive tree of SHA. usage: 8b-spread.py ROOT SHA"""
import json, os, subprocess, sys
from pathlib import Path
root, sha = Path(sys.argv[1]), sys.argv[2]
os.environ["HRR_BASE"] = sha
KIT = Path("/data/vboxuser/8b-treat/kit/held_rows_reanchor")
sys.path.insert(0, str(KIT))
import driver, cells
assert cells.BASE == sha
repo = "/data/vboxuser/Work/rpg-based-simulation/.claude/worktrees/rpg-ubuntu"
tree = root / "trees" / "w0"
for d in (tree, root / "out" / "cells", root / "tmp"):
    d.mkdir(parents=True, exist_ok=True)
if not any(tree.iterdir()):
    subprocess.run(f"git -C {repo} archive {sha} | tar -x -C {tree}", shell=True, check=True)
assert driver.tree_check(repo, sha, tree), "tree != git ls-tree"
os.chdir(tree); sys.path.insert(0, str(tree))
py = "/data/vboxuser/Work/rpg-based-simulation/.venv/bin/python"
rows = root / "out" / "rows_w0.jsonl"
for key in ("urban_political_seed42_2000t", "urban_political_seed456_1000t"):
    for k in range(1, 9):
        if driver.done_ok(root, key, k):
            continue
        if driver.free_gb(root) < 8:
            sys.exit("ABORT free < 8 GB")
        doc = driver.run_cell(root, repo, py, tree, key, k, None)
        with rows.open("a") as h:
            h.write(json.dumps(doc) + "\n")
        print(doc["cell"], doc["rc"], doc["verdict"], doc["wall_s"], doc["run_id"], flush=True)

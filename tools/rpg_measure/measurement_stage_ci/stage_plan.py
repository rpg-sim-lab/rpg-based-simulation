"""The cells of a measurement stage (stdlib only). Inputs come from environment variables, so no dispatched value is ever shell text.

  plan   : BASE_SHA, HEAD_SHA (empty = base arm only), WORLDS, SEEDS, TICKS (one number, or one per world) -> prints `matrix=` and `seeds=` lines.
  verify : the same inputs plus argv[1] = the stage directory -> exit 17 unless every planned cell is there, so the table never reads a partial stage
           (day_night_table_v5.py leaves a missing cell out without saying so). Prints one line per cell and checks one Python version and lock per arm.
"""
import json
import os
import re
import sys
from pathlib import Path

WORLDS = ("crowded_frontier", "frontier_living_world", "urban_political")  # the table's own list: another world would be dropped silently


def refuse(text):
    print(f"REFUSED: {text}", file=sys.stderr)
    raise SystemExit(16)


def split(value):
    return [part for part in re.split(r"[\s,]+", value.strip()) if part]


def cells(env):
    arms = [("base", env.get("BASE_SHA", "")), ("head", env.get("HEAD_SHA", ""))]
    arms = [(arm, sha) for arm, sha in arms if sha or arm == "base"]
    for arm, sha in arms:
        if not re.fullmatch(r"[0-9a-f]{40}", sha):
            refuse(f"{arm} sha must be a full 40-character lowercase hex sha")
    worlds, seeds, ticks = split(env.get("WORLDS", "")), split(env.get("SEEDS", "")), split(env.get("TICKS", ""))
    if not worlds or any(w not in WORLDS for w in worlds) or len(set(worlds)) != len(worlds):
        refuse(f"worlds must be distinct names from {WORLDS}")
    if not seeds or not all(s.isdigit() for s in seeds) or len(set(seeds)) != len(seeds):
        refuse("seeds must be distinct numbers")
    if len(ticks) not in (1, len(worlds)) or not all(t.isdigit() and int(t) > 0 for t in ticks):
        refuse("ticks must be one positive number, or one per world in the worlds' order")
    per_world = dict(zip(worlds, ticks * len(worlds) if len(ticks) == 1 else ticks))
    out = [{"arm": arm, "sha": sha, "world": w, "seed": int(s), "ticks": int(per_world[w])} for arm, sha in arms for w in worlds for s in seeds]
    if len(out) > 256:
        refuse(f"{len(out)} cells; a matrix holds 256")
    return out, [int(s) for s in seeds]


def verify(stage, env):
    missing, identities = [], {}
    for cell in cells(env)[0]:
        stem = Path(stage) / f"cells_{cell['arm']}" / f"{cell['arm']}_{cell['world']}_s{cell['seed']}"
        files = [Path(f"{stem}_{suffix}") for suffix in ("plain.json", "spy.json", "spy.json.dn.json", "identity.json")]
        if not all(f.is_file() and f.stat().st_size for f in files):
            missing.append(stem.name)
            continue
        plain, spy, identity = (json.loads(f.read_text(encoding="utf-8")) for f in (files[0], files[1], files[3]))
        if any(identity[k] != cell[k] for k in cell) or spy["match"] is not True or spy["final_hash"] != plain["final_hash"]:
            refuse(f"cell {stem.name} is not the planned cell, or its two runs differ")
        identities.setdefault(cell["arm"], set()).add((identity["python"], identity["uv_lock_sha256"], identity["env_digest"]))
        print(f"CELL {stem.name} ticks={cell['ticks']} final_hash={plain['final_hash']} python={identity['python']} uv_lock={identity['uv_lock_sha256']} env_digest={identity['env_digest']}")
    if missing:
        print(f"MISSING cells: {', '.join(missing)}", file=sys.stderr)
        raise SystemExit(17)
    mixed = sorted(arm for arm, seen in identities.items() if len(seen) != 1)
    if mixed:
        refuse(f"the cells of an arm differ in Python version, lock or environment: {mixed}")


def main(argv, env):
    if argv[:1] == ["plan"]:
        out, seeds = cells(env)
        print("matrix=" + json.dumps({"include": out}))
        print("seeds=" + " ".join(str(s) for s in seeds))
    elif argv[:1] == ["verify"] and len(argv) == 2:
        verify(argv[1], env)
    else:
        refuse("usage: stage_plan.py plan | verify <stage dir>")


if __name__ == "__main__":
    main(sys.argv[1:], os.environ)

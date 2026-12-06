"""Profile arm of the known-places kit (v6; M1 item 4 S1, TCK-20261206-SUBJECTS-REMEMBER-THE-PLACES-THEY-PERCEIVE-AS-TYPED-KNOWN-PLACES). cwd = the frozen FIX tree. NOT RUN by its author.

Usage: python -B known_places_profile_spy.py <world> <seed> <ticks> <out_dir> [--run-root DIR]
One arm, FIX only: the pinned kernel (tools.test_architecture.rpg_gate_run.build_kernel, the classic compiler path), the run-root redirect of the twin arm, then `ticks` ticks of `kernel.tick_once()`
under cProfile. NO masks, NO per-tick hashing and no state reads beyond what the writer itself does (the twin spy's per-tick row hash would pollute the profile). Writes <out_dir>/profile.pstats and
<out_dir>/profile_run.json (the profiled wall seconds for the loop and the entity count; absolute times under cProfile are inflated, the summary prints shares only).
"""
import argparse
import cProfile
import json
import os
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, os.getcwd())  # the tree's own src/, never an installed copy
ap = argparse.ArgumentParser()
ap.add_argument("world")
ap.add_argument("seed", type=int)
ap.add_argument("ticks", type=int)
ap.add_argument("out_dir")
ap.add_argument("--run-root", default=None)
args = ap.parse_args()
from tools.test_architecture.rpg_gate_run import build_kernel  # noqa: E402


def redirect_run_root(run_root):
    """As in known_places_twin_spy.py (from evidence/3b-perceived-decisions-kit): `data/runs/<id>` becomes `<run_root>/<id>`; no file lands in the frozen tree. Returns the counter."""
    from src.engine import replay_manager as module
    original = module.ReplayManager.__init__
    counts = {"redirected": 0, "other": 0}
    root = Path(run_root).resolve()

    def init(self, *a, **kw):
        given = kw["run_dir"] if "run_dir" in kw else (a[0] if a else None)
        path = Path(given) if given is not None else None
        if path is not None and not path.is_absolute() and path.parent == Path("data") / "runs":
            moved = root / path.name
            counts["redirected"] += 1
            if "run_dir" in kw:
                kw["run_dir"] = moved
            else:
                a = (moved,) + tuple(a[1:])
        else:
            counts["other"] += 1
        return original(self, *a, **kw)

    module.ReplayManager.__init__ = init
    return counts


out = Path(args.out_dir)
out.mkdir(parents=True, exist_ok=True)
redirected = redirect_run_root(args.run_root or str(out / "runs"))
run_id = f"kpprof_{args.world}_{args.seed}_{args.ticks}t_{os.path.basename(os.getcwd())}"
kernel = build_kernel(args.world, args.seed, run_id)
prof = cProfile.Profile()
t0 = time.perf_counter()
prof.enable()
for _ in range(args.ticks):
    kernel.tick_once()
prof.disable()
wall = time.perf_counter() - t0
prof.dump_stats(str(out / "profile.pstats"))
doc = {"world": args.world, "seed": args.seed, "ticks": args.ticks, "final_tick": kernel.state.tick, "entities_final": len(kernel.state.entities), "profiled_loop_wall_s": wall,
       "run_root_redirect": redirected, "cwd": os.getcwd(), "hashseed": os.environ.get("PYTHONHASHSEED")}
(out / "profile_run.json").write_text(json.dumps(doc, indent=1, sort_keys=True), encoding="utf-8")
kernel.shutdown()
print(f"profile spy {args.world} s{args.seed} {args.ticks}t: wrote {out / 'profile.pstats'} (profiled loop {wall:.1f}s, absolute times inflated by cProfile)")

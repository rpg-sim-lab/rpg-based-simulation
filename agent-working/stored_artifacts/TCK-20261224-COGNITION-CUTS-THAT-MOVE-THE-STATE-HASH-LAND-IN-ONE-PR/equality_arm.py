"""One arm of the equality proof. cwd = the frozen tree. python3 -B equality_arm.py <old|new> <world> <seed> <ticks> <out.json> --part A [B] [--save <moment>] [--from <moment>]"""
import argparse, collections, hashlib, json, os, sys
from pathlib import Path
sys.path.insert(0, os.getcwd())
p = argparse.ArgumentParser()
p.add_argument("side", choices=["old", "new"]); p.add_argument("world"); p.add_argument("seed", type=int); p.add_argument("ticks", type=int); p.add_argument("out")
p.add_argument("--part", nargs="+", choices=["A", "B"], required=True); p.add_argument("--save"); p.add_argument("--from", dest="start")
a = p.parse_args()
from src.engine.checkpoint import CanonicalStateHasher
from tools.rpg_measure.goal_baseline_common import kernel_for_state, load_moment, save_moment
from tools.test_architecture.rpg_gate_run import build_kernel

A = {("cognition", "subjective"): ("perception", "risk", "time"), ("cognition", "memory"): ("experience", "causal", "social"),
     ("cognition", "memory", "spatial"): ("visited_regions_count", "home_base"), ("cognition", "motivation"): ("ambition", "moral"),
     ("cognition", "relationships"): ("private_trust_count", "betrayal_records_count"), ("cognition",): ("role_model",)}
B = {("cognition", "memory"): ("habit",), ("strategic",): ("candidate_zones", "hypotheses"),
     ("social",): ("debt_history", "fear_history", "salience_history", "place_attachment", "betrayal_records")}
GONE = [row for part in a.part for row in {"A": A, "B": B}[part].items()]
seen = collections.defaultdict(collections.Counter)   # removed key -> its values, to show what was thrown away

def projected(state):
    data = json.loads(json.dumps(CanonicalStateHasher.to_canonical_data(state)))   # a copy: never edit the entities' cached dicts
    if a.side == "old":
        for body in data["entities"].values():
            for path, names in GONE:
                at = body
                for step in path: at = at[step]
                for name in names: seen[".".join((*path, name))][json.dumps(at.pop(name), sort_keys=True)] += 1   # KeyError = the list is wrong
            if "B" not in a.part: continue
            for m in body["strategic"]["marriages"].values(): seen["married_tick"][str(m.pop("married_tick"))] += 1
            for t in body["strategic"]["source_trust"].values(): seen["last_outcome"][str(t.pop("last_outcome"))] += 1
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

run_id = f"cut_{a.side}_{a.world}_{a.seed}"
kernel = kernel_for_state(load_moment(Path(a.start))[0], run_id) if a.start else build_kernel(a.world, a.seed, run_id)
digests = {kernel.state.tick: projected(kernel.state)}
for n in range(1, a.ticks + 1):
    kernel.tick_once()
    if n % 50 == 0 or n == a.ticks: digests[kernel.state.tick] = projected(kernel.state)
    if a.save and n == a.ticks // 2: save_moment(kernel.state, a.world, Path(a.save))
kernel.shutdown()
json.dump({"digests": digests, "removed_values": seen}, open(a.out, "w"), indent=1, sort_keys=True)

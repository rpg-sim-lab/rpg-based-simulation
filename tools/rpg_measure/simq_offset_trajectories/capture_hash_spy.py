"""One (key, k) rerun of a kept SimQ offset run, keeping only a hash per tick and a count of the seeded draws.

TCK-20261214-SIMQ-RUNTIME-SEED-OFFSETS-GIVE-FEWER-DISTINCT-TRAJECTORIES-THAN-OFFSETS, scope 1 and 2.
Same entry as the spread kit's run_one.py (perturb.install, then calibrate_simq --audit-mode), plus read-only wrappers.
Run with cwd = a tree archived from the measured sha: ``python -B capture_hash_spy.py <kit dir> <key> <k> <out dir>``.
Writes <out>/ticks.tsv.gz (tick, bodies hash, needs hash, world hash) and <out>/draws.json, then removes this run's own data/runs/<id> in the tree.
Its control is external: <out>/end_state.json must equal the kept run's end_state_hash.
"""

import gzip
import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any

KIT, KEY, K, OUT = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), Path(sys.argv[4])
sys.path.insert(0, str(KIT))
sys.path.insert(1, os.getcwd())

import keys  # noqa: E402
import perturb  # noqa: E402

OUT.mkdir(parents=True, exist_ok=True)
profile, anchor, ticks, world = keys.resolve(KEY)
keys.assert_not_campaign(profile)
perturb.install(anchor, OUT / "end_state.json")

import src.domains.combat_engagement.perception as perception  # noqa: E402
import tools.calibrate_simq as calibrate  # noqa: E402
from src.engine.kernel import Kernel  # noqa: E402
from src.engine.sleep_debt import is_asleep  # noqa: E402
from src.platform.rng import DeterministicRNG  # noqa: E402
from src.systems.lifecycle_systems.genetics import GeneticsSystem  # noqa: E402

TREE = os.getcwd() + os.sep
handle = gzip.open(OUT / "ticks.tsv.gz", "wt", encoding="utf-8")
draws: dict[str, list[int]] = {}  # "what|file:line|seed relation" -> [calls, first tick]
current: dict[str, Any] = {"tick": 0, "run_id": ""}


def digest(rows: list[Any]) -> str:
    return hashlib.sha256(json.dumps(rows, default=str, sort_keys=True).encode()).hexdigest()[:16]


def note(what: str, seed: int) -> None:
    frame = sys._getframe(2)
    offset = seed - (anchor + K)
    relation = "runtime" if offset == 0 else ("runtime+tick" if offset == current["tick"] else f"other({seed})" if current["tick"] == 0 else "other")
    site = f"{what}|{frame.f_code.co_filename.removeprefix(TREE)}:{frame.f_lineno}|{relation}"
    entry = draws.setdefault(site, [0, current["tick"]])
    entry[0] += 1


def wrap_rng(name: str) -> None:
    original = getattr(DeterministicRNG, name)

    def wrapper(self: Any, domain: Any, *args: Any, **kwargs: Any) -> Any:
        note(f"{name}.{domain.name}", self.seed)
        return original(self, domain, *args, **kwargs)

    setattr(DeterministicRNG, name, wrapper)


for method in ("get_float", "get_int", "choice", "weighted_choice", "sample", "next_float", "next_int"):
    wrap_rng(method)

original_noise = perception.deterministic_observation_noise


def noise(seed: int, *args: Any, **kwargs: Any) -> Any:
    note("observation_noise", seed)
    return original_noise(seed, *args, **kwargs)


setattr(perception, "deterministic_observation_noise", noise)  # noqa: B010

original_genetics = GeneticsSystem.generate_profile_from_seed


def genetics(seed: int) -> Any:
    note("genetics_from_seed", anchor + K)  # the argument mixes the world seed with a parent id, so only the site and count are read
    return original_genetics(seed)


setattr(GeneticsSystem, "generate_profile_from_seed", staticmethod(genetics))  # noqa: B010

original_tick = Kernel.tick_once


def tick_once(self: Any) -> None:
    current["tick"] = self._state.tick + 1
    original_tick(self)
    state = self._state
    current["run_id"] = str(self._run_id)
    bodies, needs = [], []
    for eid, e in sorted(state.entities.items()):
        if not (e.combat.alive and e.lifecycle.active):
            continue
        payload = e.task.payload or {}
        bodies.append([eid, list(e.navigation.position), e.combat.hp, e.task.work_kind, payload.get("reason"), payload.get("target_id"), payload.get("action") or payload.get("kind")])
        needs.append([eid, round(e.biological.hunger, 4), round(e.biological.sleep_debt, 4), is_asleep(e)])
    nodes = [[nid, list(n.position), n.kind, n.remaining_charges] for nid, n in sorted(state.resource_nodes.items())]
    handle.write(f"{state.tick}\t{digest(bodies)}\t{digest(needs)}\t{digest([nodes, len(state.entities)])}\n")


setattr(Kernel, "tick_once", tick_once)  # noqa: B010  (read-only wrapper)

sys.argv = ["calibrate_simq", "--name", world, "--profile", profile, "--seed", str(anchor + K), "--ticks", str(ticks), "--output", str(OUT), "--audit-mode"]
calibrate.main()
handle.close()
(OUT / "draws.json").write_text(json.dumps(draws, sort_keys=True), encoding="utf-8")

run_id = current["run_id"]
pruned = False
if run_id and (Path("data/runs") / run_id).is_dir():
    from tools.gate_checks.done_checker_static import delete_data_run_paths  # noqa: E402  (the tree's own copy)

    delete_data_run_paths([run_id], runs_dir=Path(TREE) / "data" / "runs", proof_dir=Path(TREE) / "reports" / "release_proof")
    pruned = True
print(f"CAPTURE {KEY} k={K} ticks={current['tick']} draw_sites={len(draws)} run_id={run_id} pruned={pruned}")

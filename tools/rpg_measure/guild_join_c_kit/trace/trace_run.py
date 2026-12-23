"""calibrate_simq for one SimQ key, unchanged, with a read-only per-tick record. Run from an arm tree: trace_run.py OUT_DIR PROFILE SEED TICKS."""
import json, os, sys
from pathlib import Path

from src.core.active_goal_choice_trace import set_active_goal_choice_writer
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.kernel import Kernel
from tools.evaluate_simq import _resolve_world_name

out, profile, seed, ticks = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
out.mkdir(parents=True, exist_ok=True)
log = (out / "ticks.jsonl").open("w")
ranked = {}


class Writer:
    def write_competition(self, entity_id, tick, scores, winner):
        ranked[entity_id] = {"winner": winner and str(getattr(winner.kind, "value", winner.kind)),
                             "top": [[str(getattr(s.kind, "value", s.kind)), round(s.utility, 2)] for s in scores[1][:5]],
                             "guild": {str(getattr(s.kind, "value", s.kind)): round(s.utility, 2) for s in scores[1] if str(getattr(s.kind, "value", s.kind)).startswith("guild")}}

    def write_reflex(self, tick, entity_id, *rest):  # report-only call of tactical_reflex.py; counted, not used
        reflexes[entity_id] = reflexes.get(entity_id, 0) + 1


reflexes = {}
spy_files = ()
if os.environ.get("SPY"):
    sys.path.insert(0, str(Path(__file__).parent))
    import queue_spy
    spy_files = queue_spy.install(out)
real = Kernel.tick_once


def tick_once(self, *a, **k):
    set_active_goal_choice_writer(Writer())
    ranked.clear()
    result = real(self, *a, **k)
    state = self.state
    bodies = {}
    for eid, e in state.entities.items():
        p = e.strategic.projects.get(e.strategic.current_project_id) if e.strategic.current_project_id else None
        b = e.biological
        bodies[eid] = {"kind": p and str(getattr(p.kind, "value", p.kind)), "pos": [int(e.navigation.position[0]), int(e.navigation.position[1])],
                       "alive": bool(e.combat.alive), "occupation": str(e.identity.occupation), "hp": e.combat.hp,
                       "needs": {n: round(getattr(b, n), 1) for n in ("hunger", "sleep_debt", "rest_pressure")}, "goal": ranked.get(eid)}
    log.write(json.dumps({"tick": state.tick, "hash": CanonicalStateHasher.get_hash(state), "bodies": bodies,
                          "joined": sorted(m for g in state.guilds.values() for m in g.open_member_ids())}) + "\n")
    return result


Kernel.tick_once = tick_once
sys.argv = ["calibrate_simq", "--name", _resolve_world_name(profile), "--profile", profile, "--seed", seed, "--ticks", ticks, "--output", str(out), "--audit-mode"]
import tools.calibrate_simq as calibrate  # noqa: E402

real_run = calibrate._run_engine


def run_engine(*a, **k):
    result = real_run(*a, **k)
    (out / "run_dir.txt").write_text(str(Path(result[0]).resolve()))
    return result


calibrate._run_engine = run_engine
calibrate.main()
log.close()
for f in spy_files:
    f.close()

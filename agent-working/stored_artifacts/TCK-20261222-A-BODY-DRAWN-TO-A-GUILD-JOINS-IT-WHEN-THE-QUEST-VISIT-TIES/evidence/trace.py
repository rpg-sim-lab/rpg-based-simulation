"""trace.py OUT: the behavioral_5k test's own run (its function, profile and flags), with a read-only record per tick. Run from an arm tree."""
import json, sys
from pathlib import Path
from src.core.strategic import ProjectStatus
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.kernel import Kernel
out = Path(sys.argv[1]); log = (out / "ticks.jsonl").open("w"); real = Kernel.tick_once; val = lambda k: str(getattr(k, "value", k))
first = {"done": False}
def row(s):
    bodies = {}
    for i, e in s.entities.items():
        st = e.strategic; p = st.projects.get(st.current_project_id or "")
        bodies[i] = [int(e.combat.alive), val(e.identity.occupation), str(e.identity.faction_id if hasattr(e.identity, "faction_id") else ""), p and val(p.kind), p and p.id, p and val(p.status),
                     int(e.navigation.position[0]), int(e.navigation.position[1]), round(e.biological.hunger, 1), e.combat.hp,
                     sorted((k, val(q.kind)) for k, q in st.projects.items() if q.status == ProjectStatus.COMPLETED)]
    return {"tick": s.tick, "hash": CanonicalStateHasher.get_hash(s) if s.tick % 100 == 0 else None, "bodies": bodies, "members": sorted(m for g in s.guilds.values() for m in g.open_member_ids())}
def tick_once(self, *a, **k):
    if not first["done"]:
        first["done"] = True; s = self.state
        log.write(json.dumps({"buildings": [[b.kind, int(b.position[0]), int(b.position[1])] for b in s.buildings.values()], "start": row(s)}) + "\n")
    r = real(self, *a, **k); log.write(json.dumps(row(self.state)) + "\n"); return r
Kernel.tick_once = tick_once
from tests.regression.test_behavioral_5k import collect_behavioral_metrics
m = collect_behavioral_metrics(*( [int(sys.argv[2])] if len(sys.argv) > 2 else [] )); log.close()
(out / "metrics.json").write_text(json.dumps(m)); print(m)

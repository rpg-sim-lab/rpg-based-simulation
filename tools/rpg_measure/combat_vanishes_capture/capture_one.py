"""One (key, k) rerun of a kept SimQ offset run, with every body, engagement decision and combat update recorded.

TCK-20261214-COMBAT-VANISHES-FROM-SANDBOX-AND-FACTION-TENSION-WORLDS-AFTER-THE-DAY-NIGHT-CHANGE, step 1.
Same entry as the spread kit's run_one.py (perturb.install, then calibrate_simq --audit-mode), plus read-only wrappers.
Run with cwd = a tree archived from the measured sha: ``python -B capture_one.py <kit dir> <key> <k> <out dir>``.
Writes <out>/capture.jsonl.gz. Its control is external: <out>/end_state.json must equal the kept run's end_state_hash.
"""

import gzip
import json
import os
import sys
from pathlib import Path

KIT, KEY, K, OUT = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), Path(sys.argv[4])
sys.path.insert(0, str(KIT))
sys.path.insert(1, os.getcwd())

import keys  # noqa: E402
import perturb  # noqa: E402

OUT.mkdir(parents=True, exist_ok=True)
profile, anchor, ticks, world = keys.resolve(KEY)
keys.assert_not_campaign(profile)
perturb.install(anchor, OUT / "end_state.json")

import tools.calibrate_simq as calibrate  # noqa: E402
from src.content_semantics.faction import get_faction_id_str, get_faction_semantics_service  # noqa: E402
from src.content_semantics.relation import RelationContext  # noqa: E402
from src.core.lodging_rules import is_lodged  # noqa: E402
from src.domains.combat_engagement.service import CombatEngagementDecisionService  # noqa: E402
from src.engine.kernel import Kernel  # noqa: E402
from src.engine.sleep_debt import is_asleep  # noqa: E402
from src.observability.event_shapers import CombatShaper  # noqa: E402

handle = gzip.open(OUT / "capture.jsonl.gz", "wt", encoding="utf-8")
factions: set[str] = set()
counts = {"body": 0, "decision": 0, "hit": 0, "tick": 0}


def write(kind, **fields):
    counts[kind] += 1
    handle.write(json.dumps({"kind": kind, **fields}, default=str) + "\n")


original_tick = Kernel.tick_once


def tick_once(self):
    original_tick(self)
    state = self._state
    write("tick", tick=state.tick, world_time=getattr(state, "world_time", None), flags={k: str(v) for k, v in (state.feature_flags or {}).items()} if state.tick == 1 else None)
    for eid, e in state.entities.items():
        if not (e.combat.alive and e.lifecycle.active):
            continue
        faction = get_faction_id_str(e)
        factions.add(faction)
        payload = e.task.payload or {}
        write(
            "body", tick=state.tick, id=eid, faction=faction, pos=list(e.navigation.position), hp=e.combat.hp, max_hp=e.combat.max_hp,
            asleep=is_asleep(e), lodged=is_lodged(e), sleep_debt=round(e.biological.sleep_debt, 2), hunger=round(e.biological.hunger, 2),
            work=e.task.work_kind, reason=payload.get("reason"), target=payload.get("target_id"), action=payload.get("action") or payload.get("kind"),
            posture=(e.properties or {}).get("last_combat_posture"), species=(e.properties or {}).get("species_id"),
        )


setattr(Kernel, "tick_once", tick_once)  # noqa: B010  (read-only spy wrapper)

original_evaluate = CombatEngagementDecisionService.evaluate


def evaluate(actor, target, state, *args, **kwargs):
    result = original_evaluate(actor, target, state, *args, **kwargs)
    write("decision", tick=state.tick, actor=actor.id, target=target.id, posture=result.posture.value)
    return result


setattr(CombatEngagementDecisionService, "evaluate", staticmethod(evaluate))  # noqa: B010

original_shape = CombatShaper.shape


def shape(self, prior_state, update, tick, *args, **kwargs):
    events = original_shape(self, prior_state, update, tick, *args, **kwargs)
    for eid, e_upd in (getattr(update, "entity_updates", None) or {}).items():
        combat = getattr(e_upd, "combat", None)
        if combat is None:
            continue
        prior = prior_state.entities.get(eid)
        write(
            "hit", tick=tick, id=eid, attacker=getattr(combat, "attacker_id", None), hp_delta=getattr(combat, "hp_delta", 0),
            outcome=getattr(combat, "outcome_kind", None), prior_hp=prior.combat.hp if prior else None, max_hp=prior.combat.max_hp if prior else None,
            mode=str(args[0] if args else kwargs.get("mode")), emitted=sorted(ev.event_type for ev in events if ev.entity_id == eid),
        )
    return events


setattr(CombatShaper, "shape", shape)  # noqa: B010

sys.argv = ["calibrate_simq", "--name", world, "--profile", profile, "--seed", str(anchor + K), "--ticks", str(ticks), "--output", str(OUT), "--audit-mode"]
calibrate.main()

service = get_faction_semantics_service()
context = RelationContext(combat_engaged=True)
hostile = sorted([a, b] for a in factions for b in factions if service.is_hostile_compat(a, b, context))
handle.write(json.dumps({"kind": "hostile_pairs", "pairs": hostile}) + "\n")
handle.close()
print(f"CAPTURE {KEY} k={K} " + " ".join(f"{n}={c}" for n, c in counts.items()) + f" hostile_pairs={len(hostile)}")

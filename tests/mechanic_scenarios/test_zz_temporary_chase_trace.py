"""TEMPORARY: traces of the red scenes. Taken out before the step ends."""
from __future__ import annotations

from dataclasses import replace
from unittest import mock

from src.engine.tactical import TacticalDecisionSystem
from tests.helpers.chase import nobody_runs
from tests.helpers.scenario import run_scenario
from tests.helpers.staging import stage
from tests.mechanic_scenarios import test_a_badly_hurt_quarry_is_run_down as hurt
from tests.mechanic_scenarios import test_a_blow_lands_at_the_end_of_its_swing_through_kernel as wall
from tests.mechanic_scenarios import test_a_body_asks_for_news as news


def _at(body):
    x, y = body.navigation.position
    return f"{x:g},{y:g}"


def _wall(off):
    rows = []
    decide = TacticalDecisionSystem.evaluate_entity_intent

    def counted(st, entity, *args, **kwargs):
        update = decide(st, entity, *args, **kwargs)
        if entity.id == wall.ATTACKER and st.tick <= 30:
            new = (update.task.payload_set or {}) if update.task else {}
            kind = update.task.work_kind_set if update.task else None
            rows.append(f"{st.tick}:{_at(entity)}/{_at(st.entities[wall.TARGET])} had {entity.task.work_kind[7:]} {entity.task.payload.get('action') or entity.task.payload.get('reason')}"
                        f" got {str(kind)[7:]} {new.get('action') or new.get('reason')}")
        return update

    with mock.patch.object(TacticalDecisionSystem, "evaluate_entity_intent", staticmethod(counted)):
        if off:
            with wall._no_wake_on_arrival():
                wall._brain_turns_of_an_archer_behind_a_wall("wolf", ticks=30)
        else:
            wall._brain_turns_of_an_archer_behind_a_wall("wolf", ticks=30)
    return rows


def _hurt_free():
    hunter_id, quarry_id, scene = hurt._strike_scene("wolf")

    def row(state):
        h, q = state.entities[hunter_id], state.entities.get(quarry_id)
        if q is None:
            return f"{state.tick}:gone"
        stepped = ("h" if h.navigation.last_moved_tick == state.tick - 1 else "") + ("q" if q.navigation.last_moved_tick == state.tick - 1 else "")
        return (f"{state.tick}:d{hurt._apart(h.navigation.position, q.navigation.position):g}{stepped}{'S' if h.action is not None else ''}"
                f"{'*' if q.combat.last_hit_tick == state.tick - 1 else ''}{'A' if q.action is not None else ''}")

    with nobody_runs(), hurt._no_movement_effect():
        run = run_scenario(hurt._compiled(), stage=scene, ticks=95, observe=row, trace=row)
    return " ".join(str(r) for r in run.trace)


def test_trace_of_the_red_scenes(monkeypatch):
    body_id, profile = news._subject_and_profile("merchant")
    foe_id = news._foe_id()
    scene = news._with_a_stronger_foe(body_id)(news._set_out_to_ask(body_id, profile, news.DIAGONAL))
    x, y = scene.entities[body_id].navigation.position
    asker = scene.entities[body_id]
    asker = replace(asker, inventory=replace(asker.inventory, items=[news.ItemStack("iron_ore", news.FULL_LOAD)]))
    scene = replace(scene, entities={**scene.entities, body_id: asker})
    near = next(p for p in ((x + 10, y), (x + 10, y + 1), (x + 9, y)) if news.LegalityServiceV2.is_statically_open(p, scene))
    scene = stage(news.at(foe_id, near))(scene)
    turns = news._record_brain_turns(monkeypatch, body_id, foe_id)
    run = run_scenario(scene, ticks=30, seed=news.SEED, observe=lambda s: s.tick,
                       trace=lambda s: f"{s.tick}:{_at(s.entities[body_id])}/{_at(s.entities[foe_id])} {s.entities[foe_id].task.payload.get('action') or s.entities[foe_id].task.payload.get('reason')}")
    monkeypatch.undo()
    out = ["NEWS turns " + str(turns), "NEWS " + " | ".join(str(r) for r in run.trace[:16]), "HURT " + _hurt_free(),
           "WALL new " + " | ".join(_wall(False)), "WALL control " + " | ".join(_wall(True))]
    raise AssertionError("\n" + "\n".join(out))

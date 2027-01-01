"""TEMPORARY: traces of the red scenes. Taken out before the step ends."""
from __future__ import annotations

from dataclasses import replace
from unittest import mock

from src.engine.candidate_selector import MovementCandidateSelector
from src.engine.scheduler import DeterministicScheduler
from src.engine.tactical import TacticalDecisionSystem
from tests.helpers.scenario import run_scenario
from tests.helpers.staging import stage
from tests.mechanic_scenarios import test_a_blow_lands_at_the_end_of_its_swing_through_kernel as wall
from tests.mechanic_scenarios import test_a_body_asks_for_news as news


def _short(reason):
    return "".join(word[0] for word in str(reason).split("_"))


def _wall(off):
    rows = []
    decide = TacticalDecisionSystem.evaluate_entity_intent

    def counted(st, entity, *args, **kwargs):
        update = decide(st, entity, *args, **kwargs)
        if entity.id == wall.ATTACKER:
            target = st.entities[wall.TARGET]
            new = (update.task.payload_set or {}) if update.task else {}
            d = abs(entity.navigation.position[0] - target.navigation.position[0]) + abs(entity.navigation.position[1] - target.navigation.position[1])
            stepped = ("h" if entity.navigation.last_moved_tick == st.tick - 1 else "") + ("q" if target.navigation.last_moved_tick == st.tick - 1 else "")
            why = ("C" if MovementCandidateSelector.chase_arrived(entity, st) else "") + ("I" if entity.task.work_kind == "ENTITY_ACT" and not entity.task.payload
                                                                                          and DeterministicScheduler._has_idle_strike(entity, st) else "")
            rows.append(f"{st.tick}:{d:g}{stepped}[{why}]{_short(entity.task.payload.get('reason'))}>{_short(new.get('action') or new.get('reason'))}")
        return update

    with mock.patch.object(TacticalDecisionSystem, "evaluate_entity_intent", staticmethod(counted)):
        if off:
            with wall._no_wake_on_arrival():
                wall._brain_turns_of_an_archer_behind_a_wall("wolf")
        else:
            wall._brain_turns_of_an_archer_behind_a_wall("wolf")
    return " ".join(rows)


def _news(monkeypatch, off):
    body_id, profile = news._subject_and_profile("merchant")
    foe_id = news._foe_id()
    scene = news._with_a_stronger_foe(body_id)(news._set_out_to_ask(body_id, profile, news.DIAGONAL))
    x, y = scene.entities[body_id].navigation.position
    asker = scene.entities[body_id]
    asker = replace(asker, inventory=replace(asker.inventory, items=[news.ItemStack("iron_ore", news.FULL_LOAD)]))
    scene = replace(scene, entities={**scene.entities, body_id: asker})
    near = next(p for p in ((x + 10, y), (x + 10, y + 1), (x + 9, y)) if news.LegalityServiceV2.is_statically_open(p, scene))
    scene = stage(news.at(foe_id, near))(scene)
    if off:
        monkeypatch.setattr(MovementCandidateSelector, "chase_arrived", staticmethod(lambda entity, state: False))
    turns = news._record_brain_turns(monkeypatch, body_id, foe_id)

    def row(s):
        a, f = s.entities[body_id], s.entities[foe_id]
        d = abs(a.navigation.position[0] - f.navigation.position[0]) + abs(a.navigation.position[1] - f.navigation.position[1])
        return f"{s.tick}:{d:g}{'S' if f.action is not None else ''}{_short(a.task.payload.get('action') or a.task.payload.get('reason'))}"

    run = run_scenario(scene, ticks=50, seed=news.SEED, observe=lambda s: s.tick, trace=row)
    monkeypatch.undo()
    return str(turns) + " " + " ".join(str(r) for r in run.trace[12:])


def test_trace_of_the_red_scenes(monkeypatch):
    out = ["NEWSNEW " + _news(monkeypatch, False), "NEWSOLD " + _news(monkeypatch, True), "WALLNEW " + _wall(False), "WALLOLD " + _wall(True)]
    raise AssertionError("\n" + "\n".join(out))

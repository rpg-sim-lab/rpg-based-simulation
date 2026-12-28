"""A shipped world's hero sets out to an attack on a townsperson it hears of; its travelling merchant, in the same place, does not
(TCK-20261226-RECIPES-NAME-AN-ARCHETYPE-SO-HEROES-AND-MERCHANTS-CARRY-ONE).

Both bodies come out of the classic compile of urban_political and are staged where a helper would stand, with the personality and navigation a factory
body gets there (the individual's, not the archetype's). The merchant holds the report too, so its staying put is its own weighting.

The fight is already on: the victim hit the orc the tick before. A body starts no fight without a reason, and this hit is the orc's."""
import dataclasses
from functools import lru_cache

import pytest

from src.content.warmup import ContentWarmupService
from tests.helpers.entities import make_state
from tests.helpers.scenario import compile_world, run_with_control
from tests.mechanic_scenarios.test_a_newborn_answers_for_its_own import ATTACKER, FLAGS, HOLDER, HOLDER_AT, SEED, VICTIM, _compiled, _with_hit_record
from tests.mechanic_scenarios.test_town_answers_an_attack import _answering_target

WORLD = "urban_political"
KINDS = {"hero": ("town_hero", "town_council"), "merchant": ("traveling_merchant", "merchant_league")}


@lru_cache(maxsize=None)
def _world():
    return compile_world(WORLD, seed=SEED)


def _shipped(occupation):
    return next(e for _, e in sorted(_world().entities.items()) if e.identity.occupation == occupation)


def _fight_with(occupation):
    """The orc's fight with a townsperson, and the shipped body standing by."""
    ContentWarmupService.warmup()
    orc = _compiled(ATTACKER, "orc_brute", (0.0, 0.0))
    victim = _compiled(VICTIM, "village_worker", (1.0, 0.0))
    struck = dataclasses.replace(orc.combat, last_attacker_id=VICTIM, last_hit_tick=0, last_hit_damage=1, last_hit_attackers=(VICTIM,), last_hit_damages=(1,))
    orc = dataclasses.replace(orc, combat=struck, task=dataclasses.replace(orc.task, work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": VICTIM}))
    orc, victim = _with_hit_record(orc, victim, taken=1), _with_hit_record(victim, orc, dealt=1)

    shipped = _shipped(occupation)
    stand_in = _compiled(HOLDER, KINDS[occupation][0], HOLDER_AT)
    holder = dataclasses.replace(shipped, id=HOLDER, navigation=stand_in.navigation,
                                 identity=dataclasses.replace(shipped.identity, personality=stand_in.identity.personality))
    return make_state(entities=[orc, victim, holder], tick=1, seed=SEED, world_time=1200)


def _without_the_id(state):
    holder = state.entities[HOLDER]
    properties = {k: v for k, v in holder.identity.properties.items() if k != "archetype_id"}
    holder = dataclasses.replace(holder, identity=dataclasses.replace(holder.identity, properties=properties))
    return dataclasses.replace(state, entities={**state.entities, HOLDER: holder})


def _seen(state):
    body = state.entities[HOLDER]
    return any(d.affected_id == VICTIM for d in body.cognition.memory.dangers), _answering_target(body) is not None


def _run(occupation):
    archetype, faction = KINDS[occupation]

    def check_setup(state, arm):
        properties = state.entities[HOLDER].identity.properties
        expected = archetype if arm == "treatment" else None
        return properties.get("archetype_id") == expected and properties["faction_id"] == faction and state.entities[ATTACKER].task.work_kind == "ENTITY_ACT"

    arms = run_with_control(lambda: _fight_with(occupation), ticks=60, observe=_seen, trace=_seen, stage_treatment=lambda state: state,
                            stage_control=_without_the_id, check_setup=check_setup, seed=SEED, flags=FLAGS)
    return [(any(heard for heard, _ in run.trace), any(working for _, working in run.trace)) for run in (arms.treatment, arms.control)]


def test_a_shipped_hero_sets_out_and_without_its_id_it_does_not():
    (heard, answered), (control_heard, control_answered) = _run("hero")
    assert heard and answered
    assert control_heard and not control_answered


def test_a_shipped_merchant_holds_the_report_and_does_not_set_out():
    (heard, answered), (control_heard, control_answered) = _run("merchant")
    assert heard and not answered
    assert control_heard and not control_answered

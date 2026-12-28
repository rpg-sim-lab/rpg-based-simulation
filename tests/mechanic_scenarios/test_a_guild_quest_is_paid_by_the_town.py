"""TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD, in the real kernel: a body takes a survey at the town hall, walks to its place on its own and is paid
from the holder's treasury. No coin appears or vanishes. Controls: a treasury that cannot pay offers nothing; with the pursuit bid off the quest is held and never paid.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace

import pytest

from src.ai.goals import quest_scorer
from src.core.enums import Faction
from src.core.state import BuildingState, RegionState
from src.core.strategic import GoalKind
from src.core.treasury import balance, total_coin, treasury_key
from src.engine.place_tax import reward_payer
from src.town.quest_offer import can_take_quest
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import compile_world, run_scenario, run_with_control

pytestmark = [pytest.mark.domain("quest"), pytest.mark.level("mechanic_scenario")]

BODY, HALL, SEED = 1, 100, 42
FLAGS = {"no_frame_pacing": True, "no_replay": True}
KEY = treasury_key(Faction.TOWN_COUNCIL)


def _town(kind: str, gold: float):
    body = make_entity(BODY, kind=kind, pos=(48.0, 50.0), faction=Faction.TOWN_COUNCIL)
    hall = BuildingState(id=HALL, kind="town_hall", position=(50.0, 50.0), hp=500, max_hp=500, functional=True)
    region = RegionState(id="hometown", name="hometown", kind="town", bounds=(0, 0, 120, 120), owner_faction_id=Faction.TOWN_COUNCIL)
    return make_state(entities=[body], seed=SEED, buildings=[hall], regions={region.id: region}, town_center=(50.0, 50.0), global_resources={KEY: gold})


def _quest(state):
    return next((p for p in state.entities[BODY].strategic.projects.values() if p.kind == GoalKind.QUEST), None)


@pytest.mark.parametrize("kind", ["human", "elf"])
def test_only_a_holder_that_can_pay_offers_a_quest(kind):
    taken = run_with_control(
        lambda: _town(kind, 100.0), ticks=30, seed=SEED, flags=FLAGS, observe=_quest, until=lambda s: _quest(s) is not None,
        stage_treatment=lambda s: s, stage_control=lambda s: replace(s, global_resources={KEY: 0.0}),
        check_setup=lambda s, arm: _quest(s) is None)
    assert taken.treatment.observed is not None
    assert taken.control.observed is None  # control: a holder that cannot pay offers nothing


def _never_pursues():
    @contextmanager
    def off():
        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(quest_scorer, "body_quest_bid", lambda *a, **k: 0.0)
            yield
    return off()


@pytest.mark.parametrize("kind", ["human", "elf"])
def test_a_survey_taken_at_the_hall_is_walked_to_and_paid(kind):
    """Nothing is staged but the town. Control: the pursuit goal bids nothing, so the body takes the same quest and is never paid."""
    def paid(state):
        quest = _quest(state)
        return quest is not None and quest.quest_status.name == "REWARDED"

    run = run_with_control(
        lambda: _town(kind, 100.0), ticks=400, seed=SEED, flags=FLAGS, observe=lambda s: s, until=paid,
        stage_treatment=lambda s: s, control_rule_off=_never_pursues, check_setup=lambda s, arm: _quest(s) is None)

    end, unpursued = run.treatment.observed, run.control.observed
    assert paid(end)
    reward = _quest(end).reward.gold
    assert end.global_resources[KEY] == 100.0 - reward
    assert total_coin(end) == total_coin(_town(kind, 100.0))
    assert _quest(unpursued) is not None and not paid(unpursued)


def test_a_body_is_offered_a_quest_at_the_town_hall_of_a_compiled_world():
    """A curious body looks at the places it knows first and visits the hall after: on this seed the quest is held at about tick 164."""
    state = compile_world("frontier_living_world", SEED)
    hall = next(b for b in state.buildings.values() if b.kind == "town_hall" and b.functional)
    holder = reward_payer(state, hall.id)
    body = next(e for _, e in sorted(state.entities.items()) if can_take_quest(e) and e.identity.faction == holder)
    body = replace(body, navigation=replace(body.navigation, position=hall.position, target=None))
    alone = replace(state, entities={body.id: body})  # no other body: a fight would take it away from the hall

    def quest(now):
        return next((p for p in now.entities[body.id].strategic.projects.values() if p.kind == GoalKind.QUEST), None)

    offered = run_scenario(alone, ticks=400, seed=SEED, flags=FLAGS, observe=quest, until=lambda s: quest(s) is not None).observed

    assert offered is not None, f"treasury {balance(state.global_resources, holder)} of {holder}, level {body.identity.evolution_level}"
    assert offered.source_building_id == hall.id
    assert offered.reward.gold <= balance(state.global_resources, holder)

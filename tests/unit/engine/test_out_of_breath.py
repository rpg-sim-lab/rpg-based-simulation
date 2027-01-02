"""A body that has spent its stamina holds the state "out_of_breath": entered below 10 points, left at 30, and without skills while it is held
(TCK-20261228-RUNNING-COSTS-BREATH)."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content.body_states import is_out_of_breath, skills_barred
from src.core.enums import Faction
from src.core.state import StaminaComponent, StatusEffectState
from src.core.updates import EntityUpdate, StaminaUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.blow_choice import blows_ready, known_blows
from src.engine.body_states import held_pace
from src.engine.combat import CombatResolutionSystem
from src.engine.rpg_depth import StaminaService
from src.observability.event_extractor import EventExtractor
from tests.helpers.entities import make_entity, make_state

pytestmark = pytest.mark.domain("substrate")

BODY, TARGET = 1, 2
BREATHLESS = StatusEffectState(kind="out_of_breath", source="stamina_points")
SKILL = "power_strike"


def _body(stamina: float, *, held: bool = False, max_stamina: float = 100.0):
    body = make_entity(BODY, kind="goblin", pos=(1.0, 0.0))
    return replace(body, stamina=StaminaComponent(current=stamina, max_stamina=max_stamina),
                   identity=replace(body.identity, learned_skills={SKILL}),
                   combat=replace(body.combat, status_effects=[BREATHLESS] if held else []))


def _kinds(body) -> list:
    return [effect.kind for effect in body.combat.status_effects]


def _events(before, after) -> list:
    return [(e.event_type, e.payload["state"]) for e in EventExtractor.extract(before, after, StateUpdate()) if e.event_type.startswith("body_state_")]


def _spend(points: float) -> StateUpdate:
    return StateUpdate(entity_updates={BODY: EntityUpdate(entity_id=BODY, stamina_update=StaminaUpdate(current_delta=-points))})


@pytest.mark.parametrize("left, expected", [(10.0, []), (9.0, ["out_of_breath"])])
def test_spending_stamina_enters_below_ten_points(left, expected):
    before = make_state(entities=(_body(100.0),))

    after = ApplyPath.apply_generation(before, _spend(100.0 - left))

    assert _kinds(after.entities[BODY]) == expected
    assert _events(before, after) == [("body_state_entered", kind) for kind in expected]


def test_the_lines_are_points_whatever_the_largest_stamina():
    after = ApplyPath.apply_generation(make_state(entities=(_body(150.0, max_stamina=150.0),)), _spend(140.0))

    assert after.entities[BODY].stamina.current == 10.0 and _kinds(after.entities[BODY]) == []


@pytest.mark.parametrize("stamina, held_after", [(27.0, True), (28.0, False)], ids=["held_at_29", "gone_at_30"])
def test_the_breath_won_back_ends_it_at_thirty(stamina, held_after):
    body = _body(stamina, held=True)
    before = make_state(entities=(replace(body, combat=replace(body.combat, readiness=100.0)),))  # rested: none comes back while the bar is not full

    after = ApplyPath.apply_passive(before)

    assert after.entities[BODY].stamina.current == stamina + 2.0
    assert _kinds(after.entities[BODY]) == (["out_of_breath"] if held_after else [])
    assert _events(before, after) == ([] if held_after else [("body_state_left", "out_of_breath")])


def test_it_is_slow_without_skills_and_told_by_the_held_state():
    spent, rested = _body(5.0, held=True), _body(100.0)

    assert held_pace(spent) == 1.4
    assert skills_barred(spent) and is_out_of_breath(spent)
    assert not skills_barred(rested) and not is_out_of_breath(rested)


@pytest.mark.parametrize("stamina, held", [(0.0, True), (100.0, False)], ids=["tired", "rested"])
def test_a_tired_body_strikes_with_its_full_attack(stamina, held):
    body = _body(stamina, held=held)
    body = replace(body, combat=replace(body.combat, readiness=100.0), identity=replace(body.identity, faction=Faction.MONSTER_HORDE))
    target = make_entity(TARGET, kind="human", faction=Faction.HERO_GUILD, pos=(2.0, 0.0))
    state = make_state(entities=(body, target))

    update = CombatResolutionSystem.resolve_attack(body, target, state)

    assert update.outcome_kind != "REJECTED", update.failure_reason
    assert update.trace["FINAL_ATK_MULT"] == 1.0


@pytest.mark.parametrize("held", [True, False], ids=["out_of_breath", "breath_back"])
def test_no_skill_is_offered_or_legal_while_out_of_breath(held):
    body = _body(30.0, held=held)
    target = make_entity(TARGET, kind="goblin", pos=(2.0, 0.0))
    state = make_state(entities=(body, target))

    offered = [blow.skill.id for blow in blows_ready(known_blows(body), state, body, target) if blow.skill]

    assert offered == ([] if held else [SKILL])
    assert StaminaService.body_can_use_skill(body, 1) is not held, "the check a strike makes when it lands"

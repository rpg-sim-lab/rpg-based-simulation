"""TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN: a body that is slower on its legs expects more blows on the way out, so it turns to fight
a foe it can match sooner than the same body unhurt.

A body and a foe of its kind, side by side on open ground, the real kernel and default flags, midday. The foe has just struck and has chosen this fight; the body
has chosen none. Largest health is 200 for both and a fresh blow of an equal is reckoned at 15 % of it, 30. A foe as fast and already on the body lands
``floor(20 tiles x own ticks a tile / 11)`` blows on the way. The control switches the movement effect of every held state off (pace 1.0)."""
from __future__ import annotations

from contextlib import contextmanager, nullcontext
from dataclasses import replace
from typing import Iterator, NamedTuple, Optional, Sequence, Tuple
from unittest import mock

import pytest

from src.cognition.common_knowledge import danger_fact_key
from src.content_semantics.faction import get_faction_semantics_service
from src.core.builder import V2EntityBuilder
from src.core.held_intent import HeldAction
from src.core.self_model import KnowledgeFact
from src.core.state import (
    AuthoritativeState,
    PersonalityComponent,
    RegionState,
    StatusEffectState,
)
from src.engine import body_states as engine_body_states
from src.engine.decision.danger_reading import read_danger
from src.engine.decision.decide import decide
from tests.helpers.chosen_fight import choosing
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.scenario import Arm, run_scenario, run_with_control
from tests.helpers.staging import at

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("mechanic_scenario")]

KINDS = ("human", "goblin")  # both 1.25 ticks a tile
SIDES = {"human": ("town_council", "goblin_tribe"), "goblin": ("goblin_tribe", "town_council")}  # the body's side, the foe's
START, TICKS = 117, 40  # 40 ticks: the first decision and then three of the foe's blows, 11 ticks apart
LEG = 4  # ticks of one leg of the step off and back: a plain tile takes under two, so the foe can cross it twice
SUBJECT, FOE = 2, 1
HERE, BESIDE, ONE_OFF = (40.0, 40.0), (41.0, 40.0), (42.0, 40.0)
BRAVERY = 0.34  # strike weight 0.48: above the hurt body's flight weight 0.44, under it with the pace off (0.52) and unhurt (0.62)


class Row(NamedTuple):
    tick: int
    hp: int
    foe_hp: int
    position: Tuple[float, float]
    apart: float
    holds: Optional[HeldAction]


def _body(eid: int, kind: str, faction_id: str, position: Tuple[float, float], *, hp: int, injured: bool, readiness: float):
    bucket = get_faction_semantics_service().get_legacy_faction_bucket(faction_id)
    body = (V2EntityBuilder(eid).kind(kind).location(*position)
            .identity(faction=bucket, properties={"species_id": kind, "faction_id": faction_id}, personality=PersonalityComponent(bravery=BRAVERY))
            .lifecycle(active=True).inventory(gold=0)
            .combat(hp=hp, max_hp=200, atk=10, def_stat=0, attack_range=1, alive=True, readiness=readiness).build())
    states = [StatusEffectState(kind="injured", source="health_share")] if injured else []
    return replace(body, combat=replace(body.combat, status_effects=states), stamina=replace(body.stamina, current=body.stamina.max_stamina))


def _believing_high(body, kind: str):
    """``body`` believing its foe's kind highly dangerous, one band above what a body that knows nothing believes."""
    fact = KnowledgeFact(subject=kind, fact_type="danger_rating", details={"danger_level": "high"}, certainty=0.3, source_id="common_knowledge", recorded_tick=0)
    knowledge = replace(body.self_model.knowledge, facts={danger_fact_key(kind): fact})
    return replace(body, self_model=replace(body.self_model, knowledge=knowledge))


def _scene(kind: str, *, hp: int, injured: bool, foe_stronger: bool = False) -> AuthoritativeState:
    side, foe_side = SIDES[kind]
    me = _body(SUBJECT, kind, side, HERE, hp=hp, injured=injured, readiness=100.0)
    me = replace(me, combat=replace(me.combat, last_hit_tick=START, last_attacker_id=FOE, last_hit_attackers=(FOE,), last_hit_damages=(30,),
                                    last_hit_damage=30))
    if foe_stronger:
        me = _believing_high(me, kind)
    foe = choosing(_body(FOE, kind, foe_side, BESIDE, hp=200, injured=False, readiness=0.0), SUBJECT)
    return AuthoritativeState(tick=START, seed=42, entities={FOE: foe, SUBJECT: me}, world_time=DAY_WORLD_TIME,
                              regions={"field": RegionState(id="field", name="Field", bounds=(0, 0, 120, 120))})


def _read(state: AuthoritativeState) -> Row:
    me, foe = state.entities[SUBJECT], state.entities[FOE]
    a, b = me.navigation.position, foe.navigation.position
    intent = me.task.held_intent
    return Row(state.tick, me.combat.hp, foe.combat.hp, a, abs(a[0] - b[0]) + abs(a[1] - b[1]), None if intent is None else intent.action)


@contextmanager
def _no_movement_effect() -> Iterator[None]:
    real = engine_body_states.body_state_rows
    with mock.patch.object(engine_body_states, "body_state_rows", lambda: tuple(replace(row, pace=1.0) for row in real())):
        yield


def _checked(state: AuthoritativeState, *, band_gap: int, action: HeldAction) -> bool:
    """The staged bands, and what the body's one comparison takes on this state."""
    me = state.entities[SUBJECT]
    reading = read_danger(me, state)
    assert [(t.body.id, t.band_gap) for t in reading.threats] == [(FOE, band_gap)], reading.threats
    decision = decide(me, state, reading)
    assert decision.choice.winner is not None and decision.choice.winner.proposal.action is action, decision.choice
    return True


def _first_decision(rows: Sequence[Row]) -> HeldAction:
    return next(row.holds for row in rows if row.holds is not None)


def _first_strike(rows: Sequence[Row]) -> Optional[int]:
    return next((row.tick for row in rows if row.foe_hp < 200), None)


def _report(name: str, rows) -> None:
    last = rows[-1]
    print(f"{name}: hp={last.hp} foe_hp={last.foe_hp} apart={last.apart} first_strike={_first_strike(rows)} holds={last.holds}")


@pytest.mark.parametrize("kind", KINDS)
def test_a_hurt_body_turns_to_fight_where_the_unhurt_one_and_the_unslowed_one_flee(kind):
    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        with nullcontext() if arm == "treatment" else _no_movement_effect():
            # blows on the way: hurt 1.75 ticks a tile, floor(35 / 11) = 3, loss 90 of 110 left; pace off 1.25, floor(25 / 11) = 2, loss 60
            return _checked(state, band_gap=0, action=HeldAction.STRIKE if arm == "treatment" else HeldAction.FLEE)

    result = run_with_control(lambda: _scene(kind, hp=110, injured=True), ticks=TICKS, observe=_read, trace=_read, stage_treatment=lambda s: s,
                              control_rule_off=_no_movement_effect, check_setup=check_setup)
    hurt, unslowed = result.treatment.trace, result.control.trace

    start = _scene(kind, hp=200, injured=False)
    # blows on the way: unhurt 1.25 ticks a tile, floor(25 / 11) = 2, loss 60 of 200 left
    assert _checked(start, band_gap=0, action=HeldAction.FLEE)
    unhurt = run_scenario(start, ticks=TICKS, observe=_read, trace=_read).trace

    for name, rows in (("hurt", hurt), ("unhurt", unhurt), ("pace off", unslowed)):
        _report(f"{kind} {name}", rows)
    assert _first_decision(hurt) is HeldAction.STRIKE and hurt[-1].foe_hp < 200, hurt
    assert _first_decision(unhurt) is HeldAction.FLEE, unhurt
    assert _first_strike(unhurt) is None or _first_strike(unhurt) > _first_strike(hurt), unhurt
    assert _first_decision(unslowed) is HeldAction.FLEE, unslowed


@pytest.mark.parametrize("kind", KINDS)
def test_a_hurt_body_that_cannot_win_still_flees(kind):
    start = _scene(kind, hp=60, injured=True, foe_stronger=True)
    # blows on the way: hurt, floor(35 / 11) = 3, each 20 % of 200 = 40, loss 120 of 60 left
    assert _checked(start, band_gap=-2, action=HeldAction.FLEE)
    rows = run_scenario(start, ticks=TICKS, observe=_read, trace=_read).trace

    _report(f"{kind} cannot win", rows)
    assert _first_decision(rows) is HeldAction.FLEE, rows
    assert not any(row.holds is HeldAction.STRIKE for row in rows) and rows[-1].foe_hp == 200, rows
    assert abs(rows[-1].position[0] - HERE[0]) + abs(rows[-1].position[1] - HERE[1]) > 1, rows


@pytest.mark.parametrize("kind", KINDS)
def test_a_turned_body_whose_foe_steps_off_and_back_changes_its_action_at_most_once(kind):
    state, rows = _scene(kind, hp=110, injured=True), []
    for stage in (None, at(FOE, ONE_OFF), at(FOE, BESIDE)):
        leg = run_scenario(state, stage=stage, ticks=LEG, observe=_read, trace=_read)
        state, rows = leg.final_state, rows + list(leg.trace)

    held = [row.holds for row in rows if row.holds is not None]
    _report(f"{kind} stepped off and back", rows)
    assert held[0] is HeldAction.STRIKE, rows
    assert sum(1 for before, after in zip(held, held[1:]) if before is not after) <= 1, rows

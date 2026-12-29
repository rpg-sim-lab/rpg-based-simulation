"""What a flight is expected to cost (TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN): own pace against the pursuer's kind, blows only once it
has caught up, one blow guessed from the band. A person is 1.25 ticks a tile and 1.75 injured, a wolf 1.0, a troll 1.75; a way is 20 tiles and a blow comes every 11 ticks."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content.decision_settings import decision_settings
from src.core.decision_bids import ThreatStanding
from src.core.state import StatusEffectState
from src.engine import walking_clock
from src.engine.decision import decide as decide_module
from src.engine.decision.danger_reading import DangerThreat, read_danger
from src.engine.decision.decide import decide
from src.engine.decision.flight_loss import flight_loss
from tests.helpers.entities import make_entity, make_state
from tests.unit.engine.decision.helpers import FOE, ME, fighter, scene, struck
from tests.unit.engine.test_power_judgement import RULES, templates, world  # noqa: F401 (fixtures)

ENGAGED, CLOSING, NEAR = ThreatStanding.ENGAGED, ThreatStanding.CLOSING, ThreatStanding.NEAR
INJURED = StatusEffectState(kind="injured", source="health_share")


def _body(ident, x, *, kind="human", hp=200, hurt=False, reach=1):
    made = make_entity(ident, kind=kind)
    combat = replace(made.combat, hp=hp, max_hp=200, range=reach, status_effects=[INJURED] if hurt else [])
    return replace(made, combat=combat, navigation=replace(made.navigation, position=(float(x), 10.0)))


def _threat(foe, *, distance=1.0, standing=ENGAGED, gap=0):
    return DangerThreat(foe, standing, gap, distance, distance <= 1, False, True)


def _loss(me, *threats, on_me=()):
    state = make_state(entities=[me, *(t.body for t in threats)])
    return flight_loss(me, state, threats, set(on_me), decision_settings())


def test_an_equal_foe_beside_an_unhurt_body_costs_two_blows_and_a_slowed_body_three():
    assert _loss(_body(1, 10), _threat(_body(2, 11))) == pytest.approx(0.3)                                  # 2 x 30 / 200
    assert _loss(_body(1, 10, hp=110, hurt=True), _threat(_body(2, 11))) == pytest.approx(90 / 110)          # 3 x 30 / 110


def test_a_body_that_outruns_its_pursuer_expects_nothing():
    assert _loss(_body(1, 10), _threat(_body(2, 11, kind="troll"))) == 0.0


def test_a_body_that_is_only_near_is_not_after_it():
    assert _loss(_body(1, 10), _threat(_body(2, 11), standing=NEAR)) == 0.0
    assert _loss(_body(1, 10)) == 0.0


@pytest.mark.parametrize("standing", [ENGAGED, CLOSING])
def test_of_two_pursuers_the_worst_counts_whatever_their_order(standing):
    weak, strong = _threat(_body(2, 11), standing=standing, gap=1), _threat(_body(3, 9), standing=standing, gap=-2)
    me = _body(1, 10)
    assert _loss(me, weak, strong) == _loss(me, strong, weak) == pytest.approx(0.4)  # 2 x 40 / 200, not the sum with 2 x 6 / 200


def test_who_struck_last_does_not_change_the_loss():
    threats = (_threat(_body(2, 11)), _threat(_body(3, 9), gap=-1))
    me = _body(1, 10)
    losses = [_loss(replace(me, combat=replace(me.combat, last_hit_attackers=(i,), last_hit_damages=(90,))), *threats) for i in (2, 3)]
    assert losses == [pytest.approx(0.36)] * 2  # 2 x 36 / 200


def test_nothing_about_the_foe_but_its_kind_its_reach_and_its_band_is_read(monkeypatch):
    me, foe = _body(1, 10), _body(2, 11)
    seen = _loss(me, _threat(foe))
    changed = replace(foe, combat=replace(foe.combat, hp=1, atk=90, readiness_speed=50.0, status_effects=[INJURED]))
    monkeypatch.setattr(walking_clock, "carried_weight", lambda entity: 0.0 if entity.id == me.id else walking_clock.carry_capacity(entity))
    assert _loss(me, _threat(changed)) == seen == pytest.approx(0.3)


def test_a_foe_short_of_reach_has_not_caught_up_unless_it_is_on_the_body():
    me, foe = _body(1, 10), _body(2, 12)
    assert _loss(me, _threat(foe, distance=2.0)) == 0.0
    assert _loss(me, _threat(foe, distance=2.0), on_me=(2,)) == _loss(me, _threat(_body(2, 11))) == pytest.approx(0.3)


def test_a_slower_archer_lands_blows_while_the_body_is_inside_its_range():
    assert _loss(_body(1, 10), _threat(_body(2, 11, kind="troll", reach=6))) == pytest.approx(0.3)  # 2 x 30 / 200: 6 x 4.375 = 26 ticks, so the whole way of 25


def test_reading_it_twice_gives_the_same_and_changes_nothing():
    me, threat = _body(1, 10), _threat(_body(2, 11))
    state = make_state(entities=[me, threat.body])
    before = (state.entities[1], state.entities[2])
    assert flight_loss(me, state, (threat,), set(), decision_settings()) == flight_loss(me, state, (threat,), set(), decision_settings())
    assert (state.entities[1], state.entities[2]) == before


@pytest.mark.parametrize("foe_x", [11, 12], ids=["beside", "two_behind"])
def test_a_body_struck_a_moment_ago_flees_the_same_with_its_foe_two_tiles_behind(world, templates, monkeypatch, foe_x):
    for module in ("decision.danger_reading", "decision.decide", "power_judgement"):
        monkeypatch.setattr(f"src.engine.{module}.power_settings", lambda: RULES)
    monkeypatch.setattr(decide_module, "retreat_destination", lambda *a, **k: (1.0, 1.0))
    me = struck(fighter(templates, ME, 10, known=(FOE,)), FOE)
    me = replace(me, identity=replace(me.identity, personality=replace(me.identity.personality, bravery=0.5)),
                 stamina=replace(me.stamina, current=me.stamina.max_stamina))
    state = scene(world, me, fighter(templates, FOE, foe_x))
    decision = decide(me, state, read_danger(me, state))
    assert decision.answers.chance_to_get_away == pytest.approx(1 / 1.3)  # 2 blows x 0.15
    assert decision.choice.winner.proposal.action.value == "FLEE"

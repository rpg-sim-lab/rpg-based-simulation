"""TCK-20261101-A-HOSTILE-ATTACKING-YOU-OUTRANKS-THE-GROUP-SHARED-TARGET.

A hostile that is engaged with the entity (it hit within the engagement hold and is within reach) is the one the defence strike is aimed at, ahead of the group's shared
target (divergence 2.149); a strike is one answer to it, flight the other. The e10 t894 position: shared target 30 and attacker 27 both adjacent, trust 0.8, VANGUARD. The attacker here has MORE hp than the shared target, so hp
(which would have picked the weaker one) cannot be what picks it: only the new term can. The rows assert the PICK, not survival.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.decision_bids import ThreatStanding
from src.core.enums import Faction
from src.core.held_intent import HeldAction
from src.core.models.social import CreatureCard
from src.core.state import AuthoritativeState, GroupRecord
from src.engine.decision.danger_reading import read_danger
from src.engine.engagement_hold import engagement_hold_ticks
from src.engine.tactical import TacticalDecisionSystem

TICK = 900
SHARED, ATTACKER, SECOND = 30, 27, 28


def _monster(eid, at, hp):
    return V2EntityBuilder(eid).kind("monster").location(*at).identity(faction=Faction.MONSTER_HORDE).combat(hp=hp, max_hp=300, readiness=100.0).build()


def _scene(*, attackers=(ATTACKER,), hit_tick=TICK - 1, shared=SHARED, hp=None, at=None):
    hp = {SHARED: 50, ATTACKER: 200, SECOND: 120, **(hp or {})}
    at = {SHARED: (2.0, 1.0), ATTACKER: (1.0, 2.0), SECOND: (0.0, 1.0), **(at or {})}
    leader = V2EntityBuilder(10).kind("human").location(10, 10).identity(faction=Faction.HERO_GUILD).combat(readiness=100.0).build()
    member = (V2EntityBuilder(1).kind("human").location(1, 1).identity(faction=Faction.HERO_GUILD, group_id=100)
              .social(cards=[CreatureCard(subject_id=10, feeling=0.6)]).combat(readiness=100.0, tactical_role="VANGUARD").build())
    if attackers:
        member = replace(member, combat=replace(member.combat, last_attacker_id=attackers[0], last_hit_tick=hit_tick,
                                                last_hit_attackers=tuple(attackers), last_hit_damages=tuple(1 for _ in attackers), last_hit_damage=len(attackers)))
    group = GroupRecord(id=100, leader_id=10, member_ids={1, 10}, shared_target_id=shared, anchor=(5, 5))
    entities = {1: member, 10: leader, **{i: _monster(i, at[i], hp[i]) for i in (SHARED, ATTACKER, SECOND)}}
    return AuthoritativeState(tick=TICK, seed=1, entities=entities, groups={100: group}), member


def _pick(state, member):
    return TacticalDecisionSystem.evaluate_entity_intent(state, member).task.payload_set["target_id"]


def _cornered(monkeypatch):
    monkeypatch.setattr("src.engine.decision.decide.retreat_destination", lambda *a, **k: None)


def test_if_it_strikes_it_strikes_the_attacker_never_the_groups_shared_target():
    state, member = _scene()
    update = TacticalDecisionSystem.evaluate_entity_intent(state, member)
    held = update.task.held_intent_set
    if held is not None and held.action is HeldAction.STRIKE:
        assert held.subject.ids == (ATTACKER,)


def test_a_cornered_member_strikes_its_attacker_not_the_groups_shared_target(monkeypatch):
    _cornered(monkeypatch)
    state, member = _scene()
    assert _pick(state, member) == ATTACKER


def test_between_two_attackers_otherwise_equal_the_groups_shared_target_breaks_the_tie(monkeypatch):
    """An idle shared target starts no fight: it only orders bodies the member is already fighting. Without the group the lower id wins."""
    _cornered(monkeypatch)
    assert _pick(*_scene(attackers=(SECOND, SHARED), hp={SHARED: 120})) == SHARED
    assert _pick(*_scene(attackers=(SECOND, SHARED), hp={SHARED: 120}, shared=None)) == SECOND


def test_when_the_attacker_is_the_shared_target_nothing_changes():
    state, member = _scene(attackers=(SHARED,))
    assert _pick(state, member) == SHARED


def test_the_attacker_comes_first_for_as_long_as_it_is_engaged(monkeypatch):
    """The engagement hold, not the 10-tick window of the tie-break."""
    _cornered(monkeypatch)
    hold = engagement_hold_ticks()
    assert _pick(*_scene(hit_tick=TICK - hold)) == ATTACKER
    state, member = _scene(hit_tick=TICK - hold - 1)
    standings = {t.body.id: t.standing for t in read_danger(member, state).threats}
    assert standings.get(ATTACKER) is not ThreatStanding.ENGAGED


def test_every_attacker_of_a_group_hit_outranks_the_shared_target_then_the_rest_of_the_key_orders_them():
    state, member = _scene(attackers=(ATTACKER, SECOND))
    assert _pick(state, member) == SECOND  # both outrank 30; between them the lower hp (120 against 200) wins
    state, member = _scene(attackers=(SECOND,))
    assert _pick(state, member) == SECOND


def test_adjacency_still_comes_first(monkeypatch):
    _cornered(monkeypatch)
    state, member = _scene(attackers=(ATTACKER, SHARED), at={ATTACKER: (6.0, 6.0)})  # both struck; the first attacker stepped back out of reach
    assert _pick(state, member) == SHARED

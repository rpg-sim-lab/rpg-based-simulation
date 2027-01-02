"""A stranger that swings at me (TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING): a swing I see counts as a hit would, for a body that was no enemy until then. My own swing
permits me nothing."""
from __future__ import annotations

import dataclasses

import pytest

from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.engine.body_verdicts import is_engaged
from src.engine.decision.danger_reading import ThreatStanding, read_danger
from src.engine.hostility import attack_allowed, has_reason_to_fight_wild
from src.engine.legality import LegalityServiceV2
from tests.helpers.entities import make_entity, make_state

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]

ME, STRIKER = 1, 2
TICK = 7
FAR = (80.0, 0.0)


def _swing_at(body_id):
    return ActionRecord("blow", ActionTarget(TargetSort.BODY, body_id), since_tick=TICK - 1, until_tick=TICK + 4)


def _me(*, record=None):
    body = make_entity(ME, kind="human", pos=(0.0, 0.0), hp=100, max_hp=100, readiness=100.0, properties={"faction_id": "town_council", "archetype_id": "adventurer_hero"})
    return dataclasses.replace(body, action=record)


def _stranger(kind, pos=(1.0, 0.0), *, record=None):
    properties = {"faction_id": "town_council", "archetype_id": "village_worker"} if kind == "human" else {"faction_id": "wild_fauna"}
    body = make_entity(STRIKER, kind=kind, pos=pos, hp=100, max_hp=100, readiness=100.0, properties=properties)
    return dataclasses.replace(body, action=record)


def _state(*bodies):
    return make_state(entities=list(bodies), tick=TICK, world_time=1200)


def _may(attacker, target):
    return LegalityServiceV2.verify_attack_legality(attacker, target, _state(attacker, target))[0]


KINDS = pytest.mark.parametrize("kind", ["human", "boar"], ids=["a stranger of no enemy people", "a wild creature"])


@KINDS
def test_a_seen_swing_permits_the_blow_back_before_the_hit_lands(kind: str) -> None:
    me = _me()
    assert not _may(me, _stranger(kind))
    assert _may(me, _stranger(kind, record=_swing_at(ME)))


@KINDS
def test_an_unseen_swing_permits_nothing(kind: str) -> None:
    me, striker = _me(), _stranger(kind, FAR, record=_swing_at(ME))
    assert not attack_allowed(me, striker, False, state=_state(me, striker))


@KINDS
def test_my_own_swing_permits_me_nothing(kind: str) -> None:
    me, stranger = _me(record=_swing_at(STRIKER)), _stranger(kind)
    assert not attack_allowed(me, stranger, False, state=_state(me, stranger))
    assert attack_allowed(stranger, me, False, state=_state(me, stranger)), "the one swung at may answer"


@KINDS
def test_a_seen_swing_engages_me_and_makes_its_striker_a_present_threat(kind: str) -> None:
    me = _me()
    for record, expected in ((None, False), (_swing_at(ME), True)):
        striker = _stranger(kind, record=record)
        assert is_engaged(me, striker, TICK) is expected
        threats = {t.body.id: t for t in read_danger(me, _state(me, striker)).threats}
        assert (STRIKER in threats and threats[STRIKER].standing is ThreatStanding.ENGAGED) is expected


def test_a_wild_creature_that_swings_at_me_is_a_reason_to_fight_it() -> None:
    me = _me()
    for record, expected in ((None, False), (_swing_at(ME), True)):
        striker = _stranger("boar", record=record)
        assert has_reason_to_fight_wild(me, striker, state=_state(me, striker)) is expected

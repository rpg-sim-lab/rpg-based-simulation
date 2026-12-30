"""Bond Synergy (ch02, "Tactical Modifiers"): only a familiar body on the striker's side lends the bonus (TCK-20261229-THE-BODY-BEING-STRUCK-LENDS-NO-ALLY-BONUS)."""
import dataclasses

import pytest

from src.core.models.social import SocialBond
from src.engine.combat import CombatResolutionSystem
from tests.helpers.entities import make_entity, make_state, with_social

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]

STRIKER, STRUCK, OTHER = 1, 2, 3
HUMAN, GOBLIN, WOLF = ("human", "town_council"), ("goblin", "goblin_warband"), ("wolf", "wild_beast_pack")
# striker kind: the kind it strikes
DUELS = {"human": (HUMAN, GOBLIN), "goblin": (GOBLIN, HUMAN)}


def _body(eid, x, y, kind_and_faction):
    kind, faction = kind_and_faction
    return make_entity(eid, kind=kind, pos=(float(x), float(y)), hp=100, max_hp=100, properties={"faction_id": faction})


def _lends(striker, struck, familiar, *others):
    """True when the blow of ``striker`` at ``struck`` takes the bonus while ``striker`` is familiar with the body ``familiar``."""
    striker = with_social(striker, bonds={familiar: SocialBond(target_id=familiar, familiarity=0.8)})
    state = make_state(entities=[striker, struck, *others], tick=100)
    _atk, _def, trace = CombatResolutionSystem._get_tactical_multipliers(striker, struck, state)
    return "BOND_SYNERGY" in trace


@pytest.mark.parametrize("name", sorted(DUELS))
def test_a_familiar_friend_beside_the_striker_lends(name):
    mine, theirs = DUELS[name]
    assert _lends(_body(STRIKER, 10, 10, mine), _body(STRUCK, 11, 10, theirs), OTHER, _body(OTHER, 10, 11, mine))


@pytest.mark.parametrize("name", sorted(DUELS))
def test_the_body_being_struck_lends_nothing(name):
    mine, theirs = DUELS[name]
    assert not _lends(_body(STRIKER, 10, 10, mine), _body(STRUCK, 11, 10, theirs), STRUCK)
    assert not _lends(_body(STRIKER, 10, 10, mine), _body(STRUCK, 11, 10, mine), STRUCK), "not even a body of its own side"


@pytest.mark.parametrize("name", sorted(DUELS))
def test_a_second_familiar_enemy_beside_the_striker_lends_nothing(name):
    mine, theirs = DUELS[name]
    assert not _lends(_body(STRIKER, 10, 10, mine), _body(STRUCK, 11, 10, theirs), OTHER, _body(OTHER, 10, 11, theirs))


@pytest.mark.parametrize("name", sorted(DUELS))
def test_a_familiar_body_of_another_side_lends_nothing(name):
    mine, theirs = DUELS[name]
    assert not _lends(_body(STRIKER, 10, 10, mine), _body(STRUCK, 11, 10, theirs), OTHER, _body(OTHER, 10, 11, WOLF))


@pytest.mark.parametrize("name", sorted(DUELS))
def test_a_body_of_its_own_side_that_the_striker_fights_lends_nothing(name):
    mine, theirs = DUELS[name]
    striker = _body(STRIKER, 10, 10, mine)
    striker = dataclasses.replace(striker, task=dataclasses.replace(striker.task, payload={"action": "ATTACK", "target_id": OTHER}))
    assert not _lends(striker, _body(STRUCK, 11, 10, theirs), OTHER, _body(OTHER, 10, 11, mine))


@pytest.mark.parametrize("name", sorted(DUELS))
def test_a_friend_that_has_just_stepped_up_lends(name):
    mine, theirs = DUELS[name]
    friend = _body(OTHER, 10, 11, mine)
    friend = dataclasses.replace(friend, navigation=dataclasses.replace(friend.navigation, last_position=(10.0, 12.0), last_moved_tick=99))
    assert _lends(_body(STRIKER, 10, 10, mine), _body(STRUCK, 11, 10, theirs), OTHER, friend)


@pytest.mark.parametrize("name", sorted(DUELS))
def test_a_body_of_its_own_side_that_struck_the_striker_a_moment_ago_lends_nothing(name):
    mine, theirs = DUELS[name]
    striker = _body(STRIKER, 10, 10, mine)
    striker = dataclasses.replace(striker, combat=dataclasses.replace(striker.combat, last_hit_tick=95, last_hit_attackers=(OTHER,)))
    assert not _lends(striker, _body(STRUCK, 11, 10, theirs), OTHER, _body(OTHER, 10, 11, mine))


@pytest.mark.parametrize("name", sorted(DUELS))
def test_a_body_of_its_own_side_that_the_striker_struck_a_moment_ago_lends_nothing(name):
    mine, theirs = DUELS[name]
    friend = _body(OTHER, 10, 11, mine)
    friend = dataclasses.replace(friend, combat=dataclasses.replace(friend.combat, last_hit_tick=95, last_hit_attackers=(STRIKER,)))
    assert not _lends(_body(STRIKER, 10, 10, mine), _body(STRUCK, 11, 10, theirs), OTHER, friend)


@pytest.mark.parametrize("name", sorted(DUELS))
def test_a_dead_friend_lends_nothing(name):
    mine, theirs = DUELS[name]
    friend = _body(OTHER, 10, 11, mine)
    friend = dataclasses.replace(friend, combat=dataclasses.replace(friend.combat, alive=False))
    assert not _lends(_body(STRIKER, 10, 10, mine), _body(STRUCK, 11, 10, theirs), OTHER, friend)


def test_a_body_of_a_trusted_other_faction_lends():
    assert _lends(_body(STRIKER, 10, 10, HUMAN), _body(STRUCK, 11, 10, GOBLIN), OTHER, _body(OTHER, 10, 11, ("human", "merchant_league")))


@pytest.mark.parametrize(("friends_party", "lends"), [(7, True), (8, False), (None, False)])
def test_a_party_member_of_a_faction_without_ties_lends(friends_party, lends):
    """The two factions have no trust in the data, so only the shared party makes the difference."""
    def in_party(body, party):
        return dataclasses.replace(body, identity=dataclasses.replace(body.identity, group_id=party))
    striker = in_party(_body(STRIKER, 10, 10, HUMAN), 7)
    friend = in_party(_body(OTHER, 10, 11, ("dwarf", "dwarven_mine_clan")), friends_party)
    assert _lends(striker, _body(STRUCK, 11, 10, GOBLIN), OTHER, friend) is lends

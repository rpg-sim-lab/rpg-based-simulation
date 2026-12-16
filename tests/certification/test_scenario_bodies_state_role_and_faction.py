"""The certification builders state the role and faction every body had under the builder default (item 8 stage 8a0).

Monster bodies keep role HERO: that is the value the default gave them, listed for R3, not changed here."""
from src.certification.scenarios import ArenaInjector, GameplayInjector, PressureInjector
from src.core.enums import EntityRole, Faction
from src.core.state import AuthoritativeState

BASE = AuthoritativeState(tick=0, seed=1, entities={})


def _pairs(state):
    return {eid: (int(e.identity.role), int(e.identity.faction)) for eid, e in state.entities.items()}


def test_a_stated_faction_builds_as_before():
    assert _pairs(ArenaInjector.build_progression_test(BASE)) == {1: (EntityRole.HERO, Faction.HERO_GUILD), 2: (EntityRole.HERO, Faction.MONSTER_HORDE)}
    assert _pairs(ArenaInjector.build_quest_battle(BASE)) == {11: (EntityRole.HERO, Faction.HERO_GUILD), 12: (EntityRole.MONSTER, Faction.MONSTER_HORDE)}


def test_bodies_that_stated_neither_build_as_hero_of_the_guild():
    assert set(_pairs(PressureInjector.inject_entities(BASE, 3)).values()) == {(0, 0)}
    for state in (GameplayInjector.build_movement_test(BASE), GameplayInjector.build_harvest_test(BASE), GameplayInjector.build_integrated_loop(BASE)):
        assert _pairs(state) == {1: (0, 0)}

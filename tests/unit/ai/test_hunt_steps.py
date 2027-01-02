"""Decision 44 (commit iii, second half): the hunger need opens a way by scavenging a carcass or hunting, for a body whose diet includes meat.

Real corpus kinds stand in (wolf: meat-only, medium power; goblin: believed low danger, so a medium wolf can overcome it). Stage order and
relations only: the order the steps are tried in, what each points at, and that a fed subject stops.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

import src.core.registries  # noqa: F401
from src.ai.goals.base import OpeningStepKind
from src.ai.goals.opening_steps import first_open_step, opening_steps
from src.ai.goals.scorers import EatScorer
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.core.state import AuthoritativeState, CorpseState, ItemStack, ResourceNodeState
from src.cognition.common_knowledge import default_self_model
from src.engine import behavior_consumers
from tests.helpers.clock import DAY_WORLD_TIME


@pytest.fixture(scope="module", autouse=True)
def _consumers():
    from src.content.repository import CatalogRepository

    repo = CatalogRepository("data/content")
    repo.load_all()
    behavior_consumers.configure_behavior_consumers(repo)
    yield
    behavior_consumers.reset_behavior_consumers()


def _kind(eid, species, pos, faction, hunger=0.0):
    return (V2EntityBuilder(eid).kind(species).location(*pos)
            .identity(role=EntityRole.MONSTER, faction=faction, properties={"species_id": species})
            .combat(hp=100, max_hp=100, attack_range=1, readiness=100.0, alive=True).lifecycle(active=True)
            .biological(hunger=hunger).replace_self_model(default_self_model()).build())

# 2026-12-07, owner yes #1045 7487080622 (S2a fixture batch): the readers choose among the places the body KNOWS, so the body here knows the berry thicket (and the wood node in the harvest test), which it stands 2 tiles from, at (12, 10) against (10, 10) (inside the perception radius, in sight);
# the sign is what node_sign produces. Nothing else about the scene or any assertion changes.
def _knowing(entity, state):
    from src.content.perception_settings import perception_settings
    from src.core.cognition import KnownPlace
    from src.engine.known_places import node_sign, with_known_places
    settings = perception_settings()
    return with_known_places(entity, [KnownPlace(f"node:{n.id}", n.kind, n.position, int(state.tick), node_sign(n, settings)) for n in state.resource_nodes.values()], 8)



def _state(*entities, corpses=(), nodes=()):
    return AuthoritativeState(world_time=DAY_WORLD_TIME, tick=5, seed=1, entities={e.id: e for e in entities}, corpses={c.id: c for c in corpses},
                              resource_nodes={n.id: n for n in nodes})


def _wolf(hunger=60.0):
    return _kind(1, "wolf", (10.0, 10.0), Faction.NEUTRAL, hunger)


def _goblin(pos=(10.0, 13.0)):
    return _kind(2, "goblin", pos, Faction.TOWN_COUNCIL)


def _carcass(pos=(10.0, 15.0), items=(ItemStack("raw_meat", 2),), dead=3):
    return CorpseState(id=1000000 + dead, original_entity_id=dead, position=pos, items=list(items), decay_tick=100)

# 2026-12-07, owner yes #1045 7487299303 (S2a fixture batch 2): scavenging reads the carcasses the body KNOWS, keyed by the dead body's kind, so each scene adds the dead goblin the corpse names (alive False, at the corpse's tile: dead
# bodies stay in the state) and the wolf has sighted the carcass from where it stands (its own tile (10, 10), the carcasses 5 to 9 tiles away, inside the perception radius); the known place is built by the real carcass_kind /
# carcass_sign, so the key is the one the writer produces. Nothing else about a scene or any assertion changes.
def _dead_goblin(eid, pos):
    dead = _kind(eid, "goblin", pos, Faction.TOWN_COUNCIL)
    return replace(dead, combat=replace(dead.combat, alive=False))


def _sighted(entity, state):
    from src.content.perception_settings import perception_settings
    from src.core.cognition import KnownPlace
    from src.engine.known_places import carcass_kind, carcass_sign, with_known_places
    settings = perception_settings()
    return with_known_places(entity, [KnownPlace(f"carcass:{c.id}", carcass_kind(state, c), c.position, int(state.tick), carcass_sign(settings, c, entity)) for c in state.corpses.values()], 8)



def test_a_meat_eater_with_no_food_node_scavenges_a_carcass_before_it_hunts():
    wolf, goblin, carcass = _wolf(), _goblin(), _carcass()
    state = _state(wolf, goblin, _dead_goblin(3, carcass.position), corpses=[carcass])
    step = first_open_step(_sighted(wolf, state), state)
    assert step.kind is OpeningStepKind.SCAVENGE and step.target_id == str(carcass.id) and step.target_pos == carcass.position


def test_with_no_carcass_it_hunts_the_creature_it_appraises_as_prey_and_names_it_as_a_typed_target():
    wolf, goblin = _wolf(), _goblin()
    step = first_open_step(wolf, _state(wolf, goblin))
    assert step.kind is OpeningStepKind.HUNT and step.target_entity_id == goblin.id
    goal = EatScorer().score(wolf, _state(wolf, goblin))
    assert goal.opening_step is OpeningStepKind.HUNT and goal.target_entity_id == goblin.id


def test_a_fed_subject_stops_hunting_because_predation_needs_hunger():
    goblin = _goblin()
    hunting = first_open_step(_wolf(hunger=60.0), _state(_wolf(hunger=60.0), goblin))
    fed = first_open_step(_wolf(hunger=0.0), _state(_wolf(hunger=0.0), goblin))
    assert hunting.kind is OpeningStepKind.HUNT and (fed is None or fed.kind is not OpeningStepKind.HUNT)


def test_it_never_hunts_what_it_cannot_overcome_or_its_own_species_and_never_scavenges_its_own_kind():
    wolf = _wolf()
    orc = _kind(2, "orc", (10.0, 13.0), Faction.TOWN_COUNCIL)  # believed high danger: a medium wolf cannot overcome it
    assert all(not s.available or s.kind is not OpeningStepKind.HUNT for s in opening_steps(wolf, _state(wolf, orc)))
    pack = _kind(2, "wolf", (10.0, 13.0), Faction.TOWN_COUNCIL)
    assert all(not s.available or s.kind is not OpeningStepKind.HUNT for s in opening_steps(wolf, _state(wolf, pack)))
    dead_wolf = _kind(3, "wolf", (10.0, 15.0), Faction.TOWN_COUNCIL)
    dead_wolf = replace(dead_wolf, combat=replace(dead_wolf.combat, alive=False))
    assert all(not s.available or s.kind is not OpeningStepKind.SCAVENGE for s in opening_steps(wolf, _state(wolf, dead_wolf, corpses=[_carcass()])))


def test_a_meat_only_body_does_not_forage_berries_but_a_person_does():
    berries = ResourceNodeState(id=10, kind="berry_thicket", position=(12.0, 10.0), yields_item="wild_berries",
                                remaining_charges=4, max_charges=8, required_ticks=8, cooldown_remaining=0)
    wolf, person = _wolf(), _kind(4, "human", (10.0, 10.0), Faction.HERO_GUILD, 60.0)
    state_w, state_p = _state(wolf, nodes=[berries]), _state(person, nodes=[berries])
    assert all(not s.available or s.kind is not OpeningStepKind.FORAGE for s in opening_steps(_knowing(wolf, state_w), state_w))
    assert first_open_step(_knowing(person, state_p), state_p).kind is OpeningStepKind.FORAGE


def test_a_leashed_animal_hunts_and_scavenges_only_within_its_own_range():
    """A territorial animal is returned home every tick past its leash, so a target out there could never be reached: it ignores a carcass
    outside its range and goes for one inside it (and the same for a creature to hunt)."""
    wolf = _wolf()
    wolf = replace(wolf, navigation=replace(wolf.navigation, home_position=(10.0, 10.0), leash_radius=8.0))
    outside = _carcass(pos=(10.0, 19.0))  # nine tiles from home: beyond the leash, though within scavenge reach
    inside = _carcass(pos=(10.0, 17.0), dead=4)
    only_outside = _state(wolf, _dead_goblin(3, outside.position), corpses=[outside])
    # 2026-12-08, owner yes #1045 7502872778 (S2a batch 5): the carcass outside the range is still not scavenged; with every known-way step closed the only open step is SEARCH (the last step), inside the wolf's range.
    assert [s.kind for s in opening_steps(_sighted(wolf, only_outside), only_outside) if s.available] == [OpeningStepKind.SEARCH]
    both = _state(wolf, _dead_goblin(3, outside.position), _dead_goblin(4, inside.position), corpses=[outside, inside])
    step = first_open_step(_sighted(wolf, both), both)
    assert step.kind is OpeningStepKind.SCAVENGE and step.target_id == str(inside.id)
    far_goblin = _goblin(pos=(10.0, 19.0))
    assert all(not s.available or s.kind is not OpeningStepKind.HUNT for s in opening_steps(wolf, _state(wolf, far_goblin)))
    assert first_open_step(wolf, _state(wolf, _goblin(pos=(10.0, 14.0)))).kind is OpeningStepKind.HUNT


def test_a_meat_only_body_does_not_harvest_a_berry_thicket_through_the_generic_harvest_goal():
    """The leak the measurement found: a wolf harvested a berry node (13 berries at once) through the plain HARVESTING goal, not the forage way."""
    from src.ai.goals.scorers import HarvestScorer

    berries = ResourceNodeState(id=10, kind="berry_thicket", position=(12.0, 10.0), yields_item="wild_berries",
                                remaining_charges=4, max_charges=8, required_ticks=8, cooldown_remaining=0)
    wood = ResourceNodeState(id=11, kind="wood_node", position=(12.0, 10.0), yields_item="wood",
                             remaining_charges=4, max_charges=8, required_ticks=8, cooldown_remaining=0)
    wolf, person = _wolf(), _kind(4, "human", (10.0, 10.0), Faction.HERO_GUILD, 60.0)
    st_wb, st_pb, st_ww = _state(wolf, nodes=[berries]), _state(person, nodes=[berries]), _state(wolf, nodes=[wood])
    assert HarvestScorer().score(_knowing(wolf, st_wb), st_wb).utility == 0.0
    assert HarvestScorer().score(_knowing(person, st_pb), st_pb).utility > 0.0
    assert HarvestScorer().score(_knowing(wolf, st_ww), st_ww).utility == 0.0
    st_pw = _state(person, nodes=[wood])
    assert HarvestScorer().score(_knowing(person, st_pw), st_pw).utility > 0.0

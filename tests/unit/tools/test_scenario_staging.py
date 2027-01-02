"""The staging steps and run readers of tests/helpers (staging.py, scenario.py, clock.py): helper behaviour only."""
from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole
from src.content.perception_settings import perception_settings
from src.core.state import AuthoritativeState, ResourceNodeState
from src.domains.world_emergence.schema import WorldEvent, WorldEventCategory
from src.engine import known_places
from src.engine.checkpoint import CanonicalStateHasher
from src.worldbuilding.compiler import _load_class_table
from tests.helpers import staging
from tests.helpers.clock import DAWN_WORLD_TIME, NIGHT_WORLD_TIME
from tests.helpers.no_born_traits import no_born_traits
from tests.helpers.scenario import body_events, compile_world, delta, occurs_within, run_scenario, run_with_control
from tests.helpers.staging import add_body, at, at_time, pick_body, place_food, remove_nodes, stage, with_needs

pytestmark = [pytest.mark.domain("substrate"), pytest.mark.level("unit")]

SMALL = "mechanic_scenario_combat_judgement_withdrawal"  # one goblin, one orc
TOWNS = "frontier_living_world"


@pytest.fixture(scope="module")
def small() -> AuthoritativeState:
    return compile_world(SMALL)


@pytest.fixture(scope="module")
def towns() -> AuthoritativeState:
    return compile_world(TOWNS)


def _free_tiles(state, region, count):
    xmin, ymin, xmax, ymax = region.bounds
    tiles = [(float(x), float(y)) for x in range(xmin, xmax + 1) for y in range(ymin, ymax + 1)
             if staging._free_for_body(state, (float(x), float(y)))]
    return tiles[:count]


def _spot(state, count=1, kind=None):
    region = next(r for r in state.regions.values() if kind is None or r.kind == kind)
    return region, _free_tiles(state, region, count)


def _hand_built() -> AuthoritativeState:
    hero = V2EntityBuilder(1).location(10.0, 10.0).identity(role=EntityRole.HERO).build()
    node = ResourceNodeState(id=1000, kind="berry_thicket", position=(30.0, 30.0), yields_item="berry",
                             remaining_charges=1, max_charges=3, required_ticks=10)
    return AuthoritativeState(tick=0, seed=42, world_time=0, entities={1: hero}, resource_nodes={1000: node})


def test_every_step_returns_a_new_state_and_leaves_its_input_alone(small):
    orc = pick_body(small, species="orc")
    _, (spot,) = _spot(small)
    before = CanonicalStateHasher.get_hash(small)
    steps = [with_needs(orc, hunger=90.0), at(orc, spot), at_time(NIGHT_WORLD_TIME), add_body(SMALL, "orc", spot),
             place_food("berry_thicket", spot, 2, world_id=TOWNS)]
    for step in steps:
        assert CanonicalStateHasher.get_hash(step(small)) != before
        assert CanonicalStateHasher.get_hash(small) == before


def test_every_step_says_it_touches_only_the_setup_state():
    for step in (stage, add_body, with_needs, at, at_time, place_food, remove_nodes):
        assert "etup state before tick 0 only" in step.__doc__, step.__name__


def test_pick_body_filters_by_species_and_raises_when_none(small):
    assert small.entities[pick_body(small, species="goblin")].kind == "goblin"
    with pytest.raises(LookupError):
        pick_body(small, species="dragon")


def test_added_body_has_the_fields_the_compile_path_sets():
    with no_born_traits():  # the two bodies differ by their number, and a trait is drawn by the number
        small = compile_world(SMALL)
        region, (spot,) = _spot(small)
        state = add_body(SMALL, "orc", spot)(small)
    added = state.entities[small.next_entity_id]
    compiled = small.entities[pick_body(small, species="orc")]
    assert (added.kind, added.identity.role, added.identity.faction, added.identity.occupation) == \
           (compiled.kind, compiled.identity.role, compiled.identity.faction, compiled.identity.occupation)
    for name in ("hp", "max_hp", "atk", "def_stat", "range", "readiness", "alive"):
        assert getattr(added.combat, name) == getattr(compiled.combat, name), name
    assert added.inventory == compiled.inventory and added.self_model == compiled.self_model
    assert {k: v for k, v in added.properties.items() if k != "spawn_region"} == \
           {k: v for k, v in compiled.properties.items() if k != "spawn_region"}
    assert added.identity.class_id in (_load_class_table().get(added.identity.occupation) or ["NOVICE"])  # the compiler's pool
    assert added.navigation.position == spot and added.navigation.region_id == region.id


def test_bodies_that_were_already_there_equal_a_plain_compile(small):
    region, (spot,) = _spot(small)
    widened = staging._compile_with_one_more(SMALL, "orc", region.id, small.seed, staging.DEFAULT_WORLDS_DIR)
    staged = add_body(SMALL, "orc", spot)(small)
    plain = compile_world(SMALL)
    assert sorted(widened.entities) == sorted(plain.entities) + [max(plain.entities) + 1]
    for body_id, body in plain.entities.items():
        assert widened.entities[body_id] == body
        assert staged.entities[body_id] == body


def test_two_adds_take_distinct_ids_and_advance_the_next_id(small):
    _, (first, second) = _spot(small, count=2)
    state = stage(add_body(SMALL, "orc", first), add_body(SMALL, "orc", second))(small)
    ids = [small.next_entity_id, small.next_entity_id + 1]
    assert [state.entities[i].navigation.position for i in ids] == [first, second]
    assert [state.entities[i].id for i in ids] == ids
    assert state.next_entity_id == ids[-1] + 1
    assert add_body(SMALL, "goblin", _free_tiles(state, _spot(state)[0], 1)[0])(state).next_entity_id == ids[-1] + 2


def test_an_earlier_step_survives_add_body(small):
    orc = pick_body(small, species="orc")
    _, (spot,) = _spot(small)
    state = stage(with_needs(orc, hunger=91.0), add_body(SMALL, "orc", spot))(small)
    assert state.entities[orc].biological.hunger == 91.0


def test_add_body_draws_with_the_incoming_seed():
    state = compile_world(SMALL, seed=7)
    region, (spot,) = _spot(state)
    added = add_body(SMALL, "orc", spot)(state).entities[state.next_entity_id]
    by_seed = {seed: staging._compile_with_one_more(SMALL, "orc", region.id, seed, staging.DEFAULT_WORLDS_DIR) for seed in (7, 42)}
    assert added.identity.personality == by_seed[7].entities[max(by_seed[7].entities)].identity.personality
    assert added.identity.personality != by_seed[42].entities[max(by_seed[42].entities)].identity.personality


def test_add_body_refuses_an_undeclared_species_and_a_taken_tile(small):
    _, (spot,) = _spot(small)
    with pytest.raises(ValueError, match=f"{SMALL}.*goblin.*orc"):
        add_body(SMALL, "dragon", spot)(small)
    with pytest.raises(ValueError, match="living body"):
        add_body(SMALL, "orc", small.entities[pick_body(small)].navigation.position)(small)


def test_added_body_in_a_town_is_counted_there_and_knows_it_from_the_new_tile(towns):
    _, (spot,) = _spot(towns, kind="TOWN")
    state = add_body(TOWNS, "human", spot)(towns)
    added = state.entities[towns.next_entity_id]
    assert added.id in state.town_entity_ids
    known = set(added.cognition.memory.spatial.known_places)
    assert known and known <= {p.place_id for p in known_places.starting_places(state, added)}


def test_with_needs_rejects_a_field_biological_does_not_have():
    with pytest.raises(ValueError, match="thirst"):
        with_needs(1, thirst=1.0)(_hand_built())


def test_clock_night_time_is_the_first_night_tick():
    from src.core.calendar import NIGHT_START_TICK

    assert NIGHT_WORLD_TIME == NIGHT_START_TICK
    assert at_time(NIGHT_WORLD_TIME)(_hand_built()).world_time == NIGHT_WORLD_TIME
    assert at_time(DAWN_WORLD_TIME)(_hand_built()).world_time == DAWN_WORLD_TIME


def test_place_food_breaks_ties_by_distance_then_x_then_y():
    state = _hand_built()
    near = (10.0, 10.0)  # the hero stands on it
    for expected in [(9.0, 10.0), (10.0, 9.0), (10.0, 11.0), (11.0, 10.0), (8.0, 10.0)]:
        placed = place_food("berry_thicket", near, 2)(state)
        node = placed.resource_nodes[state.next_node_id]
        assert node.position == expected and node.remaining_charges == 2 and node.max_charges == 3
        assert place_food("berry_thicket", near, 2)(state).resource_nodes[state.next_node_id].position == expected
        state = replace(state, blocked_tiles=state.blocked_tiles | {(int(expected[0]), int(expected[1]))})


def test_place_food_needs_a_node_to_copy():
    with pytest.raises(ValueError, match="no compiled"):
        place_food("no_such_kind", (1.0, 1.0), 1)(_hand_built())


def test_remove_nodes_removes_the_nodes_and_the_memory_of_them():
    state = _hand_built()
    patch = state.resource_nodes[1000]
    ore = replace(patch, id=1001, kind="ore_vein", position=(40.0, 40.0), yields_item="iron_ore")
    nodes = {1000: patch, 1001: ore}
    remembered = [known_places.KnownPlace(f"node:{n.id}", n.kind, n.position, 0, known_places.node_sign(n, perception_settings()))
                  for n in nodes.values()]
    hero = known_places.with_known_places(state.entities[1], remembered, perception_settings().known_places_per_kind)
    state = replace(state, entities={1: hero}, resource_nodes=nodes)

    assert sorted(state.entities[1].cognition.memory.spatial.known_places) == ["node:1000", "node:1001"]  # or the check below is empty
    removed = remove_nodes("berry_thicket")(state)
    assert sorted(removed.resource_nodes) == [1001]
    assert sorted(removed.entities[1].cognition.memory.spatial.known_places) == ["node:1001"]


def test_trace_has_one_entry_per_tick_and_until_stops_at_the_first_match():
    full = run_scenario(_hand_built(), ticks=5, observe=lambda s: s.tick, trace=lambda s: s.tick)
    assert full.trace == (1, 2, 3, 4, 5) and full.ticks == 5 and full.first_tick is None
    stopped = run_scenario(_hand_built(), ticks=5, observe=lambda s: s.tick, trace=lambda s: s.tick, until=lambda s: s.tick >= 3)
    assert stopped.trace == (1, 2, 3) and stopped.ticks == 3 and stopped.first_tick == 3 and stopped.observed == 3
    never = run_scenario(_hand_built(), ticks=2, observe=lambda s: s.tick, until=lambda s: False)
    assert never.first_tick is None and never.ticks == 2 and never.trace == ()


def test_run_with_control_passes_trace_and_until_to_both_arms():
    result = run_with_control(_hand_built, ticks=3, observe=lambda s: s.tick, stage_treatment=at_time(DAWN_WORLD_TIME),
                              check_setup=lambda s, arm: s.world_time == (DAWN_WORLD_TIME if arm == "treatment" else 0),
                              trace=lambda s: s.tick, until=lambda s: s.tick >= 2)
    assert result.treatment.trace == result.control.trace == (1, 2)


def test_delta_reads_the_field_it_is_given():
    run = run_scenario(_hand_built(), ticks=3, observe=lambda s: s.tick)
    assert delta(run, lambda s: s.tick) == 3
    assert delta(run, lambda s: len(s.entities)) == 0


def test_occurs_within_looks_at_the_first_ticks_only_and_refuses_an_empty_question():
    run = run_scenario(_hand_built(), ticks=3, observe=lambda s: s.tick, trace=lambda s: s.tick)
    assert occurs_within(run, lambda t: t == 3, ticks=3)
    assert not occurs_within(run, lambda t: t == 3, ticks=2)
    with pytest.raises(ValueError, match="traced 3"):
        occurs_within(run, lambda t: t == 9, ticks=4)
    with pytest.raises(ValueError, match="trace="):
        occurs_within(run_scenario(_hand_built(), ticks=1, observe=lambda s: s.tick), lambda t: True, ticks=1)


def test_body_events_filters_by_category_and_subject():
    wanted = WorldEvent(category=WorldEventCategory.ENTITY_DEATH, tick=1, subject="1")
    others = [WorldEvent(category=WorldEventCategory.ENTITY_DEATH, tick=1, subject="2"),
              WorldEvent(category=WorldEventCategory.NEAR_DEATH, tick=1, subject="1")]
    state = replace(_hand_built(), recent_world_events=[wanted, *others])
    assert body_events(state, 1, WorldEventCategory.ENTITY_DEATH) == (wanted,)

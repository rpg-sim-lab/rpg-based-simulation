"""A territorial body's land through the real kernel (Bible 04 section 15): a hunt off the land is not broken off, a home moves only when the land stopped feeding the body and never
into a settlement, a refused meal writes nothing, a moved home survives a save, danger on the rounds is answered, and a newborn walks its own rounds.

The bodies are wolves (and, for the moved home and the hunt, cave spiders too) of the compiled world, on calm land with no building and no resource node; each arm differs from its control in one thing.
"""
from __future__ import annotations

import pickle
from dataclasses import replace

import pytest

from src.content.perception_settings import perception_settings
from src.core.calendar import TICKS_PER_DAY
from src.core.cognition import KnownPlace
from src.core.fight import FightOpponent, FightRecord
from src.core.models.inventory import ItemStack
from src.core.models.world_records import CorpseState
from src.core.movement_modes import MovementMode
from src.core.pregnancy import PregnancyState
from src.core.species import species_of
from src.core.strategic import GoalKind
from src.domains.world_emergence.schema import WorldEventCategory
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.known_places import is_settlement, node_sign
from src.engine.own_land import land_of
from src.engine.spatial_query import SpatialQueryService
from tests.helpers.clock import DAWN_WORLD_TIME
from tests.helpers.scenario import compile_world, run_scenario
from tests.helpers.swing import one_tick_swings

pytestmark = [pytest.mark.domain("world"), pytest.mark.level("mechanic_scenario")]

WORLD, SEED = "frontier_living_world", 42
HUNGRY, MEAT = 85.0, "raw_meat"
KINDS = ["wolf", "spider"]
PREY = {"wolf": "goblin_scout", "spider": "wild_small_plant_eater"}   # what each believes it can overcome and eat
CARCASS_ID, DEAD_ID = 1_000_000, 999_999
MEAL_WINDOW = 80
HUNT_WINDOW = 300   # a chase: prey flees, a spider was seen to kill about 120 ticks in


def _of_kind(state, kind):
    return [e for e in sorted(state.entities.values(), key=lambda e: e.id) if species_of(e) == kind]


def _of_archetype(state, archetype):
    return next(e for e in sorted(state.entities.values(), key=lambda e: e.id) if e.identity.properties.get("archetype_id") == archetype)


def _wolves(state):
    return _of_kind(state, "wolf")


def _bare(state, *bodies):
    """The world with only ``bodies``, on calm land with nothing to eat and nothing lying about."""
    calm = {region_id: replace(region, hazard_level=0.0) for region_id, region in state.regions.items()}
    return replace(state, entities={b.id: b for b in bodies}, buildings={}, building_tiles={}, resource_nodes={}, ground_items={}, corpses={},
                   regions=calm, world_time=DAWN_WORLD_TIME)


def _put(body, position, *, hunger=0.0, fed_tick=None, items=()):
    navigation = replace(body.navigation, position=position, target=None, home_fed_tick=body.navigation.home_fed_tick if fed_tick is None else fed_tick)
    return replace(body, navigation=navigation, biological=replace(body.biological, hunger=hunger),
                   inventory=replace(body.inventory, items=[ItemStack(item_id, 2) for item_id in items]))


def _away(body, state):
    """A tile two radii from home that is not in a settlement (two radii west of the wolves' home lies the trading town), trying first toward the middle of the map."""
    (hx, hy), radius = land_of(body)
    xs = [e.navigation.position[0] for e in state.entities.values()]
    inward = 2.0 * radius if hx < sum(xs) / len(xs) else -2.0 * radius
    for tile in ((hx + inward, hy), (hx - inward, hy), (hx, hy + 2.0 * radius), (hx, hy - 2.0 * radius)):
        region = SpatialQueryService.get_region_at(state, tile)
        if region is None or not is_settlement(region, perception_settings()):
            return tile
    raise AssertionError("no tile off the land outside a settlement")


def _a_settlement_tile(state, home, radius):
    settings = perception_settings()
    for dx in range(0, 200, 2):
        for dy in range(0, 200, 2):
            tile = (float(dx), float(dy))
            region = SpatialQueryService.get_region_at(state, tile)
            if region is not None and is_settlement(region, settings) and abs(dx - home[0]) + abs(dy - home[1]) > radius:
                return tile
    raise AssertionError("no settlement tile off the land")


def _meal_scene(*, source, days_unfed, kind="wolf", settlement=False, food=MEAT):
    """A hungry body of ``kind`` off its land beside its one meal: a carcass, or meat (or ``food``) it carries."""
    world = compile_world(WORLD, SEED)
    wolf = _of_kind(world, kind)[0]
    home, radius = land_of(wolf)
    spot = _a_settlement_tile(world, home, radius) if settlement else _away(wolf, world)
    wolf = _put(wolf, spot, hunger=HUNGRY, fed_tick=world.tick - days_unfed * TICKS_PER_DAY, items=(food,) if source == "carried" else ())
    state = _bare(world, wolf)
    if source == "carcass":
        carcass = CorpseState(id=CARCASS_ID, original_entity_id=DEAD_ID, position=(spot[0] + 1.0, spot[1]), items=[ItemStack(MEAT, 2)], decay_tick=state.tick + 4 * MEAL_WINDOW)
        state = replace(state, corpses={CARCASS_ID: carcass})
    return state, wolf.id, home


def _run_meal(state, body_id, ticks=MEAL_WINDOW):
    def read(s):
        return [e for e in s.recent_world_events if e.category == WorldEventCategory.HOME_MOVED and e.subject == str(body_id)]

    return run_scenario(state, ticks=ticks, seed=SEED, observe=lambda s: s.entities[body_id], trace=read)


def _ate(run):
    return run.observed.biological.hunger < HUNGRY


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("source", ["carcass", "carried"])
def test_a_meal_off_land_that_stopped_feeding_moves_the_home_and_one_that_still_feeds_does_not(source, kind):
    state, body_id, home = _meal_scene(source=source, days_unfed=3, kind=kind)
    spot = state.entities[body_id].navigation.position
    moved = _run_meal(state, body_id)
    assert _ate(moved)
    body = moved.observed
    new_home = body.navigation.home_position
    assert new_home != home and abs(new_home[0] - spot[0]) + abs(new_home[1] - spot[1]) <= 1.0, "the home is where it ate"
    assert any(moved.trace), "the move is a world event"

    fed_state, fed_id, fed_home = _meal_scene(source=source, days_unfed=1, kind=kind)
    fed = _run_meal(fed_state, fed_id)
    assert _ate(fed) and fed.observed.navigation.home_position == fed_home and not any(fed.trace)


def test_a_meal_in_a_settlement_moves_no_home():
    state, body_id, home = _meal_scene(source="carried", days_unfed=3, settlement=True)
    run = _run_meal(state, body_id)
    assert _ate(run), "the meal happened, so the settlement is what kept the home"
    assert run.observed.navigation.home_position == home and not any(run.trace)


def test_food_a_wolf_cannot_eat_writes_nothing():
    state, body_id, home = _meal_scene(source="carried", days_unfed=3, food="wild_berries")
    fed_tick = state.entities[body_id].navigation.home_fed_tick
    run = _run_meal(state, body_id)
    assert not _ate(run)
    assert (run.observed.navigation.home_position, run.observed.navigation.home_fed_tick) == (home, fed_tick)


def test_a_moved_home_keeps_what_the_body_knew_and_survives_a_save():
    state, body_id, home = _meal_scene(source="carried", days_unfed=3)
    node = min(compile_world(WORLD, SEED).resource_nodes.values(), key=lambda n: n.id)
    place = KnownPlace(f"node:{node.id}", node.kind, (float(node.position[0]), float(node.position[1])), state.tick, node_sign(node, perception_settings()))
    body = state.entities[body_id]
    memory = body.cognition.memory
    memory = replace(memory, spatial=replace(memory.spatial, known_places={place.place_id: place}))
    state = replace(state, entities={body_id: replace(body, cognition=replace(body.cognition, memory=memory))})
    run = _run_meal(state, body_id)
    body = run.observed
    assert body.navigation.home_position != home
    assert place.place_id in body.cognition.memory.spatial.known_places, "a move forgets no place"

    restored = pickle.loads(pickle.dumps(run.final_state, protocol=pickle.HIGHEST_PROTOCOL))
    assert CanonicalStateHasher.get_hash(restored) == CanonicalStateHasher.get_hash(run.final_state)
    again = run_scenario(restored, ticks=40, seed=SEED, observe=lambda s: s.entities[body_id].navigation)
    assert again.observed.home_position == body.navigation.home_position


@pytest.mark.parametrize("kind", KINDS)
def test_a_hungry_hunter_off_its_land_is_not_called_back_before_it_has_eaten(kind):
    def scene(hunger):
        world = compile_world(WORLD, SEED)
        wolf = _of_kind(world, kind)[0]
        prey = _of_archetype(world, PREY[kind])
        spot = _away(wolf, world)
        wolf = _put(wolf, spot, hunger=hunger, fed_tick=world.tick)
        prey = replace(prey, navigation=replace(prey.navigation, position=(spot[0] + 1.0, spot[1]), target=None), combat=replace(prey.combat, hp=5, max_hp=5))
        return _bare(world, wolf, prey), wolf.id, spot

    def walk(state, body_id):
        def read(s):
            body = s.entities[body_id]
            project = body.strategic.projects.get(body.strategic.current_project_id or "")
            return (body.biological.hunger, None if project is None else project.kind)

        # Blows land at once: with a real swing the prey walks on and falls out of the spider's sight, and the spider does not go to it
        # (TCK-20270101-A-HUNTER-DOES-NOT-GO-TO-THE-PREY-ITS-BLOW-KILLED). Here the question is who calls the hunter back before its meal.
        with one_tick_swings():
            return run_scenario(state, ticks=HUNT_WINDOW, seed=SEED, observe=lambda s: s.entities[body_id], trace=read).trace

    state, body_id, _spot = scene(HUNGRY)
    trace = walk(state, body_id)
    fed_at = next((i for i, (hunger, _) in enumerate(trace) if hunger < HUNGRY - 5.0), None)
    assert fed_at is not None, "the hunt ended in a meal"
    assert GoalKind.OWN_LAND not in [kind for _, kind in trace[:fed_at]]

    sated, sated_id, _spot = scene(0.0)
    assert GoalKind.OWN_LAND in [kind for _, kind in walk(sated, sated_id)]   # the control: a fed one is called back at once


def test_zz_temporary_trace_of_the_spiders_kill():
    world = compile_world(WORLD, SEED)
    spider = _of_kind(world, "spider")[0]
    prey = _of_archetype(world, PREY["spider"])
    spot = _away(spider, world)
    spider = _put(spider, spot, hunger=HUNGRY, fed_tick=world.tick)
    prey = replace(prey, navigation=replace(prey.navigation, position=(spot[0] + 1.0, spot[1]), target=None), combat=replace(prey.combat, hp=5, max_hp=5))
    state = _bare(world, spider, prey)
    carcass_id = f"carcass:{1_000_000 + prey.id}"

    def read(s):
        h, p = s.entities[spider.id], s.entities.get(prey.id)
        record = None if p is None else p.lifecycle.death_record
        project = h.strategic.projects.get(h.strategic.current_project_id or "")
        return (s.tick, h.navigation.position, None if p is None else p.navigation.position, None if p is None else p.combat.hp,
                None if record is None else (record.cause.value, record.tick, record.last_attacker_id),
                carcass_id in h.cognition.memory.spatial.known_places, 1_000_000 + prey.id in s.corpses,
                None if project is None else project.kind.value, h.task.payload.get("action"), h.task.work_kind,
                round(h.biological.hunger), h.navigation.target, h.task.payload.get("target_id"), h.strategic.current_project_id)

    trace = run_scenario(state, ticks=HUNT_WINDOW, seed=SEED, observe=lambda s: None, trace=read).trace
    rows, previous = [], None
    for row in trace:
        shown = (row[5], row[6], row[9], row[11], row[13])
        if 104 <= row[0] <= 215 and (shown != previous or row[0] % 8 == 0):
            rows.append(repr((row[0], row[1], row[5], row[6], row[9], row[10], row[11], row[13])))
        previous = shown
    raise AssertionError("\n".join(rows[:30]))


def test_danger_on_the_rounds_is_answered():
    """A wolf on its way round its land is struck by the goblin warlord beside it (the two typed records a landed hit writes); in the control the warlord comes to stand there and has not struck."""
    def walk(struck):
        world = compile_world(WORLD, SEED)
        wolf = _wolves(world)[0]
        spot = _away(wolf, world)
        wolf = _put(wolf, spot, fed_tick=world.tick)

        def on_rounds(s):
            project = s.entities[wolf.id].strategic.projects.get(s.entities[wolf.id].strategic.current_project_id or "")
            return project is not None and project.kind == GoalKind.OWN_LAND

        walking = run_scenario(_bare(world, wolf), ticks=20, seed=SEED, observe=lambda s: s, until=on_rounds).observed
        assert on_rounds(walking), "the wolf is on its rounds before anything happens to it"
        wolf = walking.entities[wolf.id]
        spot = wolf.navigation.position
        enemy = _of_archetype(world, "goblin_warlord")
        enemy = replace(enemy, navigation=replace(enemy.navigation, position=(spot[0] + 1.0, spot[1]), target=None))
        if struck:
            record = FightRecord((FightOpponent(enemy.id, 1, None, taken=8),), started_tick=walking.tick, last_blow_tick=walking.tick, own_level=1, own_band=None)
            wolf = replace(wolf, combat=replace(wolf.combat, hp=wolf.combat.hp - 8, last_attacker_id=enemy.id, last_hit_tick=walking.tick, last_hit_damage=8,
                                                last_hit_attackers=(enemy.id,), last_hit_damages=(8,), fight_record=record))
        state = replace(walking, entities={wolf.id: wolf, enemy.id: enemy})

        def read(s):
            body = s.entities[wolf.id]
            project = body.strategic.projects.get(body.strategic.current_project_id or "")
            return (None if project is None else project.kind, body.navigation.movement_mode, body.task.payload.get("action"), body.combat.alive)

        return run_scenario(state, ticks=40, seed=SEED, observe=lambda s: None, trace=read).trace

    struck = walk(True)
    assert any(mode == MovementMode.RETREAT or action == "ATTACK" for _, mode, action, _ in struck), struck
    calm = walk(False)
    assert any(kind == GoalKind.OWN_LAND for kind, _, _, _ in calm)
    assert not any(mode == MovementMode.RETREAT or action == "ATTACK" for _, mode, action, _ in calm)


def test_a_newborn_wolf_walks_the_rounds_of_its_family_land():
    world = compile_world(WORLD, SEED)
    mother, father = _wolves(world)[:2]
    pregnancy = PregnancyState(father_entity_id=father.id, conceived_tick=world.tick, due_tick=world.tick + 1, litter_size=1, father_gift=None)
    mother = replace(mother, lifecycle=replace(mother.lifecycle, pregnancy=pregnancy))
    state = _bare(world, mother, father)
    first_new = max(world.entities) + 1

    def read(s):
        born = [e for i, e in sorted(s.entities.items()) if i >= first_new]
        if not born:
            return None
        project = born[0].strategic.projects.get(born[0].strategic.current_project_id or "")
        return (born[0].navigation.home_position, None if project is None else project.kind)

    trace = [row for row in run_scenario(state, ticks=200, seed=SEED, observe=lambda s: None, trace=read).trace if row is not None]
    assert trace, "no birth: the scenario shows nothing"
    assert trace[0][0] == mother.navigation.home_position
    assert any(kind == GoalKind.OWN_LAND for _, kind in trace)

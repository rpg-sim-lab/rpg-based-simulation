"""A curious body walks to a place it knows, looks at it and leaves it alone; one that does not know it, or is not curious, stays.
(TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF)

The last scenes are a present danger. At the first brain turn on which a stronger hostile is coming for the body, flight or fight wins over the visit. A walking body
rethinks only every 10 ticks and nothing wakes it when a hostile closes in, so that scene's place is farther off than the others', for that turn to fall before the arrival.
Then a body on the world's edge is hit with nowhere to flee: it stops walking to its place, and goes on once the danger ends.

The kinds are two people (a merchant and a village worker, whose own profiles differ in curiosity) and a wolf given a curious drive profile, each the compiled body, alone on calm land with nothing carried. The places are
copies of a compiled building or node put at chosen tiles, so the body's memory of them is exactly what is staged."""
from __future__ import annotations

from dataclasses import replace
from functools import lru_cache
from typing import Tuple

import pytest

from src.content.curiosity_settings import curiosity_settings
from src.content.perception_settings import perception_settings
from src.content.settings_schema import CuriosityOptionRow
from src.content_semantics.faction import are_entities_hostile
from src.content_semantics.relation import RelationContext
from src.core.arrival import has_arrived
from src.core.cognition import CLASS_NODE, KnownPlace
from src.core.held_intent import HeldAction
from src.core.items import food_hunger_recovery
from src.core.models.inventory import ItemStack
from src.core.region_resolution import world_extent
from src.core.self_model import LearnedRating
from src.core.species import species_of
from src.core.state import InventoryComponent, TaskComponent
from src.core.strategic import (
    UNEXPLORED_TARGET_ID,
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectState,
    ProjectStatus,
)
from src.domains.combat_engagement.memory_store import opponent_subject_key
from src.domains.combat_engagement.schema import OpponentModel
from src.engine import known_places
from src.engine.appraisal import can_eat_item, can_overcome
from src.engine.body_drives import drive_of
from src.engine.legality import LegalityServiceV2
from src.engine.observed_acts import coming_for
from src.engine.perceived_neighbours import uncapped_perceived
from src.engine.spatial_query import SpatialQueryService
from src.engine.tactical import TacticalDecisionSystem
from tests.helpers.chosen_fight import choosing
from tests.helpers.clock import DAWN_WORLD_TIME
from tests.helpers.scenario import (
    compile_world,
    empty_inventories,
    run_scenario,
    run_with_control,
)
from tests.helpers.staging import at, at_time, pick_body, stage, with_needs
from tests.helpers.swing import one_tick_swings

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("scenario")]

WORLD, SEED = "frontier_living_world", 42
KINDS = ("merchant", "worker", "wolf")
ARCHETYPES = {"merchant": "traveling_merchant", "worker": "village_worker"}
WOLF_PROFILE = "cautious_commoner"      # curiosity, and no territory: a wolf with it walks no rounds
INCURIOUS = "disciplined_protector"     # no curiosity
NEUTRAL, BRAVE = 0.5, 0.9              # bravery: at neutral a visit and a walk over unseen cells bid the same
STEP = 16                               # tiles from the start to a place: beyond sight (10), inside every kind's reach
WALK, TWO_WALKS = 600, 1500             # both under the 2400 ticks a place rests
SITE_IDS = (900_001, 900_002)


@lru_cache(maxsize=1)
def _compiled():
    return compile_world(WORLD, SEED)


def _subject(state, kind) -> int:
    for body_id, body in sorted(state.entities.items()):
        if (species_of(body) == "wolf") if kind == "wolf" else (body.identity.properties.get("archetype_id") == ARCHETYPES[kind]):
            return body_id
    raise LookupError(kind)


@lru_cache(maxsize=1)
def _sites() -> Tuple[Tuple[float, float], ...]:
    """A start tile with an open tile ``STEP`` east and ``STEP`` south of it: (start, east, south)."""
    state = _compiled()

    def usable(point):
        return SpatialQueryService.get_region_at(state, point) is not None and LegalityServiceV2.is_statically_open(point, state)

    xs = sorted({int(e.navigation.position[0]) for e in state.entities.values()})
    ys = sorted({int(e.navigation.position[1]) for e in state.entities.values()})
    for y in range(ys[0], ys[-1]):
        for x in range(xs[0], xs[-1]):
            corner = tuple((float(a), float(b)) for a, b in ((x, y), (x + STEP, y), (x, y + STEP)))
            if all(usable(p) for p in corner):
                return corner
    raise LookupError("no open corner in the world")


def _alone(body_id: int, *, profile=None):
    """Only the subject, on calm land, with nothing built or growing, nothing remembered, nothing carried, at the start tile, of neutral bravery."""
    def apply(state):
        body = state.entities[body_id]
        properties = dict(body.identity.properties)
        if profile:
            properties["drive_profile_id"] = profile
        memory = body.cognition.memory
        memory = replace(memory, spatial=replace(memory.spatial, known_places={}))
        identity = replace(body.identity, properties=properties, personality=replace(body.identity.personality, bravery=NEUTRAL))
        body = replace(body, navigation=replace(body.navigation, target=None), cognition=replace(body.cognition, memory=memory),
                       identity=identity, biological=replace(body.biological, hunger=0.0, sleep_debt=0.0))
        calm = {region_id: replace(region, hazard_level=0.0) for region_id, region in state.regions.items()}
        return replace(state, entities={body_id: body}, buildings={}, building_tiles={}, resource_nodes={}, ground_items={}, corpses={},
                       regions=calm, town_center=None)

    return stage(apply, empty_inventories, at_time(DAWN_WORLD_TIME), at(body_id, _sites()[0]))


def _building(number: int):
    """A copy of the world's first building that is no town hall, put at site ``number``: a hall offers a body work, and the scene is about looking."""
    template = next(b for _, b in sorted(_compiled().buildings.items()) if b.kind != "town_hall")
    return replace(template, id=SITE_IDS[number - 1], position=_sites()[number])


def _standing(*numbers: int):
    def apply(state):
        built = {b.id: b for b in (_building(n) for n in numbers)}
        tiles = {(int(b.position[0]), int(b.position[1])): b.kind for b in built.values()}
        return replace(state, buildings={**state.buildings, **built}, building_tiles={**state.building_tiles, **tiles})

    return apply


def _knowing(body_id: int, *places: KnownPlace):
    """The body knows exactly ``places``, seen at the start only."""
    def apply(state):
        body = known_places.with_known_places(state.entities[body_id], places, perception_settings().known_places_per_kind)
        return replace(state, entities={**state.entities, body_id: body})

    return apply


def _remembered(number: int) -> KnownPlace:
    b = _building(number)
    return KnownPlace(f"building:{b.id}", b.kind, b.position, 0, known_places.building_sign(_compiled(), b, perception_settings()))


def _errands(body):
    """(place id, how it ended) of the body's curiosity records, in creation order."""
    records = sorted((p for p in body.strategic.projects.values() if p.kind == GoalKind.CURIOSITY), key=lambda p: (p.created_tick, p.id))
    return [(p.objectives[0].target, p.ended_by) for p in records]


def _visits(body):
    """``_errands`` without the walks over unseen cells."""
    return [(target, end) for target, end in _errands(body) if target != UNEXPLORED_TARGET_ID]


def _setup(state, body_id, *, curious=True):
    body = state.entities[body_id]
    start = _sites()[0]
    assert list(state.entities) == [body_id] and body.combat.alive and body.navigation.position == start
    assert not body.strategic.projects and not body.inventory.items and body.biological.hunger == 0.0
    assert (drive_of(body, "curiosity") > 0.0) is curious
    assert all(abs(p[0] - start[0]) + abs(p[1] - start[1]) == STEP for p in _sites()[1:])
    return True


def _trace(body_id: int):
    def read(state):
        body = state.entities[body_id]
        return body.navigation.position, _errands(body), body.biological.hunger

    return read


def _assert_arrives_and_the_control_never_holds_it(result, place: KnownPlace):
    """Both sides: the main arm arrives, and the control, run at least as long as that took, never holds a curiosity project for the place."""
    assert _visits(result.treatment.observed) == [(place.place_id, ProjectEnd.ARRIVED)]
    assert has_arrived(result.treatment.observed.navigation.position, place.position)
    assert result.control.ticks >= result.treatment.ticks, (result.control.ticks, result.treatment.ticks)
    assert len(result.control.trace) == result.control.ticks > 0
    assert not any(target == place.place_id for _, errands, _ in result.control.trace for target, _ in errands)


def _subject_and_profile(kind):
    return _subject(_compiled(), kind), WOLF_PROFILE if kind == "wolf" else None


def _ended(body_id: int):
    return lambda state: any(end is not None for _, end in _errands(state.entities[body_id]))


def _visit_ended(body_id: int):
    return lambda state: any(end is not None for _, end in _visits(state.entities[body_id]))


@pytest.mark.parametrize("kind", KINDS)
def test_a_curious_body_walks_to_a_known_place_beyond_sight_and_one_that_does_not_know_it_never_sets_out(kind):
    body_id, profile = _subject_and_profile(kind)
    scene = stage(_alone(body_id, profile=profile), _standing(1))
    place = _remembered(1)

    def check_setup(state, arm):
        known = state.entities[body_id].cognition.memory.spatial.known_places
        assert set(known) == ({place.place_id} if arm == "treatment" else set())
        assert place.place_id == f"building:{SITE_IDS[0]}" and SITE_IDS[0] in state.buildings
        return _setup(state, body_id)

    result = run_with_control(_compiled, ticks=WALK, seed=SEED, check_setup=check_setup, until=_visit_ended(body_id), trace=_trace(body_id),
                              observe=lambda s: s.entities[body_id], stage_treatment=stage(scene, _knowing(body_id, place)), stage_control=scene)

    _assert_arrives_and_the_control_never_holds_it(result, place)
    assert _visits(result.control.observed) == []


@pytest.mark.parametrize("kind", KINDS)
def test_a_body_without_curiosity_does_not_set_out(kind):
    body_id, profile = _subject_and_profile(kind)
    place = _remembered(1)

    def scene(chosen):
        return stage(_alone(body_id, profile=chosen), _standing(1), _knowing(body_id, place))

    def check_setup(state, arm):
        assert set(state.entities[body_id].cognition.memory.spatial.known_places) == {place.place_id}
        return _setup(state, body_id, curious=arm == "treatment")

    result = run_with_control(_compiled, ticks=WALK, seed=SEED, check_setup=check_setup, until=_visit_ended(body_id), trace=_trace(body_id),
                              observe=lambda s: s.entities[body_id], stage_treatment=scene(profile), stage_control=scene(INCURIOUS))

    _assert_arrives_and_the_control_never_holds_it(result, place)
    assert _visits(result.control.observed) == []


@pytest.mark.parametrize("kind", KINDS)
def test_a_place_that_is_no_longer_there_ends_the_errand_and_is_forgotten(kind):
    body_id, profile = _subject_and_profile(kind)
    place = _remembered(1)
    scene = stage(_alone(body_id, profile=profile), _knowing(body_id, place))(_compiled())
    assert not scene.buildings and place.place_id in scene.entities[body_id].cognition.memory.spatial.known_places and _setup(scene, body_id)

    run = run_scenario(scene, ticks=WALK, seed=SEED, until=_visit_ended(body_id), observe=lambda s: s.entities[body_id])

    assert _visits(run.observed) == [(place.place_id, ProjectEnd.PLACE_GONE)]
    assert place.place_id not in run.observed.cognition.memory.spatial.known_places


@pytest.mark.parametrize("kind", KINDS)
def test_it_goes_on_to_another_place_and_not_back_to_the_first_that_day(kind):
    body_id, profile = _subject_and_profile(kind)
    places = (_remembered(1), _remembered(2))
    scene = stage(_alone(body_id, profile=profile), _standing(1, 2), _knowing(body_id, *places))(_compiled())
    assert len(scene.buildings) == 2 and _setup(scene, body_id)

    run = run_scenario(scene, ticks=TWO_WALKS, seed=SEED, observe=lambda s: s.entities[body_id])

    arrived = [target for target, end in _visits(run.observed) if end == ProjectEnd.ARRIVED]
    assert sorted(arrived) == sorted(p.place_id for p in places), _errands(run.observed)
    assert len(_visits(run.observed)) == 2, _errands(run.observed)


def _node():
    """A copy of a compiled node with charges, put at the first site, and the body's memory of it."""
    template = min((n for n in _compiled().resource_nodes.values() if n.remaining_charges > 0), key=lambda n: n.id)
    node = replace(template, id=SITE_IDS[0], position=_sites()[1], cooldown_remaining=0)
    return node, KnownPlace(f"node:{node.id}", node.kind, node.position, 0, known_places.node_sign(node, perception_settings()))


def _full_bag(body_id: int):
    """The body's one slot holds a stack of ore: it has no room for what the node yields, so it cannot use the node."""
    def apply(state):
        body = state.entities[body_id]
        inventory = replace(body.inventory, max_slots=1, items=[ItemStack(item_id="iron_ore", quantity=1)])
        return replace(state, entities={**state.entities, body_id: replace(body, inventory=inventory)})

    return apply


def _by_the_node(body_id: int, profile):
    """The body alone, knowing only a node with charges at the first site: (node, place, scene)."""
    node, place = _node()

    def apply(state):
        return replace(state, resource_nodes={node.id: node})

    scene = stage(_alone(body_id, profile=profile), apply, _knowing(body_id, place))(_compiled())
    assert scene.resource_nodes[node.id].remaining_charges > 0 and _setup(scene, body_id)
    return node, place, scene


def _visiting_nodes(monkeypatch):
    """A second errand option row, the first one's copy, that visits nodes. It goes ahead of the walk over unseen cells: ties go to row order."""
    record = curiosity_settings()
    row = record.options[0].model_dump() | {"id": "visit_node", "places": [CLASS_NODE]}
    first, *rest = record.options
    extended = record.model_copy(update={"options": [first, CuriosityOptionRow(**row), *rest]})
    # Patched where it is read: Kernel warmup reloads the catalog, so a row put into the catalog is lost.
    monkeypatch.setattr("src.ai.goals.curiosity_scorer.curiosity_settings", lambda catalog=None: extended)


def _until_the_visit_ends(scene, body_id: int):
    return run_scenario(scene, ticks=WALK, seed=SEED, until=_visit_ended(body_id), observe=lambda s: s).observed


@pytest.mark.parametrize("kind", KINDS)
def test_a_second_option_row_ends_the_visit_arrived_for_a_body_that_cannot_use_the_node(kind, monkeypatch):
    body_id, profile = _subject_and_profile(kind)
    node, place, scene = _by_the_node(body_id, profile)
    scene = _full_bag(body_id)(scene)
    bag = scene.entities[body_id].inventory
    assert len(bag.items) == bag.max_slots and node.yields_item not in {i.item_id for i in bag.items}

    assert _visits(_until_the_visit_ends(scene, body_id).entities[body_id]) == []

    _visiting_nodes(monkeypatch)
    with_row = _until_the_visit_ends(scene, body_id)

    assert _visits(with_row.entities[body_id]) == [(place.place_id, ProjectEnd.ARRIVED)]
    assert with_row.resource_nodes[node.id].remaining_charges == node.remaining_charges
    assert list(with_row.entities[body_id].inventory.items) == list(bag.items)


@pytest.mark.parametrize("kind", ("merchant", "worker"))    # not the wolf: it takes no material from a node (divergence 2.305) and no plant food
def test_a_body_that_can_use_the_node_harvests_it_on_the_visit(kind, monkeypatch):
    body_id, profile = _subject_and_profile(kind)
    node, place, scene = _by_the_node(body_id, profile)

    _visiting_nodes(monkeypatch)
    # read at the first harvest: by the time the outbid visit's record ends, the node has grown its charge back
    took = lambda s: node.yields_item in {i.item_id for i in s.entities[body_id].inventory.items}
    after = run_scenario(scene, ticks=WALK, seed=SEED, until=took, observe=lambda s: s).observed

    body = after.entities[body_id]
    assert any(o.errand_act and o.target == place.place_id for p in body.strategic.projects.values() for o in p.objectives), "the body set out for the node"
    assert took(after)
    assert after.resource_nodes[node.id].remaining_charges < node.remaining_charges


def _brave_and_unhomed(body_id: int):
    """Brave, so the walk over unseen cells outbids the visit; no home and no leash, so no leash bounds the walk."""
    def apply(state):
        body = state.entities[body_id]
        body = replace(body, navigation=replace(body.navigation, home_position=None, leash_radius=0),
                       identity=replace(body.identity, personality=replace(body.identity.personality, bravery=BRAVE)))
        return replace(state, entities={**state.entities, body_id: body})

    return apply


def test_a_brave_body_with_a_stale_place_searches_first_and_still_makes_the_visit():
    body_id, profile = _subject_and_profile("merchant")    # the widest reach of the three: the walk may end far from the known place
    place = _remembered(1)
    # the second building is unknown: finding it ends the walk
    scene = stage(_alone(body_id, profile=profile), _brave_and_unhomed(body_id), _standing(1, 2), _knowing(body_id, place))(_compiled())
    body = scene.entities[body_id]
    assert body.identity.personality.bravery == BRAVE and set(body.cognition.memory.spatial.known_places) == {place.place_id}
    assert len(scene.buildings) == 2 and _setup(scene, body_id)

    run = run_scenario(scene, ticks=TWO_WALKS + WALK, seed=SEED, until=_visit_ended(body_id), observe=lambda s: s.entities[body_id])

    records = sorted((p for p in run.observed.strategic.projects.values() if p.kind == GoalKind.CURIOSITY), key=lambda p: (p.created_tick, p.id))
    assert [p.objectives[0].target for p in records] == [UNEXPLORED_TARGET_ID, place.place_id], _errands(run.observed)
    walk, visit = records
    assert walk.ended_by in (ProjectEnd.ARRIVED, ProjectEnd.TIME_SPENT) and walk.ended_tick <= visit.created_tick, _errands(run.observed)
    assert visit.ended_by == ProjectEnd.ARRIVED, _errands(run.observed)


HUNGRY = 80.0


def _on_a_visit(body_id: int, place: KnownPlace):
    """The body already holds the errand to ``place`` as its current project."""
    def apply(state):
        body = state.entities[body_id]
        objective = ObjectiveState(id=f"curiosity_{place.place_id}", kind=ObjectiveKind.REACH_LOCATION, target=place.place_id,
                                   target_position=place.position, status=ObjectiveStatus.ACTIVE, errand_act="look")
        project = ProjectState(id="proj_curiosity_0", kind=GoalKind.CURIOSITY, status=ProjectStatus.ACTIVE, objectives=[objective],
                               active_objective_id=objective.id, score=35.0)
        strategic = replace(body.strategic, projects={project.id: project}, current_project_id=project.id, current_objective_id=objective.id)
        return replace(state, entities={**state.entities, body_id: replace(body, strategic=strategic)})

    return apply


def _with_a_meal(body_id: int):
    def apply(state):
        body = state.entities[body_id]
        food = next(i for i in ("bread", "cooked_meat", "raw_meat", "wild_berries") if food_hunger_recovery(i) > 0.0 and can_eat_item(body, i))
        inventory = replace(body.inventory, max_slots=max(body.inventory.max_slots, 1), items=[ItemStack(item_id=food, quantity=2)])
        return replace(state, entities={**state.entities, body_id: replace(body, inventory=inventory)})

    return apply


@pytest.mark.parametrize("kind", KINDS)
def test_a_hungry_body_on_a_visit_eats_first_and_the_visit_does_not_starve_it(kind):
    body_id, profile = _subject_and_profile(kind)
    place = _remembered(1)
    scene = stage(_alone(body_id, profile=profile), _standing(1), _knowing(body_id, place), _on_a_visit(body_id, place),
                  _with_a_meal(body_id), with_needs(body_id, hunger=HUNGRY))(_compiled())
    body = scene.entities[body_id]
    assert body.biological.hunger == HUNGRY and body.inventory.items and body.strategic.current_project_id == "proj_curiosity_0"

    run = run_scenario(scene, ticks=WALK, seed=SEED, observe=lambda s: s.entities[body_id], trace=_trace(body_id))

    meal = next((i for i, (_, _, hunger) in enumerate(run.trace) if hunger < HUNGRY), None)
    arrival = next((i for i, (position, _, _) in enumerate(run.trace) if has_arrived(position, place.position)), None)
    assert meal is not None and (arrival is None or meal < arrival), (meal, arrival)
    assert max(hunger for _, _, hunger in run.trace) < HUNGRY + 5.0
    assert _visits(run.observed)[0][1] is not None, "the visit ended one way or another; it is not held for good"


VISIT = "proj_curiosity_0"
DANGER_ACTS = (HeldAction.FLEE, HeldAction.KEEP_AWAY, HeldAction.STRIKE)
FAR = (24, 23, 22)    # tiles east to the danger scene's place, the first usable: the second brain turn after the start falls well before the arrival
FOE_ALONG, FOE_ASIDE = 12, (1, -1, 2, -2, 0)    # tiles east of the start and off the straight way: beyond sight from the start, in sight at the foe's first brain turn


# The worker's second brain turn is one tick later than the foe's and its way runs along the world's edge: from 14 tiles the foe is seen coming with
# open ground behind the worker, from 12 it already stands beside it on the open side and there is no way out to weigh.
FOE_ALONG_FOR = {"merchant": FOE_ALONG, "worker": 14}


def _foe_id() -> int:
    return pick_body(_compiled(), species="goblin")


def _foe_spot(along: int = FOE_ALONG) -> Tuple[float, float]:
    x, y = _sites()[0]
    return next(p for p in ((x + along, y + dy) for dy in FOE_ASIDE) if LegalityServiceV2.is_statically_open(p, _compiled()))


def _far_building():
    """The copied building, put ``FAR`` tiles east of the start."""
    state, (x, y) = _compiled(), _sites()[0]
    spot = next(p for p in ((x + along, y) for along in FAR)
                if SpatialQueryService.get_region_at(state, p) is not None and LegalityServiceV2.is_statically_open(p, state))
    return replace(_building(1), position=spot)


def _far_standing(state):
    built = _far_building()
    tile = (int(built.position[0]), int(built.position[1]))
    return replace(state, buildings={**state.buildings, built.id: built}, building_tiles={**state.building_tiles, tile: built.kind})


def _record_brain_turns(monkeypatch, body_id: int, foe_id: int):
    """(decision tick, the foe is coming for the body) for each brain turn the body takes with the foe in the world. It passes through and only records."""
    turns = []
    evaluate = TacticalDecisionSystem.evaluate_entity_intent

    def brain(state, entity, neighbors=None, region_trauma=None):
        foe = state.entities.get(foe_id)
        if entity.id == body_id and foe is not None:
            turns.append((state.tick, coming_for(foe, entity, state.tick)))
        return evaluate(state, entity, neighbors, region_trauma)

    monkeypatch.setattr(TacticalDecisionSystem, "evaluate_entity_intent", staticmethod(brain))
    return turns


def _remembering_the_foe(body):
    """``body`` with memory of a fight with the foe: it reads the foe's real strength before seeing it, not the kind's believed one."""
    key = opponent_subject_key(_foe_id())
    met = OpponentModel(subject_key=key, estimated_power=1.0, uncertainty=0.5, confidence=0.5, outcomes=("FLED",))
    combat = replace(body.cognition.memory.combat, opponent_stats={key: met})
    return replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, combat=combat)))


def _with_a_stronger_foe(body_id: int, *, remembered: bool = False, along: int = FOE_ALONG):
    """A rested, ready goblin near the way, far stronger than the body, that has chosen to fight it. ``remembered``: the body has fought it before."""
    def apply(state):
        body, foe = state.entities[body_id], _compiled().entities[_foe_id()]
        hp = body.combat.max_hp * 5
        foe = replace(foe,
                      identity=replace(foe.identity, group_id=None),
                      biological=replace(foe.biological, hunger=0.0, sleep_debt=0.0),
                      inventory=InventoryComponent(),
                      task=TaskComponent(),
                      navigation=replace(foe.navigation, target=None, home_position=_foe_spot(along), leash_radius=0),
                      combat=replace(foe.combat, hp=hp, max_hp=hp, atk=body.combat.atk * 4, readiness=100.0))
        foe = choosing(foe, body_id)
        entities = {**state.entities, foe.id: foe}
        if remembered:
            entities[body_id] = _remembering_the_foe(body)
        return at(foe.id, _foe_spot(along))(replace(state, entities=entities))

    return apply


def _broken_off(body_id: int):
    """True when the body's last decision was flight or a fight about the foe."""
    def read(state):
        held = state.entities[body_id].task.held_intent
        return held is not None and held.action in DANGER_ACTS and held.subject is not None and _foe_id() in held.subject.ids

    return read


@pytest.mark.parametrize("kind", ("merchant", "worker"))
def test_at_the_first_turn_on_which_a_stronger_foe_is_coming_the_visit_gives_way(kind, monkeypatch):
    body_id, profile = _subject_and_profile(kind)
    built, foe_id = _far_building(), _foe_id()
    place = KnownPlace(f"building:{built.id}", built.kind, built.position, 0, known_places.building_sign(_compiled(), built, perception_settings()))
    scene = stage(_alone(body_id, profile=profile), _far_standing, _knowing(body_id, place), _on_a_visit(body_id, place))
    broke, ended = _broken_off(body_id), _visit_ended(body_id)
    turns = _record_brain_turns(monkeypatch, body_id, foe_id)

    def check_setup(state, arm):
        body = state.entities[body_id]
        assert body.strategic.current_project_id == VISIT and body.navigation.position == _sites()[0]
        assert LegalityServiceV2.get_manhattan_dist(body.navigation.position, place.position) > STEP
        if arm == "control":
            assert set(state.entities) == {body_id}
            return True
        foe = state.entities[foe_id]
        assert set(state.entities) == {body_id, foe_id} and foe.combat.alive and foe.combat.readiness_speed > 0.0
        assert are_entities_hostile(body, foe, RelationContext(distance=LegalityServiceV2.get_manhattan_dist(
            body.navigation.position, foe.navigation.position), combat_engaged=True))
        assert foe.combat.max_hp > body.combat.max_hp and foe.combat.atk > body.combat.atk and not can_overcome(body, foe, state)
        assert foe_id not in {b.id for b in uncapped_perceived(body, state)}, "the foe must be out of sight when the visit starts"
        return True

    def read(state):
        body = state.entities[body_id]
        seen = foe_id in state.entities and foe_id in {b.id for b in uncapped_perceived(body, state)}
        return (state.tick, body.navigation.position, body.strategic.current_project_id, body.task.held_intent,
                body.task.payload.get("target_position"), seen, broke(state))

    def until(state):
        return ended(state) or (foe_id in state.entities and any(coming for _, coming in turns))

    result = run_with_control(_compiled, ticks=WALK, seed=SEED, check_setup=check_setup, until=until, trace=read,
                              observe=lambda s: s.entities[body_id], stage_treatment=stage(scene, _with_a_stronger_foe(body_id, remembered=kind == "worker", along=FOE_ALONG_FOR[kind])),
                              stage_control=scene)

    assert _visits(result.control.observed) == [(place.place_id, ProjectEnd.ARRIVED)]
    assert has_arrived(result.control.observed.navigation.position, place.position)

    rows = result.treatment.trace
    table = f"turns={turns}\n" + "\n".join(
        f"tick={r[0]} at={r[1]} project={r[2]} held={r[3] and r[3].action.name} walk={r[4]} seen={r[5]}" for r in rows)
    decided = next((tick for tick, coming in turns if coming), None)
    assert decided is not None, f"setup: a brain turn on which the foe is coming\n{table}"
    turn = next(i for i, row in enumerate(rows) if row[0] == decided + 1)    # the row that shows what the turn decided
    assert not any(has_arrived(row[1], place.position) for row in rows[:turn + 1]), f"setup: the turn falls before the arrival\n{table}"
    under_way = [row for row in rows[:turn]
                 if row[2] == VISIT and not row[5] and LegalityServiceV2.get_manhattan_dist(row[1], place.position)
                 < LegalityServiceV2.get_manhattan_dist(_sites()[0], place.position)]
    assert under_way, f"setup: the visit was under way before they met\n{table}"
    assert rows[turn][6], f"flight or fight about the foe wins that turn\n{table}"
    assert rows[turn][4] != place.position, f"the turn went to the errand's walk\n{table}"
    assert (place.place_id, ProjectEnd.ARRIVED) not in _errands(result.treatment.observed)


EDGE_LEG = 12            # tiles along the world's east edge from the start to the place
UNDER_WAY = 3            # tiles walked before the foe appears
SETTLE, HELD_FOR = 20, 40    # ticks given to the body to re-decide, then watched
EDGE_KINDS = ("merchant", "wolf")


@lru_cache(maxsize=1)
def _edge_column() -> Tuple[Tuple[float, float], Tuple[float, float]]:
    """(start, place) on the world's east edge, both that column and the one west of it open all the way: flight from a foe on the west has nowhere to go."""
    state = _compiled()
    _, y_min, x_max, y_max = (int(v) for v in world_extent(state))

    def usable(point):
        return SpatialQueryService.get_region_at(state, point) is not None and LegalityServiceV2.is_statically_open(point, state)

    for y in range(y_min, y_max - EDGE_LEG + 1):
        if all(usable((float(x), float(y + dy))) for x in (x_max - 1, x_max) for dy in range(EDGE_LEG + 1)):
            return (float(x_max), float(y)), (float(x_max), float(y + EDGE_LEG))
    raise LookupError("no open stretch of the world's east edge")


def _without_a_home(body_id: int):
    def apply(state):
        body = state.entities[body_id]
        body = replace(body, navigation=replace(body.navigation, home_position=None, leash_radius=0))
        return replace(state, entities={**state.entities, body_id: body})

    return apply


def _under_way_on_the_edge(kind):
    """The body some tiles into its visit along the world's edge: (body id, place, state)."""
    body_id, profile = _subject_and_profile(kind)
    start, spot = _edge_column()
    built = replace(_building(1), position=spot)

    def standing(state):
        return replace(state, buildings={built.id: built}, building_tiles={(int(spot[0]), int(spot[1])): built.kind})

    place = KnownPlace(f"building:{built.id}", built.kind, spot, 0, known_places.building_sign(_compiled(), built, perception_settings()))
    scene = stage(_alone(body_id, profile=profile), _without_a_home(body_id), at(body_id, start), standing, _knowing(body_id, place),
                  _on_a_visit(body_id, place))(_compiled())
    run = run_scenario(scene, ticks=WALK, seed=SEED, observe=lambda s: None,
                       until=lambda s: s.entities[body_id].navigation.position[1] - start[1] >= UNDER_WAY)
    body = run.final_state.entities[body_id]
    assert body.strategic.current_project_id == VISIT and body.navigation.position[0] == start[0], body.navigation.position
    assert UNDER_WAY <= body.navigation.position[1] - start[1] < EDGE_LEG - 2, f"setup: the visit is under way: {body.navigation.position}"
    return body_id, place, run.final_state


def _hit_from_the_west(state, body_id: int, foe_id: int):
    """A far stronger hostile beside the body on its west, its blow just landed; the body is hurt and believes its kind extremely dangerous."""
    body, foe = state.entities[body_id], _compiled().entities[foe_id]
    x, y = body.navigation.position
    rating = LearnedRating("danger", species_of(foe), "hurt_by", state.tick, "extreme")
    body = replace(body, self_model=body.self_model.with_learned({rating.key: rating}),
                   combat=replace(body.combat, hp=200, max_hp=1000, last_attacker_id=foe_id, last_hit_attackers=(foe_id,), last_hit_tick=state.tick))
    foe = replace(foe, identity=replace(foe.identity, group_id=None), biological=replace(foe.biological, hunger=0.0, sleep_debt=0.0),
                  inventory=InventoryComponent(), task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": body_id}),
                  navigation=replace(foe.navigation, target=None, home_position=None, leash_radius=0),
                  combat=replace(foe.combat, hp=1000, max_hp=1000, readiness=100.0))
    return at(foe_id, (x - 1, y))(replace(state, entities={body_id: body, foe_id: foe}))


def _held_by_the_foe(kind):
    """The visit under way, then ``HELD_FOR`` ticks and more beside the foe: (body id, place, the run)."""
    body_id, place, state = _under_way_on_the_edge(kind)
    foe_id = pick_body(_compiled(), species="human" if kind == "wolf" else "goblin")
    assert foe_id != body_id

    def read(s):
        body, foe = s.entities[body_id], s.entities.get(foe_id)
        distance = None if foe is None else LegalityServiceV2.get_manhattan_dist(body.navigation.position, foe.navigation.position)
        return body.navigation.position, distance, body.combat.alive

    run = run_scenario(_hit_from_the_west(state, body_id, foe_id), ticks=SETTLE + HELD_FOR, seed=SEED, observe=lambda s: s, trace=read)
    return body_id, place, run


@pytest.mark.parametrize("kind", EDGE_KINDS)
def test_a_visit_under_way_stops_when_a_foe_hits_and_no_flight_is_possible(kind):
    # Blows land at once: a foe that stands still for a swing lets the body walk away from it, and "no flight is possible" is then not staged.
    with one_tick_swings():
        body_id, place, run = _held_by_the_foe(kind)
    rows = run.trace
    assert all(alive for _, _, alive in rows), rows
    beside = [position for position, distance, _ in rows[SETTLE:] if distance is not None and distance <= 1]
    assert len(beside) >= 10, f"setup: the foe was not beside it long enough: {rows}"
    assert len(set(beside)) == 1 and not has_arrived(beside[0], place.position), f"it walked on: {rows}"

    _, _, state = _under_way_on_the_edge(kind)
    control = run_scenario(state, ticks=WALK, seed=SEED, until=_visit_ended(body_id), observe=lambda s: s.entities[body_id])
    assert _visits(control.observed) == [(place.place_id, ProjectEnd.ARRIVED)]


@pytest.mark.parametrize("kind", EDGE_KINDS)
def test_when_the_danger_ends_the_body_is_not_left_standing(kind):
    body_id, place, run = _held_by_the_foe(kind)
    held = run.observed
    body = held.entities[body_id]
    spot, records = body.navigation.position, len(_errands(body))
    healed = replace(body, combat=replace(body.combat, hp=body.combat.max_hp))

    def goes_on(s):
        now = s.entities[body_id]
        return now.navigation.position != spot and (has_arrived(now.navigation.position, place.position) or len(_errands(now)) > records)

    after = run_scenario(replace(held, entities={body_id: healed}), ticks=WALK, seed=SEED, until=goes_on, observe=lambda s: s)

    assert goes_on(after.observed), (spot, after.observed.entities[body_id].navigation.position, _errands(after.observed.entities[body_id]))

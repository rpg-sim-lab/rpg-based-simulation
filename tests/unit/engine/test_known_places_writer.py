"""The known-places writer (M1 item 4 S1; KNOW-05; TCK-20261206-SUBJECTS-REMEMBER-THE-PLACES-THEY-PERCEIVE-AS-TYPED-KNOWN-PLACES).

Covers: the typed memory and its bound (F4), replace on re-sight, the sign at the door being observable only, perception and arrival, no RNG, the cognition write staged by the phase,
starting knowledge by region type (TOWN / SETTLEMENT / WILDERNESS, and a loud error for an undeclared type), and the canonical dict that makes the memory visible in the state hash."""
import dataclasses
import random

import pytest

import src.core.registries  # noqa: F401  (seeds the item registry from content: food_class reads it)
from src.content.perception_settings import perception_settings
from src.core.builder import V2EntityBuilder
from src.core.cognition import KnownPlace, PlaceSign, SpatialMemory
from src.core.enums import Faction
from src.core.models.world_records import CorpseState
from src.core.state import AuthoritativeState, BuildingState, RegionState, ResourceNodeState
from src.core.updates import EntityUpdate, StateUpdate
from src.engine import known_places as kp
from src.engine.checkpoint_fields import FIELD_RULES, fill_missing_fields
from src.engine.checkpoint_schema import check_schema, class_key
from src.engine.known_places import (
    KnownPlacesPhase, PerceivedPlaces, UndeclaredRegionTypeError, arrival_places, building_sign, check_region_types, node_sign, perceive_places, place_due, remember, starting_places,
    with_known_places, with_starting_knowledge,
)


@pytest.fixture(scope="module")
def settings():
    return perception_settings()


def _place(i, kind="inn", tick=1, pos=(1.0, 1.0)):
    return KnownPlace(f"building:{i}", kind, pos, tick, PlaceSign())


def _state(entities, buildings=(), nodes=(), corpses=(), regions=(), tick=100):
    return AuthoritativeState(
        tick=tick, seed=1, entities={e.id: e for e in entities}, buildings={b.id: b for b in buildings}, resource_nodes={n.id: n for n in nodes},
        corpses={c.id: c for c in corpses}, regions={r.id: r for r in regions},
    )


def _body(i, kind, x, y, **nav):
    return V2EntityBuilder(i).kind(kind).location(float(x), float(y)).navigation(**nav).build()


def _building(i, kind, x, y, **kw):
    return BuildingState(id=i, kind=kind, position=(float(x), float(y)), **kw)


def _region(rid, kind, bounds=(0, 0, 100, 100)):
    return RegionState(id=rid, name=rid, bounds=bounds, kind=kind)


# --- the data -----------------------------------------------------------------------------------------------------------------------

def test_the_new_data_values_are_read_from_the_catalog(settings):
    assert (settings.known_places_per_kind, settings.place_perception_every_ticks) == (8, 5)
    assert dict(settings.settlement_region_types) == {"TOWN": True, "SETTLEMENT": True, "WILDERNESS": False, "ROAD": False, "GRASSLAND": False, "FOREST": False, "SWAMP": False}
    assert settings.place_signals["building"]["visibility"] == "high" and settings.place_signals["resource_node"]["visibility"] == "medium"
    assert settings.place_signals["carcass"]["visibility"] == "low" and settings.place_signals["carcass"]["scent"] == "medium"


# --- the typed memory and its bound -------------------------------------------------------------------------------------------------

def test_a_re_sight_replaces_the_record():
    spatial = remember(SpatialMemory(), PerceivedPlaces((_place(1, tick=5),)), 8)
    again = remember(spatial, PerceivedPlaces((_place(1, tick=9, pos=(2.0, 2.0)),)), 8)
    assert list(again.known_places) == ["building:1"] and again.known_places["building:1"].last_seen_tick == 9 and again.known_places["building:1"].position == (2.0, 2.0)


def test_nothing_new_returns_the_same_memory():
    spatial = remember(SpatialMemory(), PerceivedPlaces((_place(1),)), 8)
    assert remember(spatial, PerceivedPlaces((_place(1),)), 8) is spatial
    assert remember(spatial, PerceivedPlaces(), 8) is spatial


def test_each_kind_keeps_only_its_k_most_recent_ties_by_id():
    spatial = SpatialMemory()
    for i in range(12):
        spatial = remember(spatial, PerceivedPlaces((_place(i, kind="inn", tick=i // 2),)), 8)
    inns = [p for p in spatial.known_places.values() if p.place_kind == "inn"]
    assert len(inns) == 8   # F4: never over K
    assert min(p.last_seen_tick for p in inns) >= 2   # the oldest went first
    other = remember(spatial, PerceivedPlaces((_place(99, kind="shop", tick=0),)), 8)
    assert len([p for p in other.known_places.values() if p.place_kind == "inn"]) == 8   # a different kind has its own bound
    assert "building:99" in other.known_places


def test_the_canonical_dict_shows_the_places_sorted():
    spatial = remember(SpatialMemory(), PerceivedPlaces((_place(2), _place(1))), 8)
    canon = spatial.to_canonical_dict()
    assert [p["place_id"] for p in canon["known_places"]] == ["building:1", "building:2"]
    assert canon["known_places"][0]["seen_state"] == {"open": True, "serves": [], "work_offered": False, "food_visible": False}
    assert "known_places" not in SpatialMemory().to_canonical_dict()   # emitted only once something is remembered


# --- the sign at the door: observable only -------------------------------------------------------------------------------------------

def test_the_sign_holds_nothing_about_purse_pay_or_yield():
    assert {f.name for f in dataclasses.fields(PlaceSign)} == {"open", "serves", "work_offered", "food_visible", "holder"}


def test_an_inn_shows_its_services_and_food_and_a_shop_does_not_serve_meals(settings):
    state = _state([])
    inn = building_sign(state, _building(1, "inn", 0, 0), settings)
    assert inn.open and "EAT" in inn.serves and "REST" in inn.serves and inn.food_visible
    shop = building_sign(state, _building(2, "shop", 0, 0), settings)
    assert shop.serves == ("BUY", "SELL") and not shop.food_visible
    assert not building_sign(state, _building(3, "shop", 0, 0, functional=False), settings).open


def test_a_node_shows_food_only_while_it_is_harvestable_now(settings):
    # 2026-12-07, owner yes #1045 7487080622 (7486914370 / 7486927187): open = harvestable now (charges left, not cooling); food_visible = food AND open; the sign holds no count.
    full = ResourceNodeState(id=1, kind="herb", position=(0.0, 0.0), yields_item="herb", remaining_charges=3, max_charges=3, required_ticks=2)
    empty, cooling = dataclasses.replace(full, remaining_charges=0), dataclasses.replace(full, cooldown_remaining=5)
    berries = dataclasses.replace(full, kind="berry_thicket", yields_item="wild_berries")
    assert node_sign(berries, settings).open and node_sign(berries, settings).food_visible
    for spent in (dataclasses.replace(berries, remaining_charges=0), dataclasses.replace(berries, cooldown_remaining=5)):
        assert not node_sign(spent, settings).open and not node_sign(spent, settings).food_visible
    assert node_sign(full, settings).open and not node_sign(full, settings).food_visible   # herb is not food: open, no food shows
    assert not node_sign(empty, settings).open and not node_sign(cooling, settings).open


# --- perception, arrival, no RNG ------------------------------------------------------------------------------------------------------

def test_the_cadence_is_deterministic_and_offset_by_the_entity_id():
    assert [place_due(1, t, 5) for t in range(10)] == [place_due(1, t, 5) for t in range(10)]
    assert sum(place_due(1, t, 5) for t in range(10)) == 2
    assert place_due(1, 4, 5) and not place_due(2, 4, 5)


def test_a_subject_perceives_a_near_building_and_not_one_beyond_the_radius(settings):
    near, far = _building(1, "inn", 3, 0), _building(2, "inn", 60, 0)
    subject = _body(10, "human", 0, 0)
    seen = perceive_places(_state([subject], [near, far]), subject, settings)
    assert [p.place_id for p in seen.places] == ["building:1"]


def test_perception_draws_no_random_number(monkeypatch, settings):
    def boom(*a, **k):
        raise AssertionError("a random number was drawn")
    monkeypatch.setattr(random, "random", boom)
    monkeypatch.setattr(random, "randint", boom)
    subject = _body(10, "human", 0, 0)
    state = _state([subject], [_building(1, "inn", 3, 0)])
    assert perceive_places(state, subject, settings) == perceive_places(state, subject, settings)


def test_a_lodger_perceives_no_place(settings):
    lodger = _body(10, "human", 0, 0)
    lodger = dataclasses.replace(lodger, navigation=dataclasses.replace(lodger.navigation, lodged_in=1))
    assert perceive_places(_state([lodger], [_building(1, "inn", 1, 0)]), lodger, settings).places == ()
    assert arrival_places(_state([lodger], [_building(1, "inn", 1, 0)]), lodger, settings).places == ()


def test_arrival_writes_the_building_beside_and_the_node_and_carcass_on_the_tile(settings):
    node = ResourceNodeState(id=7, kind="herb", position=(5.0, 5.0), yields_item="herb", remaining_charges=1, max_charges=1, required_ticks=1)
    corpse = CorpseState(id=3, original_entity_id=99, position=(5.0, 5.0), items=[], decay_tick=500)
    subject = _body(10, "human", 5, 5)
    state = _state([subject], [_building(1, "inn", 6, 5), _building(2, "inn", 9, 9)], [node], [corpse])
    assert sorted(p.place_id for p in arrival_places(state, subject, settings).places) == ["building:1", "carcass:3", "node:7"]


# --- the phase ------------------------------------------------------------------------------------------------------------------------

def test_the_phase_stages_a_cognition_write_and_reads_through_an_earlier_one():
    subject = _body(10, "human", 0, 0)
    state = _state([subject], [_building(1, "inn", 1, 0)], tick=10)   # the building is beside the subject: arrival writes it on any tick
    out = KnownPlacesPhase.apply(state, StateUpdate())
    written = out.entity_updates[10].cognition_bundle_set
    assert "building:1" in written.memory.spatial.known_places
    earlier = dataclasses.replace(subject.cognition, memory=dataclasses.replace(subject.cognition.memory, spatial=dataclasses.replace(subject.cognition.memory.spatial, home_base="x")))
    staged = StateUpdate(entity_updates={10: EntityUpdate(entity_id=10, cognition_bundle_set=earlier)})
    chained = KnownPlacesPhase.apply(state, staged).entity_updates[10].cognition_bundle_set
    assert chained.memory.spatial.home_base == "x" and "building:1" in chained.memory.spatial.known_places   # the earlier write is kept


def test_the_phase_is_independent_of_the_memory_update_flag():
    import inspect
    src = inspect.getsource(kp)
    assert "ENABLE_MEMORY_UPDATE" not in src.replace("``ENABLE_MEMORY_UPDATE``", "")


def test_the_phase_is_registered_after_memory_update_and_without_a_flag():
    import re
    from pathlib import Path
    text = Path("src/engine/pipeline.py").read_text()
    m = re.search(r'run_phase\("known_places", update, lambda u: KnownPlacesPhase\.apply\(state, u\)\)', text)
    assert m is not None   # no feature flag argument
    assert text.index('"memory_update"') < m.start() < text.index('"habit_bias_action_style"')


# --- starting knowledge, by region type -----------------------------------------------------------------------------------------------

def _world(region_kind, subject_kind="human", subject_at=(5, 5)):
    region = _region("home", region_kind)
    buildings = [_building(1, "inn", 6, 5), _building(2, "shop", 90, 90)]   # the second stands beyond any perception radius
    subject = _body(10, subject_kind, *subject_at)
    return _state([subject], buildings, regions=[region], tick=0), subject


@pytest.mark.parametrize("kind", ["TOWN", "SETTLEMENT"])
def test_a_trading_body_in_a_settlement_region_knows_every_building_even_beyond_the_radius(kind):
    state, subject = _world(kind)
    assert sorted(p.place_id for p in starting_places(state, subject)) == ["building:1", "building:2"]


@pytest.mark.parametrize("kind", ["WILDERNESS", "ROAD"])
def test_a_trading_body_in_a_non_settlement_region_knows_no_building_at_the_start(kind):
    state, subject = _world(kind)
    assert starting_places(state, subject) == ()
    seen = perceive_places(state, subject)   # its first perception tick then fills in what it sees
    assert [p.place_id for p in seen.places] == ["building:1"]


def test_a_body_that_does_not_trade_gets_no_starting_buildings():
    state, subject = _world("TOWN", subject_kind="wolf")
    assert starting_places(state, subject) == ()


def test_an_undeclared_region_type_at_runtime_is_not_a_settlement_and_does_not_raise():
    """A hand-built state (a region kind, MOUNTAIN, that the table does not declare): not a settlement, and no crash inside the birth path."""
    state, subject = _world("MOUNTAIN")
    assert starting_places(state, subject) == ()


def test_the_compile_check_names_the_region_and_its_type():
    state, _ = _world("MOUNTAIN")
    with pytest.raises(UndeclaredRegionTypeError, match=r"region 'home' has type 'MOUNTAIN'"):
        check_region_types(state.regions)
    check_region_types({"a": _region("a", "TOWN"), "b": _region("b", "wilderness"), "c": _region("c", "ROAD"), "d": _region("d", "SETTLEMENT")})   # declared types pass, any letter case


def test_a_world_spec_with_an_undeclared_region_type_fails_the_compile_naming_it():
    from src.worldbuilding.compiler import WorldCompiler
    from src.worldbuilding.repository import WorldRepository
    from src.worldbuilding.schema import InvalidWorldSpecError
    spec, ctx = WorldRepository("data/worlds").load_world_with_context("frontier_living_world")
    first = spec.regions[0]
    bad = spec.model_copy(update={"regions": [first.model_copy(update={"type": "mountain"}), *spec.regions[1:]]})
    with pytest.raises(InvalidWorldSpecError, match=rf"region '{first.id}' has type 'MOUNTAIN'"):
        WorldCompiler.compile(bad, 42, context=ctx)


def _node(i, item, x):
    return ResourceNodeState(id=i, kind="n", position=(float(x), 5.0), yields_item=item, remaining_charges=1, max_charges=1, required_ticks=1)


def _starting_ids(kind, nodes=(), buildings=(), coin_home_body=None):
    body = _body(10, kind, 5, 5, home_position=(5.0, 5.0))
    state = _state([body], list(buildings), list(nodes), regions=[_region("home", "WILDERNESS")], tick=0)
    return [p.place_id for p in starting_places(state, body)]


def test_a_grazer_near_grass_knows_it_and_a_predator_does_not():
    """rpg-designer Q1(i): a node counts only if its yield is in THIS subject's diet (grass_cover is graze food, hunger_recovery 20: items.yaml)."""
    grass = _node(7, "grass_cover", 8)
    assert "node:7" in _starting_ids("small_plant_eater", [grass])
    assert "node:7" not in _starting_ids("wolf", [grass])


def test_a_predator_near_meat_knows_it_and_only_a_node_beyond_the_reach_is_left_out():
    meat, far = _node(7, "raw_meat", 8), _node(8, "raw_meat", 40)
    ids = _starting_ids("wolf", [meat, far])
    assert "node:7" in ids and "node:8" not in ids


def test_a_non_coin_grazer_near_an_inn_knows_no_inn():
    """The designer's case (stage 1: small_plant_eater 54 knew inn 20007): a paid food building needs a body that keeps coin."""
    inn = _building(1, "inn", 7, 5)
    assert _starting_ids("small_plant_eater", buildings=[inn]) == []


def test_a_coin_keeping_homed_body_knows_the_inn_only_when_its_diet_takes_a_prepared_meal():
    from src.engine.appraisal import can_use_inn_meal
    inn = _building(1, "inn", 7, 5)
    goblin = _body(10, "goblin", 5, 5, home_position=(5.0, 5.0))
    ids = [p.place_id for p in starting_places(_state([goblin], [inn], regions=[_region("home", "WILDERNESS")], tick=0), goblin)]
    assert ("building:1" in ids) == can_use_inn_meal(goblin)


def test_the_home_food_reach_is_a_data_value_and_defaults_to_ten(settings):
    assert settings.home_food_radius_tiles == 10.0
    import dataclasses as dc
    near = _node(7, "grass_cover", 14)   # 9 tiles from the home at x=5
    body = _body(10, "small_plant_eater", 5, 5, home_position=(5.0, 5.0))
    state = _state([body], [], [near], regions=[_region("home", "WILDERNESS")], tick=0)
    assert [p.place_id for p in starting_places(state, body, settings)] == ["node:7"]
    short = dc.replace(settings, home_food_radius_tiles=5.0)
    assert starting_places(state, body, short) == ()


def test_a_newborn_gets_the_same_filter_at_its_birth_tick():
    """The births path calls the same function: a grazer newborn (home = the mother's) near grass knows it; a predator newborn does not."""
    from src.engine.known_places import with_known_places
    for kind, expect in (("small_plant_eater", True), ("wolf", False)):
        baby = _body(11, kind, 5, 5, home_position=(5.0, 5.0))
        state = _state([baby], [], [_node(7, "grass_cover", 8)], regions=[_region("home", "WILDERNESS")], tick=500)
        got = with_known_places(baby, starting_places(state, baby), 8)
        assert ("node:7" in got.cognition.memory.spatial.known_places) is expect
        assert all(p.last_seen_tick == 500 for p in got.cognition.memory.spatial.known_places.values())


def test_with_starting_knowledge_writes_the_bounded_memory_into_the_entities():
    state, subject = _world("TOWN")
    out = with_starting_knowledge(state)
    assert sorted(out.entities[10].cognition.memory.spatial.known_places) == ["building:1", "building:2"]
    assert state.entities[10].cognition.memory.spatial.known_places == {}   # the input state is untouched


# --- a carcass keys on the dead body's kind (rpg-designer ruling, M1 item 4 S1) ---------------------------------------------------------------

def _carcass_world(dead_kinds):
    dead = [_body(100 + i, k, 5, 5) for i, k in enumerate(dead_kinds)]
    corpses = [CorpseState(id=1000000 + 100 + i, original_entity_id=100 + i, position=(5.0, 5.0), items=[], decay_tick=500) for i in range(len(dead))]
    subject = _body(10, "human", 5, 5)
    return _state([subject] + dead, corpses=corpses, regions=[_region("r", "WILDERNESS")], tick=50), subject


def test_the_key_carries_the_dead_bodys_kind(settings):
    state, subject = _carcass_world(["wolf"])
    (place,) = [p for p in perceive_places(state, subject, settings).places if p.place_id.startswith("carcass:")]
    assert place.place_kind == "carcass:wolf" and place.place_id == "carcass:1000100"


def test_a_corpse_whose_dead_entity_is_gone_keys_unknown(settings):
    state, subject = _carcass_world(["wolf"])
    state = dataclasses.replace(state, entities={subject.id: subject})
    (place,) = [p for p in perceive_places(state, subject, settings).places if p.place_id.startswith("carcass:")]
    assert place.place_kind == "carcass:unknown"


def test_carcasses_of_two_kinds_are_held_in_separate_buckets(settings):
    state, subject = _carcass_world(["wolf", "goblin"])
    spatial = remember(SpatialMemory(), perceive_places(state, subject, settings), 1)   # K = 1 per key: one of each kind survives
    assert sorted(p.place_kind for p in spatial.known_places.values() if p.place_id.startswith("carcass:")) == ["carcass:goblin", "carcass:wolf"]


def test_nine_carcasses_of_one_kind_keep_the_eight_most_recent():
    spatial = SpatialMemory()
    for i in range(9):
        spatial = remember(spatial, PerceivedPlaces((KnownPlace(f"carcass:{i}", "carcass:wolf", (0.0, 0.0), i, PlaceSign()),)), 8)
    held = sorted(int(p.place_id.split(":")[1]) for p in spatial.known_places.values())
    assert held == list(range(1, 9))   # the oldest (0) was evicted


def test_a_re_sight_under_another_key_replaces_the_one_entry_by_place_id():
    first = KnownPlace("carcass:5", "carcass:wolf", (0.0, 0.0), 1, PlaceSign())
    again = KnownPlace("carcass:5", "carcass:goblin", (0.0, 0.0), 2, PlaceSign())
    spatial = remember(remember(SpatialMemory(), PerceivedPlaces((first,)), 8), PerceivedPlaces((again,)), 8)
    assert list(spatial.known_places) == ["carcass:5"] and spatial.known_places["carcass:5"].place_kind == "carcass:goblin"   # one entry, filed under the latest key


def test_a_carcass_re_read_as_unknown_keeps_the_first_known_kind():
    """The dead entity can leave the state while its corpse stays (entities_remove, src/engine/apply.py:290): the same body must not move to the `unknown` bucket."""
    seen = KnownPlace("carcass:5", "carcass:wolf", (0.0, 0.0), 1, PlaceSign())
    later = KnownPlace("carcass:5", "carcass:unknown", (0.0, 0.0), 9, PlaceSign())
    spatial = remember(remember(SpatialMemory(), PerceivedPlaces((seen,)), 8), PerceivedPlaces((later,)), 8)
    kept = spatial.known_places["carcass:5"]
    assert kept.place_kind == "carcass:wolf" and kept.last_seen_tick == 9   # the kind is kept, the sighting is refreshed
    first_unknown = remember(SpatialMemory(), PerceivedPlaces((later,)), 8)
    assert first_unknown.known_places["carcass:5"].place_kind == "carcass:unknown"   # a first sighting with no kind stays unknown


# --- the canonical dict: the key joins only when something is remembered (no proof-digest scheme bump) ---------------------------------------

def test_an_empty_memory_adds_no_key_and_a_non_empty_one_adds_it_sorted():
    assert "known_places" not in SpatialMemory().to_canonical_dict()
    canon = remember(SpatialMemory(), PerceivedPlaces((_place(2), _place(1))), 8).to_canonical_dict()
    assert [p["place_id"] for p in canon["known_places"]] == ["building:1", "building:2"]


def test_a_memory_that_empties_again_drops_the_key_so_the_digest_never_depends_on_history():
    full = remember(SpatialMemory(), PerceivedPlaces((_place(1),)), 8)
    emptied = dataclasses.replace(full, known_places={})   # the bound never empties a map (it keeps K >= 1 per kind); this is the only way a map becomes empty again
    assert emptied.to_canonical_dict() == SpatialMemory().to_canonical_dict()


# --- write on substance; refresh last_seen_tick only past the window (rpg-designer) --------------------------------------------------------

def _seen(place_id="building:1", kind="inn", tick=1, **sign):
    return KnownPlace(place_id, kind, (1.0, 1.0), tick, PlaceSign(**sign))


def test_a_re_sight_inside_the_window_changes_nothing():
    first = remember(SpatialMemory(), PerceivedPlaces((_seen(tick=10),)), 8, refresh_ticks=50)
    again = remember(first, PerceivedPlaces((_seen(tick=59),)), 8, refresh_ticks=50)
    assert again is first   # 49 < 50: the same object, so the phase stages nothing


def test_a_re_sight_at_or_past_the_window_refreshes_last_seen_tick():
    first = remember(SpatialMemory(), PerceivedPlaces((_seen(tick=10),)), 8, refresh_ticks=50)
    at = remember(first, PerceivedPlaces((_seen(tick=60),)), 8, refresh_ticks=50)
    assert at is not first and at.known_places["building:1"].last_seen_tick == 60


def test_a_sign_position_or_kind_change_inside_the_window_writes_at_once():
    first = remember(SpatialMemory(), PerceivedPlaces((_seen(tick=10),)), 8, refresh_ticks=50)
    for changed in (_seen(tick=11, open=False), _seen(tick=11, serves=("EAT",)), _seen(tick=11, food_visible=True), dataclasses.replace(_seen(tick=11), position=(2.0, 2.0)), _seen(tick=11, kind="shop")):
        out = remember(first, PerceivedPlaces((changed,)), 8, refresh_ticks=50)
        assert out is not first and out.known_places["building:1"] == changed


def test_a_new_place_and_an_eviction_write_at_once():
    first = remember(SpatialMemory(), PerceivedPlaces((_seen(tick=10),)), 1, refresh_ticks=50)
    out = remember(first, PerceivedPlaces((_seen("building:2", tick=11),)), 1, refresh_ticks=50)
    assert list(out.known_places) == ["building:2"]   # K=1: the new place evicted the older one


def test_equal_last_seen_ticks_at_the_bound_evict_by_place_id_on_every_run():
    for order in ((1, 2, 3), (3, 2, 1), (2, 3, 1)):   # the insertion order must not matter
        spatial = SpatialMemory()
        for i in order:
            spatial = remember(spatial, PerceivedPlaces((_seen(f"building:{i}", tick=5),)), 8)
        spatial = remember(spatial, PerceivedPlaces(tuple(_seen(f"building:{i}", tick=5) for i in range(4, 10))), 8)
        assert sorted(spatial.known_places) == [f"building:{i}" for i in range(2, 10)]   # nine places at tick 5, K=8: building:1 (the lowest id) is the one evicted, every time


def test_a_tick_with_nothing_new_stages_no_update_for_that_entity(settings):
    subject = _body(10, "human", 0, 0)
    state = _state([subject], [_building(1, "inn", 1, 0)], tick=10)
    first = KnownPlacesPhase.apply(state, StateUpdate())
    written = first.entity_updates[10].cognition_bundle_set
    seen_before = dataclasses.replace(subject, cognition=written)
    later = _state([seen_before], [_building(1, "inn", 1, 0)], tick=10 + settings.known_place_refresh_ticks - 1)
    assert 10 not in KnownPlacesPhase.apply(later, StateUpdate()).entity_updates   # the building is beside it, nothing changed, the window has not passed
    past = _state([seen_before], [_building(1, "inn", 1, 0)], tick=10 + settings.known_place_refresh_ticks)
    assert 10 in KnownPlacesPhase.apply(past, StateUpdate()).entity_updates   # the window passed: a refresh is staged


# --- the sign remembers the holder -----------------------------------------------------------------------------------------------------

def test_the_sign_records_the_faction_that_owns_the_buildings_region(settings):
    hall = _building(1, "inn", 3, 0)
    held = dataclasses.replace(_region("r1", "TOWN"), owner_faction_id=Faction.MONSTER_HORDE.value)
    assert building_sign(_state([], regions=[held]), hall, settings).holder == "monster_horde"
    assert building_sign(_state([], regions=[_region("r1", "TOWN")]), hall, settings).holder is None
    assert building_sign(_state([]), hall, settings).holder is None


def test_a_changed_holder_is_stored_at_the_next_sight_inside_the_window():
    first = remember(SpatialMemory(), PerceivedPlaces((_seen(tick=10),)), 8, refresh_ticks=50)
    out = remember(first, PerceivedPlaces((_seen(tick=11, holder="monster_horde"),)), 8, refresh_ticks=50)
    assert out is not first and out.known_places["building:1"].seen_state.holder == "monster_horde"


def test_the_holder_is_in_the_canonical_dict_only_when_set():
    assert "holder" not in PlaceSign().to_canonical_dict()
    assert PlaceSign(holder="monster_horde").to_canonical_dict()["holder"] == "monster_horde"


def test_a_sign_that_predates_the_holder_is_filled_with_none():
    state = _state([with_known_places(_body(1, "human", 5, 5), [_seen()], 8)])
    sign = state.entities[1].cognition.memory.spatial.known_places["building:1"].seen_state
    PlaceSign.holder.__delete__(sign)   # the unset slot an older pickle leaves
    fill_missing_fields(state, rules=[next(r for r in FIELD_RULES if r.name == "holder")])
    assert sign.holder is None
    check_schema({class_key(PlaceSign): ["open", "serves", "work_offered", "food_visible"]})


def test_the_refresh_window_is_a_data_value_with_a_default(settings):
    assert settings.known_place_refresh_ticks == 50

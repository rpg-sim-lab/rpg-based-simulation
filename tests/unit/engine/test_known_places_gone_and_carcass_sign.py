"""S2a writer additions (designer ruling, TCK-20261207-SUBJECTS-CHOOSE-FOOD-FROM-THEIR-KNOWN-PLACES): a carcass shows food only while an item with quantity is left on it, and a remembered place the subject
perceives GONE (on arrival at its tile, or inside the sight gate on a perception tick) is removed from its memory through the same typed path as an eviction; out of sight it is kept."""

import src.core.registries  # noqa: F401  (seeds the item registry from content)
from src.content.perception_settings import perception_settings
from src.core.cognition import KnownPlace, PlaceSign
from src.core.models.inventory import ItemStack
from src.core.models.world_records import CorpseState
from src.engine.known_places import KnownPlacesPhase, carcass_sign, forget, gone_places, with_known_places
from src.core.updates import StateUpdate
from tests.unit.engine.test_known_places_writer import _body, _building, _state

SETTINGS = perception_settings()


def _corpse(i, items, x=5.0, y=5.0):
    return CorpseState(id=i, original_entity_id=99, position=(x, y), items=items, decay_tick=500)


def _carcass_place(i, x=5.0, y=5.0):
    return KnownPlace(f"carcass:{i}", "carcass:wolf", (x, y), 1, PlaceSign(food_visible=True))


HUMAN, WOLF = _body(20, "human", 5, 5), _body(21, "wolf", 5, 5)


def test_a_carcass_shows_food_only_while_an_item_the_seeing_body_can_eat_is_left():
    assert carcass_sign(SETTINGS, _corpse(1, [ItemStack("raw_meat", 2)]), WOLF).food_visible
    assert not carcass_sign(SETTINGS, _corpse(2, []), WOLF).food_visible
    assert not carcass_sign(SETTINGS, _corpse(3, [ItemStack("raw_meat", 0)]), WOLF).food_visible
    ration_only = _corpse(4, [ItemStack("raw_meat", 0), ItemStack("travel_ration", 1)])
    assert carcass_sign(SETTINGS, ration_only, HUMAN).food_visible
    assert not carcass_sign(SETTINGS, ration_only, WOLF).food_visible   # the meal's own diet test: a wolf cannot eat a ration


def test_a_carcass_with_only_non_food_items_shows_no_food():
    """Review item 2 (TCK-20261211-THE-SEARCH-PROBE-...): corpse_goods turns every non-coin, non-meat stack into a ground item, so a gear-only carcass must not advertise food (the node_sign food check)."""
    assert not carcass_sign(SETTINGS, _corpse(5, [ItemStack("iron_sword", 1)]), WOLF).food_visible
    assert not carcass_sign(SETTINGS, _corpse(6, [ItemStack("iron_sword", 1), ItemStack("raw_meat", 0)]), WOLF).food_visible
    assert carcass_sign(SETTINGS, _corpse(7, [ItemStack("iron_sword", 1), ItemStack("raw_meat", 2)]), WOLF).food_visible


def test_a_remembered_carcass_that_decayed_is_forgotten_when_the_subject_stands_on_its_tile():
    subject = with_known_places(_body(10, "human", 5, 5), [_carcass_place(1)], 8)
    state = _state([subject], tick=51)   # the corpse is no longer in the world
    assert gone_places(state, subject, SETTINGS, perception_due=False) == ("carcass:1",)
    out = KnownPlacesPhase.apply(state, StateUpdate())
    assert "carcass:1" not in out.entity_updates[10].cognition_bundle_set.memory.spatial.known_places


def test_a_remembered_carcass_out_of_sight_is_kept():
    subject = with_known_places(_body(10, "human", 0, 0), [_carcass_place(1, 40.0, 40.0)], 8)
    state = _state([subject], tick=50)
    assert gone_places(state, subject, SETTINGS, perception_due=True) == ()


def test_a_place_still_standing_is_never_gone_and_a_closed_building_keeps_its_record():
    inn = _building(1, "inn", 6, 5, functional=False)
    place = KnownPlace("building:1", "inn", (6.0, 5.0), 1, PlaceSign(open=True, serves=("EAT",), food_visible=True))
    subject = with_known_places(_body(10, "human", 5, 5), [place], 8)
    assert gone_places(_state([subject], [inn], tick=50), subject, SETTINGS, perception_due=True) == ()


def test_forget_removes_listed_places_and_returns_the_same_memory_when_none_is_held():
    subject = with_known_places(_body(10, "human", 5, 5), [_carcass_place(1)], 8)
    spatial = subject.cognition.memory.spatial
    assert forget(spatial, ["carcass:2"]) is spatial
    assert "carcass:1" not in forget(spatial, ["carcass:1"]).known_places


def test_a_building_gone_from_its_neighbouring_tile_is_forgotten_on_arrival():
    place = KnownPlace("building:1", "inn", (6.0, 5.0), 1, PlaceSign(open=True, serves=("EAT",), food_visible=True))
    subject = with_known_places(_body(10, "human", 5, 5), [place], 8)
    assert gone_places(_state([subject], tick=50), subject, SETTINGS) == ("building:1",)


def _inn_record(i, x, y):
    return KnownPlace(f"building:{i}", "inn", (float(x), float(y)), 1, PlaceSign(open=True, serves=("EAT",), food_visible=True))


def test_a_different_building_on_the_remembered_tile_does_not_protect_the_old_record_and_is_written_as_a_new_sight():
    """Designer guard (owner yes #1045 7487080622 batch; removal is keyed on the REMEMBERED building's own id and position): building 2 now stands where building 1 was remembered."""
    subject = with_known_places(_body(10, "human", 5, 5), [_inn_record(1, 6, 5)], 8)
    state = _state([subject], [_building(2, "inn", 6, 5)], tick=51)
    assert gone_places(state, subject, SETTINGS) == ("building:1",)
    memory = KnownPlacesPhase.apply(state, StateUpdate()).entity_updates[10].cognition_bundle_set.memory.spatial.known_places
    assert "building:1" not in memory and "building:2" in memory


def test_an_adjacent_different_building_neither_triggers_nor_protects_the_removal():
    # the remembered building 1 stands at (6,5), the subject is at (5,5): present, so a different adjacent building 2 at (5,6) must not remove it ...
    subject = with_known_places(_body(10, "human", 5, 5), [_inn_record(1, 6, 5)], 8)
    state = _state([subject], [_building(1, "inn", 6, 5), _building(2, "inn", 5, 6)], tick=51)
    assert gone_places(state, subject, SETTINGS) == ()
    # ... and when building 1 is gone from its own tile, an adjacent building 2 elsewhere does not keep its record
    state = _state([subject], [_building(2, "inn", 5, 6)], tick=51)
    assert gone_places(state, subject, SETTINGS) == ("building:1",)

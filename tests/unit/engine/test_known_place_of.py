"""The known-places reader (M1 item 4 S2a; KNOW-05; TCK-20261207-SUBJECTS-CHOOSE-FOOD-FROM-THEIR-KNOWN-PLACES): ``known_place_of`` picks the nearest place the SUBJECT remembers and can use,
and a body that remembers none gets ``None`` whatever the true map holds. Usability is a filter at the reader, by properties only."""
import dataclasses

import src.core.registries  # noqa: F401  (seeds the item registry from content)
from src.core.cognition import KnownPlace, PlaceSign
from src.engine.known_places import CLASS_BUILDING, CLASS_NODE, known_place_of, with_known_places
from tests.unit.engine.test_known_places_writer import _body, _building, _node, _state


def _knows(entity, *places):
    return with_known_places(entity, places, 8)


def _node_place(node, food=True):
    return KnownPlace(f"node:{node.id}", node.kind, node.position, 1, PlaceSign(food_visible=food))


def _inn_place(b, **sign):
    sign = {"open": True, "serves": ("EAT",), "food_visible": True, **sign}
    return KnownPlace(f"building:{b.id}", b.kind, b.position, 1, PlaceSign(**sign))


def test_a_body_that_knows_no_node_gets_none_though_one_stands_beside_it():
    grass = _node(7, "grass_cover", 6)
    body = _body(10, "small_plant_eater", 5, 5)
    assert known_place_of(_state([body], nodes=[grass]), body, CLASS_NODE) is None


def test_the_nearest_known_usable_node_wins_and_a_nearer_unknown_one_does_not_count():
    near, far, unknown = _node(1, "grass_cover", 7), _node(2, "grass_cover", 12), _node(3, "grass_cover", 6)
    body = _knows(_body(10, "small_plant_eater", 5, 5), _node_place(far), _node_place(near))
    got = known_place_of(_state([body], nodes=[near, far, unknown]), body, CLASS_NODE)
    assert got is not None and got.place_id == "node:1"


def test_a_node_outside_the_diet_or_showing_no_food_is_skipped():
    meat, grass = _node(1, "raw_meat", 6), _node(2, "grass_cover", 9)
    herbivore = _knows(_body(10, "small_plant_eater", 5, 5), _node_place(meat), _node_place(grass))
    assert known_place_of(_state([herbivore], nodes=[meat, grass]), herbivore, CLASS_NODE).place_id == "node:2"
    empty = _knows(_body(11, "small_plant_eater", 5, 5), _node_place(grass, food=False))
    assert known_place_of(_state([empty], nodes=[grass]), empty, CLASS_NODE) is None


def test_ties_break_by_place_id_not_insertion_order():
    a, b = _node(2, "grass_cover", 7), _node(1, "grass_cover", 3)
    body = _knows(_body(10, "small_plant_eater", 5, 5), _node_place(a), _node_place(b))
    assert known_place_of(_state([body], nodes=[a, b]), body, CLASS_NODE).place_id == "node:1"


def test_a_paid_food_building_needs_a_coin_keeper_and_a_sign_that_shows_food_and_is_open():
    inn = _building(1, "inn", 7, 5)
    coin = _knows(_body(10, "human", 5, 5), _inn_place(inn))
    assert known_place_of(_state([coin], buildings=[inn]), coin, CLASS_BUILDING).place_id == "building:1"
    grazer = _knows(_body(11, "small_plant_eater", 5, 5), _inn_place(inn))
    assert known_place_of(_state([grazer], buildings=[inn]), grazer, CLASS_BUILDING) is None
    for closed in ({"open": False}, {"food_visible": False}, {"serves": ()}):
        body = _knows(_body(12, "human", 5, 5), _inn_place(inn, **closed))
        assert known_place_of(_state([body], buildings=[inn]), body, CLASS_BUILDING) is None


def test_the_reader_is_read_only_and_draws_no_random_number(monkeypatch):
    import random
    monkeypatch.setattr(random, "random", lambda: (_ for _ in ()).throw(AssertionError("RNG drawn")))
    grass = _node(1, "grass_cover", 7)
    body = _knows(_body(10, "small_plant_eater", 5, 5), _node_place(grass))
    state = _state([body], nodes=[grass])
    before = dataclasses.replace(body)
    known_place_of(state, body, CLASS_NODE)
    assert body == before


def test_a_gatherer_skips_a_node_last_seen_not_harvestable_and_takes_it_again_once_re_seen():
    """Designer ruling, owner yes #1045 7487080622 (7486914370 / 7486927187): open = harvestable now, with the sign produced by node_sign. An ore node seen empty is not chosen; once it regrows and is re-seen it is chosen again."""
    from dataclasses import replace
    from src.content.perception_settings import perception_settings
    from src.engine.known_places import node_sign
    settings = perception_settings()
    ore = _node(1, "iron_ore", 7)
    spent = replace(ore, remaining_charges=0)
    body = _knows(_body(10, "human", 5, 5), KnownPlace("node:1", ore.kind, ore.position, 1, node_sign(spent, settings)))
    assert known_place_of(_state([body], nodes=[spent]), body, CLASS_NODE, food_only=False) is None
    body = _knows(body, KnownPlace("node:1", ore.kind, ore.position, 9, node_sign(ore, settings)))
    assert known_place_of(_state([body], nodes=[ore]), body, CLASS_NODE, food_only=False).place_id == "node:1"


# --- carcasses (3a-ii): usability from the KEY carcass:<dead kind>, never from the live corpse ----------------------------------------------------------

def _carcass_place(i, dead_kind, food=True, pos=(7.0, 5.0)):
    return KnownPlace(f"carcass:{i}", f"carcass:{dead_kind}", pos, 1, PlaceSign(food_visible=food))


def test_a_meat_eater_takes_a_known_carcass_of_another_kind_and_the_corpse_need_not_exist_in_the_world():
    from src.engine.known_places import CLASS_CARCASS
    # The builder default faction is HERO_GUILD, a people culture that refuses a people carcass, so the wolf states a non-declaring one.
    wolf = _knows(_body(10, "wolf", 5, 5), _carcass_place(1, "goblin"))
    wolf = dataclasses.replace(wolf, identity=dataclasses.replace(wolf.identity, properties={**(wolf.identity.properties or {}), "faction_id": "wild_beast_pack"}))
    got = known_place_of(_state([wolf]), wolf, CLASS_CARCASS)   # no corpses in the state: the live corpse is never read from afar
    assert got is not None and got.place_id == "carcass:1"


def test_a_carcass_of_its_own_kind_of_a_kind_that_leaves_no_meat_or_one_the_diet_refuses_is_skipped():
    from src.engine.known_places import CLASS_CARCASS
    wolf = _knows(_body(10, "wolf", 5, 5), _carcass_place(1, "wolf"), _carcass_place(2, "unknown"))
    assert known_place_of(_state([wolf]), wolf, CLASS_CARCASS) is None   # own species, and an unknown dead kind
    herbivore = _knows(_body(11, "small_plant_eater", 5, 5), _carcass_place(3, "goblin"))
    assert known_place_of(_state([herbivore]), herbivore, CLASS_CARCASS) is None   # a plant-eater's diet does not take meat


def test_a_carcass_last_seen_with_no_food_left_is_skipped():
    from src.engine.known_places import CLASS_CARCASS
    wolf = _knows(_body(10, "wolf", 5, 5), _carcass_place(1, "goblin", food=False))
    assert known_place_of(_state([wolf]), wolf, CLASS_CARCASS) is None


# -- the two id/class readers that keep every direct read of the record in one module (designer ruling 12-08, S2a one-reader guard) --

def test_known_place_looks_a_place_up_by_id_and_a_body_that_does_not_know_it_gets_none():
    from src.engine.known_places import known_place
    near = _node(1, "grass_cover", 7)
    body = _knows(_body(10, "small_plant_eater", 5, 5), _node_place(near))
    assert known_place(body, "node:1").place_id == "node:1"
    assert known_place(body, "node:2") is None
    assert known_place(body, "building:1") is None  # the id's class is part of the key


def test_known_place_applies_no_usability_filter_and_does_not_mutate_the_record():
    from src.engine.known_places import known_place
    empty = _node(1, "grass_cover", 7)
    body = _knows(_body(10, "small_plant_eater", 5, 5), _node_place(empty, food=False))
    before = body.cognition.memory.spatial.known_places
    assert known_place(body, "node:1") is not None  # a place showing no food is still the subject's record; the caller's own test decides
    assert body.cognition.memory.spatial.known_places is before


def test_known_places_of_returns_only_the_class_in_len_then_id_order_and_applies_accept():
    from src.engine.known_places import known_places_of
    nodes = [_node(i, "grass_cover", 6 + i) for i in (10, 2, 3)]
    inn = _building(1, "inn", 7, 5)
    body = _knows(_body(10, "human", 5, 5), *[_node_place(n) for n in nodes], _node_place(_node(4, "grass_cover", 6), food=False), _inn_place(inn))
    assert [p.place_id for p in known_places_of(body, CLASS_NODE)] == ["node:2", "node:3", "node:4", "node:10"]  # (len, id): node:10 after the single-digit ids
    assert [p.place_id for p in known_places_of(body, CLASS_NODE, accept=lambda p: p.seen_state.food_visible)] == ["node:2", "node:3", "node:10"]
    assert [p.place_id for p in known_places_of(body, CLASS_BUILDING)] == ["building:1"]


def test_known_places_of_for_a_body_that_knows_nothing_is_an_empty_tuple_and_draws_no_random_number(monkeypatch):
    import random
    from src.engine.known_places import known_places_of
    monkeypatch.setattr(random, "random", lambda: (_ for _ in ()).throw(AssertionError("RNG drawn")))
    assert known_places_of(_body(10, "human", 5, 5), CLASS_NODE) == ()

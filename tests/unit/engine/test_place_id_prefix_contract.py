"""The place-id prefix contract (TCK-20261210-KNOWN-PLACE-READERS-TAKE-A-TYPED-SUBJECT-AND-STATE-THEIR-CONTRACT).

The readers in ``src.core.cognition`` pick a class's places by the prefix the writer gave their ids (``PLACE_ID_PREFIX``). Nothing else checks that convention, so this file does: every id the
writer produces carries its class's prefix, the map has one entry per class (and no prefix hides inside another), a place of each class is returned by its own class and no other, and the
``(len(place_id), place_id)`` order puts ``node:9`` before ``node:10``."""
import src.core.registries  # noqa: F401  (seeds the item registry from content)
from src.content.perception_settings import perception_settings
from src.core import cognition
from src.core.cognition import CLASS_BUILDING, CLASS_CARCASS, CLASS_NODE, CLASS_SIGHTING, PLACE_ID_PREFIX, PREY_SIGHTING_ID, HasCognition, KnownPlace, PlaceSign, known_place, known_places_of
from src.core.models.world_records import CorpseState
from src.core.state import ResourceNodeState
from src.engine import known_places as kp
from src.engine.known_places import arrival_places, with_known_places
from tests.unit.engine.test_known_places_writer import _body, _building, _state

SETTINGS = perception_settings()
STANDING_CLASSES = {CLASS_BUILDING, CLASS_NODE, CLASS_CARCASS}   # places a thing stands in: what the sight of places writes
ALL_CLASSES = STANDING_CLASSES | {CLASS_SIGHTING}


def _scene():
    node = ResourceNodeState(id=7, kind="herb", position=(5.0, 5.0), yields_item="herb", remaining_charges=1, max_charges=1, required_ticks=1)
    corpse = CorpseState(id=3, original_entity_id=99, position=(5.0, 5.0), items=[], decay_tick=500)
    subject = _body(10, "human", 5, 5)
    return subject, _state([subject], [_building(1, "inn", 6, 5)], [node], [corpse])


def test_every_id_the_writer_produces_starts_with_its_class_prefix():
    subject, state = _scene()
    seen = {}
    for place_class, place in kp._candidates(state, subject, SETTINGS):
        seen.setdefault(place_class, []).append(place.place_id)
    assert set(seen) == STANDING_CLASSES, f"the scene must produce a place of every standing class, got {sorted(seen)}"
    assert PREY_SIGHTING_ID.startswith(PLACE_ID_PREFIX[CLASS_SIGHTING])   # the one place no sight of places writes (test_prey_sighting_places holds its writer to this id)
    for place_class, ids in seen.items():
        assert all(i.startswith(PLACE_ID_PREFIX[place_class]) for i in ids), (place_class, ids)
    arrived = {p.place_id for p in arrival_places(state, subject, SETTINGS).places}
    assert arrived == {"building:1", "node:7", "carcass:3"}


def test_the_prefix_map_has_one_entry_per_class_and_no_prefix_hides_inside_another():
    assert set(PLACE_ID_PREFIX) == ALL_CLASSES == {v for k, v in vars(cognition).items() if k.startswith("CLASS_") and isinstance(v, str)}
    prefixes = list(PLACE_ID_PREFIX.values())
    assert all(p.endswith(":") and len(p) > 1 for p in prefixes)
    assert not [(a, b) for a in prefixes for b in prefixes if a != b and a.startswith(b)]


def test_a_place_of_each_class_is_returned_by_its_own_class_and_by_no_other():
    place = {CLASS_BUILDING: KnownPlace("building:1", "inn", (1.0, 1.0), 1, PlaceSign()), CLASS_NODE: KnownPlace("node:7", "herb", (2.0, 2.0), 1, PlaceSign()),
             CLASS_CARCASS: KnownPlace("carcass:3", "carcass:wolf", (3.0, 3.0), 1, PlaceSign()), CLASS_SIGHTING: KnownPlace(PREY_SIGHTING_ID, PREY_SIGHTING_ID, (4.0, 4.0), 1, PlaceSign())}
    subject = with_known_places(_body(10, "human", 5, 5), list(place.values()), 8)
    for place_class, expected in place.items():
        assert known_places_of(subject, place_class) == (expected,), place_class
        assert known_place(subject, expected.place_id) == expected


def test_the_order_puts_a_shorter_id_first_so_node_9_comes_before_node_10():
    ids = ["node:10", "node:9", "node:100", "node:2"]
    subject = with_known_places(_body(10, "human", 5, 5), [KnownPlace(i, "herb", (1.0, 1.0), 1, PlaceSign()) for i in ids], 8)
    got = [p.place_id for p in known_places_of(subject, CLASS_NODE)]
    assert got == ["node:2", "node:9", "node:10", "node:100"] and got != sorted(ids)


def test_an_entity_state_satisfies_the_subject_protocol():
    """Run-time part of the typing: an ``EntityState`` has the ``cognition`` the readers ask for. The static part is mypy_gate over the src callers (mypy does not check tests/)."""
    subject, _ = _scene()
    assert isinstance(subject, HasCognition)
    assert not isinstance(object(), HasCognition)

"""Item 6 stage R2 (TCK-20261218-M1-A-SPECIES-FIELD-EATS-OWN-KIND-REPLACES-THE-SAME-SPECIES-RULES): the species field `eats_own_kind` is the one
own-kind rule (diet gate, carcass keys), and a same-faction PREDATION block applies only between two people-kinds (CONFLICT-05, ruling A).
Entities come from the compiled `crowded_frontier` (it holds trolls, wolves and people)."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content.schema import SpeciesDefinition
from src.core.species import species_of
from src.engine import appraisal
from src.engine.appraisal import HUNT_HUNGER, Relation, can_eat, can_eat_kind, refuses_own_kind
from src.engine.hostility import is_feeding_kill, relation
from tests.helpers.scenario import compile_world

HUNGRY = HUNT_HUNGER + 40.0


def _first(state, species, faction=None):
    from src.entities.identity_resolver import get_faction_id_str

    return next(e for e in state.entities.values() if species_of(e) == species and (faction is None or get_faction_id_str(e) == faction))


def _beside(target, anchor, dx=1.0):
    x, y = anchor.navigation.position
    return replace(target, navigation=replace(target.navigation, position=(x + dx, y)))


def _hungry(e):
    return replace(e, biological=replace(e.biological, hunger=HUNGRY))


@pytest.fixture(scope="module")
def world():
    return compile_world("crowded_frontier", 42)


def test_the_field_defaults_to_false_and_rejects_a_non_bool():
    fields = SpeciesDefinition.model_fields
    assert fields["eats_own_kind"].default is False
    with pytest.raises(Exception):
        SpeciesDefinition.model_validate({"eats_own_kind": "maybe"})


def test_no_declared_species_eats_its_own_kind_yet():
    from src.engine.behavior_consumers import get_catalog

    assert not [s.id for s in get_catalog().species.values() if s.eats_own_kind]


def test_two_hungry_trolls_beside_each_other_do_not_prey_on_each_other(world):
    a = _hungry(_first(world, "troll"))
    b = _hungry(_beside(_first(world, "troll"), a))
    b = replace(b, id=a.id + 100000)
    assert relation(a, b, night=False, tick=5) is Relation.NONE
    assert relation(b, a, night=False, tick=5) is Relation.NONE
    assert refuses_own_kind("troll", "troll") and not can_eat(a, b)


def test_a_hungry_troll_beside_a_same_faction_wolf_may_prey_on_it(world):
    from src.entities.identity_resolver import get_faction_id_str

    troll = _hungry(_first(world, "troll"))
    wolf = _beside(_first(world, "wolf", get_faction_id_str(troll)), troll)
    assert relation(troll, wolf, night=False, tick=5) is Relation.PREDATION  # new ecology, ruling A pin (a); the pair goes to rpg-designer


def test_two_hungry_people_kinds_of_one_faction_do_not_prey_on_each_other(world):
    from src.entities.identity_resolver import get_faction_id_str

    human = _hungry(_first(world, "human"))
    faction = get_faction_id_str(human)
    other = next((e for e in world.entities.values() if e.id != human.id and get_faction_id_str(e) == faction and species_of(e) != "human"
                  and can_eat_kind("human", species_of(e))), None)
    if other is None:
        pytest.skip("no same-faction people-kind of another species the human can eat in this world")
    assert relation(human, _beside(other, human), night=False, tick=5) is not Relation.PREDATION


def test_a_scavenger_refuses_its_own_kinds_corpse_at_both_sites():
    assert refuses_own_kind("wolf", "wolf") and not refuses_own_kind("wolf", "human")
    assert not can_eat_kind("wolf", "wolf")


def test_with_the_field_true_a_kind_may_eat_its_own_and_the_effects_follow(world, monkeypatch):
    wolf_a = _hungry(_first(world, "wolf"))
    wolf_b = replace(_beside(_first(world, "wolf"), wolf_a), id=wolf_a.id + 100000)
    real = appraisal.get_kind_properties

    def patched(kind):
        species, body = real(kind)
        if kind == "wolf" and species is not None:
            species = species.model_copy(update={"eats_own_kind": True})
        return species, body

    monkeypatch.setattr(appraisal, "get_kind_properties", patched)
    assert can_eat(wolf_a, wolf_b) and can_eat_kind("wolf", "wolf") and not refuses_own_kind("wolf", "wolf")


def test_an_unknown_body_split_is_pinned_known_places_refuses_it_and_tactical_rest_does_not_test_species():
    """Limits line (divergence 2.107): tactical_rest eats an unknown corpse, so a kind can eat its own once the dead record is gone."""
    from src.engine.known_places import UNKNOWN_BODY_KIND, _usable_carcass

    class _Seen:
        food_visible = True

    class _Place:
        place_kind = f"carcass:{UNKNOWN_BODY_KIND}"
        seen_state = _Seen()

    assert _usable_carcass(object(), _Place()) is False


def test_a_same_species_pair_is_none_without_the_perception_gate_running_twice(world, monkeypatch):
    human = _first(world, "human")
    mate = replace(_beside(_first(world, "human"), human), id=human.id + 100000)
    calls = []
    real = appraisal.perceives
    monkeypatch.setattr(appraisal, "perceives", lambda *a, **k: calls.append(1) or real(*a, **k))
    assert relation(human, mate, night=False, tick=5) is not Relation.PREDATION
    assert len(calls) <= 1

"""A checkpoint that holds the seven social records loads as one card per creature (TCK-20261228-ONE-CARD-PER-CREATURE-HOLDS-TRUST-GRUDGE-AND-DEFEATS).

The old file is written by this build in the old shape: a stand-in ``SocialBond`` class and the old field list of ``SocialComponent``."""
import dataclasses

import pytest

from src.content.creature_card_settings import creature_card_settings
from src.core.builder import V2EntityBuilder
from src.core.models import social as social_models
from src.core.models.social import CreatureCard, RelationshipRole, SocialComponent
from src.core.state import AuthoritativeState
from src.core.trust import known_ids
from src.core.updates import SocialUpdate
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.checkpoint_fields import (
    CheckpointFieldMissingError,
    fill_missing_fields,
)
from src.engine.checkpoint_schema import (
    check_schema,
    class_key,
    dump_with_schema,
    load_payload,
)
from src.systems.social_systems.relationships import RelationshipService

SOCIAL = class_key(SocialComponent)
BOND_FIELDS = [("target_id", int), ("familiarity", float), ("sentiment", float), ("last_interaction_tick", int), ("role", RelationshipRole)]
OLD_FIELDS = ["trust_history", "familiarity_history", "grudge_history", "combat_loss_counts", "bonds", "nemesis_ids", "regional_reputation", "betrayal_count",
              "public_reputation", "heroism_score", "notoriety_score", "last_offer_tick", "rejection_count"]
KEPT = ["regional_reputation", "betrayal_count", "public_reputation", "heroism_score", "notoriety_score", "last_offer_tick"]


def _state(cards=()) -> AuthoritativeState:
    body = V2EntityBuilder(1).kind("hero").location(1.0, 1.0).social(cards=cards, public_reputation=1.5).build()
    return AuthoritativeState(tick=3, seed=7, entities={1: body})


def _old_dump(monkeypatch, fields, records):
    """A body's state as a build wrote it whose SocialComponent had ``fields``; ``records(bond)`` gives the values of the removed ones."""
    with monkeypatch.context() as m:
        bond = dataclasses.make_dataclass("SocialBond", BOND_FIELDS, frozen=True, slots=True)
        bond.__module__ = social_models.__name__
        m.setattr(social_models, "SocialBond", bond, raising=False)
        held = records(bond)
        m.setattr(SocialComponent, "__getstate__", lambda self: [held[n] if n in held else getattr(self, n) for n in fields])
        payload, schema = dump_with_schema(_state())
    schema = {k: list(v) for k, v in schema.items()}
    schema[SOCIAL] = list(fields)
    return payload, schema


def _records(bond):
    return {
        "trust_history": {9: 0.5, 2: 0.0},
        "familiarity_history": {},
        "grudge_history": {3: 2.5},
        "combat_loss_counts": {4: 2},
        "bonds": {2: bond(2, 0.75, -0.25, 40, RelationshipRole.RIVAL), 5: bond(5, 0.1, 0.9, 12, RelationshipRole.FRIEND)},
        "nemesis_ids": {6, 3},
        "rejection_count": {7: 3},
    }


EXPECTED = [
    CreatureCard(subject_id=9, trust=0.5),
    CreatureCard(subject_id=2, trust=0.0, feeling=-0.25, familiarity=0.75, renewed_tick=40, role=RelationshipRole.RIVAL),
    CreatureCard(subject_id=3, grudge=2.5, sworn_enemy=True),
    CreatureCard(subject_id=4, defeats=2),
    CreatureCard(subject_id=5, feeling=0.9, familiarity=0.1, renewed_tick=12, role=RelationshipRole.FRIEND),
    CreatureCard(subject_id=6, sworn_enemy=True),
    CreatureCard(subject_id=7, refusals=3),
]


def _load(payload, schema):
    check_schema(schema)
    return fill_missing_fields(load_payload(payload, schema))


def test_every_value_of_the_old_records_lands_on_a_card(monkeypatch):
    loaded = _load(*_old_dump(monkeypatch, OLD_FIELDS, _records))
    body = loaded.entities[1]

    assert type(body.social) is SocialComponent
    assert body.social.cards == {card.subject_id: card for card in EXPECTED}
    assert body.social.public_reputation == 1.5
    assert list(known_ids(body)) == [9, 2]
    assert CanonicalStateHasher.get_hash(loaded) == CanonicalStateHasher.get_hash(_state(EXPECTED))


def test_a_body_with_more_creatures_than_a_new_one_would_hold_keeps_them_all(monkeypatch):
    def records(bond):
        return {**{name: {} for name in OLD_FIELDS if name not in KEPT}, "nemesis_ids": set(), "trust_history": {i: 0.1 for i in range(2, 22)}}

    loaded = _load(*_old_dump(monkeypatch, OLD_FIELDS, records))

    social = loaded.entities[1].social
    assert len(social.cards) == 20
    after = RelationshipService.process_update(social, SocialUpdate(tick_set=4, trust_delta={2: 0.1}))
    assert len(after.cards) == creature_card_settings().cards_max


def test_a_checkpoint_with_neither_the_records_nor_cards_is_refused_by_name(monkeypatch):
    payload, schema = _old_dump(monkeypatch, KEPT, lambda bond: {})

    with pytest.raises(CheckpointFieldMissingError, match="'cards'"):
        _load(payload, schema)


def test_a_checkpoint_saved_now_loads_as_the_same_state():
    state = _state(EXPECTED)

    loaded = _load(*dump_with_schema(state))

    assert loaded.entities[1].social == state.entities[1].social
    assert CanonicalStateHasher.get_hash(loaded) == CanonicalStateHasher.get_hash(state)

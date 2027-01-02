"""TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND: a campaign survivor keeps the rank it was born with, through the real record and the real rebuild."""
from __future__ import annotations

import pytest

from src.content_semantics.birth_talent import with_birth_gift
from src.core.birth_gift import (
    BirthGift,
    UnknownBirthRankError,
    UnknownBirthTraitError,
)
from src.core.builder import V2EntityBuilder
from src.domains.campaigns.orchestrator import CampaignOrchestrator
from src.domains.campaigns.state import EntityCarryForward
from tests.unit.domains.campaigns.test_campaign_orchestrator import _make_manifest, _real_episode_spec


def _carry(**kw) -> EntityCarryForward:
    base = dict(entity_id=42, level=4, xp=900, equipment={}, reputation=0.8, alive=True, kind="human", role=3, faction=1)
    base.update(kw)
    return EntityCarryForward(**base)


def _rebuilt(cf: EntityCarryForward):
    orch = CampaignOrchestrator(_make_manifest(n_episodes=2))
    orch.state.persistent_entities[42] = cf
    return orch._build_initial_state(11, _real_episode_spec()).entities[42]


def _extracted(gift) -> EntityCarryForward:
    entity = with_birth_gift(V2EntityBuilder(42).kind("human").location(3.0, 4.0).build(), gift)
    final_state = type("S", (), {"entities": {42: entity}})()
    return CampaignOrchestrator(_make_manifest(n_episodes=2))._extract_entity_carry_forwards(final_state)[42]


def test_a_gifted_survivor_is_gifted_after_an_episode():
    cf = EntityCarryForward.from_dict(_extracted(BirthGift("gifted")).to_dict())
    assert cf.birth_rank == "gifted"
    assert _rebuilt(cf).lifecycle.birth_gift == BirthGift("gifted")


def test_a_record_from_before_the_field_gives_a_body_with_no_gift():
    old = _carry().to_dict()
    del old["birth_rank"]
    assert _rebuilt(EntityCarryForward.from_dict(old)).lifecycle.birth_gift is None


def test_a_body_with_no_gift_is_recorded_with_none():
    assert _extracted(None).birth_rank == ""


def test_a_survivor_keeps_its_traits_and_a_record_without_them_has_none():
    gift = BirthGift("gifted", ("strong_arms", "big_frame"))
    record = _extracted(gift).to_dict()
    assert _rebuilt(EntityCarryForward.from_dict(record)).lifecycle.birth_gift == gift
    del record["birth_traits"]
    assert _rebuilt(EntityCarryForward.from_dict(record)).lifecycle.birth_gift == BirthGift("gifted")


def test_a_trait_that_is_no_longer_in_the_data_refuses_the_rebuild():
    with pytest.raises(UnknownBirthTraitError, match="'no_such_trait'.*entity 42"):
        _rebuilt(_carry(birth_rank="common", birth_traits=("no_such_trait",)))


def test_a_rank_that_is_no_longer_in_the_data_refuses_the_rebuild():
    with pytest.raises(UnknownBirthRankError, match="no_such_rank.*entity 42"):
        _rebuilt(_carry(birth_rank="no_such_rank"))

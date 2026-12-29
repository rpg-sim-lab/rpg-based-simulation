"""
Social relationship and reputation tests.
- RPG-0056: social_reputation_vs_meaning
"""
import pytest

from src.content.creature_card_settings import creature_card_settings
from src.core.builder import V2EntityBuilder, build_parent_bond_updates_for_birth
from src.core.creature_cards import card_of, cards_of
from src.core.models.social import CreatureCard, RelationshipRole
from src.core.state import AuthoritativeState
from src.core.updates import EntityUpdate, SocialBondUpdate, SocialUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.systems.social_systems.relationships import RelationshipService


def _fresh_social():
    return V2EntityBuilder(entity_id=1).identity(role=0).build().social


def test_one_blow_leaves_a_bond_and_a_grudge_and_no_trust():
    blow = SocialUpdate(
        tick_set=7,
        bond_updates=[SocialBondUpdate(target_id=99, sentiment_delta=-0.1, familiarity_delta=0.05)],
        grudge_delta={99: 0.25},
    )
    card = card_of(RelationshipService.process_update(_fresh_social(), blow), 99)

    assert (card.feeling, card.familiarity, card.grudge, card.trust) == (-0.1, 0.05, 0.25, None)


def test_one_update_with_more_new_creatures_than_the_limit_leaves_the_limit():
    limit = creature_card_settings().cards_max
    update = SocialUpdate(tick_set=1, grudge_delta={other: 0.5 for other in range(100, 100 + limit + 3)})

    social = RelationshipService.process_update(_fresh_social(), update)

    assert [card.subject_id for card in cards_of(social)] == list(range(100, 100 + limit))


def test_a_body_that_holds_more_than_the_limit_is_cut_at_its_next_write():
    limit = creature_card_settings().cards_max
    held = [CreatureCard(subject_id=other, trust=0.5) for other in range(100, 100 + limit + 4)]
    social = V2EntityBuilder(entity_id=1).social(cards=held).build().social

    unnamed = RelationshipService.process_update(social, SocialUpdate(heroism_delta=0.1))
    named = RelationshipService.process_update(social, SocialUpdate(tick_set=1, trust_delta={100: 0.1}))

    assert unnamed.cards is social.cards
    assert len(list(cards_of(named))) == limit


def test_every_touched_card_is_stamped_with_the_tick_and_no_other():
    social = V2EntityBuilder(entity_id=1).social(cards=[CreatureCard(subject_id=5, trust=0.1)]).build().social

    after = RelationshipService.process_update(social, SocialUpdate(tick_set=42, combat_loss_delta={6: 1}))

    assert (card_of(after, 5).renewed_tick, card_of(after, 6).renewed_tick) == (0, 42)


@pytest.mark.parametrize("field", [
    {"trust_delta": {9: 0.1}},
    {"grudge_delta": {9: 0.1}},
    {"bond_updates": [SocialBondUpdate(target_id=9, familiarity_delta=0.1)]},
    {"nemesis_promotion": [9]},
    {"combat_loss_delta": {9: 1}},
    {"rejection_increment": {9: 1}},
])
def test_an_update_that_names_a_creature_without_a_tick_is_refused(field):
    with pytest.raises(ValueError, match="creature 9 brings no tick_set"):
        RelationshipService.process_update(_fresh_social(), SocialUpdate(**field))


def test_a_merge_keeps_the_later_tick():
    early, late = SocialUpdate(tick_set=3, trust_delta={1: 0.1}), SocialUpdate(tick_set=8, trust_delta={2: 0.1})

    assert (early.merge(late).tick_set, late.merge(early).tick_set) == (8, 8)


def test_a_birth_marks_the_child_as_family_and_a_later_blow_keeps_the_mark():
    born = build_parent_bond_updates_for_birth([1], child_entity_id=99, birth_tick=5)[0].social
    social = RelationshipService.process_update(_fresh_social(), born)
    blow = SocialUpdate(tick_set=6, bond_updates=[SocialBondUpdate(target_id=99, sentiment_delta=-0.1)])

    assert card_of(social, 99).family
    assert card_of(RelationshipService.process_update(social, blow), 99).family


def test_relationship_familiarity_gain():
    entity = V2EntityBuilder(entity_id=1).identity(role=0).build()
    state = AuthoritativeState(tick=0, seed=1, entities={1: entity})
    
    # Increase familiarity with entity 99
    update = EntityUpdate(
        entity_id=1,
        social=SocialUpdate(tick_set=1, bond_updates=[SocialBondUpdate(target_id=99, familiarity_delta=0.1)])
    )
    state_upd = StateUpdate(entity_updates={1: update})

    new_state = ApplyPath.apply_generation(state, state_upd)
    social = new_state.entities[1].social

    assert card_of(social, 99).familiarity == 0.1

def test_relationship_trust_evidence():
    entity = V2EntityBuilder(entity_id=1).identity(role=0).build()
    state = AuthoritativeState(tick=0, seed=1, entities={1: entity})
    
    # Increase trust with entity 99
    update = EntityUpdate(
        entity_id=1,
        social=SocialUpdate(tick_set=1, trust_delta={99: 0.5})
    )
    state_upd = StateUpdate(entity_updates={1: update})
    
    new_state = ApplyPath.apply_generation(state, state_upd)
    social = new_state.entities[1].social
    
    assert card_of(social, 99).trust == 0.5

def test_public_reputation_impact():
    entity = V2EntityBuilder(entity_id=1).identity(role=0).build()
    state = AuthoritativeState(tick=0, seed=1, entities={1: entity})
    
    # Perform heroic deed
    update = EntityUpdate(
        entity_id=1,
        social=SocialUpdate(heroism_delta=0.5)
    )
    state_upd = StateUpdate(entity_updates={1: update})
    
    new_state = ApplyPath.apply_generation(state, state_upd)
    social = new_state.entities[1].social
    
    assert social.heroism_score == 0.5
    assert social.public_reputation == 1.5 # Base 1.0 + 0.5

def test_social_bond_role_set_via_authoritative_update_only():
    """
    Logic ID: SOC-217/SOC-247. role can only be set through SocialBondUpdate.role_set
    -> RelationshipService.process_update(), the sole authoritative apply path.
    """
    entity = V2EntityBuilder(entity_id=1).identity(role=0).build()

    update = SocialUpdate(
        tick_set=1,
        bond_updates=[SocialBondUpdate(target_id=99, role_set=RelationshipRole.RIVAL)]
    )
    new_social = RelationshipService.process_update(entity.social, update)

    assert card_of(new_social, 99).role == RelationshipRole.RIVAL


def test_process_update_role_set_none_preserves_existing_role():
    """
    A None role_set is a no-op for role -- it leaves the existing bond's role
    untouched. Logic ID: SOC-247.
    """
    entity = V2EntityBuilder(entity_id=1).identity(role=0).build()

    first_update = SocialUpdate(
        tick_set=1,
        bond_updates=[SocialBondUpdate(target_id=99, role_set=RelationshipRole.FRIEND)]
    )
    social_after_first = RelationshipService.process_update(entity.social, first_update)
    assert card_of(social_after_first, 99).role == RelationshipRole.FRIEND

    second_update = SocialUpdate(
        tick_set=1,
        bond_updates=[SocialBondUpdate(target_id=99, familiarity_delta=0.1)]
    )
    social_after_second = RelationshipService.process_update(social_after_first, second_update)

    assert card_of(social_after_second, 99).role == RelationshipRole.FRIEND
    assert card_of(social_after_second, 99).familiarity == pytest.approx(0.1)


def test_public_reputation_locality_differs_by_region_after_region_scoped_event():
    """
    TCK-20260904-REPUTATION-LOCALITY-SCOPE (AC #2): a region-scoped reputation-affecting
    event updates SocialComponent.regional_reputation[region_id] independently of the
    retained global scalar. Two reads at different regions diverge after only one region
    receives an event; the untouched region and the global scalar keep their defaults.
    """
    entity = V2EntityBuilder(entity_id=1).identity(role=0).build()

    update = SocialUpdate(regional_reputation_delta={"region_a": 0.5})
    new_social = RelationshipService.process_update(entity.social, update)

    assert new_social.regional_reputation["region_a"] == pytest.approx(0.5)
    assert new_social.regional_reputation.get("region_b", 0.0) == 0.0
    assert new_social.regional_reputation["region_a"] != new_social.regional_reputation.get("region_b", 0.0)
    # The retained global scalar is unaffected by a region-scoped delta.
    assert new_social.public_reputation == 1.0


def test_regional_reputation_delta_clamped_to_public_reputation_range():
    """Regional reputation clamps to [0.0, 2.0], matching public_reputation's own clamp."""
    entity = V2EntityBuilder(entity_id=1).identity(role=0).build()

    over_update = SocialUpdate(regional_reputation_delta={"region_a": 5.0})
    over_social = RelationshipService.process_update(entity.social, over_update)
    assert over_social.regional_reputation["region_a"] == pytest.approx(2.0)

    under_update = SocialUpdate(regional_reputation_delta={"region_a": -5.0})
    under_social = RelationshipService.process_update(over_social, under_update)
    assert under_social.regional_reputation["region_a"] == pytest.approx(0.0)


def test_regional_reputation_delta_merges_by_summing_per_region():
    """SocialUpdate.merge() sums regional_reputation_delta by key."""
    first = SocialUpdate(regional_reputation_delta={"region_a": 0.2})
    second = SocialUpdate(regional_reputation_delta={"region_a": 0.1, "region_b": 0.3})

    merged = first.merge(second)

    assert merged.regional_reputation_delta["region_a"] == pytest.approx(0.3)
    assert merged.regional_reputation_delta["region_b"] == pytest.approx(0.3)
    # Existing composition rules for reputation_set/heroism_delta/notoriety_delta unchanged.
    reputation_merge = SocialUpdate(reputation_set=1.2).merge(SocialUpdate(reputation_set=1.8))
    assert reputation_merge.reputation_set == 1.8
    heroism_merge = SocialUpdate(heroism_delta=0.1).merge(SocialUpdate(heroism_delta=0.2))
    assert heroism_merge.heroism_delta == pytest.approx(0.3)


def test_merge_sums_every_keyed_delta_dict_with_its_own_key_type():
    """TCK-20261112-SOCIALUPDATE-MERGE-REUSES-ITS-LOOP-KEY-ACROSS-KEY-TYPES: merge() sums the int-keyed
    trust, grudge and combat-loss deltas, each by its own key (the str-keyed regional-reputation
    delta has its own test above). Keys on one side only are kept."""
    first = SocialUpdate(
        trust_delta={1: 0.2, 2: 0.1},
        grudge_delta={1: 0.3},
        combat_loss_delta={7: 1},
    )
    second = SocialUpdate(
        trust_delta={1: 0.1, 3: 0.4},
        grudge_delta={1: 0.1, 4: 0.2},
        combat_loss_delta={7: 2, 8: 1},
    )

    merged = first.merge(second)

    assert merged.trust_delta == {1: pytest.approx(0.3), 2: pytest.approx(0.1), 3: pytest.approx(0.4)}
    assert merged.grudge_delta == {1: pytest.approx(0.4), 4: pytest.approx(0.2)}
    assert merged.combat_loss_delta == {7: 3, 8: 1}


def test_heroism_and_notoriety_deltas_apply_identically_to_birth_seeded_reputation():
    """TCK-20260904-INHERITED-REPUTATION-SEED (AC4): a birth-seeded public_reputation value
    (simulated here via V2EntityBuilder's construction-time seed, standing in for
    birth_record()'s own seed write) moves by the exact same heroism_delta/notoriety_delta
    amount as the SocialComponent class default -- proving process_update() has no
    floor/ceiling/persistence special-cased to birth-seed origin, and that this ticket adds
    zero new decay logic to RelationshipService.process_update()."""
    birth_seeded = V2EntityBuilder(entity_id=1).identity(role=0).social(public_reputation=0.6).build()
    default_seeded = V2EntityBuilder(entity_id=2).identity(role=0).build()
    assert default_seeded.social.public_reputation == 1.0

    heroism_update = SocialUpdate(heroism_delta=0.2)
    birth_seeded_after = RelationshipService.process_update(birth_seeded.social, heroism_update)
    default_after = RelationshipService.process_update(default_seeded.social, heroism_update)

    assert birth_seeded_after.public_reputation == pytest.approx(0.8)
    assert default_after.public_reputation == pytest.approx(1.2)
    assert (birth_seeded_after.public_reputation - birth_seeded.social.public_reputation) == pytest.approx(
        default_after.public_reputation - default_seeded.social.public_reputation
    )

    notoriety_update = SocialUpdate(notoriety_delta=0.15)
    birth_seeded_notoriety = RelationshipService.process_update(birth_seeded_after, notoriety_update)
    default_notoriety = RelationshipService.process_update(default_after, notoriety_update)

    assert (birth_seeded_notoriety.public_reputation - birth_seeded_after.public_reputation) == pytest.approx(
        default_notoriety.public_reputation - default_after.public_reputation
    )


def test_sustained_positive_sentiment_derives_role_to_friend():
    """TCK-20260907-SOCIALBOND-ROLE-WRITE-PATH (SOC-248): a real sentiment_delta crossing
    the FRIEND_SENTIMENT_THRESHOLD (0.8) through the authoritative apply-path -- not an
    explicit role_set -- derives role to FRIEND. This is the real, live production trigger
    (fires wherever sentiment_delta already flows today: contracts.py, combat.py,
    appraisal.py), unlike role_set which has zero real (non-test) callers."""
    entity = V2EntityBuilder(entity_id=1).identity(role=0).build()

    update = SocialUpdate(
        tick_set=1,
        bond_updates=[SocialBondUpdate(target_id=99, sentiment_delta=0.85)]
    )
    new_social = RelationshipService.process_update(entity.social, update)

    assert card_of(new_social, 99).feeling == pytest.approx(0.85)
    assert card_of(new_social, 99).role == RelationshipRole.FRIEND


def test_sustained_negative_sentiment_derives_role_to_rival():
    """SOC-248: the mirror-negative case, reusing appraisal.py's own real TOTAL_DISTRUST
    bound (bond.sentiment < -0.8) as RIVAL_SENTIMENT_THRESHOLD."""
    entity = V2EntityBuilder(entity_id=1).identity(role=0).build()

    update = SocialUpdate(
        tick_set=1,
        bond_updates=[SocialBondUpdate(target_id=99, sentiment_delta=-0.85)]
    )
    new_social = RelationshipService.process_update(entity.social, update)

    assert card_of(new_social, 99).feeling == pytest.approx(-0.85)
    assert card_of(new_social, 99).role == RelationshipRole.RIVAL


def test_mid_band_sentiment_change_does_not_derive_a_role():
    """SOC-248: a real sentiment_delta that does not cross either extreme leaves role at
    its NEUTRAL default -- this is not a tautology, since a naive implementation could
    derive role on every bond_update regardless of magnitude."""
    entity = V2EntityBuilder(entity_id=1).identity(role=0).build()

    update = SocialUpdate(
        tick_set=1,
        bond_updates=[SocialBondUpdate(target_id=99, sentiment_delta=0.3)]
    )
    new_social = RelationshipService.process_update(entity.social, update)

    assert card_of(new_social, 99).feeling == pytest.approx(0.3)
    assert card_of(new_social, 99).role == RelationshipRole.NEUTRAL


def test_derived_friend_role_is_not_demoted_by_a_later_mid_band_sentiment_update():
    """SOC-248: once derived (not just explicitly role_set), a promotion is sticky against
    a later sentiment_delta that lands back in the mid-band -- a regression-catching
    assertion that a naive "always re-derive from current sentiment" implementation would
    fail (it would silently reset role to NEUTRAL on the second update below)."""
    entity = V2EntityBuilder(entity_id=1).identity(role=0).build()

    first_update = SocialUpdate(
        tick_set=1,
        bond_updates=[SocialBondUpdate(target_id=99, sentiment_delta=0.9)]
    )
    social_after_first = RelationshipService.process_update(entity.social, first_update)
    assert card_of(social_after_first, 99).role == RelationshipRole.FRIEND

    second_update = SocialUpdate(
        tick_set=1,
        bond_updates=[SocialBondUpdate(target_id=99, sentiment_delta=-0.3)]
    )
    social_after_second = RelationshipService.process_update(social_after_first, second_update)

    assert card_of(social_after_second, 99).feeling == pytest.approx(0.6)
    assert card_of(social_after_second, 99).role == RelationshipRole.FRIEND


def test_extreme_negative_sentiment_can_flip_an_existing_friend_role_to_rival():
    """SOC-248: unlike nemesis_ids' own one-way-only promotion, a role derivation is not
    one-way across the FRIEND/RIVAL boundary itself -- a real, extreme sentiment reversal
    (e.g. a betrayal) can flip an existing FRIEND bond to RIVAL, since both are derived from
    the same live sentiment signal, not independently latched flags."""
    entity = V2EntityBuilder(entity_id=1).identity(role=0).build()

    first_update = SocialUpdate(
        tick_set=1,
        bond_updates=[SocialBondUpdate(target_id=99, sentiment_delta=0.9)]
    )
    social_after_first = RelationshipService.process_update(entity.social, first_update)
    assert card_of(social_after_first, 99).role == RelationshipRole.FRIEND

    second_update = SocialUpdate(
        tick_set=1,
        bond_updates=[SocialBondUpdate(target_id=99, sentiment_delta=-1.8)]
    )
    social_after_second = RelationshipService.process_update(social_after_first, second_update)

    assert card_of(social_after_second, 99).feeling == pytest.approx(-0.9)
    assert card_of(social_after_second, 99).role == RelationshipRole.RIVAL


def test_explicit_role_set_overrides_a_contradicting_derived_sentiment():
    """SOC-248: an explicit role_set still takes priority over the sentiment-derivation
    even when they'd disagree -- role_set remains a real, honored override, not dead
    scaffolding replaced outright by the new derivation."""
    entity = V2EntityBuilder(entity_id=1).identity(role=0).build()

    update = SocialUpdate(
        tick_set=1,
        bond_updates=[SocialBondUpdate(target_id=99, sentiment_delta=0.9, role_set=RelationshipRole.RIVAL)]
    )
    new_social = RelationshipService.process_update(entity.social, update)

    assert card_of(new_social, 99).feeling == pytest.approx(0.9)
    assert card_of(new_social, 99).role == RelationshipRole.RIVAL


def test_zero_sentiment_delta_bond_update_does_not_touch_role():
    """SOC-248: a bond_update with sentiment_delta left at its 0.0 default (e.g. a pure
    familiarity touch) must not evaluate role derivation at all --
    this is TCK-20260824-RELATIONSHIP-ROLE-FIELD's own established
    test_process_update_role_set_none_preserves_existing_role guarantee, re-asserted here
    directly against the new derivation code path added by this ticket."""
    entity = V2EntityBuilder(entity_id=1).identity(role=0).build()

    first_update = SocialUpdate(
        tick_set=1,
        bond_updates=[SocialBondUpdate(target_id=99, sentiment_delta=0.9)]
    )
    social_after_first = RelationshipService.process_update(entity.social, first_update)
    assert card_of(social_after_first, 99).role == RelationshipRole.FRIEND

    second_update = SocialUpdate(
        tick_set=1,
        bond_updates=[SocialBondUpdate(target_id=99, familiarity_delta=0.1)]
    )
    social_after_second = RelationshipService.process_update(social_after_first, second_update)

    assert card_of(social_after_second, 99).role == RelationshipRole.FRIEND
    assert card_of(social_after_second, 99).familiarity == pytest.approx(0.1)

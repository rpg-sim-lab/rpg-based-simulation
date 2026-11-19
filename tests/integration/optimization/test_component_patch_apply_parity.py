# Compliance IDs: PERF-015
import pytest
from src.core.state import (
    AuthoritativeState, EntityState, NavigationComponent, CombatComponent,
    BiologicalComponent, LifecycleComponent, StaminaComponent, StrategicComponent,
    AttributeComponent, IdentityComponent, InventoryComponent, LifeStage, SocialBond, SocialComponent
)
from src.core.self_model import SelfModelBundle, KnowledgeModelComponent, KnowledgeFact, UnknownFact
from src.core.updates import (
    StateUpdate, EntityUpdate, NavigationUpdate, CombatUpdate, AttributeUpdate, IdentityUpdate
)
from src.engine.cadence import SystemCadence
from src.engine.apply import ApplyPath
from src.engine.pipeline import AuthoritativeApplyPipeline
from src.systems.social_systems.relationships import RelationshipService
from src.engine.patches import extract_patches, NavigationPatch, CombatPatch, AttributePatch, IdentityPatch, SelfModelPatch

def test_component_patch_apply_parity():
    # Setup rich multi-domain entity state
    entities = {}
    for i in range(1, 11):
        entities[i] = EntityState(
            id=i,
            kind="HERO",
            navigation=NavigationComponent(position=(float(i * 10), float(i * 10))),
            combat=CombatComponent(hp=100, max_hp=100, alive=True, atk=15, def_stat=5, speed=1, readiness=100.0),
            biological=BiologicalComponent(),
            lifecycle=LifecycleComponent(age_ticks=50, max_age_ticks=2000, active=True),
            stamina=StaminaComponent(current=100.0, max_stamina=100.0),
            attributes=AttributeComponent(strength=10, agility=10),
            identity=IdentityComponent(role="WARRIOR", evolution_level=1),
            inventory=InventoryComponent(),
            strategic=StrategicComponent()
        )
    
    state = AuthoritativeState(tick=10, seed=12345, world_time=5000, entities=entities)
    
    # Construct complex update across multiple components
    e_upds = {
        1: EntityUpdate(entity_id=1, navigation=NavigationUpdate(target_set=(50.0, 50.0))),
        3: EntityUpdate(entity_id=3, attributes=AttributeUpdate(strength_delta=5)),
        4: EntityUpdate(entity_id=4, identity=IdentityUpdate(role_set="PALADIN"))
    }
    
    update = StateUpdate(entity_updates=e_upds, force_full_scan=True)
    
    # Verify patch extraction
    patches1 = extract_patches(1, e_upds[1])
    assert any(isinstance(p, NavigationPatch) for p in patches1)
    
    # Refine through pipeline
    refined_upd = AuthoritativeApplyPipeline.refine(state, update)
    
    # Authoritative systems (like combat resolution) attach combat updates to the refined update
    refined_e_upds = dict(refined_upd.entity_updates)
    combat_upd = EntityUpdate(entity_id=2, combat=CombatUpdate(hp_delta=-25), readiness_delta=15.0)
    patches2 = extract_patches(2, combat_upd)
    assert any(isinstance(p, CombatPatch) for p in patches2)
    refined_e_upds[2] = combat_upd
    refined_upd = refined_upd.replace(entity_updates=refined_e_upds)
    
    # Apply through ApplyPath
    new_state = ApplyPath.apply_generation(state, refined_upd, next_tick=11, cadence=SystemCadence())
    
    # Assert correct component transformations
    assert new_state.tick == 11
    assert new_state.entities[1].navigation.position == (10.0, 11.0)
    assert new_state.entities[2].combat.hp == 75
    assert new_state.entities[2].combat.readiness == 100.0 # 100 + 15 clamped to 100.0
    assert new_state.entities[3].attributes.strength == 15
    assert new_state.entities[4].identity.role == "PALADIN"


def test_life_stage_set_survives_full_apply_pipeline():
    """TCK-20260824-LIFE-STAGE-TRANSITIONS: mirrors the existing role_set -> 'PALADIN' pattern
    above, but for IdentityUpdate.life_stage_set, run through the full ApplyPath.apply_generation()
    pipeline (not just IdentityPatch.apply() in isolation) to catch a replace()-kwarg-omission bug."""
    entity = EntityState(id=1, kind="HERO", identity=IdentityComponent(life_stage=LifeStage.ADULT))
    state = AuthoritativeState(tick=1, seed=1, world_time=100, entities={1: entity})

    e_upd = EntityUpdate(entity_id=1, identity=IdentityUpdate(life_stage_set=LifeStage.ELDER))
    update = StateUpdate(entity_updates={1: e_upd}, force_full_scan=True)

    new_state = ApplyPath.apply_generation(state, update, next_tick=2, cadence=SystemCadence())

    assert new_state.entities[1].identity.life_stage == LifeStage.ELDER


def test_new_maturity_field_survives_apply_generation_round_trip():
    """TCK-20260831-CREATURE-TERRITORY-LIFECYCLE: mirrors
    test_life_stage_set_survives_full_apply_pipeline's pattern for the new
    IdentityUpdate.territory_maturity_delta field, run through the full
    ApplyPath.apply_generation() pipeline (not just IdentityPatch.apply() in isolation) to
    catch a replace()-kwarg-omission bug."""
    entity = EntityState(id=1, kind="goblin_warrior", identity=IdentityComponent(territory_maturity=0.0))
    state = AuthoritativeState(tick=1, seed=1, world_time=100, entities={1: entity})

    e_upd = EntityUpdate(entity_id=1, identity=IdentityUpdate(territory_maturity_delta=5.0))
    update = StateUpdate(entity_updates={1: e_upd}, force_full_scan=True)

    new_state = ApplyPath.apply_generation(state, update, next_tick=2, cadence=SystemCadence())

    assert new_state.entities[1].identity.territory_maturity == 5.0


def test_magical_demonic_entity_spawn_commits_through_authoritative_apply_path():
    """TCK-20260902-REPRODUCTION-MAGICAL-DEMONIC-PATH: a parentless magical/demonic entity
    built via EntityGenerator.spawn_magical_demonic_entity() and appended to
    StateUpdate.entities_add must survive a full ApplyPath.apply_generation() round-trip,
    including its birth-record fields and full-ADULT life stage (no maturation clock)."""
    from src.systems.world_systems.generator import EntityGenerator

    state = AuthoritativeState(tick=5000, seed=42, world_time=100, entities={})

    generator = EntityGenerator(seed=42)
    entity = generator.spawn_magical_demonic_entity(
        (10.0, 20.0), state=state, difficulty_tier=4, birth_tick=5000,
    )

    update = StateUpdate(entities_add=[entity], force_full_scan=True)
    new_state = ApplyPath.apply_generation(state, update, next_tick=5001, cadence=SystemCadence())

    result_entity = new_state.entities[entity.id]
    assert result_entity.kind == "magical_demonic_entity"
    assert result_entity.lifecycle.parent_a_entity_id is None
    assert result_entity.lifecycle.parent_b_entity_id is None
    assert result_entity.lifecycle.birth_tick == 5000
    assert result_entity.lifecycle.birth_city_id is None
    assert result_entity.identity.life_stage == LifeStage.ADULT


def test_birth_record_writes_genetic_profile_via_authoritative_apply_path():
    """TCK-20260902-REPRODUCTION-GENETICS-INHERITANCE: a combined child GeneticProfile,
    produced by V2EntityBuilder.birth_record()'s new parent-profile kwargs, must survive a
    full ApplyPath.apply_generation() round-trip -- never a direct mutation."""
    from src.core.builder import V2EntityBuilder
    from src.core.enums import EntityRole
    from src.systems.lifecycle_systems.genetics import GeneticsSystem

    parent_a_profile = GeneticsSystem.generate_profile_from_seed(1)
    parent_b_profile = GeneticsSystem.generate_profile_from_seed(2)

    child = (V2EntityBuilder(99)
             .location(0.0, 0.0)
             .birth_record(
                 parent_a_entity_id=1, parent_b_entity_id=2, birth_tick=10,
                 parent_a_genetic_profile=parent_a_profile,
                 parent_b_genetic_profile=parent_b_profile,
                 parent_a_role=EntityRole.HERO, parent_b_role=EntityRole.HERO,
             )
             .build())

    assert child.lifecycle.genetic_profile is not None

    state = AuthoritativeState(tick=10, seed=42, world_time=100, entities={})
    update = StateUpdate(entities_add=[child], force_full_scan=True)
    new_state = ApplyPath.apply_generation(state, update, next_tick=11, cadence=SystemCadence())

    result_profile = new_state.entities[99].lifecycle.genetic_profile
    assert result_profile == child.lifecycle.genetic_profile
    for attr in ("strength_mult", "agility_mult", "intelligence_mult",
                 "wisdom_mult", "constitution_mult", "charisma_mult"):
        assert 0.8 <= getattr(result_profile, attr) <= 1.3


def test_parent_bond_updates_for_birth_apply_through_authoritative_path():
    """TCK-20260902-REPRODUCTION-HUMANOID-CADENCE-PHASE: the reciprocal parent-side
    SocialBond updates produced by build_parent_bond_updates_for_birth() for both real
    parent entities must survive a full ApplyPath.apply_generation() round-trip, landing
    at familiarity=0.8/sentiment=0.8 -- never a direct mutation."""
    from src.core.builder import build_parent_bond_updates_for_birth

    parent_a = EntityState(id=1, kind="HUMAN")
    parent_b = EntityState(id=2, kind="HUMAN")
    state = AuthoritativeState(tick=10, seed=42, world_time=100, entities={1: parent_a, 2: parent_b})

    parent_updates = build_parent_bond_updates_for_birth([1, 2], child_entity_id=99, birth_tick=10)
    update = StateUpdate(
        entity_updates={u.entity_id: u for u in parent_updates},
        force_full_scan=True,
    )
    new_state = ApplyPath.apply_generation(state, update, next_tick=11, cadence=SystemCadence())

    for parent_id in (1, 2):
        bond = new_state.entities[parent_id].social.bonds[99]
        assert bond.familiarity == 0.8
        assert bond.sentiment == 0.8
        assert bond.last_interaction_tick == 10


def test_birth_commits_through_authoritative_apply_path(monkeypatch):
    """A birth is two applied updates: the conception at the check (the mother's PregnancyState, the father's cooldown) and, exactly at term, the newborn in
    `entities_add` with both parents' cooldown and reciprocal SocialBond updates. Both must survive a full ApplyPath.apply_generation() round-trip. The chance is forced to 1
    through a test profile value (never RNG patching); the shipped mate gate stays on and the pair has the friend leg (mutual sentiment at the imported FRIEND_SENTIMENT_THRESHOLD);
    the term tick and the intervals are read from the profile, never a literal."""
    from src.systems.world_systems.generator import EntityGenerator
    from src.world import births

    real = births.get_catalog()
    profile = real.get_reproduction_profile(real.species["human"].reproduction_profile)

    class _CertainCatalog:
        def get_reproduction_profile(self, profile_id):
            return real.get_reproduction_profile(profile_id).model_copy(update={"birth_chance_per_check": 1.0})

        def __getattr__(self, name):
            return getattr(real, name)

    monkeypatch.setattr(births, "get_catalog", lambda: _CertainCatalog())

    def adult(entity_id, position, friend_id):
        return EntityState(
            id=entity_id, kind="human",
            navigation=NavigationComponent(position=position),
            combat=CombatComponent(hp=100, max_hp=100, alive=True),
            identity=IdentityComponent(role="CITIZEN", life_stage=LifeStage.ADULT),
            lifecycle=LifecycleComponent(age_ticks=5000, max_age_ticks=20000, active=True),
            social=SocialComponent(bonds={friend_id: SocialBond(target_id=friend_id, sentiment=RelationshipService.FRIEND_SENTIMENT_THRESHOLD)}),
        )

    check_tick = 90
    state = AuthoritativeState(tick=check_tick, seed=42, world_time=1000, entities={101: adult(101, (10.0, 10.0), 102), 102: adult(102, (10.5, 10.5), 101)})

    # The check: a conception, no newborn yet, applied through the authoritative path.
    conception = births.BirthService.process_births(state, EntityGenerator(seed=42))
    assert not conception.entities_add
    (mother_id,) = [i for i, u in conception.entity_updates.items() if u.lifecycle and u.lifecycle.pregnancy_set]
    father_id = 102 if mother_id == 101 else 101
    conceived = ApplyPath.apply_generation(state, conception, next_tick=check_tick + 1, cadence=SystemCadence())
    pregnancy = conceived.entities[mother_id].lifecycle.pregnancy
    due = check_tick + profile.gestation_ticks
    assert pregnancy.father_entity_id == father_id and pregnancy.conceived_tick == check_tick and pregnancy.due_tick == due
    assert conceived.entities[father_id].lifecycle.reproduction_cooldowns[mother_id] == check_tick + profile.min_birth_interval_ticks

    # The term: the newborn is in entities_add exactly at the due tick and commits through the same path.
    at_term = AuthoritativeState(tick=due, seed=42, world_time=1000, entities=conceived.entities, next_entity_id=conceived.next_entity_id)
    update = births.BirthService.process_births(at_term, EntityGenerator.for_state(at_term))
    assert len(update.entities_add) == 1
    child = update.entities_add[0]
    new_state = ApplyPath.apply_generation(at_term, update, next_tick=due + 1, cadence=SystemCadence())

    result_child = new_state.entities[child.id]
    assert result_child.kind == "human"
    assert result_child.lifecycle.parent_a_entity_id == mother_id
    assert result_child.lifecycle.parent_b_entity_id == father_id
    assert result_child.lifecycle.birth_tick == due
    assert result_child.identity.life_stage == LifeStage.CHILD
    assert new_state.entities[mother_id].lifecycle.pregnancy is None
    assert new_state.entities[mother_id].lifecycle.reproduction_cooldowns[father_id] == due + profile.min_birth_interval_ticks

    for parent_id in (mother_id, father_id):
        bond = new_state.entities[parent_id].social.bonds[child.id]
        assert bond.familiarity == 0.8
        assert bond.sentiment == 0.8


def test_self_model_patch_apply_parity_durable_materialization():
    """
    TCK-20260703-SIMQ-UPLIFT3-BRANCH-B (supplementary fix): direct regression guard for
    Finding 5 — EntityUpdate.self_model_bundle_set must durably materialize into
    entity.self_model end-to-end through ApplyPath.apply_generation(), via the new
    SelfModelPatch (src/engine/patches.py).
    """
    entity = EntityState(id=1, kind="HERO", combat=CombatComponent(hp=100, max_hp=100, alive=True))
    state = AuthoritativeState(tick=1, seed=1, world_time=100, entities={1: entity})

    bundle = SelfModelBundle(
        knowledge=KnowledgeModelComponent(
            facts={"coal_ore": KnowledgeFact(subject="coal_ore", fact_type="material_source", details={"source": "old_mine"})},
            unknowns={"iron_ore": UnknownFact(subject="iron_ore", reason="never_queried")},
        )
    )

    e_upd = EntityUpdate(entity_id=1, self_model_bundle_set=bundle)

    # Patch-extraction sanity check
    patches = extract_patches(1, e_upd)
    assert any(isinstance(p, SelfModelPatch) for p in patches)

    update = StateUpdate(entity_updates={1: e_upd}, force_full_scan=True)
    new_state = ApplyPath.apply_generation(state, update, next_tick=2, cadence=SystemCadence())

    result_entity = new_state.entities[1]
    assert result_entity.self_model == bundle  # full equality, not just not-None
    assert result_entity.self_model.knowledge.facts["coal_ore"].details == {"source": "old_mine"}
    assert result_entity.self_model.knowledge.unknowns["iron_ore"].reason == "never_queried"

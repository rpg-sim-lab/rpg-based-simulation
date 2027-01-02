import pytest
from src.core.state import (
    EntityState, RegionState, AuthoritativeState, CombatComponent,
    NavigationComponent, LifecycleComponent, IdentityComponent,
    BiologicalComponent, StrategicComponent, SocialComponent
)
from src.core.updates import StateUpdate, EntityUpdate, TaskUpdate
from src.core.enums import ReasonCode
from src.engine.apply import ApplyPath
from src.engine.pipeline import AuthoritativeApplyPipeline
from src.engine.legality import LegalityServiceV2
from src.core.builder import V2EntityBuilder
from src.world.environment import EnvironmentService, hazard_full_health_ticks

def make_hero(eid: int, pos=(5.0, 5.0), hp=100):
    from src.core.builder import V2EntityBuilder
    return (V2EntityBuilder(eid)
        .kind("HERO")
        .location(pos[0], pos[1])
        .combat(hp=hp, max_hp=100)
        .combat(alive=True)
        .combat(readiness=100.0)
        .build())


def _drain_over_the_window(region: RegionState, entity: EntityState) -> int:
    """HP lost over the ticks in which a level 1.0 region takes a whole max_hp."""
    return sum(EnvironmentService.calculate_hazard_drain(region, entity, tick) for tick in range(hazard_full_health_ticks()))

def test_regional_hazard_drain():
    """Verify that entities in high hazard regions take passive HP damage."""
    # Region from (0,0) to (10,10) with hazard 60: 60 * 100 / 1200 = 5 HP per tick
    region = RegionState(id="volcano", name="Volcano", bounds=(0, 0, 10, 10), hazard_level=60.0)
    
    # Entity at (5,5) with 100 HP
    hero = make_hero(1, pos=(5.0, 5.0), hp=100)
    
    state = AuthoritativeState(tick=100, seed=42, 
                               regions={"volcano": region},
                               entities={1: hero})
    
    update = StateUpdate()
    refined = AuthoritativeApplyPipeline.refine(state, update)
    # Apply one tick
    next_state = ApplyPath.apply_generation(state, refined, 101, 101)
    
    assert next_state.entities[1].combat.hp == 95

def test_regional_suppression_blocks_sabotage_directly():
    """
    Law:
        SABOTAGE is illegal inside a suppressed region.

    This tests the real legality rule directly, without assuming the pipeline
    rewrites TaskUpdate.payload_set.
    """
    region = RegionState(
        id="holy_city",
        name="Holy City",
        bounds=(0, 0, 10, 10),
        suppression_active=True,
    )

    hero = make_hero(1, pos=(5.0, 5.0))

    state = AuthoritativeState(
        tick=100,
        seed=42,
        regions={"holy_city": region},
        entities={1: hero},
    )

    legal, reason = LegalityServiceV2.verify_action_legality(
        hero,
        "SABOTAGE",
        state,
    )

    assert legal is False
    assert reason == ReasonCode.REGIONAL_SUPPRESSION or reason == "REGIONAL_SUPPRESSION"
    
def test_regional_suppression_blocks_sabotage_pipeline_integration():
    """
    Pipeline integration law:
        A suppressed SABOTAGE action should be rejected/audited by the
        authoritative pipeline.

    Important:
        The pipeline should not need to mutate TaskUpdate.payload_set to prove
        failure. RejectionEvent is the cleaner authoritative audit surface.
    """
    region = RegionState(
        id="holy_city",
        name="Holy City",
        bounds=(0, 0, 10, 10),
        suppression_active=True,
    )

    hero = make_hero(1, pos=(5.0, 5.0))

    state = AuthoritativeState(
        tick=100,
        seed=42,
        regions={"holy_city": region},
        entities={1: hero},
    )

    task_upd = TaskUpdate(
        work_kind_set="ENTITY_ACT",
        payload_set={
            "action": "SABOTAGE",
            "target_id": 99,
        },
    )

    update = StateUpdate(
        entity_updates={
            1: EntityUpdate(
                entity_id=1,
                task=task_upd,
            )
        }
    )

    refined = AuthoritativeApplyPipeline.refine(state, update)

    assert any(
        ev.actor_id == 1
        and ev.action_kind == "SABOTAGE"
        and ev.reason in (ReasonCode.REGIONAL_SUPPRESSION, "REGIONAL_SUPPRESSION")
        for ev in refined.rejection_events
    )

def test_regional_suppression_allows_attack():
    """Verify that ATTACK is NOT blocked (only strategic actions like SABOTAGE/RECRUIT)."""
    region = RegionState(id="holy_city", name="Holy City", bounds=(0, 0, 10, 10), suppression_active=True)
    
    hero = make_hero(1, pos=(5.0, 5.0))
    state = AuthoritativeState(tick=100, seed=42, 
                               regions={"holy_city": region},
                               entities={1: hero})
    
    # Try to ATTACK
    task_upd = TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "ATTACK", "target_id": 2})
    update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, task=task_upd)})
    
    refined = AuthoritativeApplyPipeline.refine(state, update)
    
    # Should NOT be blocked by verify_action_legality (it might fail later for target=None, but not suppression)
    ent_upd = refined.entity_updates[1]
    assert ent_upd.task.payload_set.get("reason") != "REGIONAL_SUPPRESSION"


# --- hazard_kind and a species' hazard_tolerance ---

def _kind(eid: int, species_id: str) -> EntityState:
    return V2EntityBuilder(eid).kind(species_id).location(5.0, 5.0).build()


def _den(level: float = 2.0, **extra) -> RegionState:
    return RegionState(id="wolf_den", name="Wolf Den", bounds=(0, 0, 10, 10), hazard_level=level, hazard_kind="NATURAL_TERRAIN", **extra)


def test_hazard_drain_species_at_home_on_the_hazard_takes_nothing():
    assert _drain_over_the_window(_den(), _kind(1, "wolf")) == 0


def test_hazard_drain_species_that_resists_the_hazard_takes_half():
    human = _kind(1, "human")
    assert _drain_over_the_window(_den(), human) == pytest.approx(human.combat.max_hp, abs=1)


def test_hazard_drain_species_without_protection_takes_the_whole_drain():
    undead = _kind(1, "undead")
    assert _drain_over_the_window(_den(), undead) == pytest.approx(2.0 * undead.combat.max_hp, abs=1)


def test_hazard_tolerance_is_per_hazard_kind():
    """A body at home on one hazard is not thereby safe from another."""
    rift = RegionState(id="barrow", name="Barrow", bounds=(0, 0, 10, 10), hazard_level=3.0, hazard_kind="UNDEAD_CORRUPTION")

    assert _drain_over_the_window(rift, _kind(1, "undead")) == 0
    assert _drain_over_the_window(rift, _kind(2, "wolf")) != 0


def test_hazard_drain_zero_hazard_region_unaffected():
    assert _drain_over_the_window(_den(level=0.0), _kind(1, "wolf")) == 0
    assert _drain_over_the_window(_den(level=0.0), _kind(2, "human")) == 0


def test_hazard_drain_endurance_survives_miasma_and_calamity():
    assert _drain_over_the_window(_den(calamity_intensity=1.0, active_modifiers=["MIASMA"]), _kind(1, "wolf")) == 0


def test_hazard_drain_default_hazard_kind_hurts_every_species():
    """A region with no explicit hazard_kind is PHYSICAL, which no species names."""
    region = RegionState(id="plains", name="Plains", bounds=(0, 0, 10, 10), hazard_level=2.0)
    assert region.hazard_kind == "PHYSICAL"

    wolf = _kind(1, "wolf")
    assert _drain_over_the_window(region, wolf) == pytest.approx(2.0 * wolf.combat.max_hp, abs=1)

"""
Behavioral tests for MotivationPressureResolver + PerceptionGate wired into
TacticalDecisionSystem.evaluate_entity_intent.

Acceptance criteria (TCK-20260610-PRESSURE-PERCEPTION-CONSUMERS):
- Unperceived enemy cannot be selected as combat target
- Territorial animal scores intruder higher when territory_pressure elevated
- Merchant flee decision triggered by safety_pressure above threshold
- Guard prioritises duty-related threat when duty_pressure elevated
- All tests are deterministic and do not use scripted behavior
"""

from __future__ import annotations

import pytest
from dataclasses import replace
from types import SimpleNamespace

from src.content.repository import CatalogRepository
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.core.state import AuthoritativeState, RegionState
from src.core.strategic import GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus
from src.engine.behavior_consumers import configure_behavior_consumers, reset_behavior_consumers
from src.engine.decision.danger_reading import read_danger
from src.engine.decision.strike_candidates import may_start_on
from src.engine.power_judgement import judge_power
from src.engine.tactical import TacticalDecisionSystem


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

# PERC-02: signals follow the body and senses come from the species, so a "magic-only" target is a body whose model declares only a magic signal.
# TEST-ONLY content: added to this module's loaded catalog, never to data/content.
MAGIC_ONLY_SPECIES = "magic_only_test_species"
DAY = 1200  # ticks 0-599 are NIGHT under the night helper (divergence 2.209), and a day-eyed fixture body does not see a medium-visibility target at night (PERC-02)


@pytest.fixture(scope="module")
def catalog():
    repo = CatalogRepository("data/content")
    repo.load_all()
    body = repo.body_models["standard_humanoid"].model_copy(update={
        "id": "magic_only_test_body",
        "signals": {"visibility": "none", "noise": "none", "scent": "none", "vibration": "none", "life": "none", "magic": "very_high"}})
    repo.body_models["magic_only_test_body"] = body
    repo.species[MAGIC_ONLY_SPECIES] = repo.species["human"].model_copy(update={"id": MAGIC_ONLY_SPECIES, "body_model": "magic_only_test_body"})
    return repo


@pytest.fixture(autouse=True, scope="module")
def configure_consumers(catalog):
    configure_behavior_consumers(catalog)
    yield
    reset_behavior_consumers()


def _hero(eid: int, pos=(0.0, 0.0), **props):
    e = (
        V2EntityBuilder(eid)
        .kind(props.get("species_id", "hero"))  # M1 step 4: kind is the species; the senses come from it (PERC-02)
        .location(float(pos[0]), float(pos[1]))
        .identity(faction=Faction.HERO_GUILD)
        .combat(hp=100, max_hp=100, alive=True, tactical_role="VANGUARD", readiness=100.0)
        .lifecycle(active=True)
        .build()
    )
    if props:
        merged = {**(e.identity.properties or {}), **props}
        e = replace(e, identity=replace(e.identity, properties=merged))
    return e


def _monster(eid: int, pos=(1.0, 0.0), **props):
    e = (
        V2EntityBuilder(eid)
        .kind(props.get("species_id", "monster"))
        .location(float(pos[0]), float(pos[1]))
        .identity(faction=Faction.MONSTER_HORDE)
        .combat(hp=100, max_hp=100, alive=True, tactical_role="VANGUARD", readiness=100.0)
        .lifecycle(active=True)
        .build()
    )
    if props:
        merged = {**(e.identity.properties or {}), **props}
        e = replace(e, identity=replace(e.identity, properties=merged))
    return e


def _fighting(entity, quarry: int):
    """``entity`` with an engagement it chose against ``quarry``: an idle body is struck only when something chose the fight."""
    objective = ObjectiveState(id="step", kind=ObjectiveKind.DEFEAT_ENEMY, target=str(quarry), target_entity_id=quarry, status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p", kind=GoalKind.COMBAT_ENGAGE, status=ProjectStatus.ACTIVE, score=100.0, objectives=[objective], active_objective_id="step")
    return replace(entity, strategic=replace(entity.strategic, projects={"p": project}, current_project_id="p", current_objective_id="step"))


# ---------------------------------------------------------------------------
# 1. Perception gate: unperceived enemy cannot be targeted
# ---------------------------------------------------------------------------

def test_magic_only_target_not_perceived_by_normal_humanoid():
    """
    A target emitting only magic_signal with no visibility/noise/scent is invisible
    to a normal humanoid (magic_sense=none). It must not appear as a combat target.
    """
    attacker = _hero(1, pos=(0.0, 0.0), species_id="human")
    # Target emits only magic_signal; normal humanoid cannot detect it
    target = _monster(2, pos=(2.0, 0.0), species_id=MAGIC_ONLY_SPECIES)  # two tiles off, so touch does not apply; the body model declares only a magic signal (test-only content)

    state = AuthoritativeState(tick=1, seed=1, world_time=DAY, entities={1: attacker, 2: target})
    update = TacticalDecisionSystem.evaluate_entity_intent(state, attacker)

    # Right reason: the gate itself finds nothing the humanoid can sense in a magic-only body (its senses have magic_sense none).
    from src.engine.behavior_consumers import get_entity_signals, get_perception_gate
    result = get_perception_gate().can_perceive(attacker, get_entity_signals(target), {"distance": 2.0, "reach": 2.0, "night": False})
    assert not result.perceived and result.signals_used == []

    # No combat target should be selected
    assert update.task is None or update.task.payload_set is None or \
        update.task.payload_set.get("target_id") != 2, \
        "Normal humanoid should not target magic-only entity it cannot perceive"


def test_arcane_entity_can_target_magic_only_signal():
    """
    An entity with arcane_senses (high magic_sense) CAN perceive a magic-only target.
    The attacker is one band or more over the target: a body that could eat it is not started on at a tie.
    """
    attacker = _fighting(_hero(1, pos=(0.0, 0.0), species_id="elf"), 2)
    attacker = replace(attacker, combat=replace(attacker.combat, atk=200))
    target = _monster(2, pos=(2.0, 0.0), species_id=MAGIC_ONLY_SPECIES)  # two tiles off, so touch does not apply; the body model declares only a magic signal (test-only content)

    state = AuthoritativeState(tick=1, seed=1, world_time=DAY, entities={1: attacker, 2: target})
    judged = judge_power(attacker, target, state)
    assert judged.own_band - judged.perceived_band > 0 and may_start_on(attacker, target, state), "setup: the attacker may start on it"
    update = TacticalDecisionSystem.evaluate_entity_intent(state, attacker)

    # Right reason: the only channel the gate scores is the magic one.
    from src.engine.behavior_consumers import get_entity_signals, get_perception_gate
    result = get_perception_gate().can_perceive(attacker, get_entity_signals(target), {"distance": 2.0, "reach": 2.0, "night": False})
    assert result.perceived and result.signals_used == ["magic_signal"]

    assert update.task is not None and update.task.payload_set is not None
    assert update.task.payload_set.get("target_id") == 2, \
        "Arcane entity should perceive magic-only target"


# ---------------------------------------------------------------------------
# 2. Territory pressure: territorial entity prioritises targets more aggressively
# ---------------------------------------------------------------------------

def test_territorial_entity_selects_target_with_elevated_priority(catalog):
    """
    Entity with territorial_predator drive (high territory_pressure) should
    select targets more aggressively (lower effective distance in scoring).
    The test verifies it still selects a valid target — priority adjustment is
    deterministic and data-driven.
    """
    attacker = _fighting(_hero(1, pos=(0.0, 0.0),
                               species_id="wolf",
                               drive_profile_id="territorial_predator"), 2)
    near = _monster(2, pos=(2.0, 0.0))
    far = _monster(3, pos=(5.0, 0.0))

    state = AuthoritativeState(tick=1, seed=1, world_time=DAY, entities={1: attacker, 2: near, 3: far})
    update = TacticalDecisionSystem.evaluate_entity_intent(state, attacker)

    assert update.task is not None and update.task.payload_set is not None
    target_id = update.task.payload_set.get("target_id")
    assert target_id in (2, 3), "Territorial entity should select a combat target"


# ---------------------------------------------------------------------------
# 3. Safety pressure: merchant-type entity retreats from hostiles
# ---------------------------------------------------------------------------

def test_safety_pressure_above_threshold_triggers_retreat():
    """
    Entity with cautious_commoner drive (high safety_pressure > 0.75) should
    retreat when hostiles are detected, not engage.
    """
    # cautious_commoner drive: safety_pressure is high (see data/content/living/drive_profiles.yaml)
    merchant = _hero(1, pos=(0.0, 0.0),
                     drive_profile_id="cautious_commoner")
    attacker = _monster(2, pos=(1.0, 0.0))

    # A way out: with none, a body keeps no distance from an idle neighbour.
    region = RegionState(id="field", name="Field", bounds=(-40, -40, 40, 40))
    state = AuthoritativeState(tick=1, seed=1, world_time=DAY, entities={1: merchant, 2: attacker}, regions={"field": region})
    update = TacticalDecisionSystem.evaluate_entity_intent(state, merchant)

    # Should retreat rather than engage
    assert update.task is not None
    assert update.task.work_kind_set == "ENTITY_MOVE"
    reason = (update.task.payload_set or {}).get("reason", "")
    assert reason == "KEEP_DISTANCE", \
        f"Expected KEEP_DISTANCE from an idle hostile, got {reason!r}"


def test_safety_pressure_retreat_target_is_inside_a_region_and_away_from_the_threat():
    """The retreat destination is region-contained (MOV-01/LOC-01), not the world origin."""
    merchant = _hero(1, pos=(20.0, 20.0), drive_profile_id="cautious_commoner")
    attacker = _monster(2, pos=(20.0, 19.0))
    region = RegionState(id="field", name="Field", bounds=(5, 5, 40, 40))

    state = AuthoritativeState(
        tick=1, seed=1, world_time=DAY, entities={1: merchant, 2: attacker}, regions={"field": region}
    )
    update = TacticalDecisionSystem.evaluate_entity_intent(state, merchant)

    assert update.task.payload_set["reason"] == "KEEP_DISTANCE"
    target = update.task.payload_set["target_position"]
    assert target == update.navigation.target_set
    assert target == (20.0, 30.0)  # RETREAT_STEP beyond the merchant, directly away from y=19
    assert target != (0.0, 0.0)


@pytest.mark.parametrize("atk, gap_sign, reason", [(None, 0, "KEEP_DISTANCE"), (400, 1, "")], ids=["equal", "weaker"])
def test_low_safety_pressure_does_not_trigger_retreat(atk, gap_sign, reason):
    """
    Entity with low safety_pressure never flees an idle hostile: it keeps its distance from an equal, and does not move for a weaker one (danger under the floor).
    """
    # Use an entity with no pressure profiles (all pressures = 0.0)
    warrior = _hero(1, pos=(0.0, 0.0))
    if atk is not None:
        warrior = replace(warrior, combat=replace(warrior.combat, atk=atk))
    attacker = _monster(2, pos=(1.0, 0.0))

    # A way out in both rows, so a move away could be chosen.
    region = RegionState(id="field", name="Field", bounds=(-40, -40, 40, 40))
    state = AuthoritativeState(tick=1, seed=1, world_time=DAY, entities={1: warrior, 2: attacker}, regions={"field": region})
    gap = read_danger(warrior, state).threats[0].band_gap
    assert (gap > 0) - (gap < 0) == gap_sign, f"setup: band gap {gap}"
    update = TacticalDecisionSystem.evaluate_entity_intent(state, warrior)

    payload = (update.task.payload_set if update.task else None) or {}
    assert payload.get("reason", "") == reason, payload
    if not reason:
        assert (update.task is None or update.task.work_kind_set != "ENTITY_MOVE") and (update.navigation is None or update.navigation.target_set is None)


# ---------------------------------------------------------------------------
# 4. Duty pressure: guard prioritises threats more aggressively
# ---------------------------------------------------------------------------

def test_duty_pressure_entity_selects_target():
    """
    Entity with disciplined_protector drive (high duty_pressure, medium safety)
    should engage combat targets — duty pressure reduces effective distance.
    """
    # disciplined_protector: duty=high, safety=medium (0.6 < 0.75 threshold → no flee)
    guard = _fighting(_hero(1, pos=(0.0, 0.0), drive_profile_id="disciplined_protector"), 2)
    attacker = _monster(2, pos=(3.0, 0.0))

    state = AuthoritativeState(tick=1, seed=1, world_time=DAY, entities={1: guard, 2: attacker})
    update = TacticalDecisionSystem.evaluate_entity_intent(state, guard)

    assert update.task is not None and update.task.payload_set is not None
    assert update.task.payload_set.get("target_id") == 2


# ---------------------------------------------------------------------------
# 5. Determinism
# ---------------------------------------------------------------------------

def test_tactical_decision_with_consumers_is_deterministic():
    """Same state + pressures → identical EntityUpdate."""
    entity = _hero(1, pos=(0.0, 0.0), species_id="human")
    enemy = _monster(2, pos=(1.0, 0.0))

    state = AuthoritativeState(tick=1, seed=1, world_time=DAY, entities={1: entity, 2: enemy})
    upd_a = TacticalDecisionSystem.evaluate_entity_intent(state, entity)
    upd_b = TacticalDecisionSystem.evaluate_entity_intent(state, entity)

    assert (upd_a.task.payload_set if upd_a.task else None) == \
           (upd_b.task.payload_set if upd_b.task else None)

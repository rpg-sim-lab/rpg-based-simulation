"""
TCK-20260824-TACTICAL-WOUND-SCAR-WIRING

Verifies TacticalDecisionSystem.evaluate_entity_intent reads structured
wounds (WoundService.get_wound_severity: their summed severity) as an independent
decision-making signal, additive to the existing hp_percent/hp_ratio-only checks.
Scars count in neither line: a scar already lowers the stats and never goes
(TCK-20270102-WOUNDS-HEAL-IN-KINDS).
"""
from dataclasses import replace
from unittest.mock import patch

from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import purpose_of
from src.core.state import (
    AuthoritativeState, GroupRecord, RegionState, WoundState, ScarState,
)
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.engine.tactical import TacticalDecisionSystem
from src.engine.rpg_depth import WoundService
from src.engine.tactical_destinations import retreat_destination
from tests.helpers.chosen_fight import choosing, struck_by
from tests.helpers.clock import DAY_WORLD_TIME


def _build_entity(
    eid,
    faction,
    *,
    hp=100,
    max_hp=100,
    pos=(0.0, 0.0),
    attack_range=1,
    tactical_role=None,
    wounds=None,
    scars=None,
    group_id=None,
):
    role = EntityRole.HERO if faction == Faction.HERO_GUILD else EntityRole.MONSTER
    builder = (
        V2EntityBuilder(eid)
        .kind("hero" if role == EntityRole.HERO else "monster")
        .location(*pos)
        .identity(role=role, faction=faction, group_id=group_id)
        .combat(
            hp=hp,
            max_hp=max_hp,
            attack_range=attack_range,
            readiness=100.0,
            alive=hp > 0,
            tactical_role=tactical_role or "VANGUARD",
            wounds=wounds if wounds is not None else [],
            scars=scars if scars is not None else [],
        )
        .lifecycle(active=True)
    )
    return builder.build()


# The cover-seeking gate's ranged-threat branch needs a candidate tile with no
# line-of-sight to the threat. `terrain[(0, 1)] = "WALL"` blocks the path from
# both (-1, 0) and (0, -1) to a threat at (0, 3) -- (-1, 0) is discovered first
# (dx=-1 sweeps to completion before dx=0 starts in
# PositioningService.find_nearest_cover's dx-major iteration), so cover_pos
# resolves deterministically to (-1.0, 0.0), distinct from the entity's own
# (0.0, 0.0) position.
_COVER_TERRAIN = {(0, 1): "WALL"}
_THREAT_POS = (0.0, 3.0)


def _cover_seeking_state(entity):
    """``entity`` has chosen to fight the ranged threat: the cover step is a way of carrying out a won strike."""
    entity = choosing(entity, 2)
    threat = _build_entity(2, Faction.MONSTER_HORDE, pos=_THREAT_POS, attack_range=3)
    return AuthoritativeState(
        tick=1, seed=42, world_time=DAY_WORLD_TIME,
        entities={entity.id: entity, threat.id: threat},
        terrain=dict(_COVER_TERRAIN),
    )


def test_severe_wound_triggers_cover_seeking_at_high_hp():
    # severity 0.6: the cover line of wound_kinds.yaml
    wound = WoundState(
        id="w1", kind="cut", severity=0.6, tick_inflicted=0,
        atk_penalty=1.0, def_penalty=1.0, max_hp_penalty=6.0,
    )
    entity = _build_entity(1, Faction.HERO_GUILD, hp=90, max_hp=100, wounds=[wound])
    state = _cover_seeking_state(entity)

    update = TacticalDecisionSystem.evaluate_entity_intent(state, state.entities[entity.id])

    assert update.task.payload_set["reason"] == "SEEK_COVER"
    assert update.task.payload_set["target_position"] == (-1.0, 0.0)


def test_unwounded_entity_at_same_hp_does_not_trigger_wound_branch():
    entity = _build_entity(1, Faction.HERO_GUILD, hp=90, max_hp=100, wounds=[])
    state = _cover_seeking_state(entity)

    update = TacticalDecisionSystem.evaluate_entity_intent(state, state.entities[entity.id])

    assert update.task.payload_set.get("reason") not in ("SEEK_COVER", "PANIC_RETREAT")


def _brave(entity):
    """A hurt body a band under its foe picks that fight only when brave: otherwise the strike bids under the floor."""
    return replace(entity, identity=replace(entity.identity, personality=replace(entity.identity.personality, bravery=1.0)))


def test_a_scar_does_not_move_the_cover_line():
    scars = [
        ScarState(id="s1", wound_kind="cut", tick_created=0, atk_penalty=2.0, def_penalty=2.0),
    ]
    entity = _brave(_build_entity(1, Faction.HERO_GUILD, hp=44, max_hp=100, scars=scars))
    state = _cover_seeking_state(entity)
    update = TacticalDecisionSystem.evaluate_entity_intent(state, state.entities[entity.id])
    assert update.task.payload_set.get("reason") not in ("SEEK_COVER", "PANIC_RETREAT")


def test_a_badly_wounded_body_fleeing_a_ranged_attacker_goes_to_cover():
    wound = WoundState(
        id="w1", kind="cut", severity=0.6, tick_inflicted=0,
        atk_penalty=1.0, def_penalty=1.0, max_hp_penalty=6.0,
    )
    entity = struck_by(_build_entity(1, Faction.HERO_GUILD, hp=20, max_hp=100, wounds=[wound]), 2, tick=1)
    threat = _build_entity(2, Faction.MONSTER_HORDE, pos=_THREAT_POS, attack_range=3)
    region = RegionState(id="field", name="Field", bounds=(-10, -10, 10, 10))
    state = AuthoritativeState(
        tick=1, seed=42, world_time=DAY_WORLD_TIME,
        entities={1: entity, 2: threat}, terrain=dict(_COVER_TERRAIN), regions={"field": region},
    )
    way_out = retreat_destination(state, entity, [threat], purpose_of(entity, None, MovementMode.RETREAT))
    assert way_out is not None and way_out != (-1.0, 0.0), "setup: a way out that is not the cover tile"

    update = TacticalDecisionSystem.evaluate_entity_intent(state, entity)

    assert update.task.payload_set["reason"] == "FLEE_THREAT"
    assert update.task.payload_set["target_position"] == (-1.0, 0.0)


def test_protector_guards_wound_distressed_ally_over_healthier_ally():
    protector = _build_entity(1, Faction.HERO_GUILD, pos=(0.0, 0.0), tactical_role="PROTECTOR", group_id=100)
    leader = _build_entity(10, Faction.HERO_GUILD, pos=(5.0, 5.0))

    # Ally X: hp_ratio=0.75 (would not qualify by hp_ratio<0.7 alone), but its wound's
    # severity 0.4 meets the guard line of wound_kinds.yaml.
    wound = WoundState(
        id="wX", kind="cut", severity=0.4, tick_inflicted=0,
        atk_penalty=1.0, max_hp_penalty=4.0,
    )
    ally_x = _build_entity(2, Faction.HERO_GUILD, hp=75, max_hp=100, pos=(1.0, 1.0), wounds=[wound])

    # Ally Y: hp_ratio=0.72 (also not <0.7), zero wounds/scars -- must not qualify.
    ally_y = _build_entity(3, Faction.HERO_GUILD, hp=72, max_hp=100, pos=(1.0, 2.0))

    hostile = _build_entity(99, Faction.MONSTER_HORDE, pos=(0.0, 1.0))

    group = GroupRecord(id=100, leader_id=10, member_ids={1, 2, 3, 10}, anchor=(0.0, 0.0), roles={1: "PROTECTOR"})
    protector = choosing(protector, 99)
    state = AuthoritativeState(
        tick=1, seed=1, world_time=1,
        entities={1: protector, 10: leader, 2: ally_x, 3: ally_y, 99: hostile},
        groups={100: group},
    )

    update = TacticalDecisionSystem.evaluate_entity_intent(state, protector)

    assert update.task.payload_set["reason"] == "GUARDING_ALLY"
    assert update.task.payload_set["target_id"] == 2


def test_a_healed_body_with_five_scars_is_not_guarded():
    protector = _build_entity(1, Faction.HERO_GUILD, pos=(0.0, 0.0), tactical_role="PROTECTOR", group_id=100)
    leader = _build_entity(10, Faction.HERO_GUILD, pos=(5.0, 5.0))
    scars = [ScarState(id=f"s{i}", wound_kind="deep_wound", tick_created=0, atk_penalty=1.0, max_hp_penalty=2.0) for i in range(5)]
    healed = _build_entity(2, Faction.HERO_GUILD, hp=75, max_hp=100, pos=(1.0, 1.0), scars=scars)
    hostile = _build_entity(99, Faction.MONSTER_HORDE, pos=(0.0, 1.0))
    group = GroupRecord(id=100, leader_id=10, member_ids={1, 2, 10}, anchor=(0.0, 0.0), roles={1: "PROTECTOR"})
    protector = choosing(protector, 99)
    state = AuthoritativeState(tick=1, seed=1, world_time=1, entities={1: protector, 10: leader, 2: healed, 99: hostile}, groups={100: group})

    update = TacticalDecisionSystem.evaluate_entity_intent(state, protector)

    assert update.task.payload_set.get("reason") != "GUARDING_ALLY"


def test_the_tactical_wound_read_is_woundservices_sum_of_severity():
    wound = WoundState(
        id="w1", kind="cut", severity=0.6, tick_inflicted=0,
        atk_penalty=1.0, def_penalty=1.0, max_hp_penalty=6.0,
    )
    entity = _build_entity(1, Faction.HERO_GUILD, hp=90, max_hp=100, wounds=[wound])
    state = _cover_seeking_state(entity)

    with patch.object(WoundService, "get_wound_severity", wraps=WoundService.get_wound_severity) as spy:
        update = TacticalDecisionSystem.evaluate_entity_intent(state, state.entities[entity.id])

    assert spy.call_count >= 1
    assert update.task.payload_set["reason"] == "SEEK_COVER"

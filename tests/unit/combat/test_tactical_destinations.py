"""Retreat / stalemate-break destinations are inside the world (and the body's home range), never a sentinel coordinate.

Governing Rules: MOV-01, LOC-01, LOC-03, MOV-03 (docs/world_rules/space-environment/).
Each branch test asserts non-empty inputs before any containment check, and fails on the old
literal-(0.0, 0.0) code: the regions used here all start at x,y >= 5, so (0, 0) is outside them.
"""
from dataclasses import replace

import pytest

from src.core.approach_memory import ApproachMemory
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.core.navigation_purpose import TargetPurpose
from src.core.state import AuthoritativeState, RegionState, TaskComponent
from src.engine.tactical import TacticalDecisionSystem
from src.engine.tactical_destinations import (
    RETREAT_STEP,
    WANDER_RADIUS,
    containing_region,
    retreat_destination,
    wander_destination,
)
from tests.helpers.chosen_fight import choosing
from tests.helpers.clock import DAY_WORLD_TIME
from tests.unit.strategic.experience_fixture import refuse

REGION = RegionState(id="field", name="Field", bounds=(5, 5, 30, 30))
OTHER = RegionState(id="far", name="Far", bounds=(100, 100, 120, 120))


def _entity(eid, faction, hp=100, pos=(10.0, 10.0)):
    role = EntityRole.HERO if faction == Faction.HERO_GUILD else EntityRole.MONSTER
    return (
        V2EntityBuilder(eid)
        .kind("hero" if role == EntityRole.HERO else "monster")
        .location(*pos)
        .identity(role=role, faction=faction)
        .combat(hp=hp, max_hp=100, attack_range=1, readiness=100.0, alive=hp > 0)
        .lifecycle(active=True)
        .build()
    )


def _state(*entities, regions=(REGION,), tick=1):
    return AuthoritativeState(
        tick=tick, seed=42, world_time=DAY_WORLD_TIME,
        entities={e.id: e for e in entities},
        regions={r.id: r for r in regions},
    )


def _inside_some_region(state, pos):
    return containing_region(state, pos) is not None


class TestContainingRegion:
    def test_strict_bounds_no_nearest_centre_fallback(self):
        state = _state(regions=(REGION, OTHER))
        assert containing_region(state, (10.0, 10.0)).id == "field"
        # (0, 0) is nearest to "field"'s centre, but outside every region's bounds.
        assert containing_region(state, (0.0, 0.0)) is None

    def test_overlapping_bounds_resolve_by_sorted_id(self):
        a = RegionState(id="a", name="A", bounds=(0, 0, 10, 10))
        b = RegionState(id="b", name="B", bounds=(0, 0, 10, 10))
        assert containing_region(_state(regions=(b, a)), (5.0, 5.0)).id == "a"


class TestRetreatDestination:
    def test_moves_away_from_threat(self):
        me = _entity(1, Faction.HERO_GUILD, pos=(20.0, 20.0))
        foe = _entity(2, Faction.MONSTER_HORDE, pos=(20.0, 18.0))
        state = _state(me, foe)
        dest = retreat_destination(state, me, [foe], TargetPurpose("none", "WANDER"))
        assert dest == (20.0, 20.0 + RETREAT_STEP)
        assert _inside_some_region(state, dest)

    def test_clamps_to_world_bounds(self):
        me = _entity(1, Faction.HERO_GUILD, pos=(20.0, 28.0))
        foe = _entity(2, Faction.MONSTER_HORDE, pos=(20.0, 26.0))
        state = _state(me, foe)
        assert retreat_destination(state, me, [foe], TargetPurpose("none", "WANDER")) == (20.0, 30.0)

    def test_cornered_holds_when_no_home_region(self):
        me = _entity(1, Faction.HERO_GUILD, pos=(20.0, 30.0))  # on the far edge already
        foe = _entity(2, Faction.MONSTER_HORDE, pos=(20.0, 28.0))
        assert retreat_destination(_state(me, foe), me, [foe], TargetPurpose("none", "WANDER")) is None

    def test_no_threat_vector_holds(self):
        me = _entity(1, Faction.HERO_GUILD)
        assert retreat_destination(_state(me), me, [], TargetPurpose("none", "WANDER")) is None

    def test_home_region_used_when_the_world_edge_leaves_no_away_point(self):
        nook = RegionState(id="nook", name="Nook", bounds=(5, 30, 15, 30))  # inside the world, its centre level with the body
        me = _entity(1, Faction.HERO_GUILD, pos=(20.0, 30.0))  # on the world's edge
        me = replace(me, strategic=replace(me.strategic, home_region_id=nook.id))
        foe = _entity(2, Faction.MONSTER_HORDE, pos=(20.0, 28.0))
        state = _state(me, foe, regions=(REGION, nook))
        assert retreat_destination(state, me, [foe], TargetPurpose("none", "WANDER")) == nook.center

    def test_entity_outside_every_region_gets_no_away_vector(self):
        me = _entity(1, Faction.HERO_GUILD, pos=(0.0, 0.0))
        foe = _entity(2, Faction.MONSTER_HORDE, pos=(1.0, 1.0))
        assert retreat_destination(_state(me, foe), me, [foe], TargetPurpose("none", "WANDER")) is None


class TestWanderDestination:
    def test_nearby_contained_and_seeded(self):
        me = _entity(1, Faction.HERO_GUILD, pos=(20.0, 20.0))
        state = _state(me)
        dest = wander_destination(state, me)
        assert _inside_some_region(state, dest)
        assert abs(dest[0] - 20.0) <= WANDER_RADIUS and abs(dest[1] - 20.0) <= WANDER_RADIUS
        assert dest == wander_destination(state, me)  # same inputs, same answer

    def test_varies_with_tick_and_entity(self):
        me = _entity(1, Faction.HERO_GUILD, pos=(20.0, 20.0))
        other = _entity(2, Faction.HERO_GUILD, pos=(20.0, 20.0))
        a = wander_destination(_state(me, other, tick=1), me)
        assert a != wander_destination(_state(me, other, tick=2), me)
        assert a != wander_destination(_state(me, other, tick=1), other)

    def test_outside_the_world_holds(self):
        me = _entity(1, Faction.HERO_GUILD, pos=(0.0, 0.0))
        assert wander_destination(_state(me), me) is None


class TestBranchesNeverTargetTheOrigin:
    """Through evaluate_entity_intent: each previously-literal branch, on a region-bearing state."""

    def _assert_in_region(self, state, update, reason):
        assert update.task.payload_set["reason"] == reason
        target = update.task.payload_set["target_position"]
        assert target == update.navigation.target_set
        assert target != (0.0, 0.0)
        assert _inside_some_region(state, target)

    def test_low_hp_engaged_retreat(self):
        me = _entity(1, Faction.HERO_GUILD, hp=10, pos=(20.0, 20.0))
        foe = _entity(2, Faction.MONSTER_HORDE, pos=(20.0, 21.0))
        state = _state(me, foe)
        assert state.entities  # non-vacuous
        self._assert_in_region(state, TacticalDecisionSystem.evaluate_entity_intent(state, me), "KEEP_DISTANCE")

    def test_panic_gate_retreat(self):
        # hp < 10% adds 0.8 panic, tripping emotion.is_fleeing before the hostile scan.
        me = _entity(1, Faction.HERO_GUILD, hp=5, pos=(20.0, 20.0))
        foe = _entity(2, Faction.MONSTER_HORDE, pos=(20.0, 21.0))
        state = _state(me, foe)
        assert state.entities
        self._assert_in_region(state, TacticalDecisionSystem.evaluate_entity_intent(state, me), "KEEP_DISTANCE")

    def test_stalemate_break(self):
        me = _entity(1, Faction.HERO_GUILD, pos=(20.0, 20.0))
        counted_out = ApproachMemory(2, 3, (20.0, 23.0), (20.0, 20.0), nearest=1, no_gain=10)  # one more decision passes the limit
        me = choosing(replace(me, task=TaskComponent("ENTITY_MOVE", {"target_id": 2}, counted_out)), 2)
        foe = _entity(2, Faction.MONSTER_HORDE, pos=(20.0, 23.0))  # not adjacent: the breaker is for chases (CONFLICT-04)
        state = _state(me, foe)
        assert state.entities
        self._assert_in_region(state, TacticalDecisionSystem.evaluate_entity_intent(state, me), "STALEMATE_BREAK")

    def test_entity_outside_every_region_holds_instead_of_going_to_origin(self):
        me = _entity(1, Faction.HERO_GUILD, hp=5, pos=(50.0, 50.0))
        foe = _entity(2, Faction.MONSTER_HORDE, pos=(50.0, 51.0))
        state = _state(me, foe)
        update = TacticalDecisionSystem.evaluate_entity_intent(state, me)
        assert update.navigation is None or update.navigation.target_set is None
        assert update.task is None or "target_position" not in (update.task.payload_set or {})


BETWEEN = (60.0, 60.0)  # inside the extent of (REGION, OTHER), in neither region
NONE_PURPOSE = TargetPurpose("none", "WANDER")


@pytest.mark.parametrize("faction", [Faction.HERO_GUILD, Faction.MONSTER_HORDE])
class TestFlightBetweenRegions:
    """TCK-20261225-A-BODY-BETWEEN-REGIONS-HAS-NOWHERE-TO-FLEE."""

    def _pair(self, faction, pos, foe_pos, **state_fields):
        me = _entity(1, faction, pos=pos)
        foe = _entity(2, Faction.MONSTER_HORDE if faction == Faction.HERO_GUILD else Faction.HERO_GUILD, pos=foe_pos)
        return replace(_state(me, foe, regions=(REGION, OTHER)), **state_fields), me, foe

    def test_heads_away_from_the_threat(self, faction):
        state, me, foe = self._pair(faction, BETWEEN, (60.0, 58.0))
        assert containing_region(state, BETWEEN) is None
        assert retreat_destination(state, me, [foe], NONE_PURPOSE) == (60.0, 60.0 + RETREAT_STEP)

    def _two_threats(self, faction, near_pos, far_pos):
        state, me, near = self._pair(faction, BETWEEN, near_pos)
        far = replace(near, id=3, navigation=replace(near.navigation, position=far_pos))
        return replace(state, entities={**state.entities, far.id: far}), me, [near, far]

    def test_no_point_past_the_nearest_of_two_opposite_threats(self, faction):
        state, me, foes = self._two_threats(faction, (62.0, 57.0), (60.0, 67.0))  # the summed direction leads north, past the nearer one
        assert retreat_destination(state, me, foes, NONE_PURPOSE) is None

    def test_each_of_two_equally_nearest_threats_is_asked(self, faction):
        # Both 6 away (Manhattan). The summed direction (north-east) leads away from the first in sorted order, toward the second.
        state, me, foes = self._two_threats(faction, (64.0, 58.0), (54.0, 60.0))
        assert retreat_destination(state, me, foes, NONE_PURPOSE) is None
        assert retreat_destination(state, me, [foes[1]], NONE_PURPOSE) is not None  # control: the first alone gives a way out

    def test_two_threats_on_one_side_give_the_point_as_before(self, faction):
        state, me, foes = self._two_threats(faction, (62.0, 57.0), (60.0, 53.0))
        dest = retreat_destination(state, me, foes, NONE_PURPOSE)
        assert dest is not None and dest[0] < BETWEEN[0] and dest[1] > BETWEEN[1]

    def test_a_home_behind_the_threat_is_not_walked_to_past_it(self, faction):
        state, me, foe = self._pair(faction, BETWEEN, (62.0, 62.0))
        me = replace(me, strategic=replace(me.strategic, home_region_id=OTHER.id))
        dest = retreat_destination(state, me, [foe], NONE_PURPOSE)
        assert dest is not None and dest[0] < BETWEEN[0] and dest[1] < BETWEEN[1]

    def test_cornered_with_the_home_behind_the_threat_gives_no_step(self, faction):
        state, me, foe = self._pair(faction, (60.0, 120.0), (60.0, 118.0))
        me = replace(me, strategic=replace(me.strategic, home_region_id=REGION.id))  # north, past the threat
        assert retreat_destination(state, me, [foe], NONE_PURPOSE) is None

    def test_the_corner_of_the_world_holds(self, faction):
        state, me, foe = self._pair(faction, (120.0, 5.0), (118.0, 7.0))
        assert containing_region(state, (120.0, 5.0)) is None and retreat_destination(state, me, [foe], NONE_PURPOSE) is None

    def test_a_blocked_point_inside_a_region_gives_the_nearest_open_tile(self, faction):
        state, me, foe = self._pair(faction, (20.0, 20.0), (20.0, 18.0), blocked_tiles={(20, 30)})
        assert retreat_destination(state, me, [foe], NONE_PURPOSE) == (19.0, 29.0)

    def test_at_the_edge_of_the_world_holds_without_a_home(self, faction):
        state, me, foe = self._pair(faction, (60.0, 120.0), (60.0, 118.0))
        assert retreat_destination(state, me, [foe], NONE_PURPOSE) is None

    def test_at_the_edge_of_the_world_takes_the_home(self, faction):
        level = RegionState(id="edge", name="Edge", bounds=(100, 120, 120, 120))  # its centre is level with the body: not toward the threat
        state, me, foe = self._pair(faction, (60.0, 120.0), (60.0, 118.0))
        state = replace(state, regions={**state.regions, level.id: level})
        me = replace(me, strategic=replace(me.strategic, home_region_id=level.id))
        assert retreat_destination(state, me, [foe], NONE_PURPOSE) == level.center

    def test_an_unstandable_point_gives_the_nearest_open_tile(self, faction):
        state, me, foe = self._pair(faction, BETWEEN, (60.0, 58.0), blocked_tiles={(60, 70)})
        assert retreat_destination(state, me, [foe], NONE_PURPOSE) == (59.0, 69.0)

    def test_no_open_tile_near_the_point_gives_way_to_the_half_step(self, faction):
        walls = {(x, y) for x in range(57, 64) for y in range(67, 74)}
        state, me, foe = self._pair(faction, BETWEEN, (60.0, 58.0), blocked_tiles=walls)
        assert retreat_destination(state, me, [foe], NONE_PURPOSE) == (60.0, 60.0 + RETREAT_STEP / 2.0)

    def test_a_refused_point_gives_way_to_the_half_step(self, faction):
        state, me, foe = self._pair(faction, BETWEEN, (60.0, 58.0))
        me = refuse(me, (60, 70), until=1000)
        assert retreat_destination(state, me, [foe], NONE_PURPOSE) == (60.0, 60.0 + RETREAT_STEP / 2.0)


def _ranged(me, home, radius):
    return replace(me, navigation=replace(me.navigation, home_position=home, leash_radius=radius))


@pytest.mark.parametrize("faction", [Faction.HERO_GUILD, Faction.MONSTER_HORDE])
def test_the_tile_search_passes_over_a_tile_whose_way_is_refused(faction):
    me = _ranged(_entity(1, faction, pos=(20.0, 20.0)), (21.0, 20.0), 10)  # (19, 29), first in the ring, is outside the range
    foe = _entity(2, Faction.MONSTER_HORDE if faction == Faction.HERO_GUILD else Faction.HERO_GUILD, pos=(20.0, 18.0))
    state = replace(_state(me, foe, regions=(REGION, OTHER)), blocked_tiles={(20, 30)})
    assert retreat_destination(state, me, [foe], NONE_PURPOSE) == (20.0, 29.0)


@pytest.mark.parametrize("faction", [Faction.HERO_GUILD, Faction.MONSTER_HORDE])
class TestFlightIsNotHeldByTheRegion:
    """TCK-20261225-A-BODY-PINNED-AT-ITS-REGIONS-EDGE-COUNTS-AS-CORNERED-THOUGH-OPEN-LAND-LIES-BEYOND."""

    def _pair(self, faction, pos, foe_pos, regions=(REGION, OTHER)):
        me = _entity(1, faction, pos=pos)
        foe = _entity(2, Faction.MONSTER_HORDE if faction == Faction.HERO_GUILD else Faction.HERO_GUILD, pos=foe_pos)
        return _state(me, foe, regions=regions), me, foe

    def test_crosses_the_edge_of_its_region(self, faction):
        state, me, foe = self._pair(faction, (30.0, 20.0), (28.0, 20.0))
        assert retreat_destination(state, me, [foe], NONE_PURPOSE) == (30.0 + RETREAT_STEP, 20.0)

    def test_a_tile_of_two_regions_does_not_hold_it_to_the_first(self, faction):
        small = RegionState(id="a_small", name="Small", bounds=(15, 15, 25, 25))  # first by id, inside REGION
        state, me, foe = self._pair(faction, (25.0, 20.0), (23.0, 20.0), regions=(REGION, small, OTHER))
        assert retreat_destination(state, me, [foe], NONE_PURPOSE) == (25.0 + RETREAT_STEP, 20.0)

    def test_the_edge_of_the_world_holds(self, faction):
        state, me, foe = self._pair(faction, (30.0, 20.0), (28.0, 20.0), regions=(REGION,))
        assert retreat_destination(state, me, [foe], NONE_PURPOSE) is None

    def test_a_ranged_body_is_not_sent_out_of_its_range(self, faction):
        state, me, foe = self._pair(faction, (30.0, 20.0), (28.0, 20.0))
        me = _ranged(me, (30.0, 20.0), 6.0)  # the full step leaves the range, the half step does not
        assert retreat_destination(state, me, [foe], NONE_PURPOSE) == (30.0 + RETREAT_STEP / 2.0, 20.0)
        assert retreat_destination(state, _ranged(me, (30.0, 20.0), 3.0), [foe], NONE_PURPOSE) is None

    def test_a_home_region_out_of_range_is_not_taken(self, faction):
        state, me, _ = self._pair(faction, (20.0, 20.0), (20.0, 18.0))
        me = replace(me, strategic=replace(me.strategic, home_region_id=OTHER.id))
        assert retreat_destination(state, me, [], NONE_PURPOSE) == OTHER.center  # control: no range
        assert retreat_destination(state, _ranged(me, (20.0, 20.0), 6.0), [], NONE_PURPOSE) is None

    def test_threats_on_two_sides_hold_inside_a_region(self, faction):
        state, me, near = self._pair(faction, (20.0, 20.0), (22.0, 17.0))
        far = replace(near, id=3, navigation=replace(near.navigation, position=(20.0, 27.0)))
        state = replace(state, entities={**state.entities, far.id: far})
        assert retreat_destination(state, me, [near, far], NONE_PURPOSE) is None
        assert retreat_destination(state, me, [near], NONE_PURPOSE) is not None  # control: the nearer one alone gives a way out

    def test_a_home_behind_the_threat_is_not_walked_to_from_inside_a_region(self, faction):
        state, me, foe = self._pair(faction, (30.0, 30.0), (30.0, 28.0), regions=(REGION,))  # the world's corner side: no away point
        nook = RegionState(id="nook", name="Nook", bounds=(5, 5, 30, 5))
        me = replace(me, strategic=replace(me.strategic, home_region_id=nook.id))
        state = replace(state, regions={**state.regions, nook.id: nook})
        assert retreat_destination(state, me, [foe], NONE_PURPOSE) is None

    def test_wanders_past_the_edge_of_its_region(self, faction):
        state, me, _ = self._pair(faction, (30.0, 30.0), (28.0, 30.0))
        dests = [wander_destination(replace(state, tick=tick), me) for tick in range(1, 20)]
        assert any(d[0] > 30.0 or d[1] > 30.0 for d in dests)

    def test_a_wander_at_the_corner_of_the_world_stays_in_it(self, faction):
        state, me, _ = self._pair(faction, (120.0, 120.0), (118.0, 120.0))  # the far corner of the extent (5, 5, 120, 120)
        dests = [wander_destination(replace(state, tick=tick), me) for tick in range(1, 20)]
        assert all(d[0] <= 120.0 and d[1] <= 120.0 for d in dests)
        assert any(d[0] == 120.0 or d[1] == 120.0 for d in dests)  # control: some draws pointed out of the world

    def test_wanders_between_regions(self, faction):
        state, me, _ = self._pair(faction, BETWEEN, (58.0, 60.0))
        dest = wander_destination(state, me)
        assert dest is not None and abs(dest[0] - BETWEEN[0]) <= WANDER_RADIUS and abs(dest[1] - BETWEEN[1]) <= WANDER_RADIUS

    def test_a_ranged_body_does_not_wander_out_of_its_range(self, faction):
        state, me, _ = self._pair(faction, (20.0, 20.0), (18.0, 20.0))
        assert wander_destination(state, _ranged(me, (100.0, 100.0), 3.0)) is None

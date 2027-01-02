"""The SEARCH cell rule's pure functions and mark pass (M1 item 4 S2a; owner #1045 7509610684 and 7510347234; plan v12): world-anchored cells, adjacency by an edge of positive length, a snap to a
standable tile, marks with a forget window and a bound, the three kinds of mark (proximity, arrival, give-up) and the durable field's digest and checkpoint behaviour."""
from __future__ import annotations

import dataclasses
from dataclasses import replace

import pytest

import src.core.registries  # noqa: F401
from src.content.perception_settings import perception_settings
from src.core.builder import V2EntityBuilder
from src.core.cognition import AreaSearch, RefusalPurpose, SearchIntentKind, SpatialMemory, area_search_key
from src.core.navigation_experience import NavCause, NavExperienceStatus, NavigationExperience, NavigationExperienceMemory, RingEvidence
from src.core.navigation_purpose import TargetPurpose
from src.core.state import AuthoritativeState, BuildingState, RegionState, ResourceNodeState
from src.core.strategic import GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus, SEARCH_TARGET_ID
from src.core.updates import StateUpdate
from src.engine import search_cells as sc
from src.engine import known_places as kp
from src.engine.known_places import (
    CLASS_CARCASS,
    CLASS_NODE,
    PROBE_NONE_SEARCHABLE,
    PROBE_OK,
    PROBE_TOO_DARK,
    KnownPlacesPhase,
    late_cover_in_area,
    missed_in_swept_cell,
    non_searchable_pairs,
    perceive_places,
    perception_probe,
    place_due,
    search_probe,
    searchable_classes,
    uncovered_food_in_area,
)
from tests.helpers.clock import DAY_WORLD_TIME

S = perception_settings()
TRADE = RefusalPurpose.TRADE_OR_WORK
SIDE = S.search_cell_tiles


def _region(rid, bounds, kind="WILDERNESS"):
    return RegionState(id=rid, name=rid, bounds=bounds, kind=kind)


def _state(entities=(), regions=None, tick=500, buildings=()):
    regs = regions if regions is not None else {"r": _region("r", (0, 0, 100, 100))}
    return AuthoritativeState(tick=tick, seed=1, world_time=1000, entities={e.id: e for e in entities}, regions=regs, buildings={b.id: b for b in buildings}, town_center=(25, 25))


def _hunger_project(target=SEARCH_TARGET_ID):
    obj = ObjectiveState(id="hunger_search", kind=ObjectiveKind.REACH_LOCATION, target=target, target_position=(50.0, 40.0), status=ObjectiveStatus.ACTIVE)
    return ProjectState(id="proj_1", kind=GoalKind.HUNGER, status=ProjectStatus.ACTIVE, score=90.0, objectives=[obj], active_objective_id=obj.id)


def _body(pos, hunting=True, records=(), swept=None, eid=1, kind="wolf"):
    e = V2EntityBuilder(eid).kind(kind).location(*pos).build()
    if hunting:
        p = _hunger_project()
        e = replace(e, strategic=replace(e.strategic, projects={p.id: p}, current_project_id=p.id))
    mem = e.cognition.memory
    mem = replace(mem, spatial=replace(mem.spatial, swept_cells=dict(swept or {})), navigation=NavigationExperienceMemory(records=tuple(records)))
    return replace(e, cognition=replace(e.cognition, memory=mem))


def _exp(target, tick, cause=NavCause.OSCILLATION, kind="hunger", status=NavExperienceStatus.ACTIVE, ev=(RingEvidence.STATIC,)):
    return NavigationExperience(experience_id=f"nx_{target[0]}_{target[1]}_{kind}", anchor=target, purpose=TargetPurpose(kind, "walk"), cause=cause, ring_evidence=ev, from_position=(0, 0), target_tile=target,
                                need_services=frozenset(), project_id="proj_1", observed_tick=tick, cycle=1, next_review_tick=None, status=status, reviewed_tick=None, review_reason=None, project_giveups=1)


def _marks(state, e, places=()):
    sp = e.cognition.memory.spatial
    return sc.marks_for(state, e, sp, e.cognition.memory.navigation.records, S, places, perceived_now=True)


def test_cells_are_world_anchored_and_the_centre_is_the_middle():
    assert sc.cell_of((0.0, 0.0), SIDE) == (0, 0) and sc.cell_of((7.9, 8.0), SIDE) == (0, 1) and sc.cell_of((-0.5, 25.0), SIDE) == (-1, 3)
    assert sc.cell_centre((2, 3), SIDE) == (20.0, 28.0)


def test_adjacency_needs_an_edge_of_positive_length_an_overlap_counts_and_a_corner_does_not():
    a, b, c = _region("a", (0, 0, 40, 40)), _region("b", (41, 0, 80, 40)), _region("c", (0, 41, 40, 80))
    d = _region("d", (41, 41, 80, 80))   # touches a only at a corner
    e = _region("e", (30, 30, 60, 60))   # overlaps a
    one = _region("one", (41, 40, 80, 80))   # shares a ONE-tile edge with a (y = 40): adjacent; d only meets it at a corner
    assert sc.adjacent(a, one) and not sc.adjacent(a, d)
    assert sc.adjacent(a, b) and sc.adjacent(a, c) and not sc.adjacent(a, d) and sc.adjacent(a, e) and sc.adjacent(b, d)


def test_the_target_snaps_off_a_blocked_centre_and_a_cell_with_no_standable_tile_has_none():
    state = _state()
    assert sc.snapped_target(state, (5, 5), SIDE) == (44, 44)
    state.blocked_tiles.add((44, 44))
    assert sc.snapped_target(state, (5, 5), SIDE) == (44, 43)   # the nearest standable tiles are one step away; ties go to the smaller (y, x)
    for y in range(40, 48):
        for x in range(40, 48):
            state.blocked_tiles.add((x, y))
    assert sc.snapped_target(state, (5, 5), SIDE) is None
    assert sc.snapped_target(_state(), (30, 30), SIDE) is None   # outside every region: no standable tile


def test_marks_expire_at_the_forget_window_and_are_bounded_oldest_first_ties_by_the_smaller_cell():
    sp = SpatialMemory(swept_cells={(1, 1): 100})
    assert sc.is_swept(sp, (1, 1), 100 + S.search_cell_forget_ticks - 1, S.search_cell_forget_ticks)
    assert not sc.is_swept(sp, (1, 1), 100 + S.search_cell_forget_ticks, S.search_cell_forget_ticks)
    full = SpatialMemory(swept_cells={(i, 0): 10 for i in range(S.search_cells_max)})
    out = sc.with_marks(full, {(99, 99): 20}, 20, S)
    assert len(out.swept_cells) == S.search_cells_max and (0, 0) not in out.swept_cells and (99, 99) in out.swept_cells and (1, 0) in out.swept_cells   # oldest tie: the smaller cell goes
    assert sc.with_marks(out, {(99, 99): 20}, 21, S) is out   # nothing changes: the same object, so the body stays out of the dirty set
    pruned = sc.with_marks(SpatialMemory(swept_cells={(1, 1): 5}), {(2, 2): 5 + S.search_cell_forget_ticks}, 5 + S.search_cell_forget_ticks, S)
    assert (1, 1) not in pruned.swept_cells   # an expired mark is pruned on the next write


def test_a_wanderer_marks_nothing_by_position_and_a_hunger_body_marks_the_cell_it_stands_in():
    state = _state()
    assert _marks(state, _body((52.0, 52.0), hunting=False)) == {}                      # cell (6,6): tiles 48..55, centre (52, 52)
    assert _marks(state, _body((52.0, 52.0))) == {(6, 6): 500}
    assert _marks(state, _body((54.0, 52.0))) == {(6, 6): 500} and _marks(state, _body((54.1, 52.0))) == {}   # within search_mark_tiles (2) of the centre, not beyond
    assert _marks(state, _body((52.0, 52.0), swept={(6, 6): 499})) == {}   # already swept: no new mark


def test_arrival_marks_the_town_centre_cell_and_a_known_settlement_place_cell_outside_the_mark_radius():
    state = _state()
    assert sc.cell_of((25, 25), SIDE) == (3, 3)
    at_centre = _body((14.0, 14.0))   # 11 tiles from the town centre (25, 25) and 4 from the middle of its own cell (12, 12): neither the arrival rule nor the proximity rule marks it
    assert _marks(state, at_centre) == {}
    near = _body((25.0, 26.0))
    assert (3, 3) in _marks(state, near)
    place = _body((50.0, 50.0))   # 4 tiles from the middle (52, 52) of cell (6,6): only the arrival at the settlement place marks it
    assert _marks(state, place, places=[(50.0, 51.0)]).get((6, 6)) == 500


def test_a_give_up_marks_the_cell_of_its_target_whatever_its_status_and_never_twice():
    state = _state(tick=600)
    rec = _exp((83, 12), 598, status=NavExperienceStatus.REVIEWED)
    assert _marks(state, _body((50.0, 50.0), hunting=False, records=[rec])) == {(10, 1): 598}   # a wanderer with no project still marks a need give-up; REVIEWED does not matter
    done = _body((50.0, 50.0), hunting=False, records=[rec], swept={(10, 1): 598})
    assert _marks(state, done) == {}   # idempotent: the same record read twice writes nothing the second time
    newer = _exp((83, 12), 599)
    assert _marks(state, replace(done, cognition=replace(done.cognition, memory=replace(done.cognition.memory, navigation=NavigationExperienceMemory(records=(newer,)))))) == {(10, 1): 599}


def test_a_give_up_is_gated_on_the_records_need_purpose_its_cause_its_evidence_and_the_forget_window():
    state = _state(tick=600)
    for rec in (_exp((83, 12), 598, cause=NavCause.OCCUPIED), _exp((83, 12), 598, kind="none"), _exp((83, 12), 598, ev=(RingEvidence.BODIES,)), _exp((83, 12), 600 - S.search_cell_forget_ticks - 1)):
        assert _marks(state, _body((50.0, 50.0), hunting=False, records=[rec])) == {}
    assert _marks(state, _body((50.0, 50.0), hunting=False, records=[_exp((83, 12), 598, cause=NavCause.RING_BLOCKED, ev=())]))


def test_the_phase_writes_the_mark_a_give_up_whose_project_ended_still_marks_and_an_unchanged_body_stages_nothing():
    rec = _exp((83, 12), 598)
    gone = _body((50.0, 50.0), hunting=False, records=[rec])   # the project ended in the pass that filed the record
    state = _state([gone], tick=600)
    out = KnownPlacesPhase.apply(state, StateUpdate())
    assert out.entity_updates[1].cognition_bundle_set.memory.spatial.swept_cells == {(10, 1): 598}
    marked = dataclasses.replace(gone, cognition=out.entity_updates[1].cognition_bundle_set)
    assert 1 not in KnownPlacesPhase.apply(_state([marked], tick=601), StateUpdate()).entity_updates


def test_a_give_up_survives_the_experience_cap_and_the_record_at_cap_still_marks():
    cap = 8
    records = [_exp((10 * i + 3, 3), 590 + i) for i in range(cap)]
    marks = _marks(_state(tick=600), _body((50.0, 50.0), hunting=False, records=records))
    assert len(marks) == cap and marks[(73 // SIDE, 0)] == 590 + cap - 1


def test_a_body_with_no_marks_keeps_its_digest_and_a_marked_one_lists_cells_in_order():
    assert "swept_cells" not in SpatialMemory().to_canonical_dict()
    d = SpatialMemory(swept_cells={(3, 1): 7, (1, 2): 5}).to_canonical_dict()
    assert d["swept_cells"] == [{"cell": [1, 2], "tick": 5}, {"cell": [3, 1], "tick": 7}]


def test_the_checkpoint_row_restores_an_old_state_with_no_marks():
    from src.engine.checkpoint_fields import FIELD_RULES
    rule = next(r for r in FIELD_RULES if r.field == "swept_cells")
    assert rule.record == "SpatialMemory" and rule.fill(None, None) == {}


# ---- Q3: gap-based rings (owner #1045 7518315598 / 7521688023; designer ruling a47ed5b3) ----

def test_the_gap_between_regions_is_the_larger_axis_distance_and_zero_when_they_touch_or_overlap():
    a = _region("a", (0, 0, 40, 40))
    assert sc.region_gap(a, _region("touch", (40, 0, 80, 40))) == 0 and sc.region_gap(a, _region("over", (30, 30, 60, 60))) == 0
    assert sc.region_gap(a, _region("x", (50, 0, 80, 40))) == 10                      # x distance 10 between the bounds (9 tiles lie strictly between them), y overlaps
    assert sc.region_gap(a, _region("diag", (55, 52, 90, 90))) == 15                  # dx 15, dy 12: the larger
    assert sc.region_gap(a, _region("x", (50, 0, 80, 40))) == sc.region_gap(_region("x", (50, 0, 80, 40)), a)


def test_a_ring_takes_regions_within_the_gap_of_the_previous_ring_not_only_edge_neighbours():
    near, far, z = _region("near", (0, 0, 40, 40)), _region("far", (50, 0, 90, 40)), _region("z", (100, 0, 140, 40))
    state = _state(regions={r.id: r for r in (near, far, z)})
    gap = S.search_ring_gap_tiles
    assert [r.id for r in sc._ring_regions(state, [near], 0, gap)] == ["near"]
    assert [r.id for r in sc._ring_regions(state, [near], 1, gap)] == ["far", "near"]       # gap 10 is in, with no shared edge (adjacent() says no); z is 60 away
    assert [r.id for r in sc._ring_regions(state, [near], 2, gap)] == ["far", "near", "z"]  # ring 2 is measured from ring 1 (far to z: 10)
    assert [r.id for r in sc._ring_regions(state, [near], 1, 9)] == ["near"]                # the data value rules: gap 9 leaves far out


def test_food_beyond_the_ring_limit_is_searched_out_not_reached():
    home, mid, away = _region("a_home", (0, 0, 40, 40)), _region("b_mid", (45, 0, 90, 40)), _region("c_away", (200, 0, 240, 40))
    state = _state(regions={r.id: r for r in (home, mid, away)})
    body = _body((20.0, 20.0), swept={})
    every = {c: 999 for c in sc._cells_over([sc._bounds(r) for r in (home, mid)], SIDE)}
    done = _body((20.0, 20.0), swept=every)
    assert sc.next_search_target(state, body, S)[1] is False
    assert sc.next_search_target(state, done, S) == (None, True)   # SEARCHED_OUT: the region c_away is far past the gap


def test_a_body_in_no_region_starts_from_the_nearest_region_by_the_gap_and_the_body_walks_into_it():
    a, b = _region("a", (0, 0, 40, 40)), _region("b", (100, 0, 140, 40))
    state = _state(regions={"a": a, "b": b})
    assert sc._start_region(state, (60.0, 20.0)).id == "a" and sc._start_region(state, (90.0, 20.0)).id == "b"   # gap 20 to a, 10 to b
    assert sc._start_region(state, (70.0, 20.0)).id == "a"                                                      # tie 30 / 30: the smaller id
    body = _body((60.0, 20.0))
    target, out = sc.next_search_target(state, body, S)
    assert out is False and 0 <= target[0] <= 40                                                                # it walks into the nearest region
    assert sc._start_region(_state(regions={}), (1.0, 1.0)) is None and sc.next_search_target(_state(regions={}), body, S) is None


def test_a_homed_body_in_a_gap_strip_with_its_range_swept_and_hunger_pressing_widens_from_the_nearest_region():
    a, b = _region("a", (0, 0, 40, 40)), _region("b", (90, 0, 130, 40))   # home and body at (70, 20): outside every region, gap 30 to a and 20 to b
    state = _state(regions={"a": a, "b": b})
    home = (70.0, 20.0)
    body = _body(home)
    body = replace(body, navigation=replace(body.navigation, home_position=home, leash_radius=6.0), biological=replace(body.biological, hunger=57.0))
    box = {(cx, cy): 999 for cx in range(8, 10) for cy in range(1, 4)}   # every cell over the leash box (64..76, 14..26)
    body = replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, spatial=replace(body.cognition.memory.spatial, swept_cells=box))))
    target, out = sc.next_search_target(state, body, S)
    assert out is False and 90 <= target[0] <= 130 and 0 <= target[1] <= 40   # a ring cell inside the nearest region b, not SEARCHED_OUT
    fed = replace(body, biological=replace(body.biological, hunger=10.0))
    assert sc.next_search_target(state, fed, S) == (None, True)   # not pressing: the range is all it searches


# ---- honest mark (designer ruling, .claude/handover/drafts/rpg-designer-s2a-honest-mark-ruling.md, sha c8261970) ----

def test_a_cell_straddling_a_tier_edge_belongs_to_the_tier_that_holds_its_centre_and_its_snap_stays_in_the_cell():
    a, b = _region("a", (0, 0, 41, 40)), _region("b", (40, 0, 90, 40))   # cell (5,2) spans x 40..47, y 16..23: its centre (44,20) is in b only
    state = _state(regions={"a": a, "b": b})
    body = _body((20.0, 20.0))
    tiers = sc.area_tiers(state, body, S)
    assert (5, 2) not in tiers[0][0] and (4, 2) in tiers[0][0]   # tier 0 (region a): the straddling cell is not a candidate there
    assert (5, 2) in tiers[1][0]                                  # tier 1 (a plus b): it is, because its centre is in b
    target = sc.snapped_target(state, (5, 2), SIDE, tiers[1][1])
    assert sc.cell_of(target, SIDE) == (5, 2) and abs(target[0] - 44.0) + abs(target[1] - 20.0) <= S.search_mark_tiles   # the snap is inside the cell and near its centre
    assert sc.cell_target(state, body, S, (5, 2)) == target


def test_a_proximity_mark_is_written_only_on_a_tick_the_body_perceived_places():
    state = _state()
    body = _body((36.0, 36.0))   # on the centre of cell (4,4), away from the town centre, on a hunger project
    sp = body.cognition.memory.spatial
    recs = body.cognition.memory.navigation.records
    assert sc.marks_for(state, body, sp, recs, S, (), perceived_now=False) == {}                    # passing through between perception ticks marks nothing
    assert sc.marks_for(state, body, sp, recs, S, (), perceived_now=True) == {(4, 4): state.tick}   # the perception tick marks the cell it stands in


def test_a_give_up_and_an_arrival_still_mark_on_a_tick_with_no_perception():
    state = _state()
    body = _body((25.0, 25.0), records=(_exp((55, 55), 499),))
    sp, recs = body.cognition.memory.spatial, body.cognition.memory.navigation.records
    assert sc.marks_for(state, body, sp, recs, S, (), perceived_now=False) == {(6, 6): 499, (3, 3): state.tick}   # the give-up (its target's cell) and the town-centre arrival; no proximity mark


def test_a_cell_whose_snap_lies_beyond_the_mark_distance_of_its_centre_is_partial():
    state = _state(regions={"r": _region("r", (0, 0, 100, 100))})
    assert sc.is_partial_mark(state, _body((25.0, 25.0)), S, (2, 2)) is False   # open ground: the snap is the centre


def test_a_centred_cell_is_partial_when_a_corner_lies_past_the_probe_distance_from_its_snapped_target():
    """The snap is one tile east of the centre (within the mark distance): the far corner is past what a body marking from the mark distance was probed for."""
    state = _state(regions={"r": _region("r", (0, 0, 100, 100))})
    state.blocked_tiles.update((x, y) for x in range(24, 29) for y in range(24, 32))
    body = _body((30.0, 25.0))
    assert sc.cell_target(state, body, S, (3, 3)) == (29, 28)   # one tile from the centre: within the mark distance, 9 tiles from the corner (24,24)
    assert sc.is_partial_mark(state, body, S, (3, 3)) is True


def _food_node(nid, pos):
    return ResourceNodeState(id=nid, kind="berry_thicket", position=pos, yields_item="wild_berries", remaining_charges=4, max_charges=8, required_ticks=8)


def _day_state(nodes, **kw):
    return replace(_state(**kw), world_time=DAY_WORLD_TIME, resource_nodes={n.id: n for n in nodes})


def test_a_daylight_body_marking_from_the_mark_distance_perceives_a_food_node_on_the_cells_far_corner():
    """The honest mark (ruling c8261970, section 3): cell (3,3) spans tiles 24..31 (side 8, centre (28,28)); the body stands the mark distance (2) off the centre; the far corner is the farthest tile of the cell from it."""
    assert SIDE + S.search_mark_tiles <= 10.0   # the load check's invariant, restated where the geometry is
    node = _food_node(1, (24.0, 24.0))
    state = _day_state([node])
    body = _body((28.0 + S.search_mark_tiles, 28.0))
    assert (3, 3) in sc.marks_for(state, body, body.cognition.memory.spatial, (), S, (), perceived_now=True)   # it marks the cell from here
    assert "node:1" in [p.place_id for p in perceive_places(state, body, S).places]                          # and, on that perception tick, it sees the far corner
    knowing = replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, spatial=replace(body.cognition.memory.spatial, known_places={"node:1": perceive_places(state, body, S).places[0]}))))
    assert missed_in_swept_cell(state, knowing, S, (3, 3)) == ()


def test_a_food_node_in_a_marked_cell_the_body_does_not_know_is_reported_with_its_reason():
    node = _food_node(1, (24.0, 24.0))
    day = _day_state([node])
    body = _body((28.0, 28.0), kind="small_plant_eater")   # a plant eater: the node class is in its diet and searchable
    assert missed_in_swept_cell(day, body, S, (3, 3)) == (("node:1", "unexplained"),)            # daylight, open ground, a searchable class: a defect (hard bar 0)
    assert missed_in_swept_cell(day, _body((28.0, 28.0)), S, (3, 3)) == (("node:1", "not_searchable"),)   # a wolf's diet is meat: a node is not a class it searches, information not a defect
    night = replace(day, world_time=0)
    assert missed_in_swept_cell(night, body, S, (3, 3)) == (("node:1", "unexplained"),)          # night is no longer a reason: the probe stops a night mark, so a marked cell's miss is a defect
    assert missed_in_swept_cell(day, body, S, (3, 4)) == ()                                      # a node outside the cell is not this cell's
    empty = _day_state([replace(node, remaining_charges=0)])
    assert missed_in_swept_cell(empty, body, S, (3, 3)) == ()                                    # a node that shows no food is not food to miss


class _DarkGate:
    """A stand-in gate for the probe: perceives every class unless it is night (a body with no night vision). Reads the same context keys the live gate reads."""
    unprofiled_counts: dict = {}

    def __init__(self):
        self.calls = []

    def can_perceive(self, subject, signals, ctx):
        self.calls.append((dict(signals), dict(ctx)))
        return type("R", (), {"perceived": not ctx.get("night", False), "confidence": 1.0, "signals_used": ["visibility"]})()


def _marking_tick():
    return next(t for t in range(500, 520) if place_due(1, t, S.place_perception_every_ticks))


def test_the_probe_passes_by_day_and_fails_at_night_for_a_body_with_no_night_vision(monkeypatch):
    """Designer night ruling: one live-gate call per food place class of the diet, at distance search_cell_tiles + search_mark_tiles, with the live night flag."""
    gate = _DarkGate()
    monkeypatch.setattr(kp, "get_perception_gate", lambda: gate)
    body = _body((28.0, 28.0))
    day = _day_state([])
    assert kp.perception_probe(day, body, S) is True
    assert kp.perception_probe(replace(day, world_time=0), body, S) is False
    assert gate.calls and all(ctx["distance"] == SIDE + S.search_mark_tiles and ctx["reach"] == SIDE + S.search_mark_tiles for _, ctx in gate.calls)
    assert {ctx["night"] for _, ctx in gate.calls} == {False, True}


def test_the_phase_writes_a_proximity_mark_by_day_and_none_at_night_for_a_body_with_no_night_vision(monkeypatch):
    monkeypatch.setattr(kp, "get_perception_gate", lambda: _DarkGate())
    tick = _marking_tick()
    body = _body((28.0, 28.0))    # the centre of cell (3,3)
    day = replace(_state([body], tick=tick), world_time=DAY_WORLD_TIME)
    written = KnownPlacesPhase.apply(day, StateUpdate()).entity_updates[1].cognition_bundle_set.memory.spatial.swept_cells
    assert written == {(3, 3): tick}                                                     # a day mark is written
    night = replace(day, world_time=0)
    assert 1 not in KnownPlacesPhase.apply(night, StateUpdate()).entity_updates         # the probe fails: nothing is marked, nothing else changes


def test_a_body_with_no_kind_or_no_sense_profile_fails_the_probe_so_it_never_marks():
    """Designer: such a body reads baseline senses, so "its kind lacks the sense" would hide a mis-staged body. It fails the probe and writes no mark."""
    day = _day_state([])
    for kind in ("no_such_kind_in_content", ""):
        assert perception_probe(day, _body((28.0, 28.0), kind=kind), S) is False


def test_a_human_marks_by_day_and_its_carcass_row_is_listed_as_not_searchable():
    """Designer ruling (iv): a class is SEARCHABLE when the gate perceives it at side + mark with night=False. A smell-low kind never perceives a carcass at 10 tiles (0.081 < 0.15, hand arithmetic from the gate formula), so the carcass class is listed
    in the info table and does not stop a mark; the node class is searchable."""
    human = _body((28.0, 28.0), kind="human")
    assert CLASS_NODE in searchable_classes(human, S) and CLASS_CARCASS not in searchable_classes(human, S)
    assert ("human", CLASS_CARCASS) in non_searchable_pairs(human, S)
    assert search_probe(_day_state([]), human, S) == PROBE_OK


def test_a_plant_eater_at_night_gets_too_dark_and_by_day_the_probe_passes():
    """The graze cause (trace v3, #1045 7539459255): small_plant_eater, vision medium without night vision; a node at 10 tiles is seen by day (0.162) and never at night (0.135)."""
    grazer = _body((28.0, 28.0), kind="small_plant_eater")
    day = _day_state([])
    assert searchable_classes(grazer, S) == (CLASS_NODE,)
    assert search_probe(day, grazer, S) == PROBE_OK
    assert search_probe(replace(day, world_time=0), grazer, S) == PROBE_TOO_DARK


def test_a_body_with_no_searchable_class_reports_none_searchable_and_marks_nothing():
    assert search_probe(_day_state([]), _body((28.0, 28.0), kind="no_such_kind_in_content"), S) == PROBE_NONE_SEARCHABLE
    assert search_probe(_day_state([]), _body((28.0, 28.0), kind=""), S) == PROBE_NONE_SEARCHABLE


@pytest.mark.parametrize("seed", (1, 2, 3, 4, 5, 6))
def test_every_cell_the_walk_marks_shows_its_food_nodes_unexplained_misses_are_zero(seed):
    """Liveness property (ruling c8261970): on seeded maps with food nodes, for every non-partial daylight mark the body knows each food node of the cell after the perception at the mark position."""
    import random
    rng = random.Random(seed)
    w, h = 48, 48
    nodes = [_food_node(i + 1, (float(rng.randint(1, w - 1)), float(rng.randint(1, h - 1)))) for i in range(12)]
    regions = {"a": _region("a", (0, 0, w, h))}
    state = replace(AuthoritativeState(tick=1000, seed=seed, world_time=DAY_WORLD_TIME, entities={}, regions=regions, town_center=(w // 2, h // 2)), resource_nodes={n.id: n for n in nodes})
    body = _body((float(rng.randint(1, 10)), float(rng.randint(1, 10))))
    misses = []
    for _ in range(400):
        state = replace(state, tick=state.tick + 40)
        found = sc.next_search_target(state, body, S)
        if found is None or found[1]:
            break
        target = found[0]
        body = replace(body, navigation=replace(body.navigation, position=(float(target[0]), float(target[1]))))
        seen = {p.place_id: p for p in perceive_places(state, body, S).places}
        spatial = replace(body.cognition.memory.spatial, known_places={**body.cognition.memory.spatial.known_places, **seen})
        marks = sc.marks_for(state, replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, spatial=spatial))), spatial, (), S, (), perceived_now=True)
        spatial = sc.with_marks(spatial, marks, state.tick, S)
        body = replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, spatial=spatial)))
        for cell in marks:
            misses += [m for m in missed_in_swept_cell(state, body, S, cell) if m[1] == "unexplained"]
    assert misses == []


# ---- a cell centred in NO region (designer ruling ade33dda) ----

def test_a_cell_centred_in_no_region_is_a_candidate_in_the_lowest_tier_that_overlaps_it_and_is_targeted_in_area():
    a, b = _region("a", (0, 0, 40, 40)), _region("b", (50, 0, 90, 40))   # the strip x 41..49 lies in no region; cell (5,2) spans x 40..47, y 16..23: centre (44,20) in the strip, it overlaps a at x = 40
    state = _state(regions={"a": a, "b": b})
    body = _body((20.0, 20.0))
    tiers = sc.area_tiers(state, body, S)
    assert (5, 2) in tiers[0][0] and (5, 2) in tiers[1][0]                         # a candidate in tier 0 (it overlaps a), and so in the nested tier 1
    assert (6, 2) not in tiers[0][0] and (6, 2) in tiers[1][0]                     # cell (6,2) is centred in b: tier 1 only (the centred rule is unchanged)
    assert sc.cell_target(state, body, S, (5, 2)) == (40, 20)                     # the in-area tile of the cell nearest its centre
    assert sc.is_partial_mark(state, body, S, (5, 2)) is False                    # by design, not PARTIAL


def test_a_food_node_on_the_far_in_area_corner_of_a_gap_centred_cell_is_known_at_the_mark():
    a, b = _region("a", (0, 0, 40, 40)), _region("b", (50, 0, 90, 40))
    node = _food_node(1, (40.0, 23.0))   # in a, in cell (5,2), the far in-area corner from the target (40,20)
    state = _day_state([node], regions={"a": a, "b": b})
    body = _body((40.0, 20.0))
    assert (5, 2) in sc.marks_for(state, body, body.cognition.memory.spatial, (), S, (), perceived_now=True)
    assert "node:1" in [p.place_id for p in perceive_places(state, body, S).places]
    assert uncovered_food_in_area(state, body, S) == ()


def test_a_food_node_in_a_cell_no_tier_holds_is_reported_uncovered(monkeypatch):
    import src.engine.known_places as kp
    a = _region("a", (0, 0, 40, 40))
    state = _day_state([_food_node(1, (30.0, 30.0))], regions={"a": a})
    body = _body((20.0, 20.0))
    assert uncovered_food_in_area(state, body, S) == ()
    holes = sc.area_tiers(state, body, S)
    for cells, _ in holes:
        cells.discard(sc.cell_of((30.0, 30.0), SIDE))   # a hole made by hand in the cells the detector reads
    monkeypatch.setattr(kp, "area_tiers", lambda *args, **kw: holes)
    assert uncovered_food_in_area(state, body, S) == (("node:1", 0),)


@pytest.mark.parametrize("seed", (1, 2, 3, 4, 5, 6, 7, 8))
def test_no_food_node_inside_a_search_area_lies_in_a_cell_no_tier_holds_on_non_tiling_maps(seed):
    """Liveness property (ruling ade33dda): regions with gaps between them (the kind a catalog world has); food nodes inside them; a body in each region: UNCOVERED = 0."""
    import random
    rng = random.Random(seed)
    regions, x = {}, 0
    for i in range(4):
        w = rng.randint(12, 40)
        regions[f"r{i}"] = _region(f"r{i}", (x, 0, x + w, rng.randint(20, 60)))
        x += w + rng.randint(1, 9)   # a gap of 1..9 tiles: within search_ring_gap_tiles, centred in no region for some cells
    nodes = [_food_node(i + 1, (float(rng.randint(0, x)), float(rng.randint(0, 20)))) for i in range(30)]
    state = _day_state(nodes, regions=regions)
    for r in regions.values():
        body = _body((float(r.bounds[0] + 1), float(r.bounds[1] + 1)))
        assert uncovered_food_in_area(state, body, S) == ()


def test_a_food_node_on_the_rim_of_tier_0_whose_cell_is_centred_in_the_next_ring_is_late_cover_and_not_uncovered():
    """LATE_COVER (info, designer ruling ade33dda): a (0..43) and b (44..90) touch; cell (5,2) spans x 40..47 with its centre (44,20) in b, so only tier 1 holds it. A node at (42,20) lies in a (tier 0's area) but is searched with tier 1."""
    a, b = _region("a", (0, 0, 43, 40)), _region("b", (44, 0, 90, 40))
    state = _day_state([_food_node(1, (42.0, 20.0)), _food_node(2, (20.0, 20.0))], regions={"a": a, "b": b})
    body = _body((20.0, 20.0))
    tiers = sc.area_tiers(state, body, S)
    assert (5, 2) not in tiers[0][0] and (5, 2) in tiers[1][0]
    assert late_cover_in_area(state, body, S) == (("node:1", 0, 1),)          # node 2 (cell (2,2), tier 0) is not late
    assert uncovered_food_in_area(state, body, S) == ()                        # a later tier holds it: UNCOVERED stays 0


# ---- food_scent (owner #1045 7539452891): a food node gives off a low_medium scent; an ore node stays scentless ----

def _seen_at_night(kind, node):
    state = replace(_day_state([node]), world_time=0)
    return {p.place_id for p in perceive_places(state, _body((28.0, 28.0), kind=kind), S).places}


def test_a_smell_medium_kind_perceives_a_food_node_5_tiles_off_by_scent_at_night():
    """small_plant_eater: smell medium (0.6) x food_scent low_medium (0.45) x 0.75 x (1 - 0.04 x 5) = 0.162 >= 0.15; its vision is lowered to low at night, so the node is seen by scent alone."""
    assert "node:1" in _seen_at_night("small_plant_eater", _food_node(1, (33.0, 28.0)))


def test_an_ore_node_gives_off_no_scent_so_the_same_body_does_not_perceive_it_at_night():
    ore = ResourceNodeState(id=2, kind="iron_vein", position=(33.0, 28.0), yields_item="iron_ore", remaining_charges=4, max_charges=8, required_ticks=8)
    assert "node:2" not in _seen_at_night("small_plant_eater", ore)


def test_a_smell_low_kind_gets_nothing_from_a_low_medium_food_scent_at_night():
    """human: smell low (0.3) x 0.45 x 0.75 x 0.8 = 0.081 < 0.15."""
    assert "node:1" not in _seen_at_night("human", _food_node(1, (33.0, 28.0)))


# ---- a cell centred in a region OUTSIDE the body's search area (designer ruling 2026-12-09; UNCOVERED seeds 4 and 6) ----

def test_uncovered_seed_4_a_node_on_the_edge_of_a_ring_region_whose_cell_is_centred_in_an_unreachable_region_is_covered():
    """Seed 4 of the non-tiling property (reproduced as fixed regions): body in r1, tier 1 = r0 r1 r2 (r3 is 26 tiles off). Node (80,11) is in r2; its cell (10,1) is centred (84,12) in r3, outside the whole search area."""
    regs = {"r0": _region("r0", (0, 0, 19, 39)), "r1": _region("r1", (21, 0, 56, 45)), "r2": _region("r2", (64, 0, 80, 25)), "r3": _region("r3", (82, 0, 94, 45))}
    state = _day_state([_food_node(1, (80.0, 11.0))], regions=regs)
    body = _body((22.0, 1.0), kind="small_plant_eater")
    assert (10, 1) in sc.area_tiers(state, body, S)[1][0]
    assert uncovered_food_in_area(state, body, S) == ()
    assert sc.cell_target(state, body, S, (10, 1)) == (80, 12) and sc.is_partial_mark(state, body, S, (10, 1)) is False   # a single strip piece: a full mark
    at_target = replace(body, navigation=replace(body.navigation, position=(80.0, 12.0)))
    assert "node:1" in [p.place_id for p in perceive_places(state, at_target, S).places]


def test_uncovered_seed_6_a_node_on_the_edge_of_tier_1_whose_cell_is_centred_in_an_unreachable_region_is_covered():
    """Seed 6: body in r0, tier 1 = r0 r1 (r2 is 30 tiles off). Node (64,14) is in r1; its cell (8,1) is centred (68,12) in r2."""
    regs = {"r0": _region("r0", (0, 0, 37, 56)), "r1": _region("r1", (39, 0, 66, 36)), "r2": _region("r2", (67, 0, 79, 29)), "r3": _region("r3", (87, 0, 123, 43))}
    state = _day_state([_food_node(1, (64.0, 14.0))], regions=regs)
    body = _body((1.0, 1.0), kind="small_plant_eater")
    assert (8, 1) in sc.area_tiers(state, body, S)[1][0]
    assert uncovered_food_in_area(state, body, S) == ()
    assert sc.cell_target(state, body, S, (8, 1)) == (66, 12) and sc.is_partial_mark(state, body, S, (8, 1)) is False


def test_an_l_shaped_piece_of_a_gap_centred_cell_gives_a_partial_mark_that_is_still_written_and_a_miss_there_is_partial_miss():
    """Designer ruling 2026-12-09: A is x 0..41, B is x 0..47 / y 0..17; cell (5,2) (x 40..47, y 16..23, centre (44,20)) is centred in neither, and its pieces are the strip x 40..41 and the strip y 16..17: a target at (41,20) leaves B's
    far corner (47,16) 6 + 4 = 10 > DEFAULT_RADIUS - mark = 8 away. PARTIAL, written for liveness; a food miss there is PARTIAL_MISS (information)."""
    a, b = _region("a", (0, 0, 41, 60)), _region("b", (0, 0, 47, 17))
    node = _food_node(1, (47.0, 16.0))
    state = _day_state([node], regions={"a": a, "b": b})
    body = _body((41.0, 20.0), kind="small_plant_eater")
    assert sc.cell_target(state, body, S, (5, 2)) == (41, 20)
    assert sc.is_partial_mark(state, body, S, (5, 2)) is True
    assert (5, 2) in sc.marks_for(state, body, body.cognition.memory.spatial, (), S, (), perceived_now=True)   # still written
    assert missed_in_swept_cell(state, body, S, (5, 2)) == (("node:1", "partial_miss"),)


# --- TCK-20261211-THE-SEARCH-PROBE-CARCASS-FOOD-SIGN-AND-LODGER-MARKS-MATCH-WHAT-THE-BODY-CAN-SENSE (review items 1, 3, 5b) ---

def test_the_probe_distance_is_the_worst_case_manhattan_distance_from_a_centre_mark_to_the_far_corner(monkeypatch):
    """Review item 1: the mark test is Manhattan (within search_mark_tiles of the cell centre), the gate's `distance` is Manhattan, so the probe asks at exactly the worst case: centre-to-corner side plus the mark. Brute force over the mark diamond."""
    cx, cy = sc.cell_centre((3, 3), SIDE)
    steps = [i / 4 for i in range(-int(S.search_mark_tiles * 4), int(S.search_mark_tiles * 4) + 1)]
    worst = max(abs(cx + dx - corner_x) + abs(cy + dy - corner_y)
                for dx in steps for dy in steps if abs(dx) + abs(dy) <= S.search_mark_tiles
                for corner_x in (cx - SIDE / 2, cx + SIDE / 2) for corner_y in (cy - SIDE / 2, cy + SIDE / 2))
    gate = _DarkGate()
    monkeypatch.setattr(kp, "get_perception_gate", lambda: gate)
    kp.perception_probe(_day_state([]), _body((28.0, 28.0)), S)
    assert gate.calls and all(ctx["distance"] == worst for _, ctx in gate.calls)


def test_a_lodged_body_on_a_hunger_project_writes_no_proximity_mark(monkeypatch):
    """Review item 3: perceive, arrival, gone and refusals return nothing for a lodger; the marks pass must too (a lodged body perceived nothing, so it swept nothing)."""
    monkeypatch.setattr(kp, "get_perception_gate", lambda: _DarkGate())
    tick = _marking_tick()
    body = _body((28.0, 28.0))
    lodged = replace(body, navigation=replace(body.navigation, lodged_in=1))
    day = replace(_state([lodged], tick=tick), world_time=DAY_WORLD_TIME)
    assert 1 not in KnownPlacesPhase.apply(day, StateUpdate()).entity_updates
    free = replace(_state([body], tick=tick), world_time=DAY_WORLD_TIME)   # the same body, not lodged, marks (the test would pass vacuously otherwise)
    assert KnownPlacesPhase.apply(free, StateUpdate()).entity_updates[1].cognition_bundle_set.memory.spatial.swept_cells == {(3, 3): tick}


def test_a_lodged_body_on_the_town_centre_writes_no_arrival_mark():
    """Review item 3, the arrival marks: a body lodged in a town inn stands on the town centre; it arrived nowhere and sweeps nothing."""
    body = _body((25.0, 25.0))
    lodged = replace(body, navigation=replace(body.navigation, lodged_in=1))
    state = _day_state([])
    assert (float(state.town_center[0]), float(state.town_center[1])) == (25.0, 25.0)
    assert sc.marks_for(state, lodged, lodged.cognition.memory.spatial, (), S, (), perceived_now=False) == {}
    assert sc.marks_for(state, body, body.cognition.memory.spatial, (), S, (), perceived_now=False) != {}   # not vacuous


def test_a_refusal_dated_in_the_future_does_not_lock_a_place():
    """Review item 5b: a refusal tick later than the state's tick (a hand-built or loaded state) kept the place locked past the window."""
    place = kp.KnownPlace("building:9", "shop", (1.0, 1.0), 1, kp.PlaceSign(open=True)).with_refusal(TRADE, 5000)
    assert kp.refused_for(place, TRADE, 100, S) is False
    assert kp.refused_for(place.with_refusal(TRADE, 100), TRADE, 100, S) is True   # a refusal this tick still locks
    spatial = SpatialMemory(known_places={"building:9": place})
    assert kp.with_refusals(spatial, {("building:9", TRADE): 100}, S).known_places["building:9"].refusal_tick(TRADE) == 100   # the door refusing NOW replaces the future date, so it locks


def test_with_refusals_reads_the_settings_it_is_given():
    """Review item 5b: with_refusals read the global settings, ignoring the ones passed in."""
    short = replace(S, place_recheck_ticks=10)
    held = kp.KnownPlace("building:9", "shop", (1.0, 1.0), 1, kp.PlaceSign(open=True)).with_refusal(TRADE, 100)
    spatial = SpatialMemory(known_places={"building:9": held})
    again = kp.with_refusals(spatial, {("building:9", TRADE): 150}, short)       # 50 ticks on, past the short window of 10: renewed
    assert again.known_places["building:9"].refusal_tick(TRADE) == 150
    kept = kp.with_refusals(spatial, {("building:9", TRADE): 105}, short)        # 5 ticks on, inside the window: the held tick stays
    assert kept is spatial


def test_a_hungry_body_with_no_searchable_food_looking_in_a_told_region_writes_no_food_search_mark(monkeypatch):
    """The node probe belongs to the lead-search marks: seeing a vein must not make a hunger mark for a body whose diet leaves nothing to search. Living game is searchable food for a meat eater, so it is ruled out here."""
    monkeypatch.setattr(kp, "_game_searchable", lambda subject, settings: False)
    body = _body((4.0, 4.0), kind="dragonkin")   # stands on a cell centre, outside the told region
    search = AreaSearch(SearchIntentKind.MATERIAL, "iron_ore", "hills", taken_tick=500, sought_tick=500, started_tick=500)
    spatial = replace(body.cognition.memory.spatial, area_searches={area_search_key(SearchIntentKind.MATERIAL, "iron_ore", "hills"): search})
    state = _day_state([], regions={"r": _region("r", (0, 0, 39, 39)), "hills": _region("hills", (40, 0, 60, 20))})
    probe, area_sight = kp._search_sight(state, body, spatial, S, True)
    assert area_sight, "the vein probe passes for this body, so the case is reached"
    assert probe == kp.PROBE_NONE_SEARCHABLE
    assert sc.marks_for(state, body, spatial, (), S, (), perceived_now=probe in (kp.PROBE_OK, kp.PROBE_NIGHT), area_sight=area_sight) == {}


# ---- a town is last for a body it cannot feed (rpg-designer, 2027-01-01 and 2027-01-02) ---------------------------------------

def _town_on_wild_land():
    """A town with two wild regions lying over parts of it; (28, 28) is in all three, and the town wins the tile."""
    regions = (_region("a_town", (0, 0, 39, 39), "TOWN"), _region("forest", (24, 0, 63, 39)), _region("den", (16, 24, 55, 63)))
    return _state(regions={r.id: r for r in regions})


def _in_the_town(cell):
    cx, cy = sc.cell_centre(cell, SIDE)
    return cx <= 39 and cy <= 39


def _walked(state, body, steps):
    """The cells the search hands out one after the other, each marked as swept before the next is asked."""
    swept, out = {}, []
    for _ in range(steps):
        now = replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, spatial=replace(body.cognition.memory.spatial, swept_cells=dict(swept)))))
        target, searched_out = sc.next_search_target(state, now, S)
        if searched_out:
            break
        out.append(sc.cell_of(target, SIDE))
        swept[out[-1]] = 999
    return out


def test_a_body_no_town_can_feed_starts_from_every_wild_region_on_its_tile_and_takes_the_town_cells_of_a_ring_last():
    state = _town_on_wild_land()
    forest = {(cx, cy) for cx in range(3, 8) for cy in range(0, 5)}
    den = {(cx, cy) for cx in range(2, 7) for cy in range(3, 8)}
    walked = _walked(state, _body((28.0, 28.0)), len(forest | den))
    assert set(walked) == forest | den                                                    # the first ring: both wild regions, not one of them
    flags = [_in_the_town(c) for c in walked]
    assert flags == sorted(flags) and any(flags) and not all(flags), "last, not never"


def test_a_body_a_town_can_feed_looks_in_the_town_first_by_distance():
    state = _town_on_wild_land()
    walked = _walked(state, _body((28.0, 28.0), kind="human"), 25)
    assert walked[:5] == [(3, 3), (3, 2), (2, 3), (4, 3), (3, 4)]
    assert all(_in_the_town(c) for c in walked)


def test_a_body_no_town_can_feed_in_a_region_that_is_only_town_still_gets_a_cell():
    state = _state(regions={"a_town": _region("a_town", (0, 0, 39, 39), "TOWN")})
    assert sc.next_search_target(state, _body((20.0, 20.0)), S) == ((20.0, 20.0), False)


def test_a_homed_body_no_town_can_feed_takes_the_town_cells_of_its_range_last():
    state = _town_on_wild_land()
    body = _body((28.0, 28.0))
    body = replace(body, navigation=replace(body.navigation, home_position=(28.0, 28.0), leash_radius=20.0))
    in_range = sc.area_tiers(state, body, S)[0][0]
    walked = _walked(state, body, len(in_range))
    assert walked[:2] == [(5, 3), (3, 5)]                                                 # the two nearest cells the town does not hold
    flags = [_in_the_town(c) for c in walked]
    assert flags == sorted(flags) and any(flags)

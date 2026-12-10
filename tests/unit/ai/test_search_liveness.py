"""SEARCH liveness (M1 item 4 S2a; plan v12; owner #1045 7510347234 FB): on seeded random maps, a body that walks to each target it is given (and the known-places phase marks the cell) sweeps a new cell every
step until the area is searched out; STUCK (no new mark for ``search_stuck_ticks`` while unswept cells remain) never fires; no body returns to a cell inside its forget window; the same project id is kept
across targets (the target id is the constant SEARCH_TARGET_ID); a walled-off pocket is marked by a give-up and the body moves on. SLOW_SEARCH counts are recorded as information."""
from __future__ import annotations

import random
from dataclasses import replace

import pytest

import src.core.registries  # noqa: F401
from src.content.perception_settings import perception_settings
from src.core.builder import V2EntityBuilder
from src.core.cognition import SpatialMemory
from src.core.navigation_experience import NavCause, NavExperienceStatus, NavigationExperience, NavigationExperienceMemory, RingEvidence
from src.core.navigation_purpose import TargetPurpose
from src.core.state import AuthoritativeState, RegionState, ResourceNodeState
from src.core.strategic import GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus, SEARCH_TARGET_ID
from src.engine import search_cells as sc
from src.engine.known_places import PROBE_OK, missed_in_swept_cell, perceive_places, search_probe, uncovered_food_in_area
from tests.helpers.search_observer import OPEN, TOO_DARK, SearchTick, search_counts

S = perception_settings()
SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)
HOP_TICKS = 40   # a generous walk per hop at ~0.6 tiles/tick over the longest hop of these maps


def _map(seed):
    rng = random.Random(seed)
    w, h = rng.choice((30, 45, 60)), rng.choice((30, 45, 60))
    regions = {"a": RegionState(id="a", name="a", bounds=(0, 0, w, h), kind="WILDERNESS")}
    if seed % 2 == 0:   # a second region beside it, to be reached by the one widening ring (an unhomed body)
        regions["b"] = RegionState(id="b", name="b", bounds=(w + 1, 0, w + 1 + 20, h), kind="WILDERNESS")
    state = AuthoritativeState(tick=1000, seed=seed, world_time=1000, entities={}, regions=regions, town_center=(w // 2, h // 2))
    for _ in range(rng.randint(0, 40)):
        state.blocked_tiles.add((rng.randint(0, w), rng.randint(0, h)))
    return state, rng


def _body(pos, home=None, leash=0.0, kind="wolf"):
    nav = {"home_position": home, "leash_radius": leash} if home is not None else {}
    e = V2EntityBuilder(1).kind(kind).location(*pos).navigation(**nav).build()
    obj = ObjectiveState(id="o", kind=ObjectiveKind.REACH_LOCATION, target=SEARCH_TARGET_ID, target_position=pos, status=ObjectiveStatus.ACTIVE)
    p = ProjectState(id="proj_1", kind=GoalKind.HUNGER, status=ProjectStatus.ACTIVE, score=90.0, objectives=[obj], active_objective_id="o")
    return replace(e, biological=replace(e.biological, hunger=50.0), strategic=replace(e.strategic, projects={p.id: p}, current_project_id=p.id))


def _walk(state, body, homed=False):
    """Walk the body to each target the rule gives, marking as the phase does; returns (cells swept in order, ticks per mark, searched_out)."""
    swept_order, gaps, last_mark = [], [], 0
    for step in range(2000):
        state = replace(state, tick=state.tick + HOP_TICKS)
        found = sc.next_search_target(state, body, S)
        assert found is not None
        target, out = found
        if out:
            return swept_order, gaps, True
        cell = sc.cell_of(target, S.search_cell_tiles)
        assert cell not in swept_order or not sc.is_swept(body.cognition.memory.spatial, cell, state.tick, S.search_cell_forget_ticks)   # never back to a cell inside its forget window
        body = replace(body, navigation=replace(body.navigation, position=(float(target[0]), float(target[1]))))
        marks = sc.marks_for(state, body, body.cognition.memory.spatial, (), S, (), perceived_now=True)
        assert cell in marks, f"seed step {step}: walking to the target of {cell} did not mark it"
        spatial = sc.with_marks(body.cognition.memory.spatial, marks, state.tick, S)
        body = replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, spatial=spatial)))
        swept_order.append(cell)
        gaps.append(HOP_TICKS)
        assert HOP_TICKS < S.search_stuck_ticks   # STUCK (no new mark for search_stuck_ticks) cannot fire while every hop marks within one walk
    pytest.fail("the search never ended")


@pytest.mark.parametrize("seed", SEEDS)
def test_an_unhomed_body_sweeps_a_new_cell_every_step_and_ends_searched_out(seed):
    state, rng = _map(seed)
    body = _body((rng.randint(1, 20), rng.randint(1, 20)))
    order, gaps, out = _walk(state, body)
    assert out and len(order) == len(set(order)) and len(order) > 0   # a new cell every step, then searched out
    slow = sum(1 for g in gaps if g >= S.search_stall_ticks)
    assert slow == 0   # SLOW_SEARCH is information; the pure walk has none by construction (recorded for the observer's comparison)


@pytest.mark.parametrize("seed", SEEDS)
def test_a_homed_body_stays_inside_its_range_and_ends_searched_out(seed):
    state, rng = _map(seed)
    home = (rng.randint(8, 20), rng.randint(8, 20))
    body = _body(home, home=home, leash=15.0)
    order, gaps, out = _walk(state, body)
    assert out
    for cell in order:
        target = sc.cell_target(state, body, S, cell)
        assert target is None or abs(target[0] - home[0]) + abs(target[1] - home[1]) <= 15.0


def test_a_homed_body_in_famine_widens_by_one_ring_once_its_range_is_searched_out_and_a_fed_one_does_not():
    state = AuthoritativeState(tick=1000, seed=1, world_time=1000, entities={}, regions={"a": RegionState(id="a", name="a", bounds=(0, 0, 40, 40), kind="WILDERNESS"), "b": RegionState(id="b", name="b", bounds=(41, 0, 80, 40), kind="WILDERNESS")}, town_center=(20, 20))
    home = (10, 10)
    body = _body(home, home=home, leash=6.0)
    every = {(cx, cy): 999 for cx in range(-2, 12) for cy in range(-2, 12) if sc.cell_target(state, body, S, (cx, cy)) is not None}
    body = replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, spatial=SpatialMemory(swept_cells=every))))
    assert sc.next_search_target(state, body, S) == (None, True)   # fed: the range is searched out and it holds
    starving = replace(body, biological=replace(body.biological, hunger=57.0))
    target, out = sc.next_search_target(state, starving, S)
    assert not out and target is not None   # pressing hunger (57 = 0.6 x 95, the escalation onset): a ring cell
    peckish = replace(body, biological=replace(body.biological, hunger=56.0))
    assert sc.next_search_target(state, peckish, S) == (None, True)   # 56 holds


def test_an_unhomed_body_crossing_a_three_region_chain_keeps_searching_through_the_moving_window():
    regions = {k: RegionState(id=k, name=k, bounds=b, kind="WILDERNESS") for k, b in (("a", (0, 0, 30, 30)), ("b", (31, 0, 60, 30)), ("c", (61, 0, 90, 30)))}
    state = AuthoritativeState(tick=1000, seed=1, world_time=1000, entities={}, regions=regions, town_center=(15, 15))
    body = _body((15.0, 15.0))
    seen_regions = set()
    for _ in range(60):
        found = sc.next_search_target(state, body, S)
        assert found is not None
        target, out = found
        if out:
            break
        body = replace(body, navigation=replace(body.navigation, position=(float(target[0]), float(target[1]))))
        marks = sc.marks_for(state, body, body.cognition.memory.spatial, (), S, (), perceived_now=True)
        body = replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, spatial=sc.with_marks(body.cognition.memory.spatial, marks, state.tick, S))))
        seen_regions.add("a" if target[0] <= 30 else "b" if target[0] <= 60 else "c")
    assert seen_regions == {"a", "b", "c"}   # the area follows the region it stands in: the window moves, and the chain is crossed


def test_a_walled_in_pocket_is_marked_by_the_give_up_and_the_body_moves_on():
    state, _ = _map(1)
    body = _body((14.0, 14.0))   # 4 tiles off the centre (12, 12) of its first cell: outside the mark distance, so only the give-up marks it
    first = sc.next_search_target(state, body, S)[0]
    cell = sc.cell_of(first, S.search_cell_tiles)
    rec = NavigationExperience(experience_id="nx", anchor=(int(first[0]), int(first[1])), purpose=TargetPurpose("hunger", "walk"), cause=NavCause.OSCILLATION, ring_evidence=(RingEvidence.STATIC,), from_position=(14, 14),
                               target_tile=(int(first[0]), int(first[1])), need_services=frozenset(), project_id="proj_1", observed_tick=state.tick - 1, cycle=1, next_review_tick=None, status=NavExperienceStatus.ACTIVE,
                               reviewed_tick=None, review_reason=None, project_giveups=1)
    marks = sc.marks_for(state, body, body.cognition.memory.spatial, (rec,), S, (), perceived_now=True)
    assert marks[cell] == state.tick - 1   # marked from the record, though the body never arrived
    body = replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, spatial=sc.with_marks(body.cognition.memory.spatial, marks, state.tick, S))))
    again = sc.next_search_target(state, body, S)[0]
    assert sc.cell_of(again, S.search_cell_tiles) != cell   # the body heads for a different cell: the same project id continues, its target is the constant SEARCH_TARGET_ID


MEASURED_MAX_GAP_TICKS = 40   # the largest gap between two marks in the forage trace on 5dd3d8d33 (s2a_diag_v8: marks at t35..t650, largest gap 39 ticks); a window is counted in daylight SEARCH ticks, not wall ticks


def _food(pos, nid=1):
    return ResourceNodeState(id=nid, kind="berry_thicket", position=pos, yields_item="wild_berries", remaining_charges=4, max_charges=8, required_ticks=8)


def _hop(state, body):
    """One search hop as the phase does it: stand on the next target, perceive, mark. Returns (body, marked cells, searched_out)."""
    found = sc.next_search_target(state, body, S)
    assert found is not None
    target, out = found
    if out:
        return body, {}, True
    body = replace(body, navigation=replace(body.navigation, position=(float(target[0]), float(target[1]))))
    seen = {p.place_id: p for p in perceive_places(state, body, S).places}
    spatial = replace(body.cognition.memory.spatial, known_places={**body.cognition.memory.spatial.known_places, **seen})
    probe_body = replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, spatial=spatial)))
    marks = sc.marks_for(state, probe_body, spatial, (), S, (), perceived_now=search_probe(state, body, S) == PROBE_OK)
    spatial = sc.with_marks(spatial, marks, state.tick, S)
    return replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, spatial=spatial))), marks, False


@pytest.mark.parametrize("seed", SEEDS)
def test_far_food_is_found_or_the_area_is_searched_out_within_the_window_counted_in_daylight_search_ticks(seed):
    """The far-food liveness check (designer ruling ade33dda section 1, owner #1045 7539283229): food in the far corner of the area, outside the first cells. STUCK 0, UNEXPLAINED 0, UNCOVERED 0, and the food is known or the search ends
    SEARCHED_OUT within cells x the measured largest mark gap, counted in daylight SEARCH ticks."""
    state, rng = _map(seed)
    w, h = state.regions["a"].bounds[2], state.regions["a"].bounds[3]
    node = _food((float(w - 2), float(h - 2)))
    state = replace(state, resource_nodes={node.id: node})
    body = _body((float(rng.randint(1, 10)), float(rng.randint(1, 10))), kind="small_plant_eater")
    cells = len(set().union(*(c for c, _ in sc.area_tiers(state, body, S))))
    ticks, unexplained, out = [], [], False
    for _ in range(cells + 2):
        state = replace(state, tick=state.tick + MEASURED_MAX_GAP_TICKS)
        body, marks, out = _hop(state, body)
        if out:
            break
        ticks += [SearchTick(OPEN)] * (MEASURED_MAX_GAP_TICKS - 1) + [SearchTick(OPEN, marked=bool(marks))]
        unexplained += [m for cell in marks for m in missed_in_swept_cell(state, body, S, cell) if m[1] == "unexplained"]
        if "node:1" in body.cognition.memory.spatial.known_places:
            break
    counts = search_counts(ticks, stall=S.search_stall_ticks, stuck=S.search_stuck_ticks)
    assert "node:1" in body.cognition.memory.spatial.known_places or out
    assert counts.stuck == 0 and unexplained == [] and uncovered_food_in_area(state, body, S) == ()
    assert counts.open_ticks <= cells * MEASURED_MAX_GAP_TICKS


def test_a_search_that_crosses_one_night_holds_too_dark_then_resumes_with_stuck_zero_and_unexplained_zero():
    """The night-crossing check (night ruling): from dusk (world_time 1700) through one night to the morning after (3100). The plant eater has no night vision, so from tick 1800 to 2999 (1200 ticks) SEARCH is closed TOO_DARK and no mark is
    written; at dawn it resumes. STUCK 0 (closed ticks are skipped), UNEXPLAINED 0."""
    state, rng = _map(1)
    w, h = state.regions["a"].bounds[2], state.regions["a"].bounds[3]
    node = _food((float(w - 2), float(h - 2)))
    state = replace(state, resource_nodes={node.id: node})
    body = _body((float(rng.randint(1, 10)), float(rng.randint(1, 10))), kind="small_plant_eater")
    ticks, unexplained, open_n = [], [], 0
    for wt in range(1700, 3100):
        now = replace(state, world_time=wt, tick=state.tick + (wt - 1700))
        if search_probe(now, body, S) != PROBE_OK:
            ticks.append(SearchTick(TOO_DARK))
            continue
        open_n += 1
        if open_n % MEASURED_MAX_GAP_TICKS:
            ticks.append(SearchTick(OPEN))
            continue
        body, marks, out = _hop(now, body)
        assert not out
        ticks.append(SearchTick(OPEN, marked=bool(marks)))
        unexplained += [m for cell in marks for m in missed_in_swept_cell(now, body, S, cell) if m[1] == "unexplained"]
    counts = search_counts(ticks, stall=S.search_stall_ticks, stuck=S.search_stuck_ticks)
    assert counts.too_dark_ticks == 1200 and counts.stuck == 0 and unexplained == []   # only: TOO_DARK holds the whole night, STUCK 0, UNEXPLAINED 0 (no resume-position assert: the TownScorer leak, TCK-20261209-TOWN-RETURN-SCORES-BODIES-THAT-HAVE-NO-USE-FOR-A-TOWN)

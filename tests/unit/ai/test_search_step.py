"""The SEARCH step (M1 item 4 S2a, rpg-designer Q5; TCK-20261207-SUBJECTS-CHOOSE-FOOD-FROM-THEIR-KNOWN-PLACES): a subject that knows no way to meet its need, with every earlier step closed, walks a deterministic search leg:
homed and outside its range it heads home, else it sweeps one cardinal direction clamped into its range or region. No random number; a threat outranks it; with no region there is no step."""
from __future__ import annotations

from dataclasses import replace

import pytest

import src.core.registries  # noqa: F401
from src.ai.goals.base import NeedAccess, OpeningStepKind
from src.ai.goals.opening_steps import NO_SEARCHABLE_FOOD, SEEK_WORK_CLOSED, TOO_DARK, first_open_step, opening_steps
from src.ai.goals.scorers import EatScorer
from src.content.perception_settings import perception_settings
from src.core.builder import V2EntityBuilder
from src.core.cognition import KnownPlace, PlaceSign, RefusalPurpose
from src.core.state import AuthoritativeState, RegionState, ResourceNodeState
from src.engine.known_places import with_known_places
from src.engine.need_pull import HUNGER_LINE


@pytest.fixture(scope="module", autouse=True)
def _consumers():
    from src.content.repository import CatalogRepository
    from src.engine.behavior_consumers import configure_behavior_consumers, reset_behavior_consumers

    repo = CatalogRepository("data/content")
    repo.load_all()
    configure_behavior_consumers(repo)
    yield
    reset_behavior_consumers()


SIDE = perception_settings().search_cell_tiles


def _wolf(pos=(50.0, 50.0), home=None, leash=0.0, hunger=0.75 * HUNGER_LINE, eid=1):
    nav = {"home_position": home, "leash_radius": leash} if home is not None else {}
    e = V2EntityBuilder(eid).kind("wolf").location(*pos).navigation(**nav).build()
    return replace(e, biological=replace(e.biological, hunger=hunger))


def _state(*entities, tick=500, region=True, nodes=()):
    regions = {"r": RegionState(id="r", name="r", bounds=(0, 0, 100, 100), kind="WILDERNESS")} if region else {}
    return AuthoritativeState(tick=tick, seed=1, world_time=1000, entities={e.id: e for e in entities}, regions=regions, resource_nodes={n.id: n for n in nodes})


def _search(entity, state):
    return next(s for s in opening_steps(entity, state) if s.kind is OpeningStepKind.SEARCH)


def test_search_is_the_last_step_and_a_body_that_knows_no_way_walks_to_the_nearest_unswept_cell_inside_its_region():
    wolf = _wolf(pos=(52.0, 52.0))
    state = _state(wolf)
    assert opening_steps(wolf, state)[-1].kind is OpeningStepKind.SEARCH
    step = _search(wolf, state)
    assert step.available and step.target_pos == (52.0, 52.0)   # the body stands in cell (6, 6) (tiles 48..55); its centre tile is the nearest unswept target (ties by (cy, cx) put it first)


def test_the_target_is_a_pure_function_of_the_inputs_and_moves_on_once_the_cell_is_swept():
    wolf = _wolf(pos=(52.0, 52.0))
    a, again = _search(wolf, _state(wolf)), _search(wolf, _state(wolf))
    assert a.target_pos == again.target_pos
    swept = replace(wolf, cognition=replace(wolf.cognition, memory=replace(wolf.cognition.memory, spatial=replace(wolf.cognition.memory.spatial, swept_cells={(6, 6): 490}))))
    b = _search(swept, _state(swept))
    assert b.available and b.target_pos != a.target_pos
    expired = _search(swept, _state(swept, tick=490 + perception_settings().search_cell_forget_ticks))
    assert expired.target_pos == a.target_pos   # a mark older than the forget window is unswept again


def test_a_body_that_has_swept_its_whole_region_is_searched_out_with_the_typed_reason_and_no_way_found():
    from src.ai.goals.opening_steps import SEARCHED_OUT

    wolf = _wolf(pos=(52.0, 52.0))
    every = {(cx, cy): 490 for cx in range(0, 13) for cy in range(0, 13)}
    wolf = replace(wolf, cognition=replace(wolf.cognition, memory=replace(wolf.cognition.memory, spatial=replace(wolf.cognition.memory.spatial, swept_cells=every))))
    step = _search(wolf, _state(wolf))
    assert not step.available and step.reason == SEARCHED_OUT
    score = EatScorer().score(wolf, _state(wolf))
    assert score.need_access is NeedAccess.NO_WAY_FOUND and score.no_open_step and score.utility == pytest.approx(wolf.biological.hunger)


def test_outside_its_range_a_homed_body_heads_home():
    wolf = _wolf(pos=(80.0, 50.0), home=(50.0, 50.0), leash=8.0)
    step = _search(wolf, _state(wolf))
    assert step.available and step.target_pos == (50.0, 50.0)


def test_inside_its_range_the_target_is_a_tile_inside_the_range():
    wolf = _wolf(pos=(50.0, 50.0), home=(50.0, 50.0), leash=4.0)
    step = _search(wolf, _state(wolf))
    assert step.available and abs(step.target_pos[0] - 50.0) + abs(step.target_pos[1] - 50.0) <= 4.0 + 1e-9


def test_a_food_place_it_knows_wins_over_the_search_and_a_threat_outranks_the_pull(monkeypatch):
    import src.ai.goals.scorers as scorers
    berries = ResourceNodeState(id=10, kind="berry_thicket", position=(53.0, 50.0), yields_item="wild_berries", remaining_charges=4, max_charges=8, required_ticks=8)
    herb = V2EntityBuilder(2).kind("human").location(50.0, 50.0).build()   # a coin-keeping body that forages
    herb = replace(herb, biological=replace(herb.biological, hunger=0.75 * HUNGER_LINE))
    herb = with_known_places(herb, [KnownPlace("node:10", "berry_thicket", (53.0, 50.0), 500, PlaceSign(open=True, food_visible=True))], 8)
    state = _state(herb, nodes=[berries])
    assert first_open_step(herb, state).kind is OpeningStepKind.FORAGE   # an earlier step wins: the search ends when a food place is known
    wolf = _wolf()
    state_w = _state(wolf)
    monkeypatch.setattr(scorers, "acting_threat_to", lambda entity, state: True)
    score = EatScorer().score(wolf, state_w)
    assert score.opening_step is OpeningStepKind.SEARCH and score.utility == pytest.approx(wolf.biological.hunger)   # a present threat outranks it


def test_the_search_ticks_carry_no_known_way_and_a_body_with_no_region_has_no_step():
    wolf = _wolf()
    score = EatScorer().score(wolf, _state(wolf))
    assert score.opening_step is OpeningStepKind.SEARCH and score.need_access is NeedAccess.NO_KNOWN_WAY and not score.no_open_step
    nowhere = EatScorer().score(wolf, _state(wolf, region=False))
    assert nowhere.opening_step is None and nowhere.no_open_step and nowhere.need_access is NeedAccess.NO_WAY_WITHIN_REACH


# --- the SEARCH project can always be pre-empted (designer ruling, S2a): the same project is re-pointed, not dropped and recreated ---
def _search_project():
    from src.core.strategic import GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus, SEARCH_TARGET_ID

    obj = ObjectiveState(id="hunger_search", kind=ObjectiveKind.REACH_LOCATION, target=SEARCH_TARGET_ID, target_position=(50.0, 40.0), status=ObjectiveStatus.ACTIVE)
    return ProjectState(id="proj_search_1", kind=GoalKind.HUNGER, status=ProjectStatus.ACTIVE, score=90.0, objectives=[obj], active_objective_id=obj.id)


def _route(wolf, state, candidate):
    from src.ai.goals.live_record_route import route_live_record

    return route_live_record(wolf, candidate, lambda e, i: None, state)


def test_a_search_project_is_repointed_to_a_forage_step_that_opens_with_the_same_project_id():
    from src.ai.goals.base import GoalScore
    from src.core.strategic import GoalKind, ObjectiveStatus

    project = _search_project()
    wolf = _wolf()
    wolf = replace(wolf, strategic=replace(wolf.strategic, projects={project.id: project}, current_project_id=project.id))
    forage = GoalScore(kind=GoalKind.HUNGER, utility=80.0, target_id="node:10", target_pos=(53.0, 50.0), opening_step=OpeningStepKind.FORAGE, need_access=NeedAccess.NO_WAY_WITHIN_REACH)
    upd = _route(wolf, _state(wolf), forage).update
    assert upd is not None and [p.id for p in upd.projects_add_or_update] == [project.id]   # the SAME project, no new one
    moved = upd.projects_add_or_update[0]
    active = next(o for o in moved.objectives if o.id == moved.active_objective_id)
    assert active.target == "node:10" and active.status == ObjectiveStatus.ACTIVE and upd.current_objective_id_set == active.id
    assert next(o for o in moved.objectives if o.id != active.id).status == ObjectiveStatus.RESOLVED


def test_a_search_candidate_repoints_the_search_objective_same_ids():
    from src.ai.goals.base import GoalScore
    from src.core.strategic import GoalKind, SEARCH_TARGET_ID

    project = _search_project()
    wolf = _wolf()
    wolf = replace(wolf, strategic=replace(wolf.strategic, projects={project.id: project}, current_project_id=project.id))
    again = GoalScore(kind=GoalKind.HUNGER, utility=80.0, target_id=SEARCH_TARGET_ID, target_pos=(60.0, 50.0), opening_step=OpeningStepKind.SEARCH, need_access=NeedAccess.NO_KNOWN_WAY)
    upd = _route(wolf, _state(wolf), again).update
    # designer ruling a47ed5b3 Q1 (the forage trace): the same target id at a new position now re-points the objective's position; the project and objective stay the same, and nothing is dropped or recreated
    assert upd is not None and [p.id for p in upd.projects_add_or_update] == [project.id]
    moved = upd.projects_add_or_update[0]
    assert moved.active_objective_id == project.active_objective_id and moved.objectives[0].target == SEARCH_TARGET_ID and tuple(moved.objectives[0].target_position) == (60.0, 50.0)


# --- the joint ruling: SEARCH opens only when there is truly NO known way; RULE 0 walks to a known settlement place first ---
def test_search_does_not_open_while_the_body_carries_food():
    from src.core.state import ItemStack

    wolf = _wolf()
    wolf = replace(wolf, inventory=replace(wolf.inventory, items=[ItemStack("raw_meat", 1)]))
    assert not _search(wolf, _state(wolf)).available and "food" in _search(wolf, _state(wolf)).reason


def test_search_does_not_open_while_a_need_project_that_serves_the_need_is_current():
    from src.core.strategic import ObjectiveKind, ObjectiveState, ObjectiveStatus

    project = _search_project()
    work = ObjectiveState(id="hunger_10", kind=ObjectiveKind.REACH_LOCATION, target="10", target_position=(20.0, 10.0), status=ObjectiveStatus.ACTIVE)
    project = replace(project, objectives=[work], active_objective_id=work.id)
    wolf = _wolf()
    wolf = replace(wolf, strategic=replace(wolf.strategic, projects={project.id: project}, current_project_id=project.id))
    step = _search(wolf, _state(wolf))
    assert not step.available and "need project" in step.reason
    searching = replace(project, objectives=_search_project().objectives, active_objective_id=_search_project().active_objective_id)
    wolf = replace(wolf, strategic=replace(wolf.strategic, projects={searching.id: searching}))
    assert _search(wolf, _state(wolf)).available   # a project on the search leg itself does not close the search


def test_search_does_not_open_when_a_known_way_to_earn_is_blocked_only_by_a_present_threat(monkeypatch):
    from src.engine import work_shift
    from tests.unit.engine.test_earn_shift import _hall, _state as _earn_state, _worker

    from src.engine.known_places import _building_place
    worker = _worker(hunger=70.0, pos=(0.0, 0.0))   # a broke, hungry human standing on the town centre (so SEEK_WORK is closed) beside a hiring workplace it can reach
    hall = _hall()
    state = _earn_state(worker, hall)
    # 2026-12-10, rpg-planner decision (owner Q1(a) #1045 7580116693, S2b-i): the finders read the subject's KNOWN places, so the worker knows the hall it could reach, with S1's own record constructor (the S2a known-inn device). Nothing else changes.
    worker = with_known_places(worker, [_building_place(state, hall,int(state.tick), perception_settings())], 8)
    state = _earn_state(worker, hall)
    monkeypatch.setattr(work_shift, "held_work_is_threatened", lambda e, s: True)   # the shift is not takeable now: only the threat blocks it
    blocked = _search(worker, state)
    assert not blocked.available and "threat" in blocked.reason
    monkeypatch.setattr(work_shift, "held_work_is_threatened", lambda e, s: False)
    free = _search(worker, state)
    assert not free.available and "earlier step" in free.reason   # no threat: the earn step itself is open, so SEARCH is closed by order


def test_rule_zero_a_known_settlement_place_with_no_food_building_is_the_first_search_target():
    from src.core.cognition import KnownPlace, PlaceSign

    wolf = _coin_keeper((20.0, 20.0))   # broke: a sign with no service is a look for a body that keeps coin only (designer 2027-01-02)
    town = RegionState(id="town", name="town", bounds=(60, 60, 90, 90), kind="TOWN")
    wild = RegionState(id="wild", name="wild", bounds=(0, 0, 59, 59), kind="WILDERNESS")
    state = replace(_state(wolf), regions={"town": town, "wild": wild})
    near_wild = KnownPlace("building:1", "shrine", (25.0, 20.0), 400, PlaceSign(open=True))      # known, but in a wilderness: not a settlement place
    far_town = KnownPlace("building:2", "inn", (70.0, 70.0), 400, PlaceSign(open=False))        # a settlement place with no usable food
    nearer_town = KnownPlace("building:3", "smithy", (62.0, 61.0), 400, PlaceSign(open=True))   # the nearest settlement place
    wolf = with_known_places(wolf, [near_wild, far_town, nearer_town], 8)
    step = _search(wolf, state)
    assert step.available and step.target_pos == (20.0, 20.0)   # look near before far (designer 7ed44ebc, owner #1045 7540188284): the place is in tier 1 (the town is 1 tile off the wild), so the wild tier-0 cell under the body comes first
    assert EatScorer().score(wolf, state).need_access is NeedAccess.NO_KNOWN_WAY
    from src.engine import search_cells as sc
    swept = {cell: 500 for cell in sc.area_tiers(state, wolf, perception_settings())[0][0]}   # every tier-0 cell swept
    done = replace(wolf, cognition=replace(wolf.cognition, memory=replace(wolf.cognition.memory, spatial=replace(wolf.cognition.memory.spatial, swept_cells=swept))))
    after = _search(done, state)
    assert after.available and after.target_pos == (62.0, 61.0)   # tier 0 swept: rule 0's nearest settlement place, before the tier-1 sweep


# --- scorers.py:35 continuation (S2a): a held harvest project's "still worth it" reads the subject's own record, never the world's live node state ---
def _harvest_hold(open_flag, known=True):
    from src.core.strategic import GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus

    node = ResourceNodeState(id=10, kind="berry_thicket", position=(53.0, 50.0), yields_item="wild_berries", remaining_charges=0, max_charges=8, required_ticks=8)   # live truth: EMPTY
    obj = ObjectiveState(id="harvesting_10", kind=ObjectiveKind.REACH_LOCATION, target="10", target_position=(53.0, 50.0), status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="proj_h", kind="harvesting", status=ProjectStatus.ACTIVE, score=50.0, objectives=[obj], active_objective_id=obj.id)
    e = V2EntityBuilder(2).kind("human").location(50.0, 50.0).build()
    e = replace(e, strategic=replace(e.strategic, projects={project.id: project}, current_project_id=project.id))
    if known:
        e = with_known_places(e, [KnownPlace("node:10", "berry_thicket", (53.0, 50.0), 400, PlaceSign(open=open_flag, food_visible=open_flag))], 8)
    return e, _state(e, nodes=[node])


def test_a_held_harvest_continues_on_the_record_not_on_the_live_node():
    from src.ai.goals.scorers import HarvestScorer

    e, state = _harvest_hold(open_flag=True)
    score = HarvestScorer().score(e, state)
    assert score.target_id == "10" and score.utility == pytest.approx(50.0 / 3.0)   # last seen harvestable: it continues, though the live node is empty (the subject has not seen it empty)
    e, state = _harvest_hold(open_flag=False)
    assert HarvestScorer().score(e, state).target_id != "10"   # last seen not harvestable: the continuation ends
    e, state = _harvest_hold(open_flag=True, known=False)
    assert HarvestScorer().score(e, state).target_id != "10"   # a node it does not know ends the continuation


# --- the SEARCH objective follows the open step's target (designer ruling on the forage trace, S2a Q1): same project id, same objective id, typed re-point ---
def _hunger_candidate(wolf, state):
    return EatScorer().score(wolf, state)


def _with_search_project(wolf, target_pos):
    project = _search_project()
    obj = replace(project.objectives[0], target_position=target_pos)
    project = replace(project, objectives=[obj])
    return replace(wolf, strategic=replace(wolf.strategic, projects={project.id: project}, current_project_id=project.id)), project


def _swept(wolf, cells, tick=500):
    spatial = replace(wolf.cognition.memory.spatial, swept_cells={c: tick for c in cells})
    return replace(wolf, cognition=replace(wolf.cognition, memory=replace(wolf.cognition.memory, spatial=spatial)))


def test_after_a_mark_the_search_objective_takes_the_new_step_target_by_the_next_decision():
    from src.core.strategic import SEARCH_TARGET_ID, ObjectiveStatus
    from src.engine.search_cells import cell_of

    wolf = _wolf(pos=(52.0, 52.0))
    first = _search(wolf, _state(wolf)).target_pos
    wolf, project = _with_search_project(wolf, first)
    marked = _swept(wolf, [cell_of(first, SIDE)])
    state = _state(marked)
    second = _search(marked, state).target_pos
    assert second != first                                            # the step moved on once its cell was swept
    upd = _route(marked, state, _hunger_candidate(marked, state)).update
    assert upd is not None and [p.id for p in upd.projects_add_or_update] == [project.id]   # the SAME project
    moved = upd.projects_add_or_update[0]
    active = next(o for o in moved.objectives if o.id == moved.active_objective_id)
    assert active.id == project.active_objective_id and active.target == SEARCH_TARGET_ID and active.status == ObjectiveStatus.ACTIVE   # the same objective, the same status
    assert tuple(active.target_position) == tuple(second) and len(moved.objectives) == len(project.objectives)
    assert upd.current_project_id_set in (None, "") and upd.current_objective_id_set in (None, "")


def test_a_search_objective_already_at_the_step_target_is_left_alone():
    wolf = _wolf(pos=(52.0, 52.0))
    here = _search(wolf, _state(wolf)).target_pos
    wolf, _ = _with_search_project(wolf, here)
    upd = _route(wolf, _state(wolf), _hunger_candidate(wolf, _state(wolf))).update
    assert upd is not None and upd.projects_add_or_update == []


def test_the_objective_never_drifts_from_the_open_step_for_longer_than_one_decision():
    from src.engine.search_cells import cell_of

    wolf = _wolf(pos=(52.0, 52.0))
    wolf, project = _with_search_project(wolf, _search(wolf, _state(wolf)).target_pos)
    swept: list = []
    for _ in range(6):                                                # a property over a sequence of marks: after each decision the objective equals the step
        state = _state(wolf)
        step = _search(wolf, state)
        upd = _route(wolf, state, _hunger_candidate(wolf, state)).update
        active_pos = project.objectives[0].target_position
        if upd is not None and upd.projects_add_or_update:
            project = upd.projects_add_or_update[0]
            active_pos = project.objectives[0].target_position
            wolf = replace(wolf, strategic=replace(wolf.strategic, projects={project.id: project}))
        assert tuple(active_pos) == tuple(step.target_pos)
        swept.append(cell_of(step.target_pos, SIDE))
        wolf = _swept(wolf, swept)


# --- rule 0 keeps a homed body in its range (designer ruling on the forage trace, S2a Q2; D57) ---
def test_rule_zero_skips_a_known_settlement_place_outside_a_homed_bodys_range_and_an_unhomed_body_still_takes_it():
    from src.core.cognition import KnownPlace, PlaceSign

    town = RegionState(id="town", name="town", bounds=(60, 60, 90, 90), kind="TOWN")
    wild = RegionState(id="wild", name="wild", bounds=(0, 0, 59, 59), kind="WILDERNESS")
    outside = KnownPlace("building:3", "smithy", (62.0, 61.0), 400, PlaceSign(open=True))        # a settlement place, far outside a leash of 10 around (20, 20)
    homed = _coin_keeper((20.0, 20.0))   # broke: a building helps only a body that keeps coin (designer 2027-01-02)
    homed = replace(homed, navigation=replace(homed.navigation, home_position=(20.0, 20.0), leash_radius=10.0))
    homed = with_known_places(homed, [outside], 8)
    state = replace(_state(homed), regions={"town": town, "wild": wild})
    step = _search(homed, state)
    assert step.available and step.target_pos != (62.0, 61.0)                                     # not rule 0's place: the sweep inside the range
    from src.engine.rpg_depth import LeashService
    assert LeashService.way_in_range(homed, step.target_pos)
    free = with_known_places(_coin_keeper((20.0, 20.0)), [outside], 8)
    free_state = replace(_state(free), regions={"town": town, "wild": wild})
    assert _search(free, free_state).target_pos == (20.0, 20.0)   # no range-bound home: the place is in range, but it is in tier 1, so the wild tier-0 cell under the body comes first (look near before far)
    from src.engine import search_cells as sc
    swept = {cell: 500 for cell in sc.area_tiers(free_state, free, perception_settings())[0][0]}
    done = replace(free, cognition=replace(free.cognition, memory=replace(free.cognition.memory, spatial=replace(free.cognition.memory.spatial, swept_cells=swept))))
    assert _search(done, free_state).target_pos == (62.0, 61.0)   # tier 0 swept: the unhomed body takes the place


def _grazer(pos=(50.0, 50.0), kind="small_plant_eater", eid=1):
    e = V2EntityBuilder(eid).kind(kind).location(*pos).build()
    return replace(e, biological=replace(e.biological, hunger=0.75 * HUNGER_LINE))


@pytest.mark.parametrize(("kind", "looks"), [("wolf", False), ("small_plant_eater", False), ("human", True)])
def test_no_building_helps_a_body_that_keeps_no_coin_also_one_that_shows_no_service(kind, looks):
    """Designer rule 2027-01-02: a known town hall (a sign with no service) is a first look for a broke human; a body that keeps no coin takes a wild cell."""
    body = _grazer(pos=(36.0, 20.0), kind=kind)
    body = with_known_places(body, [KnownPlace("building:7", "town_hall", (60.0, 20.0), 500, PlaceSign())], 8)
    regions = {"a": RegionState(id="a", name="a", bounds=(0, 0, 40, 40), kind="WILDERNESS"), "t": RegionState(id="t", name="t", bounds=(41, 0, 80, 40), kind="TOWN")}
    swept = {(x, y): 490 for x in range(3) for y in range(3)}   # three and more nearer cells searched: a farther look is open
    body = replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, spatial=replace(body.cognition.memory.spatial, swept_cells=swept))))
    step = _search(body, replace(_state(body), regions=regions))
    assert step.available
    assert (step.target_pos == (60.0, 20.0)) is looks
    assert looks or step.target_pos[0] <= 40.0


def test_a_search_ends_when_its_last_cell_is_swept_and_is_open_again_when_a_mark_fades():
    """Designer ruling 2027-01-02: a search also ends on the SEARCH step's own SEARCHED_OUT; a search closed for another reason is left."""
    from src.ai.goals.live_record_route import hunger_way_closed
    from src.ai.goals.opening_steps import SEARCHED_OUT
    from src.core.strategic import ProjectEnd, ProjectStatus

    project = _search_project()
    wolf = _wolf(pos=(52.0, 52.0))
    wolf = replace(wolf, strategic=replace(wolf.strategic, projects={project.id: project}, current_project_id=project.id))
    assert hunger_way_closed(_state(wolf), wolf, project, 500) is None   # cells are left
    every = {(cx, cy): 490 for cx in range(13) for cy in range(13)}
    done = replace(wolf, cognition=replace(wolf.cognition, memory=replace(wolf.cognition.memory, spatial=replace(wolf.cognition.memory.spatial, swept_cells=every))))
    assert _search(done, _state(done)).reason == SEARCHED_OUT
    ended = hunger_way_closed(_state(done), done, project, 500)
    assert ended is not None and (ended.status, ended.ended_by) == (ProjectStatus.ABANDONED, ProjectEnd.PLACE_GONE)
    lodged = replace(done, navigation=replace(done.navigation, lodged_in=7))
    assert hunger_way_closed(_state(lodged), lodged, project, 500) is None
    later = _state(done, tick=490 + perception_settings().search_cell_forget_ticks)
    assert _search(done, later).available and hunger_way_closed(later, done, project, later.tick) is None


def test_search_closes_too_dark_at_night_for_a_body_without_night_vision_and_reopens_by_day():
    """Owner #1045 7539283229: searching needs sight. A plant eater (vision medium, no night vision) cannot see a node at the search distance at night: SEARCH is closed with the typed reason TOO_DARK, the goal says TOO_DARK and holds; the same body by day searches."""
    grazer = _grazer()
    night = replace(_state(grazer), world_time=0)
    step = _search(grazer, night)
    assert not step.available and step.reason == TOO_DARK
    score = EatScorer().score(grazer, night)
    assert score.need_access is NeedAccess.TOO_DARK and score.no_open_step and score.utility == pytest.approx(grazer.biological.hunger)
    day = _state(grazer)
    assert _search(grazer, day).available                                # the probe passes at dawn and the step reopens


def test_a_body_with_night_vision_keeps_searching_at_night():
    wolf = _wolf()
    assert _search(wolf, replace(_state(wolf), world_time=0)).available   # the wolf has night vision and smell: its probe passes at night


def test_a_body_with_no_searchable_food_class_has_search_closed_with_the_named_reason():
    """Owner #1045 7539420806: a body with no kind or no sense profile (no searchable class) holds with the typed reason NO_SEARCHABLE_FOOD."""
    stray = _grazer(kind="no_such_kind_in_content")
    step = _search(stray, _state(stray))
    assert not step.available and step.reason == NO_SEARCHABLE_FOOD
    assert EatScorer().score(stray, _state(stray)).need_access is NeedAccess.NO_SEARCHABLE_FOOD


def test_a_search_closed_for_darkness_ends_its_project_and_is_open_again_at_dawn():
    """Designer rule 2027-01-01 (replaces ruling 2026-12-09 (b), hold on the project): a plant eater searching at midnight cannot see to go on (SEARCH closed TOO_DARK), so the hunger project ends and holds nothing; at dawn, by the same test, SEARCH is open
    again with the cell target its position gives."""
    from src.ai.goals.live_record_route import hunger_way_closed
    from src.core.strategic import ProjectEnd
    from src.core.strategic import GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus, SEARCH_TARGET_ID
    from src.engine import search_cells as sc
    from tests.helpers.clock import DAWN_WORLD_TIME

    obj = ObjectiveState(id="hunger_search", kind=ObjectiveKind.REACH_LOCATION, target=SEARCH_TARGET_ID, target_position=(50.0, 40.0), status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="proj_1", kind=GoalKind.HUNGER, status=ProjectStatus.ACTIVE, score=90.0, objectives=[obj], active_objective_id=obj.id)
    grazer = _grazer()
    grazer = replace(grazer, strategic=replace(grazer.strategic, projects={project.id: project}, current_project_id=project.id))
    midnight = replace(_state(grazer), world_time=0)
    held = _search(grazer, midnight)
    assert not held.available and held.reason == TOO_DARK
    ended = hunger_way_closed(midnight, grazer, project, midnight.tick)
    assert ended is not None and (ended.status, ended.ended_by) == (ProjectStatus.ABANDONED, ProjectEnd.PLACE_GONE)
    dawn = replace(midnight, world_time=DAWN_WORLD_TIME)
    assert hunger_way_closed(dawn, grazer, project, dawn.tick) is None   # by day the search goes on
    reopened = _search(grazer, dawn)
    expected = sc.next_search_target(dawn, grazer, perception_settings())
    assert reopened.available and expected is not None and reopened.target_pos == expected[0]


def _two_region_state(*entities):
    """r_a (0..40, wilderness) and r_b (45..100, wilderness) 4 tiles apart (inside search_ring_gap_tiles): the town centre (50, 20) lies in r_b, so it is in tier 1 for a body in r_a and in tier 0 for a body in r_b."""
    regions = {"a": RegionState(id="a", name="a", bounds=(0, 0, 40, 40), kind="WILDERNESS"), "b": RegionState(id="b", name="b", bounds=(45, 0, 100, 40), kind="WILDERNESS")}
    return replace(AuthoritativeState(tick=500, seed=1, world_time=1000, entities={e.id: e for e in entities}, regions=regions), town_center=(50, 20))


def _coin_keeper(pos):
    e = V2EntityBuilder(2).kind("human").location(*pos).build()
    return replace(e, biological=replace(e.biological, hunger=0.75 * HUNGER_LINE))


def _seek_work(entity, state):
    return next(s for s in opening_steps(entity, state) if s.kind is OpeningStepKind.SEEK_WORK)


def test_look_near_before_far_a_coin_keeper_in_a_non_town_region_searches_its_own_tier_before_the_town_centre_in_tier_1():
    """Designer ruling 7ed44ebc (owner #1045 7540188284): a look target in tier k opens only once the cells of tiers < k are swept. The centre (50, 20) is in tier 1 for a body in r_a: tier 0's cells come first, and SEEK_WORK opens once they are swept."""
    from src.engine import search_cells as sc

    keeper = _coin_keeper((20.0, 20.0))
    state = _two_region_state(keeper)
    settings = perception_settings()
    tiers = sc.area_tiers(state, keeper, settings)
    assert tiers[0][1]((50.0, 20.0)) is False and tiers[1][1]((50.0, 20.0)) is True    # the centre is in tier 1
    work, search = _seek_work(keeper, state), _search(keeper, state)
    # 2026-12-10, rpg-planner decision (owner Q1(a) #1045 7580116693, S2b-i): SEEK_WORK is closed for good (a body that knows no hiring place runs SEARCH), so it never opens at the centre; the intent (tier 0's cells are searched first, tier 1 after) is kept on SEARCH.
    assert not work.available and work.reason == SEEK_WORK_CLOSED and work.target_pos is None
    assert search.available and sc.cell_of(search.target_pos, settings.search_cell_tiles) in tiers[0][0]   # a tier-0 cell first
    swept = {cell: 500 for cell in tiers[0][0]}
    done = replace(keeper, cognition=replace(keeper.cognition, memory=replace(keeper.cognition.memory, spatial=replace(keeper.cognition.memory.spatial, swept_cells=swept))))
    opened = _seek_work(done, state)
    assert not opened.available and opened.reason == SEEK_WORK_CLOSED                   # closed for good, swept or not
    onward = _search(done, state)
    assert onward.available and sc.cell_of(onward.target_pos, settings.search_cell_tiles) not in tiers[0][0]   # tier 0 is swept: SEARCH moves on to a later tier


def test_look_near_before_far_a_town_start_is_unchanged_the_centre_in_tier_0_opens_seek_work_at_once():
    keeper = _coin_keeper((70.0, 30.0))
    state = _two_region_state(keeper)
    step = _seek_work(keeper, state)
    # 2026-12-10, rpg-planner decision (owner Q1(a) #1045 7580116693, S2b-i): SEEK_WORK no longer walks to the true town centre; it is closed for good, whatever the tier.
    assert not step.available and step.reason == SEEK_WORK_CLOSED and step.target_pos is None


# --- TCK-20261211-THE-SEARCH-PROBE-CARCASS-FOOD-SIGN-AND-LODGER-MARKS-MATCH-WHAT-THE-BODY-CAN-SENSE (review items 5a, 5c): neither reproduced; these pin why ---

def test_every_coin_keeping_species_has_a_searchable_diet_class_so_the_mark_pass_and_the_step_probe_agree():
    """Review item 5a: the SEARCH step of an earn errand probes with CLASS_BUILDING extra, the mark pass without. The extra counts only for a body whose diet leaves nothing searchable, so the two agree while no coin keeper is such a body.
    A species that breaks this gets SEARCH opened and writes no proximity mark."""
    import yaml

    from src.engine.known_places import searchable_classes
    from src.engine.serves import keeps_coin

    ids = [r["id"] for r in yaml.safe_load(open("data/content/living/species.yaml")) if isinstance(r, dict) and "id" in r]
    bodies = {sid: V2EntityBuilder(1).kind(sid).location(10.0, 10.0).build() for sid in ids}
    keepers = [sid for sid, body in bodies.items() if keeps_coin(body)]
    assert keepers   # not vacuous
    assert [sid for sid in keepers if not searchable_classes(bodies[sid], perception_settings())] == []


@pytest.mark.parametrize("refused_tick, blocked", [(None, True), (499, False)])
def test_a_workplace_the_door_refused_is_not_a_known_way_that_only_a_threat_blocks(monkeypatch, refused_tick, blocked):
    """Review item 5c: a workplace that could not pay is refused at the door, and the refusal window already drops it from the blocker's known workplace. A threatened body with no other way may then search."""
    import src.ai.goals.opening_steps as steps_mod

    monkeypatch.setattr(steps_mod.work_shift, "held_work_is_threatened", lambda entity, state: True)
    monkeypatch.setattr(steps_mod.work_shift, "shift_survivable", lambda entity, state, pos: True)
    body = V2EntityBuilder(1).kind("human").location(5.0, 5.0).build()
    place = KnownPlace("building:7", "smithy", (8.0, 5.0), 1, PlaceSign(open=True, work_offered=True)).with_refusal(RefusalPurpose.TRADE_OR_WORK, refused_tick)
    body = with_known_places(body, [place], 8)
    assert (steps_mod._search_blocker(body, _state(body)) is not None) is blocked

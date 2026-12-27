"""A territorial body's own land (TCK-20261225-A-TERRITORIAL-BODY-HOLDS-ITS-OWN-LAND): the data, the answers of ``own_land``, the meal rule through the transfer resolution,
and the home fact through the navigation patch and the canonical form. Then the goal: its bid, its aim and the end of its walk. The real-kernel scenarios are in tests/mechanic_scenarios."""
from __future__ import annotations

import shutil
from dataclasses import replace
from pathlib import Path

import pytest
import yaml

from src.ai.goals.live_record_route import retarget_search_objective
from src.ai.goals.own_land_scorer import OwnLandScorer
from src.content.own_land_settings import OWN_LAND_SETTINGS_FILE, OwnLandSettingsError, own_land_settings
from src.content.repository import CatalogRepository
from src.core.arrival import own_land_walk_ended
from src.core.builder import V2EntityBuilder
from src.core.calendar import TICKS_PER_DAY
from src.core.movement_modes import MovementMode
from src.core.navigation_component import with_home_given
from src.core.navigation_purpose import objective_walk_purpose, purpose_of
from src.core.state import AuthoritativeState, ItemStack, RegionState
from src.core.strategic import OWN_LAND_TARGET_ID, GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectEnd, ProjectState, ProjectStatus, end_record
from src.core.updates import EntityUpdate, NavigationUpdate, StateUpdate
from src.domains.world_emergence.schema import WorldEventCategory
from src.engine import own_land
from src.engine.domain.core_actions import carried_meal
from src.engine.economy import ResourceTransactionSystem
from src.engine.patches import NavigationPatch
from src.strategy.destination_suppression import propose_target
from src.systems.strategic_systems.intelligence import _completed
from src.systems.world_systems.generator import EntityGenerator
from tests.unit.strategic.experience_fixture import refuse

REAL = Path("data/content")
FILE = "living/own_land.yaml"
HOME = (50.0, 50.0)
LATE = 3 * TICKS_PER_DAY  # the land has not fed a body whose home was given at the start


def _body(*, species="wolf", archetype="hungry_wolf", profile=None, home=HOME, at=HOME, fed_tick=None, food=None, body_id=1):
    properties = {}
    if archetype:
        properties["archetype_id"] = archetype
    if profile:
        properties["drive_profile_id"] = profile
    builder = (V2EntityBuilder(body_id).kind(species).location(*at).navigation(home_position=home)
               .identity(properties=properties))
    if food:
        builder = builder.inventory(items=[ItemStack(food, 2)])
    return with_home_given(builder.build(), fed_tick)


def _state(*bodies, tick=LATE, regions=()):
    return AuthoritativeState(tick=tick, seed=1, entities={b.id: b for b in bodies}, regions={r.id: r for r in regions})


def _eat(state, body):
    update = StateUpdate(entity_updates={body.id: EntityUpdate(entity_id=body.id, resource_transfers=carried_meal(body, state.tick))})
    return ResourceTransactionSystem.resolve_all(state, update)


def _home_events(update):
    return [e for e in update.world_events_add if e.category == WorldEventCategory.HOME_MOVED]


# --- the data ---

def test_the_values_are_the_designs():
    s = own_land_settings()
    assert dict(s.radius_tiles) == {"small": 8, "medium": 15, "large": 25}
    assert (s.rounds_points, s.point_period_ticks, s.leave_after_ticks) == (8, 300, 2 * TICKS_PER_DAY)
    assert (s.bid_base, s.bid_per_territory_drive) == (20.0, 15.0)


def test_a_catalog_without_the_record_is_refused():
    class Empty:
        own_land_settings = {}

    with pytest.raises(OwnLandSettingsError, match=OWN_LAND_SETTINGS_FILE):
        own_land_settings(Empty())


def _load(tmp_path, name, **values):
    root = tmp_path / name
    shutil.copytree(REAL, root, ignore=shutil.ignore_patterns("world_modules", "simulation_scenarios"))
    path = root / FILE
    records = yaml.safe_load(path.read_text())
    records[0].update(values)
    path.write_text(yaml.safe_dump(records))
    repo = CatalogRepository(str(root))
    return repo, repo.load_all()


def test_changing_a_value_changes_the_catalog_fingerprint(tmp_path):
    a, a_again, b = (_load(tmp_path, name, **values)[0] for name, values in (("a", {}), ("a_again", {}), ("b", {"leave_after_days": 3})))
    assert a.fingerprint == a_again.fingerprint
    assert a.fingerprint != b.fingerprint


def test_a_missing_size_row_is_refused_at_load(tmp_path):
    repo, report = _load(tmp_path, "short", radius_tiles={"small": 8, "medium": 15})
    assert "radius_tiles" in str(report.schema_errors)
    with pytest.raises(OwnLandSettingsError):
        own_land_settings(repo)


# --- who has a land, and where it is ---

@pytest.mark.parametrize("body, drive", [
    (_body(), 0.9),                                                                   # compiled: the archetype's profile
    (_body(archetype=None, profile="territorial_predator"), 0.9),                     # born: the profile, no archetype
    (_body(profile="cautious_commoner"), 0.0),                                        # its own profile is read before the archetype's
    (_body(species="goblin", archetype="goblin_raider"), 0.6),
    (_body(species="orc", archetype="orc_brute"), 0.6),
    (_body(species="orc", archetype="orc_warchief"), 0.6),                            # the leader's own profile
    (_body(species="human", archetype="frontier_guard"), 0.0),                        # the guard's profile the leader's was made from
    (_body(species="goblin", archetype=None, profile="disciplined_protector"), 0.0),  # a home, no territory drive
    (_body(archetype=None), 0.0),
])
def test_the_territory_drive_is_the_bodys_profile_else_its_archetypes(body, drive):
    assert own_land.territory_drive(body) == pytest.approx(drive)


def test_the_land_is_the_home_and_the_radius_of_the_size_word():
    assert own_land.land_of(_body()) == (HOME, 15)
    assert own_land.land_of(_body(species="spider", archetype="cave_spider")) == (HOME, 8)
    assert own_land.land_of(_body(home=None)) is None
    assert own_land.land_of(_body(species="orc", archetype="orc_warchief")) == (HOME, 15)
    assert own_land.land_of(_body(species="human", archetype="bandit_scout")) is None   # the drive without a size word is no land
    assert own_land.land_of(_body(archetype=None)) is None


def test_the_edge_of_the_land_is_on_it_and_one_tile_more_is_not():
    body = _body()
    assert own_land.is_on_own_land(body, (60.0, 55.0))
    assert not own_land.is_on_own_land(body, (60.0, 56.0))


def test_the_land_feeds_until_two_days_after_the_last_meal():
    assert own_land.land_feeds(_body(), 2 * TICKS_PER_DAY - 1)
    assert not own_land.land_feeds(_body(), 2 * TICKS_PER_DAY)
    assert own_land.land_feeds(_body(fed_tick=LATE), LATE + 2 * TICKS_PER_DAY - 1)


def test_the_rounds_are_eight_points_on_the_land_one_each_period():
    body = _body()
    points = [own_land.aim_point(body, k * 300) for k in range(8)]
    assert len(set(points)) == 8
    assert all(abs(x - HOME[0]) + abs(y - HOME[1]) == 10 for x, y in points)  # two thirds of 15
    assert own_land.aim_point(body, 299) == points[0]
    assert own_land.aim_point(body, 8 * 300) == points[0]
    assert own_land.aim_point(_body(body_id=2), 0) == points[1]  # the body's id shifts the start
    assert own_land.aim_point(_body(archetype=None), 0) is None


# --- the meal ---

def test_a_meal_on_the_land_renews_the_tick_and_keeps_the_home():
    body = _body(food="raw_meat")
    out = _eat(_state(body), body)
    assert out.entity_updates[1].navigation.home_fed_tick_set == LATE
    assert out.entity_updates[1].navigation.home_position_set is None
    assert not _home_events(out)


def test_a_meal_off_land_that_stopped_feeding_moves_the_home_and_says_so():
    body = _body(at=(90.0, 50.0), food="raw_meat")
    out = _eat(_state(body), body)
    nav = out.entity_updates[1].navigation
    assert (nav.home_position_set, nav.home_fed_tick_set) == ((90.0, 50.0), LATE)
    (event,) = _home_events(out)
    assert event.subject == "1"
    assert event.payload == {"old_x": 50.0, "old_y": 50.0, "new_x": 90.0, "new_y": 50.0, "reason": "land_not_feeding"}


def test_a_meal_off_land_that_still_feeds_moves_nothing():
    body = _body(at=(90.0, 50.0), food="raw_meat")
    out = _eat(_state(body, tick=TICKS_PER_DAY), body)
    assert out.entity_updates[1].navigation is None and not _home_events(out)


def test_a_meal_in_a_settlement_never_moves_a_home():
    town = RegionState(id="town", name="town", bounds=(80, 40, 100, 60), kind="TOWN")
    body = _body(at=(90.0, 50.0), food="raw_meat")
    out = _eat(_state(body, regions=(town,)), body)
    assert out.entity_updates[1].navigation is None and not _home_events(out)


def test_a_refused_meal_writes_nothing():
    fed = _body(at=(90.0, 50.0), food="raw_meat")
    meal = carried_meal(fed, LATE)
    empty = _body(at=(90.0, 50.0))  # the food is gone when the transfer is checked
    out = ResourceTransactionSystem.resolve_all(_state(empty), StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, resource_transfers=meal)}))
    assert [r.accepted for r in out.entity_updates[1].intent_results] == [False]
    assert out.entity_updates[1].navigation is None and not _home_events(out)


def test_a_body_without_a_land_eats_as_before():
    body = _body(species="goblin", archetype=None, profile="disciplined_protector", at=(90.0, 50.0), food="raw_meat")
    out = _eat(_state(body), body)
    assert out.entity_updates[1].navigation is None and not _home_events(out)


def test_two_meals_in_one_tick_move_the_home_once():
    body = _body(at=(90.0, 50.0), food="raw_meat")
    meals = carried_meal(body, LATE) * 2
    out = ResourceTransactionSystem.resolve_all(_state(body), StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, resource_transfers=meals)}))
    assert [r.accepted for r in out.entity_updates[1].intent_results] == [True, True]
    assert len(_home_events(out)) == 1


def test_a_home_given_after_the_start_counts_from_that_tick():
    assert with_home_given(_body(), 500).navigation.home_fed_tick == 500
    assert with_home_given(_body(), 0).navigation.home_fed_tick is None
    assert with_home_given(_body(home=None), 500).navigation.home_fed_tick is None
    goblin = EntityGenerator(seed=1).spawn_goblin((5.0, 5.0), _state(tick=900))
    assert goblin.navigation.home_fed_tick == 900


# --- the saved fact ---

def test_the_patch_writes_the_moved_home_and_the_tick():
    body = _body()
    changes: dict = {}
    NavigationPatch(entity_id=1, navigation=NavigationUpdate(home_position_set=(9.0, 9.0), home_fed_tick_set=7)).apply(body, changes)
    assert (changes["navigation"].home_position, changes["navigation"].home_fed_tick) == ((9.0, 9.0), 7)


def test_a_merge_keeps_the_home_writes_of_either_side():
    written = NavigationUpdate(home_position_set=(9.0, 9.0), home_fed_tick_set=7)
    for merged in (written.merge(NavigationUpdate(wait_count_delta=1)), NavigationUpdate(wait_count_delta=1).merge(written)):
        assert (merged.home_position_set, merged.home_fed_tick_set) == ((9.0, 9.0), 7)


def test_a_body_without_the_tick_keeps_its_canonical_form():
    assert "home_fed_tick" not in _body().navigation.to_canonical_dict()
    assert _body(fed_tick=5).navigation.to_canonical_dict()["home_fed_tick"] == 5


# --- the goal ---

def _score(body, *, tick=LATE):
    return OwnLandScorer().score(body, _state(body, tick=tick))


def test_the_walk_is_bid_off_the_point_and_not_at_it():
    body = _body()
    bid = _score(body)
    assert bid.utility == 20.0 + 15.0 * own_land.territory_drive(body)
    assert bid.target_pos == own_land.aim_point(body, LATE) and bid.target_id == OWN_LAND_TARGET_ID
    there = _body(at=own_land.aim_point(body, LATE))
    assert _score(there).utility == 0.0


def test_a_body_without_a_land_bids_nothing():
    assert _score(_body(home=None)).utility == 0.0


def _having_given_up(body, point):
    """``body`` remembering that a walk of its rounds to ``point`` failed."""
    return refuse(body, (int(point[0]), int(point[1])), purpose=objective_walk_purpose(GoalKind.OWN_LAND), until=LATE + 10_000)


def test_a_given_up_point_is_skipped_and_the_next_aim_is_taken():
    body = _body()
    first, second = own_land.aim_point(body, LATE), own_land.aim_point(body, LATE + 300)
    assert _score(_having_given_up(body, first)).target_pos == second


def test_a_moved_aim_follows_on_the_same_record():
    body = _body()
    objective = ObjectiveState(id="own_land_own_land", kind=ObjectiveKind.REACH_LOCATION, target=OWN_LAND_TARGET_ID,
                               target_position=own_land.aim_point(body, LATE), status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="proj_own_land_1", kind=GoalKind.OWN_LAND, status=ProjectStatus.ACTIVE, objectives=[objective],
                           active_objective_id=objective.id, lock_until_tick=7, created_tick=3, score=30.0)
    body = replace(body, strategic=replace(body.strategic, projects={project.id: project}, current_project_id=project.id, current_objective_id=objective.id))
    later = _score(body, tick=LATE + 300)
    update = retarget_search_objective(body, project, later)
    (moved,) = update.projects_add_or_update
    assert moved == replace(project, objectives=[replace(objective, target_position=later.target_pos)])
    assert update.current_project_id_set is None


def test_the_walk_ends_when_the_body_arrives_at_its_recorded_point():
    objective = ObjectiveState(id="own_land_own_land", kind=ObjectiveKind.REACH_LOCATION, target=OWN_LAND_TARGET_ID,
                               target_position=(56.0, 50.0), status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="proj_own_land_1", kind=GoalKind.OWN_LAND, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id=objective.id)
    assert own_land_walk_ended(_body(at=(55.0, 50.0)), project)
    assert not own_land_walk_ended(_body(at=(54.0, 50.0)), project)


def _walked(body, point, *, ended_tick):
    """The body holding the record of a rounds walk that arrived at ``point``."""
    objective = ObjectiveState(id="own_land_own_land", kind=ObjectiveKind.REACH_LOCATION, target=OWN_LAND_TARGET_ID, target_position=point, status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="proj_own_land_1", kind=GoalKind.OWN_LAND, objectives=[objective], active_objective_id=objective.id)
    record = end_record(project, ProjectStatus.COMPLETED, ProjectEnd.ARRIVED, ended_tick)
    return replace(body, strategic=replace(body.strategic, projects={record.id: record}))


def test_a_reached_point_is_done_for_the_period_and_the_next_one_is_bid():
    home = _body()
    point = own_land.aim_point(home, LATE)
    fed = _walked(home, point, ended_tick=LATE + 20)
    assert _score(fed, tick=LATE + 40).utility == 0.0                                        # walked off the point, same period
    assert _score(fed, tick=LATE + 300).target_pos == own_land.aim_point(fed, LATE + 300)    # the next period names the next point
    assert _score(_walked(home, point, ended_tick=LATE - 1), tick=LATE + 40).utility > 0.0   # an arrival of an earlier period


def test_a_body_off_its_land_is_not_called_back_before_the_next_period():
    off = _body(at=(HOME[0] + 40.0, HOME[1]))
    fed = _walked(off, own_land.aim_point(off, LATE), ended_tick=LATE + 20)
    assert _score(fed, tick=LATE + 40).utility == 0.0
    assert _score(fed, tick=LATE + 300).utility > 0.0


def test_a_substituted_point_reached_ends_the_period_and_does_not_reopen_the_given_up_one():
    home = _body()
    first, second = own_land.aim_point(home, LATE), own_land.aim_point(home, LATE + 300)
    assert _score(_having_given_up(_walked(home, second, ended_tick=LATE + 20), first), tick=LATE + 40).utility == 0.0


def test_an_arrival_does_not_give_up_or_block_the_point():
    home = _body()
    point = own_land.aim_point(home, LATE)
    fed = _walked(home, point, ended_tick=LATE + 20)
    assert propose_target(fed, point, LATE + 40, purpose_of(fed, None, MovementMode.WANDER)) is not None
    assert not fed.strategic.blockers


def test_only_an_own_land_arrival_is_written_as_arrived():
    walk = ProjectState(id="proj_own_land_1", kind=GoalKind.OWN_LAND)
    meal = ProjectState(id="proj_hunger_1", kind=GoalKind.HUNGER)
    assert (_completed(walk, LATE).ended_by, _completed(walk, LATE).ended_tick) == (ProjectEnd.ARRIVED, LATE)
    assert _completed(meal, LATE).ended_by is None and _completed(meal, LATE).status == ProjectStatus.COMPLETED

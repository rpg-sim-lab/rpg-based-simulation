"""TCK-20261027-CAPACITY-GATE-FIRST-RECORD-OF-KIND-IS-DEAD-SO-LIVE-SIBLING-NEVER-RESUMED.

The strategic winner lookup used to take the FIRST stored project of the kind in dict order, any status: a COMPLETED or ABANDONED first match blocked the resume of a live
sibling, skipped the capacity gate (a duplicate over the cap) and the capacity trim then evicted the entity's own suspended project. The record a goal continues, resumes
or supersedes is now the live one (the current project, else the newest live record), matched on its typed target (rpg-designer's ruling, 2026-10-28, rules 1-5):
a matching target continues (current) or resumes; a different target is superseded by a winning candidate, cap-neutral; no live record goes through the gate.
"""
from __future__ import annotations

import pickle
from dataclasses import fields, replace

import pytest

from src.ai.goals.base import GoalScore
from src.ai.goals.live_record_route import pursued_record, route_live_record
from src.core.quests import QuestState
from src.engine.service_prices import REST_PRICE_GOLD
from src.content.perception_settings import perception_settings
from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.state import AuthoritativeState, BuildingState
from src.core.strategic import (
    SEARCH_TARGET_ID, ErrandBrief, GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectEnd, ProjectState, ProjectStatus,
    is_live_project, live_projects, project_target_matches, same_kind_record, supersede_record,
)
from src.core.updates import EntityUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.cadence import SystemCadence
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.known_places import _building_place, with_known_places
from src.engine.tactical import _suspend_project_for_threat
from src.systems.strategic_systems import intelligence
from src.systems.strategic_systems.intelligence import StrategicIntelligenceSystem
from tests.helpers.clock import DAY_WORLD_TIME

FATIGUE = GoalKind.FATIGUE
INN = "7"          # the id of the only inn: the fatigue candidate's target_id in these states
ELSEWHERE = "99"
INN_BUILDING = BuildingState(id=7, kind="inn", position=(5.0, 5.0), functional=True)


def _project(pid, status, target=INN, entity=None, created=0, kind=FATIGUE, score=10.0, lock=0):
    objective = ObjectiveState(id=f"o_{pid}", kind=ObjectiveKind.REACH_LOCATION, target=target, target_entity_id=entity, status=ObjectiveStatus.ACTIVE)
    return ProjectState(id=pid, kind=kind, status=status, objectives=[objective], active_objective_id=objective.id, score=score, created_tick=created, lock_until_tick=lock,
                        suspended_since=500 if status == ProjectStatus.SUSPENDED else None)  # N10: a SUSPENDED record carries its clock (the state tick is 500), so the first-sight stamp has nothing to write


def _entity(projects, current=None, max_projects=3, sleep_debt=90.0):
    entity = V2EntityBuilder(1).kind("human").location(0.0, 0.0).cognition(max_active_projects=max_projects).build()
    entity = replace(entity, biological=replace(entity.biological, sleep_debt=sleep_debt), inventory=replace(entity.inventory, gold=REST_PRICE_GOLD))  # [TAG A FUND] holds the bed's price: the tests are about project lookup, not payment (decision 73) (a coin-keeping kind: D43, 2.224)
    strategic = replace(entity.strategic, projects={p.id: p for p in projects}, current_project_id=current,
                        current_objective_id=(projects[0].active_objective_id if current and projects else None))
    return with_known_places(replace(entity, strategic=strategic), [_building_place(AuthoritativeState(tick=500, seed=1, buildings={7: INN_BUILDING}), INN_BUILDING, 500,perception_settings())], 8)   # told of the inn


def _state(entity):
    return AuthoritativeState(tick=500, seed=1, world_time=DAY_WORLD_TIME, entities={entity.id: entity}, buildings={7: INN_BUILDING})  # daylight: a hunger search cannot go on in the dark


def _evaluate(entity):
    return StrategicIntelligenceSystem.evaluate_strategic_intent(_state(entity), entity, force=True)


def _apply(entity, update):
    """The projects after the update's add-or-update, in the order the update lists them (a later entry for an id wins)."""
    projects = dict(entity.strategic.projects)
    for p in update.projects_add_or_update or []:
        projects[p.id] = p
    return projects


# --- the lookup -----------------------------------------------------------------------------------------------------------

def test_the_current_project_of_the_kind_is_the_record():
    projects = {p.id: p for p in (_project("a", ProjectStatus.SUSPENDED, created=5), _project("b", ProjectStatus.ACTIVE, created=1))}
    assert same_kind_record(projects, FATIGUE, "b").id == "b"


def test_the_newest_live_record_wins_independent_of_dict_order():
    older, newer = _project("a", ProjectStatus.SUSPENDED, created=3), _project("b", ProjectStatus.SUSPENDED, created=9)
    assert same_kind_record({"a": older, "b": newer}, FATIGUE).id == "b"
    assert same_kind_record({"b": newer, "a": older}, FATIGUE).id == "b"


def test_a_tie_on_created_tick_goes_to_the_larger_id_and_an_active_record_beats_a_suspended_one():
    tie = {p.id: p for p in (_project("a", ProjectStatus.SUSPENDED, created=4), _project("b", ProjectStatus.SUSPENDED, created=4))}
    assert same_kind_record(tie, FATIGUE).id == "b"
    mixed = {p.id: p for p in (_project("a", ProjectStatus.ACTIVE, created=1), _project("b", ProjectStatus.SUSPENDED, created=9))}
    assert same_kind_record(mixed, FATIGUE).id == "a"


@pytest.mark.parametrize("dead", (ProjectStatus.COMPLETED, ProjectStatus.ABANDONED))
def test_a_dead_record_takes_no_part_in_the_lookup(dead):
    projects = {p.id: p for p in (_project("dead", dead, created=99), _project("live", ProjectStatus.SUSPENDED, created=1))}
    assert same_kind_record(projects, FATIGUE).id == "live"
    assert same_kind_record({"dead": projects["dead"]}, FATIGUE) is None


def _quest(pid, status=ProjectStatus.ACTIVE, created=0):
    base = _project(pid, status, created=created)
    return QuestState(**{f.name: getattr(base, f.name) for f in fields(ProjectState)})


@pytest.mark.parametrize("current", (None, "quest"))
def test_a_named_only_record_is_not_found_by_kind_current_or_not(current):
    quest, plain = _quest("quest", created=9), _project("plain", ProjectStatus.SUSPENDED, created=1)
    assert same_kind_record({"quest": quest, "plain": plain}, FATIGUE, current).id == "plain"
    assert same_kind_record({"quest": quest}, FATIGUE, current) is None


def test_a_named_score_takes_its_record_at_any_target():
    quest = _quest("quest", ProjectStatus.ACTIVE)
    entity = _entity([quest], current="quest")
    named = GoalScore(kind=FATIGUE, utility=50.0, target_id=ELSEWHERE, project_id="quest")
    route = route_live_record(entity, named, lambda *_: None, _state(entity))
    assert route.target_matches and route.existing.id == "quest"


@pytest.mark.parametrize("projects", ([], [_project("gone", ProjectStatus.COMPLETED)]))
def test_a_name_with_no_live_record_is_an_error(projects):
    entity = _entity(projects)
    with pytest.raises(ValueError, match="body 1: the fatigue goal names project gone"):
        pursued_record(entity, GoalScore(kind=FATIGUE, utility=50.0, target_id=INN, project_id="gone"))


def test_target_match_reads_the_entity_key_when_either_side_has_one_else_the_id_and_none_matches_none():
    assert project_target_matches(_project("p", ProjectStatus.ACTIVE, target="1", entity=14), "2", 14)
    assert not project_target_matches(_project("p", ProjectStatus.ACTIVE, target="1", entity=14), "1", 15)
    assert not project_target_matches(_project("p", ProjectStatus.ACTIVE, target="1", entity=None), "1", 15)
    assert project_target_matches(_project("p", ProjectStatus.ACTIVE, target="7"), 7, None)
    assert not project_target_matches(_project("p", ProjectStatus.ACTIVE, target="7"), "8", None)
    assert project_target_matches(_project("p", ProjectStatus.ACTIVE, target=None), None, None)


# --- the winner: continue / resume / supersede / gate --------------------------------------------------------------------

def test_a_dead_record_first_in_dict_order_no_longer_blocks_the_resume_of_the_live_sibling():
    """Acceptance 1: dead first, a SUSPENDED sibling later at the candidate's target -> it is resumed; no project is created; nothing is evicted."""
    dead = _project("dead", ProjectStatus.ABANDONED, created=1)
    live = _project("live", ProjectStatus.SUSPENDED, created=2)
    entity = _entity([dead, live])
    update = _evaluate(entity)
    assert [(p.id, p.status) for p in update.projects_add_or_update] == [("live", ProjectStatus.ACTIVE)]
    assert update.current_project_id_set == "live"
    assert len(_apply(entity, update)) == 2


def test_the_current_project_at_the_same_target_continues_with_no_update():
    current = _project("cur", ProjectStatus.ACTIVE, created=1)
    entity = _entity([current], current="cur")
    update = _evaluate(entity)
    assert not update.projects_add_or_update
    assert update.current_project_id_set is None


def test_no_live_record_goes_through_the_cap_gate_and_a_full_cap_below_the_onset_refuses():
    """Rule 4 (decision 2): dead records are no reason to pass; at a full cap only an escalated need is admitted."""
    full = [_project(f"l{i}", ProjectStatus.SUSPENDED, kind=f"other{i}") for i in range(3)]
    dead = _project("dead", ProjectStatus.COMPLETED)
    assert _evaluate(_entity(full + [dead], sleep_debt=50.0)).projects_add_or_update == []
    admitted = _evaluate(_entity(full + [dead], sleep_debt=90.0)).projects_add_or_update
    assert [getattr(p.kind, "value", p.kind) for p in admitted] == ["fatigue"]


def _winning_entity():
    """A live SUSPENDED fatigue record at another target, an unrelated current project that the fatigue candidate beats, and an older same-kind duplicate."""
    stale = _project("stale", ProjectStatus.SUSPENDED, target=ELSEWHERE, created=1)
    record = _project("record", ProjectStatus.SUSPENDED, target=ELSEWHERE, created=5)
    current = _project("cur", ProjectStatus.ACTIVE, target="x", kind="travel", score=0.5, created=2)
    return _entity([current, stale, record], current="cur")


def test_a_different_target_candidate_that_wins_the_switch_ends_exactly_one_record_and_creates_one():
    entity = _winning_entity()
    update = _evaluate(entity)
    ended = [p for p in update.projects_add_or_update if p.ended_by is not None]
    assert [(p.id, p.status, p.ended_by) for p in ended] == [("record", ProjectStatus.ABANDONED, ProjectEnd.SUPERSEDED_BY_TARGET)]
    created = [p for p in update.projects_add_or_update if p.id not in entity.strategic.projects]
    assert len(created) == 1 and getattr(created[0].kind, "value", created[0].kind) == "fatigue"
    assert update.current_project_id_set == created[0].id
    after = _apply(entity, update)
    # the older duplicate is left alone and the live count of the kind is unchanged (one ended, one created)
    assert after["stale"].status == ProjectStatus.SUSPENDED and after["stale"].ended_by is None
    live_fatigue = [p for p in live_projects(after).values() if p.kind == FATIGUE]
    assert len(live_fatigue) == 2 and "record" not in {p.id for p in live_fatigue}


def test_a_different_target_candidate_that_loses_the_switch_changes_nothing_and_creates_nothing():
    """The current project is locked and strong: the switch returns None, so no record is ended and no project is created (rule 5 as amended)."""
    stale = _project("stale", ProjectStatus.SUSPENDED, target=ELSEWHERE, created=1)
    current = _project("cur", ProjectStatus.ACTIVE, target="x", kind="travel", score=500.0, created=2, lock=10_000)
    # TCK-20261029-AN-ESCALATED-NEED-THAT-WINS-SCORING-LOSES-THE-PROJECT-SWITCH (STRAT-359, 2.228): escalated needs now take the switch (covered in test_escalated_need_takes_the_project_switch.py); this row tests a non-escalated loser.
    entity = _entity([current, stale], current="cur", sleep_debt=50.0)
    update = _evaluate(entity)
    assert not update.projects_add_or_update
    assert all(p.ended_by is None for p in _apply(entity, update).values())


def test_the_current_project_of_the_kind_at_another_target_is_kept_when_the_candidate_does_not_beat_its_live_score():
    """The live score of a current project of the candidate's own kind equals the candidate's, so the switch returns None: nothing is ended or created (rule 5 as amended)."""
    current = _project("cur", ProjectStatus.ACTIVE, target=ELSEWHERE, score=0.0, created=1)
    entity = _entity([current], current="cur")
    update = _evaluate(entity)
    assert not update.projects_add_or_update and update.current_project_id_set is None


# --- ended_by: typed, hash-neutral, one writer -------------------------------------------------------------------------------

def test_supersede_record_is_abandoned_with_the_typed_reason():
    ended = supersede_record(_project("r", ProjectStatus.SUSPENDED))
    assert (ended.status, ended.ended_by) == (ProjectStatus.ABANDONED, ProjectEnd.SUPERSEDED_BY_TARGET)
    assert not is_live_project(ended)


def test_ended_by_is_none_by_default_and_absent_from_the_canonical_dict_until_set():
    plain = _entity([_project("r", ProjectStatus.SUSPENDED)])
    assert plain.strategic.projects["r"].ended_by is None
    assert "ended_by" not in plain.to_canonical_dict()["strategic"]["projects"]["r"]
    ended = replace(plain, strategic=replace(plain.strategic, projects={"r": supersede_record(plain.strategic.projects["r"])}))
    assert ended.to_canonical_dict()["strategic"]["projects"]["r"]["ended_by"] == "SUPERSEDED_BY_TARGET"
    assert ended.to_canonical_dict()["strategic"]["projects"]["r"]["status"] != plain.to_canonical_dict()["strategic"]["projects"]["r"]["status"]


def test_a_state_with_no_superseded_project_hashes_exactly_as_it_did_before_the_field_existed():
    """Hash neutrality: the canonical form of a project with ended_by None is the pre-field form (status, kind, objectives, no extra key)."""
    entity = _entity([replace(_project("r", ProjectStatus.SUSPENDED), suspended_since=None)])  # N10: the pre-field form has no suspension clock (None is omitted from the canonical dict)
    assert set(entity.to_canonical_dict()["strategic"]["projects"]["r"]) == {"kind", "status", "active_objective_id", "objectives"}
    state = _state(entity)
    assert CanonicalStateHasher.get_hash(state) == CanonicalStateHasher.get_hash(_state(entity))


@pytest.mark.parametrize("ended_by", (None, ProjectEnd.SUPERSEDED_BY_TARGET))
def test_ended_by_round_trips_through_the_state_checkpoint_and_the_canonical_hash(ended_by):
    project = replace(_project("r", ProjectStatus.ABANDONED if ended_by else ProjectStatus.SUSPENDED), ended_by=ended_by)
    state = _state(_entity([project]))
    restored = pickle.loads(pickle.dumps(state, protocol=pickle.HIGHEST_PROTOCOL))   # ScenarioCheckpointer's blob format
    assert restored.entities[1].strategic.projects["r"].ended_by == ended_by
    assert CanonicalStateHasher.get_hash(restored) == CanonicalStateHasher.get_hash(state)
    if ended_by:
        assert CanonicalStateHasher.get_hash(state) != CanonicalStateHasher.get_hash(_state(_entity([replace(project, ended_by=None)])))


def test_a_project_built_without_the_field_loads_with_none():
    """A record or snapshot from before the field: the constructor default is None."""
    legacy = {k: v for k, v in _project("r", ProjectStatus.SUSPENDED).__dict__.items() if k != "ended_by"} if hasattr(_project("r", ProjectStatus.SUSPENDED), "__dict__") else None
    if legacy is None:  # slots dataclass
        import dataclasses
        legacy = {f.name: getattr(_project("r", ProjectStatus.SUSPENDED), f.name) for f in dataclasses.fields(ProjectState) if f.name != "ended_by"}
    assert ProjectState(**legacy).ended_by is None


def test_ended_by_is_set_only_with_abandoned_and_supersede_record_is_its_only_writer():
    """Invariant: ended_by set implies ABANDONED; nothing under src/ writes ended_by except supersede_record."""
    import pathlib
    import re
    assert supersede_record(_project("r", ProjectStatus.ACTIVE)).status == ProjectStatus.ABANDONED
    writers = []
    for path in pathlib.Path("src").rglob("*.py"):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            code = line.split("#", 1)[0]
            if re.search(r"\bended_by\s*=(?!=)", code) and "ended_by: Optional" not in code:
                writers.append(f"{path}:{number}")
    assert writers == [f"src/core/strategic.py:{writers[0].rsplit(':', 1)[1]}"] and len(writers) == 1, writers
    assert "supersede_record" in pathlib.Path(writers[0].rsplit(":", 1)[0]).read_text(encoding="utf-8")


def test_the_cognition_graph_shows_ended_by_beside_the_status_only_when_set():
    from src.systems.strategic_systems.cognition_export import CognitionGraphExporter
    live = _project("r", ProjectStatus.SUSPENDED)
    entity = _entity([live])
    node = next(n for n in CognitionGraphExporter.export(entity).nodes if n.id == "r")
    assert node.attributes["status"] == "SUSPENDED" and "ended_by" not in node.attributes
    ended = replace(entity, strategic=replace(entity.strategic, projects={"r": supersede_record(live)}))
    node = next(n for n in CognitionGraphExporter.export(ended).nodes if n.id == "r")
    assert node.attributes["status"] == "ABANDONED" and node.attributes["ended_by"] == "SUPERSEDED_BY_TARGET"


# --- a matching live record is never left beside a same-target duplicate (designer edges a and b) --------------------------
def test_an_active_record_that_lost_current_project_id_is_made_current_not_duplicated():
    """Several writers clear current_project_id without ending the project (e.g. building arrival), so an ACTIVE non-current record is a reachable state."""
    orphan = _project("orphan", ProjectStatus.ACTIVE, created=3)
    entity = _entity([orphan], current=None)
    update = _evaluate(entity)
    assert update.current_project_id_set == "orphan"
    assert update.current_objective_id_set == orphan.active_objective_id
    assert not update.projects_add_or_update


def test_a_resume_that_returns_none_ends_the_tick_with_no_project_created(monkeypatch):
    suspended = _project("sus", ProjectStatus.SUSPENDED, created=3)
    entity = _entity([suspended])
    monkeypatch.setattr(StrategicIntelligenceSystem, "resume_project", staticmethod(lambda entity, project_id: None))
    update = _evaluate(entity)
    assert not update.projects_add_or_update
    assert update.current_project_id_set is None


@pytest.mark.parametrize("status, current", [(ProjectStatus.ACTIVE, True), (ProjectStatus.ACTIVE, False), (ProjectStatus.SUSPENDED, False)])
def test_a_matching_live_record_never_coexists_with_a_new_project_of_the_same_kind_and_target(status, current):
    record = _project("rec", status, created=3)
    entity = _entity([record], current="rec" if current else None)
    created = [p for p in (_evaluate(entity).projects_add_or_update or []) if p.id != "rec"]
    assert created == []


def test_an_orphan_that_loses_the_margin_leaves_the_current_project_unchanged():
    """An ACTIVE matching record that is not current, beside another live current project, goes through the switch check: a loss changes nothing."""
    other = _project("other", ProjectStatus.ACTIVE, target="x", kind="travel", score=100000.0, created=1)
    orphan = _project("orphan", ProjectStatus.ACTIVE, created=3)
    # TCK-20261029-AN-ESCALATED-NEED-THAT-WINS-SCORING-LOSES-THE-PROJECT-SWITCH (STRAT-359, 2.228): escalated needs now take the switch (covered in test_escalated_need_takes_the_project_switch.py); this row tests a non-escalated loser.
    entity = _entity([other, orphan], current="other", sleep_debt=50.0)
    update = _evaluate(entity)
    assert update.current_project_id_set is None
    assert not update.projects_add_or_update


def test_an_orphan_that_wins_the_switch_becomes_current_with_nothing_created_and_the_live_count_unchanged():
    other = _project("other", ProjectStatus.ACTIVE, target="x", kind="travel", score=0.5, created=1)
    orphan = _project("orphan", ProjectStatus.ACTIVE, created=3)
    entity = _entity([other, orphan], current="other")
    update = _evaluate(entity)
    assert update.current_project_id_set == "orphan"
    assert update.current_objective_id_set == orphan.active_objective_id
    after = _apply(entity, update)
    assert set(after) == {"other", "orphan"}
    assert after["other"].status == ProjectStatus.SUSPENDED and after["orphan"].status == ProjectStatus.ACTIVE
    # A fresh commitment: stored at the goal's utility now and locked like a freshly switched-in project (t+10), not left at the orphan's old score and lock.
    assert after["orphan"].lock_until_tick == 510 and after["orphan"].score != orphan.score
    assert len([p for p in after.values() if p.status in (ProjectStatus.ACTIVE, ProjectStatus.SUSPENDED)]) == 2


def test_an_active_matching_record_is_made_current_when_the_current_project_is_dead_or_absent():
    done = _project("done", ProjectStatus.COMPLETED, target="x", kind="travel", created=1)
    orphan = _project("orphan", ProjectStatus.ACTIVE, created=3)
    update = _evaluate(_entity([done, orphan], current="done"))
    assert update.current_project_id_set == "orphan"


# --- a paused record beside a running goal contests it (divergence 2.322) --------------------------------------------------

def _paused(kind=GoalKind.SOCIAL, **kw):
    return _project("sus", ProjectStatus.SUSPENDED, kind=kind, created=1, **kw)


def _running(score=50.0, lock=0, kind="travel"):
    return _project("cur", ProjectStatus.ACTIVE, target="x", kind=kind, score=score, lock=lock, created=2)


def _score(monkeypatch, kind, utility, target=INN):
    """The scored competition replaced by one goal, so its worth is exact; the rest of the strategic pass is the real one."""
    goal = GoalScore(kind=kind, utility=utility, target_id=target, target_pos=(5.0, 5.0))
    monkeypatch.setattr(intelligence, "_rank_tier5_candidates", lambda *_: [goal])


@pytest.mark.parametrize("kind", [GoalKind.SOCIAL, GoalKind.FATIGUE])
@pytest.mark.parametrize("beside", [ProjectStatus.ACTIVE, ProjectStatus.COMPLETED, None])
def test_the_route_of_a_paused_record_is_a_candidate_beside_a_live_current_project_and_a_resume_otherwise(kind, beside):
    others = [] if beside is None else [_project("cur", beside, target="x", kind="travel", created=2)]
    entity = _entity([_paused(kind), *others], current="cur" if others else None)
    route = route_live_record(entity, GoalScore(kind=kind, utility=30.0, target_id=INN), StrategicIntelligenceSystem.resume_project, _state(entity))
    if beside == ProjectStatus.ACTIVE:
        assert route.update is None
        assert (route.orphan.id, route.orphan.status, route.orphan.suspended_since) == ("sus", ProjectStatus.ACTIVE, None)
    else:
        assert route.orphan is None
        assert route.update.current_project_id_set == "sus"


def test_a_resume_that_gives_no_record_beside_a_running_goal_makes_no_candidate_and_writes_nothing():
    entity = _entity([_running(), _paused()], current="cur")
    route = route_live_record(entity, GoalScore(kind=GoalKind.SOCIAL, utility=90.0, target_id=INN), lambda *_: None, _state(entity))
    assert route.orphan is None and route.update is not None
    assert not route.update.projects_add_or_update and route.update.current_project_id_set is None


@pytest.mark.parametrize("cap", [3, 2], ids=["a free place", "no free place"])
@pytest.mark.parametrize("utility, resumes", [(55.0, False), (65.0, True)], ids=["under the margin", "over the margin"])
def test_a_paused_goal_takes_the_place_of_the_running_one_only_over_the_margin(monkeypatch, utility, resumes, cap):
    """The margin is 9. A loss writes no record, so the paused one keeps its clock and target; a paused record has its place, so the capacity gate is not asked."""
    _score(monkeypatch, GoalKind.SOCIAL, utility)
    entity = _entity([_running(), _paused()], current="cur", max_projects=cap, sleep_debt=0.0)
    update = _evaluate(entity)
    if not resumes:
        assert not update.projects_add_or_update and update.current_project_id_set is None
        return
    assert update.current_project_id_set == "sus"
    after = _apply(entity, update)
    assert set(after) == {"cur", "sus"}
    assert (after["cur"].status, after["cur"].suspended_since) == (ProjectStatus.SUSPENDED, 500)
    assert (after["sus"].status, after["sus"].suspended_since, after["sus"].score) == (ProjectStatus.ACTIVE, None, utility)


@pytest.mark.parametrize("act", ["explore", "ask"])
@pytest.mark.parametrize("until, spent", [(500, True), (499, True), (501, False)], ids=["its last tick", "past its time", "inside its time"])
def test_a_paused_errand_past_its_time_ends_before_the_choice_and_one_inside_it_returns_over_the_margin(monkeypatch, act, until, spent):
    """The state tick is 500, and an errand is spent from ``until_tick`` on. The stand-in bids for the paused errand only while its record is live, as the held bid does."""
    brief = ErrandBrief(("inn",), (), until)
    paused = _paused(GoalKind.CURIOSITY)
    paused = replace(paused, objectives=[replace(paused.objectives[0], errand_act=act, errand_search=brief)])
    goal = GoalScore(kind=GoalKind.CURIOSITY, utility=65.0, target_id=INN, target_pos=(5.0, 5.0), errand_act=act, errand_search=brief)

    def ranked(*args):
        body = next(a for a in args if hasattr(a, "strategic"))
        return [goal] if is_live_project(body.strategic.projects["sus"]) else []

    monkeypatch.setattr(intelligence, "_rank_tier5_candidates", ranked)
    entity = _entity([_running(), paused], current="cur", sleep_debt=0.0)
    update = StrategicIntelligenceSystem.evaluate_strategic_intent_with_expiry(_state(entity), entity, force=True)
    after = _apply(entity, update)
    if spent:
        assert (after["sus"].status, after["sus"].ended_by, after["sus"].ended_tick) == (ProjectStatus.ABANDONED, ProjectEnd.TIME_SPENT, 500)
        assert after["cur"].status == ProjectStatus.ACTIVE and update.current_project_id_set is None
    else:
        assert update.current_project_id_set == "sus" and after["sus"].status == ProjectStatus.ACTIVE
        assert after["cur"].status == ProjectStatus.SUSPENDED


def _hurt(entity):
    """Below 80% health: the running project's lock still counts (a healthy body with no hostile near reads it as expired, STRAT-236)."""
    return replace(entity, combat=replace(entity.combat, hp=entity.combat.max_hp // 2))


@pytest.mark.parametrize("utility, lock, taken", [(26.0, 10_000, False), (40.0, 10_000, False), (40.0, 0, True)],
                         ids=["the join's own bid, locked", "over the margin, locked", "over the margin, unlocked"])
def test_a_paused_guild_join_does_not_displace_a_locked_guild_visit(monkeypatch, utility, lock, taken):
    """TCK-20261224-A-SUSPENDED-JOIN-IS-RESUMED-OVER-A-RUNNING-VISIT-WITHOUT-THE-SWITCH-CHECK."""
    _score(monkeypatch, GoalKind.GUILD_JOIN, utility)
    entity = _hurt(_entity([_running(score=25.0, lock=lock, kind=GoalKind.GUILD), _paused(GoalKind.GUILD_JOIN)], current="cur", sleep_debt=0.0))
    update = _evaluate(entity)
    assert (update.current_project_id_set == "sus") is taken
    assert bool(update.projects_add_or_update) is taken


@pytest.mark.parametrize("utility, lock, returns", [(70.0, 10_000, False), (90.0, 10_000, True), (55.0, 0, False), (70.0, 0, True)],
                         ids=["locked, under the urgency floor", "locked, over the floor", "unlocked, under the margin", "unlocked, over the margin"])
def test_a_paused_retreat_returns_by_the_lock_and_margin_of_any_goal(monkeypatch, utility, lock, returns):
    """A retreat is no standing need: past a lock it needs a worth over the running one's plus the margin AND over the urgency floor of 80; without a lock, over the margin of 9."""
    _score(monkeypatch, GoalKind.COMBAT_RETREAT, utility)
    entity = _hurt(_entity([_running(score=50.0, lock=lock), _paused(GoalKind.COMBAT_RETREAT)], current="cur", sleep_debt=0.0))
    update = _evaluate(entity)
    assert (update.current_project_id_set == "sus") is returns
    assert bool(update.projects_add_or_update) is returns


@pytest.mark.parametrize("threat, returns", [(False, True), (True, False)], ids=["no threat", "a present threat"])
def test_a_paused_hunger_past_its_onset_returns_past_the_lock_unless_a_threat_is_present(monkeypatch, threat, returns):
    _score(monkeypatch, GoalKind.HUNGER, 70.0)
    entity = _entity([_running(score=90.0, lock=10_000), _paused(GoalKind.HUNGER)], current="cur", sleep_debt=0.0)
    entity = _hurt(replace(entity, identity=replace(entity.identity, faction=Faction.HERO_GUILD), biological=replace(entity.biological, hunger=90.0)))
    state = _state(entity)
    if threat:
        hostile = V2EntityBuilder(2).kind("goblin").location(0.0, 1.0).build()
        hostile = replace(hostile, identity=replace(hostile.identity, faction=Faction.MONSTER_HORDE))
        state = replace(state, entities={**state.entities, hostile.id: hostile})
    update = StrategicIntelligenceSystem.evaluate_strategic_intent(state, entity, force=True)
    assert (update.current_project_id_set == "sus") is returns


# --- a goal that loses the switch check does not leave the running one without its next step -------------------------------

def _searching(entity_projects=()):
    """A hungry body whose current project is a search walking to (5, 5), with any other records beside it."""
    search = _running(score=55.0, kind=GoalKind.HUNGER)
    objective = replace(search.objectives[0], target=SEARCH_TARGET_ID, target_position=(5.0, 5.0))
    body = _entity([replace(search, objectives=[objective]), *entity_projects], current="cur", sleep_debt=0.0)
    return replace(body, biological=replace(body.biological, hunger=40.0))  # hungry, below the onset: under 20 the need reads as met


def _bids(monkeypatch, rival, own_target, own_place, own_utility=55.0):
    """The rival bids best and stays under the margin; the current goal bids second."""
    goals = [GoalScore(kind=GoalKind.SOCIAL, utility=rival, target_id=INN, target_pos=(1.0, 1.0)),
             GoalScore(kind=GoalKind.HUNGER, utility=own_utility, target_id=own_target, target_pos=own_place)]
    monkeypatch.setattr(intelligence, "_rank_tier5_candidates", lambda *_: goals)


@pytest.mark.parametrize("others", [(), (_paused(),)], ids=["a fresh rival", "a paused rival"])
def test_a_search_goes_from_cell_to_cell_while_a_rival_bids_best_and_loses(monkeypatch, others):
    entity = _searching(others)
    for cell in ((9.0, 9.0), (13.0, 9.0)):
        _bids(monkeypatch, 60.0, SEARCH_TARGET_ID, cell)
        update = _evaluate(entity)
        assert update.current_project_id_set is None
        assert [p.id for p in update.projects_add_or_update] == ["cur"]
        assert [o.target_position for o in update.projects_add_or_update[0].objectives] == [cell]
        projects = _apply(entity, update)
        assert set(projects) == {p.id for p in entity.strategic.projects.values()}
        entity = replace(entity, strategic=replace(entity.strategic, projects=projects))


@pytest.mark.parametrize("target, utility", [(ELSEWHERE, 55.0), (SEARCH_TARGET_ID, 15.0)], ids=["another target", "a bid under the floor"])
def test_the_running_record_stays_as_it_is_when_its_goal_gives_no_next_step(monkeypatch, target, utility):
    entity = _searching()
    record = _running(score=55.0, lock=10_000, kind=GoalKind.HUNGER)  # walking to "x", not a search; locked, so the rival loses whatever the running goal bids
    entity = _hurt(replace(entity, strategic=replace(entity.strategic, projects={"cur": record})))
    _bids(monkeypatch, 60.0, target, (9.0, 9.0), utility)
    update = _evaluate(entity)
    assert not update.projects_add_or_update and update.current_project_id_set is None and update.current_objective_id_set is None


# --- a goal suspended earlier in this tick stays suspended -----------------------------------------------------------------

NEW_CELL = (9.0, 9.0)


def _fused(entity, suspended):
    """One fused strategic pass, applied, over what the earlier half of the tick staged: the threat suspension of a won flight or strike, or nothing."""
    update = StateUpdate()
    if suspended:
        staged = _suspend_project_for_threat(entity, [V2EntityBuilder(2).kind("goblin").build()], 500)
        update = StateUpdate(entity_updates={entity.id: EntityUpdate(entity_id=entity.id, strategic=staged)})
    state = _state(entity)
    after = StrategicIntelligenceSystem.fused_strategic_pass(state, update, SystemCadence(strategic_intelligence=1))
    return ApplyPath.apply_partial(state, after).entities[entity.id].strategic


def _rival_bids_best(monkeypatch):
    _bids(monkeypatch, 60.0, SEARCH_TARGET_ID, NEW_CELL)


def _own_goal_wins(monkeypatch):
    goals = [GoalScore(kind=GoalKind.HUNGER, utility=55.0, target_id=SEARCH_TARGET_ID, target_pos=NEW_CELL)]
    monkeypatch.setattr(intelligence, "_rank_tier5_candidates", lambda *_: goals)


@pytest.mark.parametrize("bids", [_rival_bids_best, _own_goal_wins], ids=["a rival bids best and loses", "its own goal wins"])
def test_a_search_suspended_this_tick_is_not_written_active_again_by_the_goal_pass(monkeypatch, bids):
    bids(monkeypatch)
    after = _fused(_searching(), suspended=True)
    assert (after.projects["cur"].status, after.projects["cur"].suspended_since) == (ProjectStatus.SUSPENDED, 500)
    assert (after.current_project_id, after.current_objective_id) in (("", ""), (None, None))


@pytest.mark.parametrize("bids", [_rival_bids_best, _own_goal_wins], ids=["a rival bids best and loses", "its own goal wins"])
def test_with_nothing_suspended_the_search_goes_on_to_the_new_cell(monkeypatch, bids):
    bids(monkeypatch)
    after = _fused(_searching(), suspended=False)
    assert (after.current_project_id, after.projects["cur"].status) == ("cur", ProjectStatus.ACTIVE)
    assert [o.target_position for o in after.projects["cur"].objectives] == [NEW_CELL]


def test_a_goal_chosen_after_the_suspension_is_current_and_the_old_record_stays_suspended(monkeypatch):
    _bids(monkeypatch, 90.0, SEARCH_TARGET_ID, NEW_CELL)
    after = _fused(_searching(), suspended=True)
    assert after.current_project_id not in (None, "", "cur")
    assert after.projects[after.current_project_id].kind == GoalKind.SOCIAL
    assert after.current_objective_id == after.projects[after.current_project_id].active_objective_id
    assert (after.projects["cur"].status, after.projects["cur"].suspended_since) == (ProjectStatus.SUSPENDED, 500)


@pytest.mark.parametrize("name", ["HARVESTING", "SOCIAL"])
def test_a_goal_kind_never_matches_a_live_project_kind_record_of_the_same_string(name):
    """GoalKind and ProjectKind are str enums that compare equal on HARVESTING and SOCIAL. Kind identity is class-strict: the lookup finds no record, the ProjectKind
    record is untouched, and (this class being strict, there is no orphan on the 2.9 scale to protect) the candidate goes through the gate as a kind with no live record."""
    from src.core.strategic import ProjectKind, same_kind, same_kind_record
    project_kind, goal_kind = getattr(ProjectKind, name), getattr(GoalKind, name)
    assert project_kind == goal_kind
    record = _project("route", ProjectStatus.SUSPENDED, kind=project_kind, created=3, score=1.7)
    assert not same_kind(record, goal_kind)
    assert same_kind(record, project_kind)
    assert same_kind_record({"route": record}, goal_kind) is None
    assert same_kind_record({"route": record}, project_kind) is record


def test_a_goal_kind_record_still_matches_a_goal_kind_and_a_raw_string_kind_stays_on_the_goal_side():
    from src.core.strategic import same_kind
    assert same_kind(_project("a", ProjectStatus.ACTIVE, kind=GoalKind.HARVESTING), GoalKind.HARVESTING)
    assert same_kind(_project("b", ProjectStatus.ACTIVE, kind="travel"), "travel")


@pytest.mark.parametrize("name", ["HARVESTING", "SOCIAL"])
def test_a_projects_kind_keeps_its_enum_class_through_every_path_that_rebuilds_it(name):
    """The class-strict kind match only works if the class survives: the checkpoint blob (pickle), dataclasses.replace, the canonical dict (hash input) and the
    StrategicPatch apply path (merge_dict) all keep a GoalKind-created and a ProjectKind-created project as they were. There is no dict-to-project loader in src/."""
    from src.core.strategic import ProjectKind
    from src.core.updates import StrategicUpdate
    from src.engine.patches import StrategicPatch
    goal_project = _project("g", ProjectStatus.ACTIVE, kind=getattr(GoalKind, name), created=1)
    route_project = _project("p", ProjectStatus.SUSPENDED, kind=getattr(ProjectKind, name), created=2)
    entity = _entity([goal_project, route_project])
    state = _state(entity)

    def classes(projects):
        return {pid: type(p.kind) for pid, p in projects.items()}
    expected = {"g": GoalKind, "p": ProjectKind}
    assert classes(entity.strategic.projects) == expected
    restored = pickle.loads(pickle.dumps(state, protocol=pickle.HIGHEST_PROTOCOL))
    assert classes(restored.entities[1].strategic.projects) == expected
    assert classes({pid: replace(p, score=9.0) for pid, p in entity.strategic.projects.items()}) == expected
    canonical = entity.to_canonical_dict()["strategic"]["projects"]
    assert {pid: type(v["kind"]) for pid, v in canonical.items()} == expected
    changes = {}
    StrategicPatch(entity_id=1, strategic=StrategicUpdate(projects_add_or_update=[replace(goal_project, score=3.0), replace(route_project, score=4.0)])).apply(entity, changes)
    assert classes(changes["strategic"].projects) == expected

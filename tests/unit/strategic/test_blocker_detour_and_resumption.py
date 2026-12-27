
from dataclasses import replace
from src.core.state import AuthoritativeState
from src.core.updates import StateUpdate, EntityUpdate
from src.core.quests import QuestState
from src.core.strategic import GoalKind, ProjectState, ProjectStatus, ObjectiveState, ObjectiveStatus, LeadState, LeadCertainty, BlockerState, StrategicComponent
from src.systems.strategic import StrategicIntelligenceSystem
from src.systems.strategic_systems.detour import interrupted_by_a_done_detour
from src.core.builder import V2EntityBuilder
from src.core.enums import ReasonCode
from src.core.state import IntentResult

def create_mock_entity(id, pos=(0,0), project=None):
    builder = (V2EntityBuilder(id)
               .kind("ACTOR")
               .location(*pos)
               .combat(hp=100, atk=10)
               .lifecycle(active=True))
    
    if project:
        builder = builder.strategic(
            projects={project.id: project},
            current_project_id=project.id
        )
    
    return builder.build()

def test_a_material_blocker_with_a_lead_takes_a_detour():
    obj = ObjectiveState(id="obj1", kind="reach_location", target="10", status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="proj1", kind="harvesting", status=ProjectStatus.ACTIVE, objectives=[obj], active_objective_id="obj1")
    entity = create_mock_entity(1, pos=(10,10), project=project)
    blocker = BlockerState(id="blocker_mat_iron_ore", kind="material", subject="iron_ore", severity=1.0)
    lead = LeadState(id="lead1", kind="location", subject="iron_ore", detail="5.0,5.0", certainty=LeadCertainty.PRECISE)
    entity = replace(entity, strategic=replace(entity.strategic, leads={"lead1": lead}, blockers={blocker.id: blocker}))

    state = AuthoritativeState(entities={1: entity}, tick=1, seed=1)

    from src.engine.pipeline import AuthoritativeApplyPipeline
    raw_update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1)}, force_full_scan=True)
    ent_up = AuthoritativeApplyPipeline.refine(state, raw_update).entity_updates[1]

    assert ent_up.strategic.current_project_id_set.startswith("proj_detour_")
    assert ent_up.strategic.current_objective_id_set.startswith("detour_blocker_mat_iron_ore")


def test_a_harvest_step_that_did_not_fail_files_no_blocker():
    obj = ObjectiveState(id="obj1", kind="reach_location", target="10", status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="proj1", kind="harvesting", status=ProjectStatus.ACTIVE, objectives=[obj], active_objective_id="obj1")
    entity = create_mock_entity(1, pos=(10,10), project=project)
    inferred = StrategicIntelligenceSystem.infer_blockers(entity, "ENTITY_ACT", {"action": "INTERACT", "target_id": 10}, current_project=project)
    assert inferred.blockers_add_or_update == []

def test_detour_completion_and_resumption():
    # 1. Setup: Suspended parent + Active detour
    parent = ProjectState(id="parent", kind="harvesting", status=ProjectStatus.SUSPENDED, suspended_since=50)
    detour_obj = ObjectiveState(id="d_obj", kind="reach_location", target="(5, 5)", status=ObjectiveStatus.ACTIVE)
    detour = ProjectState(id="detour", kind="detour", status=ProjectStatus.ACTIVE, objectives=[detour_obj], active_objective_id="d_obj", created_tick=50)
    
    entity = create_mock_entity(1, pos=(0,0))
    entity = replace(entity, strategic=replace(entity.strategic, 
                                               projects={"parent": parent, "detour": detour},
                                               current_project_id="detour",
                                               current_objective_id="d_obj"))
    
    # 2. Mark detour as COMPLETED (simulating success)
    detour_completed = replace(detour, status=ProjectStatus.COMPLETED)
    entity = replace(entity, strategic=replace(entity.strategic, projects={"parent": parent, "detour": detour_completed}))
    
    state = AuthoritativeState(entities={1: entity}, tick=100, seed=1)
    
    # 3. Execute Pipeline
    from src.engine.pipeline import AuthoritativeApplyPipeline
    raw_update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1)}, force_full_scan=True)
    refined = AuthoritativeApplyPipeline.refine(state, raw_update)
    ent_up = refined.entity_updates[1]
    
    assert ent_up.strategic.current_project_id_set == "parent"
    assert any(p.id == "parent" and p.status == ProjectStatus.ACTIVE for p in ent_up.strategic.projects_add_or_update)

def _held(pid, kind, status, *, since=None, created=0):
    return ProjectState(id=pid, kind=kind, status=status, suspended_since=since, created_tick=created)


def _returned_to(*projects, current=None):
    strategic = StrategicComponent(projects={p.id: p for p in projects}, current_project_id=current)
    pair = interrupted_by_a_done_detour(strategic)
    return None if pair is None else (pair[0].id, pair[1].id)


def test_a_detour_inside_a_detour_returns_to_the_one_it_interrupted():
    projects = (_held("parent", "harvesting", ProjectStatus.SUSPENDED, since=50),
                _held("a", "detour", ProjectStatus.SUSPENDED, since=60, created=50),
                _held("b", "detour", ProjectStatus.COMPLETED, created=60))
    assert _returned_to(*projects, current="b") == ("b", "a")
    assert _returned_to(*projects) == ("b", "a")


def test_a_detour_with_no_project_suspended_on_its_tick_resumes_nothing():
    projects = (_held("parent", "harvesting", ProjectStatus.SUSPENDED, since=90),
                _held("old", "detour", ProjectStatus.COMPLETED, created=20))
    assert _returned_to(*projects) is None
    assert _returned_to(*projects, current="old") is None


def test_a_current_project_that_is_no_done_detour_resumes_nothing():
    projects = (_held("parent", "harvesting", ProjectStatus.SUSPENDED, since=20),
                _held("old", "detour", ProjectStatus.COMPLETED, created=20),
                _held("now", "social", ProjectStatus.ACTIVE))
    assert _returned_to(*projects, current="now") is None


def test_of_two_finished_detours_the_newest_one_returns_to_what_it_interrupted():
    projects = (_held("first", "harvesting", ProjectStatus.SUSPENDED, since=20),
                _held("second", "social", ProjectStatus.SUSPENDED, since=60),
                _held("older", "detour", ProjectStatus.COMPLETED, created=20),
                _held("newer", "detour", ProjectStatus.COMPLETED, created=60))
    assert _returned_to(*projects) == ("newer", "second")


def test_an_interrupted_quest_is_resumed_when_its_detour_is_done():
    quest = QuestState(id="q", kind=GoalKind.QUEST, status=ProjectStatus.SUSPENDED, suspended_since=50)
    detour = _held("d", "detour", ProjectStatus.COMPLETED, created=50)
    assert _returned_to(quest, detour, current="d") == ("d", "q")


def test_access_blocker_resolution():
    # 1. Setup: Project blocked by ACCESS
    blocker = BlockerState(id="b_acc", kind="access", subject="(10, 10)", severity=0.8)
    parent = ProjectState(id="parent", kind="harvesting", status=ProjectStatus.ACTIVE)
    
    entity = create_mock_entity(1, pos=(0,0))
    entity = replace(entity, strategic=replace(entity.strategic, 
                                               projects={"parent": parent},
                                               blockers={"b_acc": blocker},
                                               current_project_id="parent"))
    
    # 2. Reach (10,10) - should resolve blocker
    entity = replace(entity, navigation=replace(entity.navigation, position=(10, 10)))
    state = AuthoritativeState(entities={1: entity}, tick=100, seed=1)
    
    # 3. The strategic pass resolves it
    from src.engine.pipeline import AuthoritativeApplyPipeline
    update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1)}, force_full_scan=True)
    resolved_up = AuthoritativeApplyPipeline.refine(state, update)
    
    ent_up = resolved_up.entity_updates[1]
    assert any(b.id == "b_acc" and b.resolved for b in ent_up.strategic.blockers_add_or_update)


def test_a_harvest_step_that_found_the_bag_full_files_the_inventory_blocker():
    obj = ObjectiveState(id="obj1", kind="reach_location", target="10", status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="proj1", kind="harvesting", status=ProjectStatus.ACTIVE, objectives=[obj], active_objective_id="obj1")
    entity = create_mock_entity(1, pos=(10,10), project=project)
    refused = IntentResult(transaction_id="t1", accepted=False, reason=ReasonCode.INVENTORY_FULL, source_kind="NODE", source_id=10)
    entity = replace(entity, identity=replace(entity.identity, latest_intent_results=(refused,)))
    inferred = StrategicIntelligenceSystem.infer_blockers(entity, "ENTITY_ACT", {"action": "INTERACT", "target_id": 10}, current_project=project)
    assert [b.id for b in inferred.blockers_add_or_update] == ["blocker_inventory_full"]

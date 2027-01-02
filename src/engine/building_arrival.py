"""What a subject does on arriving at a building its project walked to (SURV-06, EXCH-02), and the end of a visit the place can do nothing with.

What the place does for the body is asked once, of ``door_answer``: the arrival acts on the first service that answers yes, and otherwise ends the project. A project ends as
completed when the need is met or nothing here was the place's fault, and as failed, with its reason, when the place refused or cannot do it now. A hunger project whose
objective is a shop is the SELL opening step: once nothing is left to sell there, the visit is over and the next hunger goal points on.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

from src.content.decision_settings import decision_settings
from src.core.cognition import RefusalPurpose
from src.core.lodging_rules import REST_AWAKE
from src.core.strategic import ProjectEnd, ProjectStatus, end_record
from src.core.updates import EntityUpdate, StrategicUpdate, TaskUpdate
from src.engine.appraisal import edible_stacks
from src.engine.building_services import offers_work
from src.engine.door_answer import DoorAnswer, door_answer, visit_answers
from src.engine.lodging import lodges
from src.engine.meals import completed_project
from src.engine.service_admission import admits
from src.engine.work_shift import inn_in_reach, meal_in_reach, repoint_to_consume

if TYPE_CHECKING:
    from src.core.state import BuildingState


def _end_project(entity: Any, project: Any) -> EntityUpdate:
    """The update that completes `project` (its active objective resolved) and clears the subject's current project."""
    return EntityUpdate(entity_id=entity.id, strategic=completed_project(project))


def _fail_project(state: Any, entity: Any, project: Any, reason: ProjectEnd) -> EntityUpdate:
    """The update that ends `project` as failed, with its typed reason, and clears the subject's current project."""
    return EntityUpdate(entity_id=entity.id, strategic=StrategicUpdate(
        projects_add_or_update=[end_record(project, ProjectStatus.ABANDONED, reason, state.tick)], current_project_id_set="", current_objective_id_set=""))


def _act(entity: Any, action: str, building_id: int) -> EntityUpdate:
    return EntityUpdate(entity_id=entity.id, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": action, "target_id": building_id}))


def _meal_in_reach(state: Any, entity: Any) -> bool:
    """True when the subject could buy a meal in reach now: `work_shift.meal_in_reach`, the one predicate (also read by the re-point of a need project from its earn step to the meal)."""
    return meal_in_reach(state, entity)


def _unserved_end(state: Any, entity: Any, project: Any, answers: dict) -> EntityUpdate:
    """The end of a hunger visit the place does nothing with: completed when only the body's own matter or a service it does not offer stood in the way, or when the body can pay a
    meal and none is sold here; otherwise failed, as refused when a service was refused and as way-closed when the place cannot do it now."""
    found = set(answers.values())
    if found <= {DoorAnswer.OWN_MATTER, DoorAnswer.NOT_OFFERED} or (admits(entity, "EAT") and answers[RefusalPurpose.MEAL] is DoorAnswer.NOT_OFFERED):
        return _end_project(entity, project)
    return _fail_project(state, entity, project, ProjectEnd.REFUSED if DoorAnswer.REFUSED in found else ProjectEnd.WAY_CLOSED)


def _hunger_arrival(state: Any, entity: Any, project: Any, building_id: int) -> EntityUpdate:
    """The hunger project's action at the building it reached: a sale while one remains, else a meal, a shift, a wait or the end.

    At a shop with nothing left to sell the visit is not ended by kind alone (divergence 2.223): a subject that can now pay for a meal in reach ends the visit and goes to eat (the pull
    goes to the step that can meet the need, SURV-06/07). At a building with work the SAME project is re-pointed to that meal (`work_shift.repoint_to_consume`, also called by the
    strategic route): not ended, which would write COMPLETED while the subject is still hungry and leave a gap up to the strategic cadence."""
    building = state.buildings.get(building_id)
    answers = dict(visit_answers(state, entity, building, "hunger"))
    if answers[RefusalPurpose.SELL] is DoorAnswer.YES:
        return _act(entity, "SELL", building_id)
    if getattr(building, "kind", None) == "shop" and _meal_in_reach(state, entity):
        return _end_project(entity, project)
    if entity.biological.hunger < decision_settings().hunger_need_floor:
        return _end_project(entity, project)  # fed: a meal is bought only for a hunger (no paying to eat when not hungry)
    if answers[RefusalPurpose.MEAL] is DoorAnswer.YES:
        carried = edible_stacks(entity, entity.inventory.items)
        if carried:  # food in the bag goes before a paid meal: decided here, where the request is made
            return EntityUpdate(entity_id=entity.id, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "EAT", "what": carried[0].item_id}))
        return _act(entity, "EAT", building_id)
    if building is not None and offers_work(building) and _meal_in_reach(state, entity):
        inn = cast("BuildingState", inn_in_reach(state, entity))  # not None: `_meal_in_reach` is `admits(EAT) and inn_in_reach(...) is not None` (annotation only)
        return EntityUpdate(entity_id=entity.id, strategic=repoint_to_consume(project, "hunger", str(inn.id), (inn.position[0], inn.position[1])))
    if answers[RefusalPurpose.WORK] is DoorAnswer.YES:
        return _act(entity, "WORK", building_id)  # a request: the action step starts the shift this tick
    if answers[RefusalPurpose.WORK] is DoorAnswer.WAIT:
        # Not takeable NOW because of a present threat (designer ruling 2026-10-30): the hunger project stays current, nothing is dispatched, and the
        # tactical answer to the threat takes over through the normal switch; the next decision judges again. The project is not ended or abandoned.
        return EntityUpdate(entity_id=entity.id)
    return _unserved_end(state, entity, project, answers)


def _bed_arrival(state: Any, entity: Any, project: Any, building_id: int) -> EntityUpdate:
    """The arrival of a fatigue or recover project at its bed's building. With no bed for the subject either project ends way-closed; with one, a fatigue project sleeps (``REST``) and a recover
    project rests awake (``REST_AWAKE``)."""
    building = state.buildings.get(building_id)
    held = entity.task.payload
    action = "REST" if project.kind == "fatigue" else REST_AWAKE
    served = held.get("action") == action and held.get("target_id") == building_id and held.get("outcome") == "SUCCESS"
    if served and (entity.navigation.lodged_in == building_id or (building is not None and not lodges(building))):
        return EntityUpdate(entity_id=entity.id)  # the served rest stands (in its bed, or where no beds are declared): a new act would be served, and charged, again
    if door_answer(state, entity, building, RefusalPurpose.BED) is not DoorAnswer.YES:
        # F3: the bed is taken, or the subject can no longer pay it: no REST on the reach tile, the project ends with the typed way-closed end and the subject re-decides.
        return _fail_project(state, entity, project, ProjectEnd.WAY_CLOSED)
    return _act(entity, action, building_id)


def building_arrival_update(state: Any, entity: Any, project: Any, building_id: int) -> EntityUpdate:
    """The survival action by project kind at the building the subject reached: a meal, a shift or a sale (hunger), a bed (fatigue and recover); anything else is idle."""
    kind = getattr(project, "kind", "")
    if kind == "hunger":
        return _hunger_arrival(state, entity, project, building_id)
    if kind in ("fatigue", "recover"):
        return _bed_arrival(state, entity, project, building_id)
    return EntityUpdate(entity_id=entity.id)

"""The purpose of a navigation target (the #996 rework, TCK-20261123-A-SUBJECT-REMEMBERS-WHY-A-PLACE-FAILED-AND-RECONSIDERS-IT-BY-THAT-REASON; design: docs/plans/systemic_world/experience_memory_design.md section 2.1 and 4).

A target is chosen FOR something: the project the subject is on and the movement mode its writer sets. That pair travels with the target (``NavigationComponent.target_purpose``, written by the navigation patch with every NEW
target) so a later refusal of the place can be scoped to what the subject was doing, not to the tile alone. The three functions here are PURE reads of the entity and the update staged so far: no state is written,
no kind, role, faction or name is read (the project kind is the project's own typed kind value).
``purpose_and_gate_after`` is the navigation patch's rule for the stored pair after an update.

* ``purpose_of``: the purpose a writer's NEW target will carry. A writer calls it once, binds the result to one name and passes that same name to the gate and to ``target_purpose_set``.
* ``stored_purpose``: a re-emission site carries the purpose already stored.
* ``ungated_purpose``: the by-value own-tile writes that skip the gate (a hold, a flight step); their target is stored with ``target_gated`` False.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from src.core.hold_mode import effective_movement_mode, hold_reset_kwargs
from src.core.movement_modes import MovementMode
from src.core.strategic import ProjectStatus

_HOLDS = (ProjectStatus.ACTIVE, ProjectStatus.SUSPENDED)
NO_PROJECT_KIND = "none"  # the project kind of a purpose when the subject has no current project
OBJECTIVE_WALK_MODE = MovementMode.WANDER  # the mode every walk to a project objective's place is stored with
OBJECTIVE_WALK_MODES = (OBJECTIVE_WALK_MODE,)  # the same, as the walk modes a goal asks about before it sets out
CHASE_WALK_MODES = (MovementMode.PURSUE, MovementMode.INTERCEPT)  # the modes a walk after a body is stored with, asked by a goal before it takes up a chase


@dataclass(frozen=True, slots=True)
class TargetPurpose:
    """What a target was chosen for: ``project_kind`` is the VALUE of the subject's current project's kind ("hunger" / "fatigue" are the need-project kinds; ``NO_PROJECT_KIND`` when none) and ``movement_mode`` the VALUE of
    the `MovementMode` the target is stored with."""
    project_kind: str
    movement_mode: str

    def to_canonical(self) -> dict:
        """The canonical-dict form."""
        return {"project_kind": self.project_kind, "movement_mode": self.movement_mode}


def purpose_canonical(purpose: Optional[TargetPurpose], gated: bool) -> dict:
    """The canonical-dict entries of a navigation's target purpose and gate flag: each present only while set, so the form of a subject whose target carries neither is unchanged."""
    return {**({"target_purpose": purpose.to_canonical()} if purpose is not None else {}), **({"target_gated": True} if gated else {})}


def _value(enum_or_str: Any) -> str:
    return str(getattr(enum_or_str, "value", enum_or_str))


def _project_kind_value(entity: Any, staged: Optional[Any]) -> str:
    """The kind value of the subject's current project AFTER the staged strategic update (its current project id, its added or updated and removed projects)."""
    strat = entity.strategic
    upd = getattr(staged, "strategic", None) if staged is not None else None
    current_id = strat.current_project_id
    projects = strat.projects
    if upd is not None:
        if upd.current_project_id_set is not None:
            current_id = upd.current_project_id_set
        projects = {**projects, **{p.id: p for p in upd.projects_add_or_update}}
        for removed in upd.projects_remove:
            projects = {k: v for k, v in projects.items() if k != removed}
    project = projects.get(current_id) if current_id else None
    return NO_PROJECT_KIND if project is None else _value(project.kind)


def _effective_mode(entity: Any, staged: Optional[Any], mode_set: Optional[MovementMode]) -> MovementMode:
    """The mode a target written now is stored with: ``mode_set`` when the writer's update sets one, else the mode a walk decision leaves (a HOLD becomes WANDER when the writer resets it, `hold_reset_kwargs`), else the mode in force."""
    if mode_set is not None:
        return mode_set
    reset = hold_reset_kwargs(entity, staged).get("movement_mode_set")
    return reset if reset is not None else effective_movement_mode(entity, staged)


def purpose_of(entity: Any, staged: Optional[Any] = None, mode_set: Optional[MovementMode] = None) -> TargetPurpose:
    """The purpose of a NEW target written now: (the project kind current after ``staged``, the effective mode the update leaves stored). Pure."""
    return TargetPurpose(_project_kind_value(entity, staged), _value(_effective_mode(entity, staged, mode_set)))


def ungated_purpose(entity: Any, mode_set: Optional[MovementMode] = None, staged: Optional[Any] = None) -> TargetPurpose:
    """The purpose of a by-value own-tile target that skips the gate: the same pair as `purpose_of`; a separate name so the static check can tell a gated write from an ungated one (neither may mix)."""
    return purpose_of(entity, staged, mode_set)


def objective_walk_purpose(project_kind: Any) -> TargetPurpose:
    """The purpose the walk of a ``project_kind`` project is filed with: what a scorer asks a gate about before that project is current."""
    return TargetPurpose(_value(project_kind), OBJECTIVE_WALK_MODE.value)


def stored_purpose(entity: Any) -> Optional[TargetPurpose]:
    """The purpose stored with the entity's target (None for a target restored from an old checkpoint, or when no target is held). A re-emission carries it unchanged."""
    purpose: Optional[TargetPurpose] = entity.navigation.target_purpose
    return purpose


def walk_is_orphaned(entity: Any) -> bool:
    """Whether the stored walk names a project kind the body no longer holds, at tick start. The held intent is judged by the caller."""
    purpose = stored_purpose(entity)
    if entity.navigation.target is None or purpose is None or purpose.project_kind == NO_PROJECT_KIND:
        return False
    return not any(p.status in _HOLDS and str(getattr(p.kind, "value", p.kind)) == purpose.project_kind for p in entity.strategic.projects.values())


def purpose_and_gate_after(u_nav: Any, stored_nav: Any, final_target: Any) -> tuple:
    """The stored target's purpose and gate flag after a navigation update (the #996 rework, design section 4): they are written ONLY together with the target the patch keeps.
    A cleared target takes neither; a target that is not the stored one takes the update's own (a write with no purpose stores None and False); the target that stays the stored one keeps the stored pair,
    unless the update re-emits that same target and names them. So when `anchored_target` DROPS the update's set and keeps the stored target, the dropped write's purpose and flag are dropped with it."""
    if final_target is None:
        return None, False
    if final_target != stored_nav.target:
        return u_nav.target_purpose_set, bool(u_nav.target_gated_set)
    if u_nav.target_set is not None and final_target == u_nav.target_set:
        purpose = u_nav.target_purpose_set if u_nav.target_purpose_set is not None else stored_nav.target_purpose
        gated = u_nav.target_gated_set if u_nav.target_gated_set is not None else stored_nav.target_gated
        return purpose, gated
    return stored_nav.target_purpose, stored_nav.target_gated


def haste_after(u_nav: Any, stored_nav: Any, final_target: Any) -> float:
    """The stored haste after a navigation update, decided from the target the patch KEEPS. No target: 0. A new target takes the update's haste, or 0 when it names none. The stored target kept: the
    update's own when it names one, 0 when it sets a mode without one, else the stored one (a re-affirmed target, a step, a yield or a failure). A dropped target write takes its haste with it."""
    if final_target is None:
        return 0.0
    if final_target != stored_nav.target:
        return float(u_nav.haste_set or 0.0)
    dropped = u_nav.target_set is not None and u_nav.target_set != final_target
    if u_nav.haste_set is not None and not dropped:
        return float(u_nav.haste_set)
    return 0.0 if u_nav.movement_mode_set is not None else float(stored_nav.haste)


def haste_in_force(entity: Any, ent_upd: Any) -> float:
    """The haste of the walk after this tick's pending update (read before the patch applies it, like the movement mode)."""
    u_nav = None if ent_upd is None else ent_upd.navigation
    if u_nav is None:
        return float(entity.navigation.haste)
    cleared = u_nav.target_clear or u_nav.clear_target
    kept = u_nav.target_set if u_nav.target_set is not None else (None if cleared else entity.navigation.target)
    return haste_after(u_nav, entity.navigation, kept)

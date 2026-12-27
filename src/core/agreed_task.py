"""The tasks a body agreed to help with (``StrategicComponent.agreed_tasks``), keyed by agreement id.

The agreement itself stays on the asker and alone settles; the entry here is what the helper was told. Pure reads and staged changes
only, in the lowest layer so that systems, ai and engine share one definition of each."""
from __future__ import annotations

from typing import TYPE_CHECKING, Dict, Mapping, Optional, Tuple

from src.core.strategic import AgreedTask, ContractTask, ObjectiveKind
from src.core.update_models.strategic import StrategicUpdate

if TYPE_CHECKING:
    from src.core.state import EntityState
    from src.core.strategic import ObjectiveState

_TARGET_PREFIX = "agreed:"


def take_on_task(agreement_id: str, asker_id: int, task: ContractTask, tick: int, until: int) -> StrategicUpdate:
    """The helper's staged entry for an agreement accepted on ``tick``, held until ``until``."""
    entry = AgreedTask(agreement_id=agreement_id, asker_id=asker_id, task=task, accepted_tick=tick, until_tick=until)
    return StrategicUpdate(agreed_tasks_add={agreement_id: entry})


def current_agreed_task(entity: "EntityState", tick: int) -> Optional[AgreedTask]:
    """The task the helper works for: the oldest entry not yet due (by accepted tick, then agreement id), or None."""
    live = [entry for entry in entity.strategic.agreed_tasks.values() if tick < entry.until_tick]
    return min(live, key=lambda entry: (entry.accepted_tick, entry.agreement_id), default=None)


def agreed_target_id(agreement_id: str) -> str:
    """The objective target that stands for one agreement. Matched by comparing, never parsed."""
    return f"{_TARGET_PREFIX}{agreement_id}"


def is_agreed_task_objective(objective: "ObjectiveState") -> bool:
    """True for the step of an agreed task: a walk to a told place, naming no body."""
    return (objective.kind == ObjectiveKind.REACH_LOCATION and objective.target_entity_id is None
            and objective.target is not None and objective.target.startswith(_TARGET_PREFIX))


def merged_agreed_tasks(current: Dict[str, AgreedTask], add: Mapping[str, AgreedTask],
                        remove: Tuple[str, ...]) -> Dict[str, AgreedTask]:
    """The agreed tasks after a staged change: removals apply before additions; ``current`` itself when nothing is staged."""
    if not add and not remove:
        return current
    merged = {k: v for k, v in current.items() if k not in remove}
    merged.update(add)
    return merged

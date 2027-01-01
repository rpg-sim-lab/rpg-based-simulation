"""What a body remembers of its quarry from its last closing move (TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN, divergence 2.270).

Durable state on ``TaskComponent.approach``. Lifecycle: written by the tactical pass with every move that closes on a quarry (pursuit, intercept, bracketing); kept only while the task is
still an ``ENTITY_MOVE`` naming that quarry (``TaskPatch.apply``); dropped with any other task, a wait and an attack included, and with a new task payload that does not write it
(kiting). It also carries the anti-stalemate count of the chase (divergence 2.361): the smallest distance reached and the decisions since. A leaf module: state, updates and decision code all read it."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional, Tuple


@dataclass(frozen=True, slots=True)
class ApproachMemory:
    """The quarry, the tile distance to it, where it stood and where the subject stood, at the subject's last closing move; ``nearest`` is the smallest distance to this
    quarry since the memory began and ``no_gain`` what the decisions since that distance have counted up."""
    quarry_id: int
    distance: int
    quarry_position: Tuple[float, float]
    own_position: Tuple[float, float]
    nearest: int
    no_gain: int

    def still_applies(self, work_kind: str, payload: Mapping[str, Any]) -> bool:
        """True while the task is still a move toward the same quarry."""
        return work_kind == "ENTITY_MOVE" and payload.get("target_id") == self.quarry_id

    def to_canonical_dict(self) -> Dict[str, Any]:
        """The hashed form."""
        return {"quarry_id": self.quarry_id, "distance": self.distance, "quarry_position": [self.quarry_position[0], self.quarry_position[1]], "own_position": [self.own_position[0], self.own_position[1]],
                "nearest": self.nearest, "no_gain": self.no_gain}


def approach_after(current: Optional[ApproachMemory], new: Optional[ApproachMemory], work_kind: str, payload: Mapping[str, Any], new_payload: bool) -> Optional[ApproachMemory]:
    """The memory a task carries after an update: the newly written one; else the current one unless the update wrote a new payload; either only while it still applies."""
    memory = new if new is not None else (None if new_payload else current)
    return memory if memory is not None and memory.still_applies(work_kind, payload) else None


def canonical_task(task: Any) -> Dict[str, Any]:
    """The hashed form of a ``TaskComponent``; ``approach`` and ``held_intent`` are omitted when None, so a task with neither hashes as it did before the fields existed."""
    res: Dict[str, Any] = {"work_kind": task.work_kind, "payload": dict(sorted(task.payload.items()))}
    if task.approach is not None:
        res["approach"] = task.approach.to_canonical_dict()
    if task.held_intent is not None:
        res["held_intent"] = task.held_intent.to_canonical_dict()
    return res

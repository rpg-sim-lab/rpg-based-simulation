"""The quests a run's bodies hold: created, taken and finished (the nightly batch; counted, never an alarm).

A quest record is a project record that carries ``quest_status``. A plain project of kind quest (an adventure route to go and accept one) is not one.
Each quest counts once per body and project id. A quest a body holds before tick 1 is not new in the replay, so it shows in a count only when the run
writes its record or its status again.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Mapping, Set, Tuple

from tools.rpg_measure import cognition_metrics
from tools.rpg_measure.replay_reader import ReplayError, iter_updates
from tools.test_architecture import nightly_batch_repeat

FINISHED = ("COMPLETED", "REWARD_PENDING", "REWARDED")  # QuestStatus names, as the replay writes them
STATUSES = ("ACTIVE", *FINISHED)

Quest = Tuple[int, str]  # (body id, project id)


def _finishes(status: Any) -> bool:
    """A status written in any other form is refused: skipping it would read as "not finished"."""
    if status not in STATUSES:
        raise ReplayError(f"unknown quest status {status!r}")
    return status in FINISHED


def _read_body(eid: int, changes: Mapping[str, Any], records: Set[Quest], finished: Set[Quest]) -> None:
    for project in (changes.get("strategic") or {}).get("projects_add_or_update") or []:
        if "quest_status" in project:
            quest = (eid, str(project["id"]))
            records.add(quest)
            if _finishes(project["quest_status"]):
                finished.add(quest)
    update = changes.get("quest")
    if update:  # two quests of one body in one tick arrive as one update "MULTI" that holds them
        for part in update.get("multi_updates") or [update]:
            if part["status_set"] is not None and _finishes(part["status_set"]):
                finished.add((eid, str(part["quest_id"])))


def _records_and_finished(run_dir: Path, ticks: int) -> Tuple[Set[Quest], Set[Quest]]:
    """Every quest record written and every quest finished. A replay with a tick missing is refused."""
    nightly_batch_repeat.check_manifest(run_dir)
    records: Set[Quest] = set()
    finished: Set[Quest] = set()
    seen = 0
    for _tick, update in iter_updates(run_dir):
        seen += 1
        for sid, changes in (update.get("entity_updates") or {}).items():
            _read_body(int(sid), changes, records, finished)
    if seen != ticks:
        raise ReplayError(f"the replay holds {seen} tick(s) of {ticks}")
    return records, finished


def _counts(run_dir: Path, ticks: int) -> Dict[str, int]:
    records, finished = _records_and_finished(run_dir, ticks)
    bodies = cognition_metrics.collect(run_dir)[0]
    for eid, body in bodies.items():
        body.projects = {pid: kind for pid, kind in body.projects.items() if (eid, pid) in records}
    use = cognition_metrics.project_use(bodies).values()
    return {"created": sum(row["created"] for row in use), "taken": sum(row["ever_current"] for row in use), "finished": len(finished)}


def quests(run_artifacts: Any) -> Dict[str, Any]:
    """``{created, taken, finished}``, or ``{not_read}``: a replay that cannot be read is never a count of zero."""
    try:
        return _counts(Path(run_artifacts.run_dir), run_artifacts.ticks)
    except (ReplayError, OSError, KeyError, TypeError, ValueError, AttributeError, IndexError, RuntimeError) as exc:
        return {"not_read": f"{type(exc).__name__}: {exc}"}

"""A won flight or strike suspends the current project, unless its objective is finished: that project gives no direction and the goal pass ends it
(TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA)."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.strategic import GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus
from src.engine.tactical import _suspension_for
from tests.unit.engine.decision.helpers import DAY, FOE, ME, fighter
from tests.unit.engine.test_power_judgement import templates, world  # noqa: F401 (fixtures)


@pytest.mark.parametrize("status, suspended", [(ObjectiveStatus.ACTIVE, True), (ObjectiveStatus.UNRESOLVED, True),
                                               (ObjectiveStatus.RESOLVED, False), (ObjectiveStatus.FAILED, False)])
def test_a_flight_leaves_a_finished_project_to_the_goal_pass(templates, status, suspended):
    objective = ObjectiveState(id="o", kind=ObjectiveKind.REACH_LOCATION, target="20.0,10.0", target_position=(20.0, 10.0), status=status)
    project = ProjectState(id="p", kind=GoalKind.FATIGUE, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id="o")
    me = fighter(templates, ME, 10)
    me = replace(me, strategic=replace(me.strategic, projects={"p": project}, current_project_id="p", current_objective_id="o"))

    assert (_suspension_for(me, None, [fighter(templates, FOE, 11)], DAY) is not None) is suspended

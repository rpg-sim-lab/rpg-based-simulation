"""`live_record_route.hunger_way_closed`: a hunger project ends when the node it walks to is one the body itself remembers as not open; anything else it names is left alone."""
from dataclasses import replace

import pytest

from src.ai.goals.live_record_route import hunger_way_closed
from src.core.cognition import KnownPlace, PlaceSign
from src.core.strategic import (
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectState,
    ProjectStatus,
)
from src.engine.known_places import with_known_places
from tests.helpers.entities import make_entity

AT = (12.0, 10.0)


def _body(node_open):
    body = make_entity(1, kind="goblin", pos=(10.0, 10.0))
    if node_open is None:
        return body
    return with_known_places(body, [KnownPlace("node:5", "berry_thicket", AT, 1, PlaceSign(open=node_open, food_visible=node_open))], 8)


def _project(kind="hunger", at=AT, entity_id=None):
    step = ObjectiveState(id=f"{kind}_5", kind=ObjectiveKind.REACH_RESOURCE, target="5", target_position=at, target_entity_id=entity_id, status=ObjectiveStatus.ACTIVE)
    return ProjectState(id="p", kind=kind, status=ProjectStatus.ACTIVE, objectives=[step], active_objective_id=step.id)


def test_a_node_remembered_as_bare_ends_the_hunger_project():
    ended = hunger_way_closed(None, _body(False), _project(), 40)  # a node step reads the body's memory only, no world
    assert ended is not None and (ended.status, ended.ended_by) == (ProjectStatus.ABANDONED, ProjectEnd.PLACE_GONE)


@pytest.mark.parametrize(("body", "project"), [
    (_body(True), _project()),                        # open, as remembered
    (_body(None), _project()),                        # not remembered
    (_body(False), _project(at=(30.0, 10.0))),        # a building or a carcass with the node's number stands elsewhere
    (_body(False), _project(entity_id=5)),            # a living target
    (_body(False), replace(_project(), kind="harvesting")),
], ids=["open", "forgotten", "same_number_elsewhere", "living_target", "another_goal"])
def test_anything_else_is_left_as_it_is(body, project):
    assert hunger_way_closed(None, body, project, 40) is None

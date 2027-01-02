"""An INTERACT proposal adds no work of its own, and a blocked or hit gatherer is still stopped (TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE;
designer f7360bf1 section 2), now on the action record (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING).

V1  a gatherer at work keeps the one record it has: no progress counter moves and its bar is left alone.
I1  a STUNNED gatherer (tuple wounds/scars): the status is still there after and the record is gone; one that only asks for the work gets one GLOBAL_PROPOSAL rejection and no record.
I2  a gatherer HIT for >= 10 in the tick: the record is gone and INTERACTION_RESET counted (Law 159).
Real tick, local executor and worker route.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from tests.helpers import act_proposal_scenes as S

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario"), pytest.mark.usefixtures("blows_land_at_once")]


def _run_gatherer(route, monkeypatch, *, is_stunned=False, working=True):
    rec = S.Recorder().install(monkeypatch)
    state, g, _pos = S.gatherer(is_stunned=is_stunned, working=working)
    after = S.tick(state, route)._state
    return rec, g, after.entities[g.id]


def _hit_gatherer(route, monkeypatch):
    rec = S.Recorder().install(monkeypatch)
    state, g, pos = S.gatherer()
    gob = S.tuples(next(e for e in S.world().entities.values() if e.kind == "goblin"))
    gob = replace(gob, navigation=replace(gob.navigation, position=(pos[0] + 1.0, pos[1]), target=None, path=[], lodged_in=None), combat=replace(gob.combat, atk=40, readiness=100.0, range=1))
    gob = S.with_task(gob, {"action": "ATTACK", "target_id": g.id})
    after = S.tick(replace(state, entities={g.id: g, gob.id: gob}), route)._state
    return rec, g.id, after.entities[g.id]


@pytest.mark.parametrize("route", S.ROUTES)
def test_V1_a_gatherer_at_work_keeps_its_one_record(route, monkeypatch):
    _rec, before, after = _run_gatherer(route, monkeypatch)
    assert after.action == before.action
    assert after.combat.readiness >= before.combat.readiness


@pytest.mark.parametrize("route", S.ROUTES)
def test_I1_a_stunned_gatherer_is_stopped_and_keeps_its_status(route, monkeypatch):
    _rec, _before, after = _run_gatherer(route, monkeypatch, is_stunned=True)
    assert [s.kind for s in after.combat.status_effects] == ["stunned"], "NOT PRODUCED if the status is gone before the phases read it"
    assert after.action is None


@pytest.mark.parametrize("route", S.ROUTES)
def test_I1_a_stunned_body_asking_to_gather_is_refused(route, monkeypatch):
    rec, before, after = _run_gatherer(route, monkeypatch, is_stunned=True, working=False)
    assert after.action is None
    assert len([e for e in rec.global_proposals if e["actor"] == before.id]) == 1


@pytest.mark.parametrize("route", S.ROUTES)
def test_I2_a_gatherer_hit_for_ten_or_more_is_stopped(route, monkeypatch):
    rec, gid, after = _hit_gatherer(route, monkeypatch)
    assert after.combat.hp <= 90, "NOT PRODUCED: no hit landed"
    assert after.action is None
    assert rec.interaction_resets >= 1


@pytest.mark.parametrize("route", S.ROUTES)
def test_starting_a_work_neither_needs_nor_empties_the_bar(route):
    state, g, _pos = S.gatherer(working=False)
    after = S.tick(state, route)._state.entities[g.id]
    assert after.action is not None and after.action.target.number == 10000, "NOT PRODUCED: the work did not start"
    assert after.combat.readiness >= g.combat.readiness

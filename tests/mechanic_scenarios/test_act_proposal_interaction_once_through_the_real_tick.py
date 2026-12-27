"""An INTERACT/WORK proposal adds no progress of its own and a blocked or hit gatherer is still reset (TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE;
designer f7360bf1 section 2: an EMPTY InteractionUpdate does not survive the compactor, so the proposal keeps `replace(interaction, progress_delta=0)`).

V1  a gatherer's held INTERACT adds +1 progress in one tick (main: +2, the proposal's +1 and the routing's).
I1  a STUNNED gatherer (tuple wounds/scars): the status is still there after, progress 3 -> 0, one GLOBAL_PROPOSAL rejection, and the act did not run.
I2  a gatherer HIT for >= 10 in the tick: progress 3 -> 0 and INTERACTION_RESET counted (Law 159, interaction.py).
P6  interaction progress +1 at most per body and tick for an ENTITY_ACT work item.
The held-work pass (`InteractionPhase.advance_held_gathering`) is the one adder, so V1 and I1 hold whatever the strip leaves; the strip still has to drop the proposal's target.
Real tick, local executor and worker route.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.state import InteractionComponent
from src.engine.pipeline_phases import trust
from tests.helpers import act_proposal_scenes as S

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]


def _run_gatherer(route, monkeypatch, *, is_stunned=False, progress=3):
    rec = S.Recorder().install(monkeypatch)
    state, g, _pos = S.gatherer(is_stunned=is_stunned, progress=progress)
    after = S.tick(state, route)._state
    return rec, g.id, after.entities[g.id]


def _hit_gatherer(route, monkeypatch):
    rec = S.Recorder().install(monkeypatch)
    state, g, pos = S.gatherer(progress=3)
    gob = S.tuples(next(e for e in S.world().entities.values() if e.kind == "goblin"))
    gob = replace(gob, navigation=replace(gob.navigation, position=(pos[0] + 1.0, pos[1]), target=None, path=[], lodged_in=None), combat=replace(gob.combat, atk=40, readiness=100.0, range=1))
    gob = S.with_task(gob, {"action": "ATTACK", "target_id": g.id})
    after = S.tick(replace(state, entities={g.id: g, gob.id: gob}), route)._state
    return rec, g.id, after.entities[g.id]


@pytest.mark.parametrize("route", S.ROUTES)
def test_V1_a_gatherers_held_interact_adds_one_progress_in_one_tick(route, monkeypatch):
    _rec, _gid, after = _run_gatherer(route, monkeypatch, progress=0)
    assert after.interaction.progress == 1 and type(after.interaction.progress) is int, "main reads 2: the proposal's +1 and the routing's +1"


@pytest.mark.parametrize("route", S.ROUTES)
def test_I1_a_stunned_gatherer_is_reset_and_keeps_its_status(route, monkeypatch):
    rec, gid, after = _run_gatherer(route, monkeypatch, is_stunned=True)
    assert [s.kind for s in after.combat.status_effects] == ["stunned"], "NOT PRODUCED if the status is gone before the phases read it"
    assert after.interaction.progress == 0
    assert len([e for e in rec.global_proposals if e["actor"] == gid]) == 1


@pytest.mark.parametrize("route", S.ROUTES)
def test_I2_a_gatherer_hit_for_ten_or_more_is_reset(route, monkeypatch):
    rec, gid, after = _hit_gatherer(route, monkeypatch)
    assert after.combat.hp <= 90, "NOT PRODUCED: no hit landed"
    assert after.interaction.progress == 0
    assert rec.interaction_resets >= 1


# ---- mutants: what each replacement of the strip can and cannot break ----


def _install(monkeypatch, make):
    real = trust.strip_act_proposal
    monkeypatch.setattr(trust, "strip_act_proposal", lambda update: make(real(update), update))


@pytest.mark.parametrize("mutant", [lambda s, o: replace(s, interaction=None), lambda s, o: replace(s, interaction=o.interaction), lambda s, o: o],
                         ids=["interaction-none", "progress-kept", "strip-off"])
def test_the_one_adder_holds_whatever_the_strip_leaves(mutant, monkeypatch):
    """The held-work pass sets the point and resets a blocked gatherer, so no strip mutant adds a second point or saves a stunned one."""
    _install(monkeypatch, mutant)
    assert _run_gatherer("local", monkeypatch, progress=0)[2].interaction.progress == 1
    assert _run_gatherer("local", monkeypatch, is_stunned=True)[2].interaction.progress == 0


def _readiness_after_starting(route):
    state, g, _pos = S.gatherer(progress=0)
    g = replace(g, interaction=InteractionComponent())  # holds the task, nothing started yet
    after = S.tick(replace(state, entities={g.id: g}), route)._state.entities[g.id]
    assert after.interaction.target_node_id == 10000, "NOT PRODUCED: the work did not start"
    return after.combat.readiness


@pytest.mark.parametrize("route", S.ROUTES)
def test_starting_a_work_is_paid(route):
    assert _readiness_after_starting(route) == 0


def test_mutant_keeping_the_proposals_target_starts_work_for_free(monkeypatch):
    _install(monkeypatch, lambda stripped, original: replace(stripped, interaction=original.interaction))
    assert _readiness_after_starting("local") == 100

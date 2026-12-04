"""An INTERACT/WORK proposal adds no progress of its own and a blocked or hit gatherer is still reset (TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE;
designer f7360bf1 section 2: an EMPTY InteractionUpdate does not survive the compactor, so the proposal keeps `replace(interaction, progress_delta=0)`).

V1  a gatherer's held INTERACT adds +1 progress in one tick (main: +2, the proposal's +1 and the routing's).
I1  a STUNNED gatherer (tuple wounds/scars): the status is still there after, progress 3 -> 0, one GLOBAL_PROPOSAL rejection, and the act did not run.
I2  a gatherer HIT for >= 10 in the tick: progress 3 -> 0 and INTERACTION_RESET counted (Law 159, interaction.py).
P6  interaction progress +1 at most per body and tick for an ENTITY_ACT work item.
MUTANTS (each is a replacement of `trust.strip_act_proposal` the kernel looks up at call time; the named row must go RED): (a) interaction None fails I1, (b) an EMPTY InteractionUpdate() fails I1,
(c) keeping progress_delta fails V1, (d) the strip off (identity) fails V1.
Real tick, local executor and worker route.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.updates import InteractionUpdate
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


# ---- mutants: the named row must go RED when the strip is replaced by the mutant ----


def _install(monkeypatch, make):
    real = trust.strip_act_proposal
    monkeypatch.setattr(trust, "strip_act_proposal", lambda update: make(real(update), update))


def _stunned_progress_after(monkeypatch, make):
    _install(monkeypatch, make)
    _rec, _gid, after = _run_gatherer("local", monkeypatch, is_stunned=True)
    return after.interaction.progress


def _healthy_progress_after(monkeypatch, make):
    _install(monkeypatch, make)
    _rec, _gid, after = _run_gatherer("local", monkeypatch, progress=0)
    return after.interaction.progress


def test_mutant_a_interaction_none_fails_I1(monkeypatch):
    assert _stunned_progress_after(monkeypatch, lambda stripped, original: replace(stripped, interaction=None)) == 3, "None lets a stunned gatherer keep its progress"


def test_mutant_b_an_empty_interaction_update_fails_I1(monkeypatch):
    assert _stunned_progress_after(monkeypatch, lambda stripped, original: replace(stripped, interaction=InteractionUpdate())) == 3, "the compactor prunes the empty update to None"


def test_mutant_c_keeping_progress_delta_fails_V1(monkeypatch):
    assert _healthy_progress_after(monkeypatch, lambda stripped, original: replace(stripped, interaction=original.interaction)) == 2


def test_mutant_d_the_strip_off_fails_V1(monkeypatch):
    assert _healthy_progress_after(monkeypatch, lambda stripped, original: original) == 2

"""The strip's ORIGIN rule (TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE; designer 8adecba1, red-tests review v2 BLOCKER 4).

The strip is ONE call in `Kernel._phase_resolution`, made only for a result whose work id is the ENTITY_ACT packet id of its own entity, and made BEFORE the kernel adds its own owed GRIEF write (so the
kernel's write is never stripped). Two rows, both routes:
(a) one real tick with an ACT body, a BRAIN body (a newborn, woken and so never throttled) and a MOVE body, on the thread worker route (a process pool would hand back copies: out of scope), `trust.strip_act_proposal` replaced by a recorder: it is called for the ACT body only, and the other bodies' updates reach refine as the
    very objects their results carried.
(b) an ACT body with an owed grief trigger keeps the kernel's strategic write (the grief concern), which a strip at the trust boundary would drop.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.death_cause import DeathCause, DeathRecord
from src.core.enums import Faction
from src.core.models.social import CreatureCard
from src.core.state import AuthoritativeState
from src.engine.kernel import Kernel
from src.engine.pipeline import AuthoritativeApplyPipeline as Pipeline
from src.engine.pipeline_phases import trust
from src.platform.rng import DeterministicRNG
from tests.helpers import act_proposal_scenes as S
from tests.helpers.entities import with_social

pytestmark = [pytest.mark.domain("engine"), pytest.mark.level("scenario"), pytest.mark.parametrize("route", S.ROUTES)]


class _RecordingExecutor:
    """Delegates to the real executor and keeps the results it returned."""

    def __init__(self, inner) -> None:
        self._inner = inner
        self.results = []

    def execute(self, *args, **kwargs):
        out = self._inner.execute(*args, **kwargs)
        self.results = list(out)
        return out

    def __getattr__(self, name):
        return getattr(self._inner, name)


def _hero(eid, pos, **task):
    b = V2EntityBuilder(eid).kind("hero").location(*pos).identity(faction=Faction.HERO_GUILD).combat(hp=500, max_hp=500, readiness=100.0, attack_range=1).lifecycle(active=True)
    if task:
        b = b.task(**task)
    return b.build()


def test_the_strip_is_called_for_the_act_body_only_and_the_other_updates_pass_through_untouched(route, monkeypatch):
    act = S.attacker(1, (10.0, 10.0), {"action": "ATTACK", "target_id": 10})
    brain = _hero(2, (30.0, 30.0))
    brain = replace(brain, lifecycle=replace(brain.lifecycle, birth_tick=4, parent_a_entity_id=1))  # a newborn: `_is_first_decision_of_a_born_body` wakes it and a wake is not throttled
    mover = _hero(3, (40.0, 40.0), work_kind="ENTITY_MOVE", payload={"target_position": (40.0, 45.0), "reason": "TEST"})
    state = S.combat_state([act, S.victim(10, (11.0, 10.0), 1000), brain, mover], control=False)

    real = trust.strip_act_proposal
    called = []
    monkeypatch.setattr(trust, "strip_act_proposal", lambda update: (called.append(update.entity_id), real(update))[1])
    raw_seen = {}
    real_refine = Pipeline.refine

    def refine(st, update, *a, **k):
        raw_seen.update(update.entity_updates)
        return real_refine(st, update, *a, **k)

    monkeypatch.setattr(Pipeline, "refine", staticmethod(refine))

    inner, manager = S.executor_for(route)
    executor = _RecordingExecutor(inner)
    kernel = Kernel(profile=S.PROD_SMALL, state=state, rng=DeterministicRNG(S.SEED), flags={"no_frame_pacing": True, "no_replay": True}, executor=executor)
    try:
        kernel.tick_once()
    finally:
        kernel.shutdown()
        if manager is not None:
            manager.shutdown()

    kinds = {r.entity_id: r.work_id.rsplit(":", 1)[-1] for r in executor.results}
    assert kinds.get(1) == "ENTITY_ACT", f"the scene needs an ACT body, saw {kinds}"
    assert {k for k in kinds.values()} >= {"ENTITY_ACT", "ENTITY_MOVE", "ENTITY_BRAIN"}, f"the scene needs a MOVE and a BRAIN body too, saw {kinds}"
    assert called == [1], "the strip is called for the ACT body only"
    for r in executor.results:
        if not r.work_id.endswith(":ENTITY_ACT"):
            assert raw_seen[r.entity_id] is r.update, f"body {r.entity_id} ({r.work_id}) must reach refine as the very object its result carried"


def test_an_act_body_with_an_owed_grief_trigger_keeps_the_kernels_strategic_write(route):
    ally = replace(S.victim(20, (11.0, 12.0), 1), combat=replace(S.victim(20, (11.0, 12.0), 1).combat, alive=False, hp=0))
    ally = replace(ally, lifecycle=replace(ally.lifecycle, active=False, death_record=DeathRecord(cause=DeathCause.COMBAT, tick=4)))
    griever = S.attacker(1, (10.0, 10.0), {"action": "ATTACK", "target_id": 10})
    griever = with_social(griever, cards=[CreatureCard(subject_id=20, trust=0.9)])
    state = AuthoritativeState(tick=5, seed=S.SEED, entities={1: griever, 10: S.victim(10, (11.0, 10.0), 1000), 20: ally})
    after = S.tick(state, route)._state
    assert "grief_ally_20" in after.entities[1].strategic.concerns, "the owed grief write must survive the ACT body's strip (the call sits before the kernel's drain)"

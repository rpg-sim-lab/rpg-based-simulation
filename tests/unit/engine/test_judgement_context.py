"""One judgement under both executors: the serial executor hands the judge the state, the concurrent one its ``WorkerPacket`` (``JudgementContext``).

The packets are the ones ``ConcurrentExecutionAdapter`` itself builds for a compiled, crowded gate world.
"""
from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace
from typing import Iterator

import pytest

from src.config.profiles import PROD_SMALL
from src.core.state import AuthoritativeState, EntityState
from src.core.work import WorkClass, WorkItem
from src.core.worker_protocol import WorkerPacket
from src.engine.executor import ConcurrentExecutionAdapter
from src.engine.hostility import Relation, attack_allowed, is_wild_creature, relation
from src.engine.legality import LegalityServiceV2
from src.engine.power_judgement import judge_power
from src.engine.spatial_query import SpatialQueryService
from src.platform.rng import DeterministicRNG
from tests.helpers.scenario import compile_world

Scene = tuple[AuthoritativeState, dict[int, WorkerPacket]]


class _CapturedError(Exception):
    pass


class _CapturingManager:
    packets: list[WorkerPacket] = []

    def execute_batch(self, packets: list[WorkerPacket], worker: object, concurrency_limit: int) -> None:
        """Keep the packets and stop before any worker runs."""
        self.packets = list(packets)
        raise _CapturedError


@pytest.fixture(scope="module")
def scene() -> Scene:
    """(state, packet of each living entity). As compiled no body of this world out-bands another, so one is made strong: the judge then answers both ways."""
    compiled = compile_world("crowded_frontier", 42)
    strong = compiled.entities[min(eid for eid, body in compiled.entities.items() if body.combat.alive)]
    strong = replace(strong, combat=replace(strong.combat, atk=10_000, max_hp=10_000, hp=10_000))
    state = replace(compiled, entities={**compiled.entities, strong.id: strong}).readonly_view()
    manager = _CapturingManager()
    items = [WorkItem(owner_id=i, work_id=str(i), work_class=WorkClass.CRITICAL, work_kind="ENTITY_ACT", payload={}, priority=0) for i in sorted(state.entities)]
    with pytest.raises(_CapturedError):
        ConcurrentExecutionAdapter(manager).execute(items, state, DeterministicRNG(42), PROD_SMALL)
    return state, {p.subject.id: p for p in manager.packets}


def _pairs(state: AuthoritativeState) -> Iterator[tuple[EntityState, EntityState]]:
    """Every living body with every living body within ten tiles of it."""
    for eid in sorted(state.entities):
        observer = state.entities[eid]
        for other_id in sorted(SpatialQueryService.nearby_entities(state, observer.navigation.position, 10.0)):
            if other_id != eid and state.entities[other_id].combat.alive:
                yield observer, state.entities[other_id]


def test_the_judge_answers_the_same_from_a_worker_packet_as_from_the_state(scene: Scene) -> None:
    """The same verdict, company count and regard from either context, on a crowded world that judges both ways."""
    state, packets = scene
    company, verdicts, relations = 0, set(), set()
    for observer, other in _pairs(state):
        packet = packets[observer.id]
        from_state, from_packet = judge_power(observer, other, state), judge_power(observer, other, packet)
        assert from_packet == from_state, (observer.id, other.id)
        assert from_packet.company_count == from_state.company_count
        regard = relation(observer, other, state=state)
        assert relation(observer, other, state=packet) is regard, (observer.id, other.id)
        company = max(company, from_state.company_count)
        verdicts.add(from_state.can_overcome)
        relations.add(regard)
    assert company >= 1 and verdicts == {True, False}, "the scene must be crowded and judge both ways"
    assert Relation.NONE in relations and len(relations) > 1


def test_attack_legality_answers_the_same_from_a_worker_packet_as_from_the_state(scene: Scene) -> None:
    """The legality verdict and its reason do not depend on which context carries the tick."""
    state, packets = scene
    reasons = set()
    for observer, other in _pairs(state):
        from_state = LegalityServiceV2.verify_attack_legality(observer, other, state)
        assert LegalityServiceV2.verify_attack_legality(observer, other, packets[observer.id]) == from_state, (observer.id, other.id)
        reasons.add(from_state[1])
    assert len(reasons) > 1


def _quiet_pair(state: AuthoritativeState) -> tuple[EntityState, EntityState]:
    """A pair with no recent hit, neither of which appraises the other as prey: only a faction verdict could permit an attack."""
    return next((a, b) for a, b in _pairs(state)
                if Relation.PREDATION not in (relation(a, b, state=state), relation(b, a, state=state)) and b.combat.last_hit_tick is None and a.combat.last_hit_tick is None)


@pytest.mark.parametrize("missing", ["tick", "world_time", "entities"])
def test_a_context_that_is_not_a_judgement_context_raises_when_predation_must_be_judged(scene: Scene, missing: str) -> None:
    """A missing member is named, never read as a refusal or a permission."""
    state, _ = scene
    a, b = _quiet_pair(state)
    fields = {"tick": state.tick, "world_time": state.world_time, "entities": state.entities}
    del fields[missing]
    broken = SimpleNamespace(**fields)
    with pytest.raises(TypeError, match=missing):
        attack_allowed(a, b, False, state=broken)


@pytest.mark.parametrize("missing", ["tick", "world_time", "entities"])
def test_attack_legality_raises_on_a_context_that_is_not_a_judgement_context(scene: Scene, missing: str) -> None:
    """The legality entry point raises too: a non-conforming context is a defect."""
    state, _ = scene
    a, b = _quiet_pair(state)
    fields = {"tick": state.tick, "world_time": state.world_time, "entities": state.entities}
    del fields[missing]
    with pytest.raises(TypeError, match=missing):
        LegalityServiceV2.verify_attack_legality(a, b, SimpleNamespace(**fields), is_opportunity_attack=True)


def test_a_faction_verdict_needs_no_judgement_context(scene: Scene) -> None:
    """A permitted faction verdict returns before anything is judged."""
    state, _ = scene
    a, b = next((a, b) for a, b in _pairs(state) if a.identity.properties.get("faction_id") and not is_wild_creature(a) and not is_wild_creature(b))
    assert attack_allowed(a, b, True, state=SimpleNamespace(tick=state.tick)) is True


def test_legality_still_refuses_to_judge_without_a_context(scene: Scene) -> None:
    """No context at all still raises, as before."""
    state, _ = scene
    a, b = _quiet_pair(state)
    with pytest.raises(TypeError):
        LegalityServiceV2.verify_attack_legality(a, b, None, is_opportunity_attack=True)


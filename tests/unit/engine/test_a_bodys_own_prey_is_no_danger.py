"""A body's own prey adds nothing to the price of a way, hungry or fed; prey that the appraisal no longer calls prey is a danger again (Bible ch04)."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.core.decision_bids import ThreatStanding
from src.core.state import AuthoritativeState, EntityState
from src.engine.danger_cost import priced_dangers
from src.engine.decision.danger_reading import DangerReading, DangerThreat
from src.engine.huntable_prey import is_prey_to
from src.engine.perceived_neighbours import uncapped_perceived
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_entity, make_state

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("unit")]


def _goblin(body_id: int, x: float) -> EntityState:
    return make_entity(body_id, kind="goblin", pos=(x, 40.0), hp=60, max_hp=60, atk=12, def_stat=5, readiness=100, attack_range=1,
                       properties={"faction_id": "goblin_clan", "archetype_id": "goblin"})


def _wolf(hunger: float, reported_at: float) -> EntityState:
    wolf = make_entity(1, kind="wolf", pos=(40.0, 40.0), hp=300, max_hp=300, atk=30, def_stat=5, readiness=100, attack_range=1,
                       properties={"faction_id": "wild_beast_pack", "archetype_id": "hungry_wolf"})
    report = DangerReport(DangerKind.ATTACK, 99, (reported_at, 40.0), 0, 10, DangerSense.SEEN, source_id=2)
    return replace(wolf, biological=replace(wolf.biological, hunger=hunger),
                   cognition=replace(wolf.cognition, memory=replace(wolf.cognition.memory, dangers=(report,))))


def _state(*bodies: EntityState) -> AuthoritativeState:
    return make_state(entities=list(bodies), tick=10, seed=42, world_time=DAY_WORLD_TIME)


@pytest.mark.parametrize("hunger", [0.0, 99.0], ids=["fed", "hungry"])
@pytest.mark.parametrize("at", [48.0, 500.0], ids=["in-view", "only-remembered"])
def test_a_wolf_pays_nothing_for_its_prey(hunger: float, at: float) -> None:
    """The goblin is food the wolf can take, whether it is in view or only reported."""
    wolf, goblin = _wolf(hunger, at), _goblin(2, at)
    state = _state(wolf, goblin)

    assert is_prey_to(wolf, goblin, state)
    assert priced_dangers(wolf, state) == ()


def _townsman(body_id: int, x: float) -> EntityState:
    return make_entity(body_id, kind="human", pos=(x, 40.0), hp=100, max_hp=100, atk=12, def_stat=5, readiness=100, attack_range=1,
                       properties={"faction_id": "town_council", "archetype_id": "town_guard"})


@pytest.mark.parametrize("source_side, priced", [("own", False), ("other", True)])
def test_a_reported_guard_who_struck_a_goblin_is_no_danger_to_his_own_side(source_side: str, priced: bool) -> None:
    """The same report naming a goblin as the attacker is priced."""
    report = DangerReport(DangerKind.ATTACK, 99, (500.0, 40.0), 0, 10, DangerSense.SEEN, source_id=2)
    holder = _townsman(1, 40.0)
    holder = replace(holder, cognition=replace(holder.cognition, memory=replace(holder.cognition.memory, dangers=(report,))))
    source = _townsman(2, 500.0) if source_side == "own" else _goblin(2, 500.0)

    assert bool(priced_dangers(holder, _state(holder, source))) is priced


def test_prey_in_strong_company_is_a_danger_again() -> None:
    """Company turns the appraisal, so the same goblin is priced."""
    wolf, goblin = _wolf(0.0, 48.0), _goblin(2, 48.0)
    state = _state(wolf, goblin, _goblin(3, 49.0), _goblin(4, 47.0), _goblin(5, 50.0))
    threat = DangerThreat(goblin, ThreatStanding.NEAR, 1, 8.0, False, False, False)
    reading = DangerReading(uncapped_perceived(wolf, state), (threat,), 0.0, 0.0)

    assert not is_prey_to(wolf, goblin, state)
    assert [danger.source_id for danger in priced_dangers(wolf, state, reading)] == [goblin.id]

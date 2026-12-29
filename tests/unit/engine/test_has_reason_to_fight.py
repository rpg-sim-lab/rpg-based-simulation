"""The fight goal's reason test (``has_reason_to_fight_wild``): a wild creature that is only near is no reason to fight
(TCK-20261229-THE-FIGHT-GOAL-PICKS-A-NEAR-BEAST-THAT-IS-NO-ENEMY, divergence 2.341)."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.ai.goals import scorers
from src.ai.goals.scorers import CombatEngageScorer
from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.core.state import EntityState
from src.engine.hostility import (
    Relation,
    attack_allowed,
    has_reason_to_fight_wild,
    relation,
)
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_entity, make_state

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]

HOLDER, VICTIM, ATTACKER, PACKMATE = 1, 2, 3, 4
TOWN, PACK = "town_council", "wild_beast_pack"


def _body(body_id: int, x: float, kind: str, faction: str, archetype: str, **stats) -> EntityState:
    stats = {"hp": 300, "max_hp": 300, "atk": 60, "def_stat": 15, **stats}
    return make_entity(body_id, kind=kind, pos=(x, 0.0), readiness=100, attack_range=1,
                       properties={"faction_id": faction, "archetype_id": archetype}, **stats)


def _holder(archetype: str = "frontier_guard", **stats) -> EntityState:
    return _body(HOLDER, 25.0, "human", TOWN, archetype, **stats)


def _wolf(hunger: float = 0.0, **stats) -> EntityState:
    wolf = _body(ATTACKER, 22.0, "wolf", PACK, "hungry_wolf", **{"hp": 45, "max_hp": 45, "atk": 12, "def_stat": 2, **stats})
    return replace(wolf, biological=replace(wolf.biological, hunger=hunger))


def _reporting(body: EntityState, source_id: int = ATTACKER, affected_id: int = VICTIM) -> EntityState:
    report = DangerReport(kind=DangerKind.ATTACK, affected_id=affected_id,place=(20.0, 0.0), first_tick=1, last_tick=1, sense=DangerSense.SEEN, source_id=source_id)
    return replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, dangers=(report,))))


def _hit_by(body: EntityState, attacker_id: int) -> EntityState:
    return replace(body, combat=replace(body.combat, last_hit_attackers=(attacker_id,), last_hit_damages=(1,), last_hit_tick=1, last_attacker_id=attacker_id))


def _state(*bodies: EntityState):
    victim = _body(VICTIM, 20.0, "human", TOWN, "village_worker", hp=100, max_hp=100, atk=10, def_stat=0)
    return make_state(entities=(victim, *bodies), tick=1, seed=42, world_time=DAY_WORLD_TIME)


def _reason(holder: EntityState, other: EntityState) -> bool:
    return has_reason_to_fight_wild(holder, other, state=_state(holder, other))


def test_between_peoples_the_goal_still_reads_the_factions_and_no_species(monkeypatch):
    """A goblin is offered by the factions alone, and the wild reasons are never asked for the pair."""
    monkeypatch.setattr(scorers, "has_reason_to_fight_wild", lambda *a, **k: pytest.fail("asked for a pair of peoples"))
    seen = []
    monkeypatch.setattr(scorers, "are_entities_hostile", lambda a, b, context: seen.append((b.id, context.source_species, context.target_species)) or True)
    holder, goblin = _holder(), _body(ATTACKER, 22.0, "goblin", "goblin_warband", "goblin_scout")
    assert scorers._bodies_it_may_fight(holder, _state(holder, goblin), [goblin]) == [goblin]
    assert seen == [(ATTACKER, None, None)]


def test_a_near_fed_beast_that_did_nothing_is_no_reason():
    assert not _reason(_holder(), _wolf())


def test_an_attacker_of_the_bodys_side_is_a_reason():
    assert _reason(_reporting(_holder()), _wolf())


@pytest.mark.parametrize("holder, wolf", [(_hit_by(_holder(), ATTACKER), _wolf()), (_holder(), _hit_by(_wolf(), HOLDER))], ids=["holder_hit", "beast_hit"])
def test_a_hit_lately_either_way_is_a_reason(holder, wolf):
    assert _reason(holder, wolf)


def test_prey_is_no_reason_to_fight_for_hunger_hunts_it():
    hunter, weak = _wolf(hunger=99.0, hp=300, max_hp=300, atk=60), _holder(hp=10, max_hp=100, atk=1, def_stat=0)
    state = _state(hunter, weak)
    assert relation(hunter, weak, state=state) is Relation.PREDATION, "the staged wolf hunts the staged townsman"
    assert not has_reason_to_fight_wild(hunter, weak, state=state)
    bitten = _hit_by(hunter, HOLDER)
    assert has_reason_to_fight_wild(bitten, weak, state=_state(bitten, weak)), "prey that struck back is a reason like any other body"


def test_a_beast_that_hunts_the_body_is_a_reason():
    hunter, weak = _wolf(hunger=99.0, hp=300, max_hp=300, atk=60), _holder(hp=10, max_hp=100, atk=1, def_stat=0)
    state = _state(hunter, weak)
    assert relation(weak, hunter, state=state) not in (Relation.PREDATION, Relation.SIDE_ATTACKER, Relation.FACTION_HOSTILE)
    assert has_reason_to_fight_wild(weak, hunter, state=state)


def test_the_others_report_against_the_body_is_no_reason_for_the_body():
    holder, wolf = _holder(), _reporting(_wolf(), source_id=HOLDER, affected_id=PACKMATE)
    packmate = replace(_wolf(), id=PACKMATE)
    state = _state(holder, wolf, packmate)
    assert attack_allowed(holder, wolf, False, state=state), "the blow is permitted, for the wolf's reason"
    assert not has_reason_to_fight_wild(holder, wolf, state=state)


@pytest.mark.parametrize("archetype, stats, willing", [
    ("frontier_guard", {}, True),
    ("frontier_guard", {"atk": 1, "def_stat": 0, "hp": 10, "max_hp": 10}, False),
    ("village_worker", {}, False),
], ids=["helpful_and_strong", "helpful_and_weak", "hardly_helps"])
def test_only_a_seen_attack_makes_a_body_willing_and_never_less_willing(archetype, stats, willing):
    """Nobody is willing without the seen attack. With it a body that can stand and whose kind helps is; one whose kind hardly helps stays as unwilling as one that saw nothing, not more."""
    saw_nothing = _holder(archetype, **stats)
    saw = _reporting(saw_nothing)
    utility = {name: CombatEngageScorer().score(body, _state(body, _wolf())).utility for name, body in (("nothing", saw_nothing), ("saw", saw))}
    assert utility["nothing"] == 0.0
    assert (utility["saw"] > 0.0) is willing

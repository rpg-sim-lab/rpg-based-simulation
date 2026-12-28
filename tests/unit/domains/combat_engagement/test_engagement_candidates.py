"""Who the engagement phase appraises: the same test as tactical targeting (decision 47).

TCK-20261214-TOWN-AND-BEAST-PACK-CHOOSE-TO-ENGAGE-AND-STAND-ADJACENT-BUT-EVERY-COMBAT-UPDATE-IS-REJECTED: the phase
picked candidates by faction verdict alone, so town bodies got "engage" verdicts toward wolves nobody may attack.
"""
from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace
from typing import Optional

import pytest

from src.content.common_knowledge_seed import seeded_knowledge
from src.content.repository import CatalogRepository
from src.core.builder import V2EntityBuilder
from src.core.calendar import is_night
from src.core.enums import EntityRole, Faction
from src.core.self_model import SelfModelBundle
from src.core.state import AuthoritativeState, EntityState
from src.core.updates import EntityUpdate
from src.domains.combat_engagement.phase import (
    COMBAT_RISK_BELIEF_ID,
    CombatEngagementPhase,
    opponent_subject_key,
)
from src.engine import behavior_consumers
from src.engine.appraisal import Relation
from src.engine.engagement_hold import engagement_hold_ticks
from src.engine.engagement_candidates import select_engagement_candidate
from src.engine.hostility import relation
from src.engine.spatial_query import SpatialQueryService
from tests.helpers.judgement import clock
from src.engine.power_judgement import judge_power

FACTION_OF = {"wolf": "wild_beast_pack", "human": "town_council", "goblin": "goblin_warband"}
HUNGRY = 90.0
TICK = 50
NOON = 1200  # daytime: the default world_time 0 is night, which changes what a body perceives


@pytest.fixture(scope="module", autouse=True)
def catalog() -> Iterator[CatalogRepository]:
    """The real content catalog, with behaviour consumers configured for this module."""
    repo = CatalogRepository("data/content")
    repo.load_all()
    behavior_consumers.configure_behavior_consumers(repo)
    yield repo
    behavior_consumers.reset_behavior_consumers()


def _body(eid: int, kind: str, pos: tuple[float, float], *, atk: int, hunger: float = 0.0) -> EntityState:
    return (V2EntityBuilder(eid).kind(kind).location(*pos)
            .identity(role=EntityRole.MONSTER, faction=Faction.MONSTER_HORDE,
                      properties={"species_id": kind, "faction_id": FACTION_OF[kind]})
            .combat(hp=100, max_hp=100, atk=atk, attack_range=1, readiness=100.0, alive=True)
            .lifecycle(active=True).biological(hunger=hunger).build())


def _human(eid: int = 1) -> EntityState:
    return _body(eid, "human", (10.0, 10.0), atk=3)


def _wolf(eid: int = 2, pos: tuple[float, float] = (11.0, 10.0), hunger: float = 0.0) -> EntityState:
    return _body(eid, "wolf", pos, atk=60, hunger=hunger)


def _apply(*bodies: EntityState) -> dict[int, EntityUpdate]:
    assert not is_night(NOON)
    state = AuthoritativeState(tick=TICK, world_time=NOON, seed=42, entities={b.id: b for b in bodies})
    return CombatEngagementPhase.apply(state, select_candidate=select_engagement_candidate, judge=judge_power).entity_updates


def _posture(update: Optional[EntityUpdate]) -> tuple[Optional[int], Optional[str]]:
    props = (update.property_updates or {}) if update else {}
    return props.get("last_combat_posture_target"), props.get("last_combat_posture")


def test_a_wolf_nobody_may_attack_gets_no_posture_but_its_danger_is_still_recorded() -> None:
    """A wary-of wolf informs risk belief and opponent memory only."""
    human, wolf = _human(), _wolf()
    assert relation(human, wolf, state=clock(False, TICK)) is Relation.WARY  # the setup: a danger, not a target

    updates = _apply(human, wolf)

    assert _posture(updates.get(human.id)) == (None, None)
    assert _posture(updates.get(wolf.id)) == (None, None)
    assert [b.id for b in updates[human.id].strategic.beliefs_add_or_update] == [COMBAT_RISK_BELIEF_ID]
    assert opponent_subject_key(wolf.id) in updates[human.id].cognition_bundle_set.memory.combat.opponent_stats


def test_a_real_target_farther_out_is_chosen_over_a_nearer_wolf() -> None:
    """A nearer danger does not hide an attack target."""
    human, wolf = _human(), _wolf()
    goblin = _body(3, "goblin", (13.0, 10.0), atk=3)
    assert relation(human, goblin, state=clock(False, TICK)) is Relation.FACTION_HOSTILE

    updates = _apply(human, wolf, goblin)

    target, posture = _posture(updates[human.id])
    assert target == goblin.id
    assert posture is not None


def test_a_hungry_predator_still_gets_a_posture_toward_its_prey(catalog: CatalogRepository) -> None:
    """Prey is an attack target for the hunter."""
    goblin = _body(1, "goblin", (10.0, 10.0), atk=3)
    # Predation reads what the wolf believes about goblins; a compiled world seeds that knowledge, a hand-built body has none.
    wolf = replace(_wolf(hunger=HUNGRY), self_model=SelfModelBundle(knowledge=seeded_knowledge(catalog)))
    assert relation(wolf, goblin, state=clock(False, TICK)) is Relation.PREDATION

    target, posture = _posture(_apply(goblin, wolf)[wolf.id])

    assert target == goblin.id
    assert posture is not None


def test_a_recent_hit_still_gives_the_victim_a_posture_toward_the_wolf() -> None:
    """With no other target, the creature that just hit the actor is one."""
    wolf = _wolf()
    human = _human()
    human = replace(human, combat=replace(human.combat, last_hit_tick=TICK - 2, last_hit_attackers=(wolf.id,)))

    target, posture = _posture(_apply(human, wolf)[human.id])

    assert target == wolf.id
    assert posture is not None


@pytest.mark.parametrize("past_the_hold, is_attack_target", [(0, True), (1, False)], ids=["on_the_last_tick", "one_tick_after"])
def test_a_wild_creature_that_hit_stays_a_candidate_for_the_engagement_hold(past_the_hold: int, is_attack_target: bool) -> None:
    """The fed wolf is no attack target by appraisal; after the hold it is only the danger it was before the hit."""
    wolf = _wolf()
    hit_tick = TICK - engagement_hold_ticks() - past_the_hold
    human = _human()
    human = replace(human, combat=replace(human.combat, last_hit_tick=hit_tick, last_hit_attackers=(wolf.id,)))

    chosen, attack = select_engagement_candidate(human, [wolf], state=clock(False, TICK))

    assert (chosen.id if chosen else None, attack) == (wolf.id, is_attack_target)


def test_a_real_enemy_keeps_the_posture_when_a_nearer_wolf_has_just_bitten() -> None:
    """A recent hit must not take the posture from an enemy tactical will fight."""
    wolf = _wolf()
    goblin = _body(3, "goblin", (13.0, 10.0), atk=3)
    human = _human()
    human = replace(human, combat=replace(human.combat, last_hit_tick=TICK - 2, last_hit_attackers=(wolf.id,)))

    target, posture = _posture(_apply(human, wolf, goblin)[human.id])

    assert target == goblin.id
    assert posture is not None


def test_a_recent_hit_between_two_townsfolk_gives_no_posture() -> None:
    """The recent-hit fallback is for a pair with a wild creature only."""
    victim, striker = _human(), _human(eid=3)
    striker = replace(striker, navigation=replace(striker.navigation, position=(11.0, 10.0)))
    victim = replace(victim, combat=replace(victim.combat, last_hit_tick=TICK - 2, last_hit_attackers=(striker.id,)))

    assert _posture(_apply(victim, striker).get(victim.id)) == (None, None)


def test_the_nearer_of_two_attack_targets_is_chosen_whatever_order_they_arrive_in() -> None:
    """Candidates are judged nearest first."""
    human = _human()
    near = _body(3, "goblin", (12.0, 10.0), atk=3)
    far = _body(4, "goblin", (15.0, 10.0), atk=3)

    chosen, is_attack_target = select_engagement_candidate(human, [far, near], state=clock(False, TICK))

    assert (chosen.id if chosen else None, is_attack_target) == (near.id, True)


@pytest.mark.parametrize("bystanders", [(), (_wolf(),)], ids=["nobody_near", "only_a_wary_body"])
def test_an_old_posture_is_cleared_when_there_is_no_attack_target(bystanders: tuple[EntityState, ...]) -> None:
    """An old refusal of a body must not stay on the actor and withhold a later strike on it."""
    human = _human()
    held = {**human.identity.properties, "last_combat_posture": "retreat", "last_combat_posture_target": 99}
    human = replace(human, identity=replace(human.identity, properties=held))

    props = _apply(human, *bystanders)[human.id].property_updates

    assert props == {"last_combat_posture": None, "last_combat_posture_target": None}



def test_a_dead_inactive_or_lodged_body_never_reaches_the_selector(monkeypatch: pytest.MonkeyPatch) -> None:
    """The phase filters these out itself; the spatial query is stubbed so that its own filtering cannot answer for it."""
    human = _human()
    dead, inactive, lodged, present = (_body(eid, "goblin", (10.0 + eid, 10.0), atk=3) for eid in (3, 4, 5, 6))
    dead = replace(dead, combat=replace(dead.combat, alive=False))
    inactive = replace(inactive, lifecycle=replace(inactive.lifecycle, active=False))
    lodged = replace(lodged, navigation=replace(lodged.navigation, lodged_in=1))
    bodies = (human, dead, inactive, lodged, present)
    monkeypatch.setattr(SpatialQueryService, "nearby_entities", staticmethod(lambda *_: [b.id for b in bodies]))
    offered: dict[int, list[int]] = {}

    def spy(actor: EntityState, nearby: list[EntityState], *, state: AuthoritativeState) -> tuple[None, bool]:
        offered[actor.id] = [other.id for other in nearby]
        return None, False

    state = AuthoritativeState(tick=TICK, world_time=NOON, seed=42, entities={b.id: b for b in bodies})
    CombatEngagementPhase.apply(state, select_candidate=spy, judge=judge_power)

    assert offered[human.id] == [present.id]

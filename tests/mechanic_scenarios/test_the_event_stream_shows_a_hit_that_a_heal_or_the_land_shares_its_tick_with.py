"""A hit shows in the event stream with its own damage, whatever else moves the body's health on that tick (Bible ch01, Death Attribution).

A human and a wolf are each struck once for 7, at full health, in a fight already on. In one row the struck body spends an attribute point on vitality on the same tick (a heal
of 10, larger than the hit), in another it stands on dangerous land (the drain turns the update's outcome label to HAZARD). The control is the same blow with neither.
Real kernel, default flags, seed 42, one tick; the events are the ones the kernel's own shaper call builds, asked for
NORMAL mode because the light mode keeps no non-lethal damage row.
"""
from __future__ import annotations

import dataclasses
from typing import Any, Dict, List, Tuple

import pytest

import src.observability.event_shapers as shapers
from src.observability.config import ObservabilityMode
from src.core.fight import FightOpponent, FightRecord
from src.core.state import AuthoritativeState, RegionState, TaskComponent
from src.world.environment import hazard_full_health_ticks
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import run_scenario

pytestmark = [pytest.mark.domain("observability"), pytest.mark.level("scenario"), pytest.mark.usefixtures("blows_land_at_once")]

ATTACKER, STRUCK = 1, 2
START = 20
MAX_HP = 100
STRUCK_KINDS = {"human": ("town_council", "village_worker", ("bandit_company", "bandit_cutpurse")),
                "wolf": ("wild_beast_pack", "hungry_wolf", ("town_council", "frontier_guard"))}
ROWS = ("plain", "heal", "dangerous_land")


def _scene(kind: str, row: str) -> AuthoritativeState:
    faction, archetype, (hitter_faction, hitter_archetype) = STRUCK_KINDS[kind]
    attacker = make_entity(ATTACKER, kind="human", pos=(0.0, 0.0), hp=MAX_HP, max_hp=MAX_HP, atk=13, def_stat=0, readiness=100, attack_range=1,
                           hunger=0.0, sleep_debt=0.0, properties={"faction_id": hitter_faction, "archetype_id": hitter_archetype})
    fight_on = dataclasses.replace(attacker.combat, last_attacker_id=STRUCK, last_hit_tick=START - 1, last_hit_damage=1, last_hit_attackers=(STRUCK,), last_hit_damages=(1,))
    record = FightRecord(opponents=(FightOpponent(opponent_id=STRUCK, level=1, band=None, taken=1),), started_tick=START - 1, last_blow_tick=START - 1, own_level=1, own_band=None)
    fight_on = dataclasses.replace(fight_on, fight_record=record)  # the blow it took: a body does not start on one that could eat it
    attacker = dataclasses.replace(attacker, combat=fight_on, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": STRUCK}))
    struck = make_entity(STRUCK, kind=kind, pos=(1.0, 0.0), hp=MAX_HP, max_hp=MAX_HP, atk=1, def_stat=5, readiness=0, hunger=0.0, sleep_debt=0.0,
                         properties={"faction_id": faction, "archetype_id": archetype})
    if row == "heal":
        struck = dataclasses.replace(struck, combat=dataclasses.replace(struck.combat, readiness=100),
                                     identity=dataclasses.replace(struck.identity, unspent_ap=1),
                                     task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ALLOCATE_AP", "attribute": "vitality", "amount": 1}))
    regions = {}
    if row == "dangerous_land":
        regions = {"deep": RegionState(id="deep", name="Deep", bounds=(0, 0, 10, 10), hazard_level=1.000001 * hazard_full_health_ticks() / MAX_HP,
                                       hazard_kind="ARCANE_CORRUPTION")}
    return make_state(entities=[attacker, struck], tick=START, seed=42, world_time=1200, regions=regions)


def _run(kind: str, row: str) -> Tuple[List[Any], AuthoritativeState]:
    built: List[Any] = []
    real = shapers.run_shadow_shapers

    def keep(*args: Any) -> List[Any]:
        events = real(*args[:3], ObservabilityMode.NORMAL)
        built.extend(events)
        return events

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(shapers, "run_shadow_shapers", keep)
        run = run_scenario(_scene(kind, row), ticks=1, observe=lambda s: None)
    return built, run.final_state


def _about_the_struck_body(events: List[Any]) -> Dict[str, List[Any]]:
    found: Dict[str, List[Any]] = {}
    for event in events:
        if event.entity_id == STRUCK and event.event_type in ("combat_damage", "combat_initiated", "hazard_drain_applied"):
            found.setdefault(event.event_type, []).append((event.payload.get("attacker_id"), event.payload.get("damage")))
    return found


@pytest.fixture(scope="module", params=STRUCK_KINDS)
def rows(request: pytest.FixtureRequest) -> Dict[str, Tuple[Dict[str, List[Any]], int]]:
    out = {}
    for row in ROWS:
        events, final = _run(request.param, row)
        out[row] = (_about_the_struck_body(events), final.entities[STRUCK].combat.hp)
    return out


def test_the_scene_does_what_each_row_says(rows) -> None:
    plain_hp = rows["plain"][1]
    assert plain_hp < MAX_HP < plain_hp + 10
    assert rows["heal"][1] == plain_hp + 10  # the heal is larger than the hit
    assert rows["dangerous_land"][1] < plain_hp


@pytest.mark.parametrize("row", ("heal", "dangerous_land"))
def test_the_hit_shows_as_it_does_without_the_heal_or_the_land(rows, row: str) -> None:
    control, events = rows["plain"][0], rows[row][0]
    assert control["combat_initiated"] == [(ATTACKER, None)]
    assert control["combat_damage"] == [(ATTACKER, 7)]
    assert events.get("combat_initiated") == control["combat_initiated"]
    assert events.get("combat_damage") == control["combat_damage"]
    assert ("hazard_drain_applied" in events) == (row == "dangerous_land")

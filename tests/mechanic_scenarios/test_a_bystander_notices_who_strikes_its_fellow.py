"""An intruder that strikes a body's fellow is a danger to that body, though it never touches it (ch04, "Whom a body goes to fight").

Real kernel ticks, default flags. The bystander stands beside its fellow; the intruder, far the stronger (a weaker body does not start on a stronger one),
is striking the fellow. The bystander and its fellow neither step nor strike, so both stay at the report's place.
MAIN    from the tick the bystander learns of the attack it holds the report to the end of the window and lists the intruder as hostile.
CONTROL the same three bodies with the intruder held still too and nobody struck: no report, not listed, no reaction.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content_semantics.faction import get_faction_semantics_service
from src.core.builder import V2EntityBuilder
from src.core.held_intent import HeldAction
from src.core.state import AuthoritativeState, RegionState, TaskComponent
from src.engine.perceived_neighbours import perceived_hostiles
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.held_still import neither_steps_nor_strikes
from tests.helpers.scenario import run_scenario

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("scenario")]

START, TICKS = 117, 25
BYSTANDER, INTRUDER, FELLOW = 1, 2, 3
REACTIONS = {HeldAction.FLEE, HeldAction.KEEP_AWAY, HeldAction.STRIKE}
SCENES = [pytest.param(("wolf", "wild_beast_pack"), ("human", "town_council"), id="wolf"),
          pytest.param(("lizardfolk", "swamp_tribe"), ("human", "merchant_league"), id="lizardfolk")]


def _body(eid, who, at, *, hp=100, atk=10):
    species, faction_id = who
    bucket = get_faction_semantics_service().get_legacy_faction_bucket(faction_id)
    return (V2EntityBuilder(eid).kind(species).location(*at).identity(faction=bucket, properties={"species_id": species, "faction_id": faction_id})
            .lifecycle(active=True).inventory(gold=0)
            .combat(hp=hp, max_hp=hp, atk=atk, attack_range=1, alive=True, readiness=100.0, readiness_speed=10.0).build())


def _run(kind, stranger, *, striking):
    """Per tick: (the bystander holds a report naming the intruder, lists it as hostile, its held action, the fellow's hp)."""
    bystander = neither_steps_nor_strikes(_body(BYSTANDER, kind, (21.0, 21.0)))  # it stays where the report is
    fellow = neither_steps_nor_strikes(_body(FELLOW, kind, (21.0, 20.0), hp=500, atk=2))
    intruder = _body(INTRUDER, stranger, (20.0, 20.0), hp=1000, atk=30)
    if striking:
        intruder = replace(intruder, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": FELLOW}),
                           combat=replace(intruder.combat, last_attacker_id=FELLOW, last_hit_tick=START - 1, last_hit_damage=1,
                                          last_hit_attackers=(FELLOW,), last_hit_damages=(1,)))
        fellow = replace(fellow, combat=replace(fellow.combat, last_attacker_id=INTRUDER, last_hit_tick=START - 1, last_hit_damage=8,
                                                last_hit_attackers=(INTRUDER,), last_hit_damages=(8,)))
    else:
        intruder = neither_steps_nor_strikes(intruder)
    state = AuthoritativeState(tick=START, seed=42, entities={b.id: b for b in (bystander, intruder, fellow)}, world_time=DAY_WORLD_TIME,
                               regions={"field": RegionState(id="field", name="Field", bounds=(0, 0, 60, 60))})

    def _row(now):
        me = now.entities[BYSTANDER]
        intent = me.task.held_intent
        return (any(r.source_id == INTRUDER for r in me.cognition.memory.dangers),
                INTRUDER in [b.id for b in perceived_hostiles(me, now)],
                None if intent is None else intent.action,
                now.entities[FELLOW].combat.hp)

    return run_scenario(state, ticks=TICKS, trace=_row, observe=_row, flags={"no_frame_pacing": True, "no_replay": True}).trace


@pytest.mark.parametrize("kind,stranger", SCENES)
def test_the_bystander_keeps_the_report_and_lists_who_strikes_its_fellow(kind, stranger):
    rows = _run(kind, stranger, striking=True)
    hps = [hp for *_, hp in rows]
    assert hps[-1] < 500, f"setup: no blow landed during the run, hp {hps}"
    first = next((i for i, row in enumerate(rows) if row[0]), None)
    assert first is not None, "the bystander never learnt of the attack"
    assert all(row[0] for row in rows[first:]), f"the report ended on arrival: {[row[0] for row in rows]}"
    assert all(row[1] for row in rows[first:]), f"the attacker is not noticed: {[row[1] for row in rows]}"


@pytest.mark.parametrize("kind,stranger", SCENES)
def test_control_the_same_intruder_idle_is_no_danger(kind, stranger):
    rows = _run(kind, stranger, striking=False)
    assert not any(reported or listed for reported, listed, *_ in rows)
    assert not {action for _, _, action, _ in rows} & REACTIONS

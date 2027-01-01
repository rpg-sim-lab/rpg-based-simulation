"""Real kernel: gathering from a node runs on the action record (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING), for two kinds, each case with its control."""
from dataclasses import replace

import pytest

from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.state import EntityState
from tests.helpers import act_proposal_scenes as S
from tests.helpers.scenario import run_scenario
from tests.helpers.swing import one_tick_swings

NODE_ID = 10000
TICKS = 20
BAR = 40.0
KINDS = ("human", "orc")


def _gatherer(kind: str, pos, *, strength: int = 5, hp: int = 100) -> EntityState:
    one = (V2EntityBuilder(1).kind(kind).location(*pos).identity(faction=Faction.HERO_GUILD)
           .combat(hp=hp, max_hp=100, atk=5, def_stat=0, readiness=BAR, attack_range=1).lifecycle(active=True).build())
    one = replace(one, attributes=replace(one.attributes, strength=strength))
    return S.with_task(one, {"action": "INTERACT", "target_id": NODE_ID})


def _scene(kind: str, *, strength: int = 5, hp: int = 100, foe_atk=None, working: bool = False):
    world = S.world()
    node = replace(world.resource_nodes[NODE_ID], kind="wood_node", yields_item="wood", required_ticks=TICKS, remaining_charges=1, max_charges=1)
    pos = (float(node.position[0]), float(node.position[1]))
    bodies = {1: _gatherer(kind, pos, strength=strength, hp=hp)}
    if working:  # a hit stops a running action; a start in the tick of the hit is not stopped
        record = ActionRecord(action="harvest_heavy", target=ActionTarget(TargetSort.NODE, NODE_ID), since_tick=0, until_tick=100)
        bodies[1] = replace(bodies[1], action=record, task=replace(bodies[1].task, payload={}))
    if foe_atk is not None:
        foe = (V2EntityBuilder(2).kind("goblin").location(pos[0] + 1.0, pos[1]).identity(faction=Faction.MONSTER_HORDE)
               .combat(hp=500, max_hp=500, atk=foe_atk, def_stat=0, readiness=100.0, attack_range=1).lifecycle(active=True).build())
        bodies[2] = S.with_task(foe, {"action": "ATTACK", "target_id": 1})
    return replace(world, entities=bodies, resource_nodes={NODE_ID: node}, ground_items={}, corpses={})


def _rows(state, ticks: int):
    """Per tick: (record or None, wood carried, readiness, hp, position) of body 1."""
    rows = []

    def seen(now):
        one = now.entities[1]
        rows.append((one.action, sum(s.quantity for s in one.inventory.items if s.item_id == "wood"), one.combat.readiness, one.combat.hp, one.navigation.position))

    run_scenario(state, ticks=ticks, observe=seen, trace=seen)
    return rows[:ticks]


@pytest.mark.parametrize("kind", KINDS)
def test_gathering_ends_after_the_rows_ticks_and_a_stronger_body_is_sooner(kind):
    weak, strong = _rows(_scene(kind, strength=5), TICKS + 1), _rows(_scene(kind, strength=15), TICKS + 1)

    def first_wood(rows):
        return next((n for n, row in enumerate(rows, 1) if row[1] >= 1), None)

    assert (first_wood(weak), first_wood(strong)) == (TICKS, TICKS - 2), "10 points above 5 save 10 % of 20 ticks"
    assert [row[0] is not None for row in weak[:TICKS]] == [True] * (TICKS - 1) + [False]
    assert {row[2] for row in weak[:TICKS]} == {BAR}, "the bar stands while the work lasts"


@pytest.mark.parametrize("kind", KINDS)
def test_a_hard_hit_stops_it_and_a_small_one_does_not(kind):
    # Blows land at once: with a real swing the gatherer sees it coming and leaves its work before either blow lands (seen in the run), so how hard the
    # hit is would no longer be asked.
    with one_tick_swings():
        hard, small = _rows(_scene(kind, foe_atk=40, working=True), 2), _rows(_scene(kind, foe_atk=2, working=True), 2)

    for rows, stopped in ((hard, True), (small, False)):
        hit = next(n for n, row in enumerate(rows) if row[3] < 100)
        assert (rows[hit][0] is None) is stopped, rows


@pytest.mark.parametrize("kind", KINDS)
def test_a_gatherer_that_leaves_steps_in_the_tick_it_stops(kind):
    rows = _rows(_scene(kind, hp=30, foe_atk=4), 12)

    start = rows[0][4]
    moved = next((n for n, row in enumerate(rows) if row[4] != start), None)
    assert moved is not None, "a badly hurt body that is being hit leaves"
    assert rows[moved][0] is None and rows[moved][1] == 0

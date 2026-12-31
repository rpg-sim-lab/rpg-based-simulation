"""TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING, through the real kernel: what happens to a body that is at its work, each case with its control.

Staged, and named where used: health and debt set between two ticks (a light blow, a collapse), records written by hand (two bodies at one tree), a task written before
every tick (the strike after work). Everything else is the kernel's own."""
from __future__ import annotations

from dataclasses import replace
from math import floor

import pytest

from src.config.profiles import PROD_SMALL
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.state import AuthoritativeState, TaskComponent
from src.engine.action_apply import idle_unknown_actions
from src.engine.action_wake import action_woken
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.checkpoint_schema import dump_with_schema
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.engine.sleep_debt import SLEEP_DEBT
from src.platform.rng import DeterministicRNG
from tests.helpers.chosen_fight import choosing
from tests.helpers.entities import make_entity
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.helpers.scenario import DEFAULT_FLAGS, DEFAULT_SEED
from tests.mechanic_scenarios import test_a_shift_stopped_halfway_pays_its_part as shift
from tests.mechanic_scenarios import test_gathering_takes_the_rows_ticks as gather
from tests.unit.engine.test_checkpoint_old_interaction import _load

KINDS = gather.KINDS
TICKS = gather.TICKS
NODE_ID = gather.NODE_ID


def _kernel(state: AuthoritativeState) -> Kernel:
    return Kernel(profile=PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state=state, rng=DeterministicRNG(DEFAULT_SEED),
                  flags=dict(DEFAULT_FLAGS), governor=PinnedNormalGovernor(), executor=LocalSequentialExecutor())


def _wood(state: AuthoritativeState, who: int = 1) -> int:
    return sum(s.quantity for s in state.entities[who].inventory.items if s.item_id == "wood")


def _change(kernel: Kernel, who: int = 1, **parts) -> None:
    """Writes parts of one body between two ticks (the staged numbers of a scene)."""
    one = replace(kernel.state.entities[who], **parts)
    kernel._state = replace(kernel.state, entities={**kernel.state.entities, who: one})


# ------------------------------------------------------------------------------------------------- light blows
def _gathering_under_blows(kind: str, blow_ticks: tuple) -> tuple:
    """(tick the wood arrived, ticks on which a blow woke the body). Each blow is 4 of 100 health, staged: health and the hit tick are written before the tick."""
    kernel = _kernel(gather._scene(kind))
    woken, arrived = [], None
    try:
        for n in range(1, TICKS + 6):
            if n in blow_ticks:
                one = kernel.state.entities[1]
                _change(kernel, combat=replace(one.combat, hp=one.combat.hp - 4, last_hit_tick=kernel.state.tick - 1))
                if action_woken(kernel.state.entities[1], kernel.state, threat_every=2):
                    woken.append(n)
            kernel.tick_once()
            if arrived is None and _wood(kernel.state):
                arrived = n
    finally:
        kernel.shutdown()
    return arrived, tuple(woken)


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("blows", [(4,), (4, 5, 6, 7, 8)], ids=["one_light_blow", "five_in_five_ticks"])
def test_light_blows_wake_it_and_it_goes_on_to_bring_the_thing_in(kind, blows):
    assert _gathering_under_blows(kind, blows) == (TICKS, blows), "it looks up at each blow and, with nothing better to do, finishes on time"
    assert _gathering_under_blows(kind, ()) == (TICKS, ())  # control


# ------------------------------------------------------------------------------------------------- collapse
@pytest.mark.parametrize("kind", KINDS)
def test_a_gatherer_that_collapses_stops_and_keeps_nothing(kind):
    def run(collapses: bool):
        kernel = _kernel(gather._scene(kind))
        try:
            for n in range(1, TICKS + 2):
                if collapses and n == 8:  # staged: the debt is put on the collapse line
                    one = kernel.state.entities[1]
                    _change(kernel, biological=replace(one.biological, sleep_debt=SLEEP_DEBT.collapse_line))
                kernel.tick_once()
                if collapses and n == 8:
                    assert kernel.state.entities[1].action is None
            return _wood(kernel.state)
        finally:
            kernel.shutdown()

    assert (run(True), run(False)) == (0, 1), "the row says the part done is lost"


@pytest.mark.parametrize("species", shift.KINDS)
def test_a_worker_that_collapses_halfway_is_paid_its_part(species):
    def run(collapses: bool) -> int:
        kernel = shift._kernel(shift._state(species))
        try:
            record = shift._started(kernel)
            for _ in range(205):
                if collapses and kernel.state.tick == record.since_tick + 100:
                    one = kernel.state.entities[1]
                    _change(kernel, biological=replace(one.biological, sleep_debt=SLEEP_DEBT.collapse_line))
                kernel.tick_once()
                if kernel.state.entities[1].action is None:
                    break
            return kernel.state.entities[1].inventory.gold
        finally:
            kernel.shutdown()

    assert (run(True), run(False)) == (3, 6), "the row says the part done counts"


# ------------------------------------------------------------------------------------------------- two at one tree
def _two_at_one_tree(kind: str, since: dict) -> tuple:
    """Two bodies on one node with one charge, their records written by hand (``since``: who started how long ago); both end on the same tick."""
    base = gather._scene(kind)
    first = base.entities[1]
    until = 10 + 5
    bodies = {}
    for who, ago in since.items():
        record = ActionRecord("harvest_heavy", ActionTarget(TargetSort.NODE, NODE_ID), since_tick=10 - ago, until_tick=until)
        bodies[who] = replace(first, id=who, action=record, task=TaskComponent(work_kind="ENTITY_ACT", payload={}))
    kernel = _kernel(replace(base, tick=10, entities=bodies))
    try:
        for _ in range(10):
            kernel.tick_once()
            if any(e.action is None for e in kernel.state.entities.values()):
                break
        now = kernel.state.entities
        return tuple((_wood(kernel.state, who), now[who].action is None, now[who].task.payload.get("ended_action")) for who in (1, 2))
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("kind", KINDS)
def test_of_two_at_one_tree_the_earlier_starter_gets_the_thing_and_the_other_is_free_at_once(kind):
    assert _two_at_one_tree(kind, {1: 1, 2: 4}) == ((0, True, "target_gone"), (1, True, "action_ended"))
    assert _two_at_one_tree(kind, {1: 4, 2: 1}) == ((1, True, "action_ended"), (0, True, "target_gone"))  # control: the starts swapped


# ------------------------------------------------------------------------------------------------- the bar after work
def _ticks_to_strike(kind: str, working: bool) -> int:
    """Ticks from a foe standing beside the body to its first strike (its bar empties). ``working``: the foe comes when the work ends; else at once, to an idle twin.
    Staged: the foe is added between two ticks, and the order to strike is written before every tick from then on."""
    base = gather._scene(kind)
    if not working:
        one = base.entities[1]
        base = replace(base, entities={1: replace(one, task=TaskComponent(work_kind="ENTITY_ACT", payload={}))})
    kernel = _kernel(base)
    try:
        if working:
            for _ in range(TICKS):
                kernel.tick_once()
            assert kernel.state.entities[1].action is None and _wood(kernel.state) == 1
        assert kernel.state.entities[1].combat.readiness == gather.BAR, "the twins have the same bar when the foe comes"
        pos = kernel.state.entities[1].navigation.position
        foe = (V2EntityBuilder(2).kind("goblin").location(pos[0] + 1.0, pos[1]).identity(faction=Faction.MONSTER_HORDE)
               .combat(hp=500, max_hp=500, atk=0, def_stat=0, readiness=0.0, attack_range=1).lifecycle(active=True).build())
        kernel._state = replace(kernel.state, entities={**kernel.state.entities, 2: foe})
        for n in range(1, 30):
            before = kernel.state.entities[1].combat.readiness
            _change(kernel, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": 2}))
            kernel.tick_once()
            if kernel.state.entities[1].combat.readiness < before:
                return n
        raise AssertionError("it never struck")
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("kind", KINDS)
def test_no_blow_comes_from_a_bar_that_filled_during_work(kind):
    idle = _ticks_to_strike(kind, working=False)
    assert idle > 1, "a bar filled during the work would strike at once"
    assert _ticks_to_strike(kind, working=True) >= idle


# ------------------------------------------------------------------------------------------------- save and load
def _onwards(state: AuthoritativeState, ticks: int) -> list:
    kernel = _kernel(state)
    try:
        seen = []
        for _ in range(ticks):
            kernel.tick_once()
            seen.append((CanonicalStateHasher.get_hash(kernel.state), _wood(kernel.state)))
        return seen
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("kind", KINDS)
def test_saved_and_loaded_in_the_middle_of_an_action_it_ends_the_same_tick_for_tick(kind):
    kernel = _kernel(gather._scene(kind))
    try:
        for _ in range(7):
            kernel.tick_once()
        middle = kernel.state
    finally:
        kernel.shutdown()
    assert middle.entities[1].action is not None
    loaded = _load(*dump_with_schema(middle))
    idle_unknown_actions(loaded)

    undisturbed = _onwards(middle, TICKS)
    assert [wood for _, wood in undisturbed][TICKS - 8] == 1
    assert _onwards(loaded, TICKS) == undisturbed
    dropped = replace(loaded, entities={1: replace(loaded.entities[1], action=None)})  # control: a load that lost the record ends otherwise
    assert _onwards(dropped, TICKS) != undisturbed


# ------------------------------------------------------------------------------------------------- a cry during a shift
WORKER, ALLY, BANDIT = 1, 2, 3
#: Two kinds of person who defend their own side: every archetype that declares a ``defend_weight`` is human.
DEFENDERS = {"frontier_guard": "town_council", "adventurer_hero": "hero_guild"}


def _person(who: int, faction: str, archetype: str, pos: tuple, *, hp: int, atk: int, readiness: int):
    return make_entity(who, kind="human", pos=pos, hp=hp, max_hp=hp, atk=atk, def_stat=2, readiness=readiness, attack_range=1,
                       properties={"faction_id": faction, "archetype_id": archetype})


def _shift_with_a_cry(archetype: str, raid: bool) -> tuple:
    """(coins, ticks of the shift done when it ended, how far the worker stood from the ally's place 30 ticks later). ``raid``: a bandit falls on one of the
    worker's own side, eleven tiles off and at night, after 100 ticks of the shift."""
    faction = DEFENDERS[archetype]
    base = shift._state("human")
    worker = _person(WORKER, faction, archetype, (5.0, 6.0), hp=120, atk=12, readiness=100)
    worker = replace(worker, task=base.entities[WORKER].task)
    kernel = shift._kernel(replace(base, entities={WORKER: worker}, world_time=0))
    try:
        record = shift._started(kernel)
        done = None
        for _ in range(235):
            if kernel.state.tick == record.since_tick + 100 and raid:
                ally = _person(ALLY, faction, "village_worker", (16.0, 6.0), hp=400, atk=1, readiness=0)
                bandit = choosing(_person(BANDIT, "bandit_company", "bandit_cutpurse", (17.0, 6.0), hp=70, atk=10, readiness=100), ALLY)
                kernel._state = replace(kernel.state, entities={**kernel.state.entities, ALLY: ally, BANDIT: bandit})
            before = kernel.state.tick
            kernel.tick_once()
            if done is None and kernel.state.entities[WORKER].action is None:
                done = before - record.since_tick
            if done is not None and before - record.since_tick >= done + 30:
                break
        one = kernel.state.entities[WORKER]
        return one.inventory.gold, done, abs(one.navigation.position[0] - 16.0)
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("archetype", DEFENDERS)
def test_a_worker_who_hears_one_of_its_own_cry_goes_to_help_and_is_paid_its_part(archetype):
    coins, done, away = _shift_with_a_cry(archetype, raid=True)

    assert done is not None and 100 <= done < 130, f"it left soon after the cry, at {done} ticks"
    assert coins == floor(6 * done / 200), "paid the part done"
    assert away < 8.0, f"it went towards the cry: {away} tiles away"
    assert _shift_with_a_cry(archetype, raid=False)[:2] == (6, 199)  # control: no cry, it works to the end

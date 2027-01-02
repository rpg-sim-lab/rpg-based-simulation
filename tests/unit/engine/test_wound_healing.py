"""Wounds heal with time, in the passive step of the apply path (TCK-20270102-WOUNDS-HEAL-IN-KINDS, Bible ch01 section 6).

A wound grows one healed tick a simulation tick, two asleep or resting, and leaves at its row's ``heal_ticks``; a deep one leaves a scar and a body holds at most the
settings' number of scars. What comes back raises the largest health only."""
from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

import pytest

import src.content.wound_kinds as wound_reader
from src.content.wound_kinds import row_of, wound_kinds
from src.core.builder import V2EntityBuilder
from src.core.models.inventory import EquipSlot, ItemStack
from src.core.state import AuthoritativeState, EntityState, ScarState, WoundState
from src.core.updates import CombatUpdate, EntityUpdate, IdentityUpdate, InventoryUpdate, StateUpdate, WoundUpdate
from src.engine.apply import ApplyPath, _recompute_derived_stats
from src.engine.cadence import SystemCadence
from src.engine.natural_healing import heal_period
from src.engine.rpg_depth import WoundService
from src.engine.starvation import STARVING_LINE
from src.engine.wound_healing import heal_wounds
from src.observability.event_extractor import EventExtractor

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]

SWORD = "iron_sword"


def _wound(kind: str = "cut", share: float = 0.3, wound_id: str = "w1", left: int | None = None) -> WoundState:
    """A fresh wound of ``kind``; ``left`` is how many ticks of healing it still needs."""
    wound = WoundService.create_wound(row_of(kind), share, 0, wound_id)
    return wound if left is None else replace(wound, healed_ticks=row_of(kind).heal_ticks - left)


def _body(*wounds: WoundState, scars: tuple = (), sword: bool = False) -> EntityState:
    """A human whose stats are those of its wounds, scars and gear."""
    body = V2EntityBuilder(1).kind("human").combat(hp=50, max_hp=100).lifecycle(active=True).build()
    body = replace(body, combat=replace(body.combat, wounds=wounds, scars=scars))
    if sword:
        body = replace(body, equipment=replace(body.equipment, slots={EquipSlot.MAIN_HAND: SWORD}),
                       inventory=replace(body.inventory, items=[ItemStack(SWORD, 1)]))
    changes: dict = {}
    _recompute_derived_stats(body, changes, False, 0)
    return ApplyPath._fast_replace_entity(body, changes)


def _asleep(body: EntityState) -> EntityState:
    return replace(body, task=replace(body.task, work_kind="ENTITY_ACT", payload={"action": "SLEEP"}))


def _tick(body: EntityState, cadence: int = 1, **update: object) -> EntityState:
    state = AuthoritativeState(tick=1, seed=1, entities={1: body})
    updates = {1: EntityUpdate(entity_id=1, **update)} if update else {}
    return ApplyPath.apply_generation(state, StateUpdate(entity_updates=updates), 2 * cadence, None, SystemCadence(lifecycle=cadence)).entities[1]


def _ticks_until_healed(body: EntityState, cadence: int = 1) -> int:
    passes = 0
    while body.combat.wounds:
        body = _tick(body, cadence)
        passes += 1
        assert passes <= 100, "setup: the wound should be close to healed"
    return passes * cadence


@pytest.mark.parametrize("cadence", [1, 10])
def test_a_wound_heals_one_tick_a_tick_whatever_the_cadence_of_the_pass(cadence: int) -> None:
    body = _body(_wound())
    assert _tick(body, cadence).combat.wounds[0].healed_ticks == cadence
    assert _ticks_until_healed(_body(_wound(left=20)), cadence) == 20


def test_a_sleeping_body_needs_half_the_ticks() -> None:
    assert wound_kinds().rest_factor == 2
    assert _ticks_until_healed(_asleep(_body(_wound(left=20)))) == 10


def test_one_rest_factor_in_the_data_holds_for_wounds_and_for_health(monkeypatch: pytest.MonkeyPatch) -> None:
    body = _asleep(_body(_wound()))
    period = heal_period(100, True, 1.0)
    quick = wound_kinds().model_copy(update={"rest_factor": 4})
    monkeypatch.setattr(wound_reader, "warmed_catalog", lambda: SimpleNamespace(wound_kinds={quick.id: quick}))

    assert _tick(body).combat.wounds[0].healed_ticks == 4
    assert heal_period(100, True, 1.0) * 2 == period


def test_two_wounds_that_end_on_one_tick_leave_together() -> None:
    after = _tick(_body(_wound(wound_id="a", left=1), _wound("deep_wound", 0.6, "b", left=1)))

    assert after.combat.wounds == () and [s.id for s in after.combat.scars] == ["s_b"]
    assert after.combat.max_hp == _body().combat.max_hp - int(after.combat.scars[0].max_hp_penalty)
    assert after.combat.atk == pytest.approx(_body().combat.atk - after.combat.scars[0].atk_penalty)


def test_the_stats_return_and_current_health_does_not_change() -> None:
    whole, body = _body(), _body(_wound(left=1))
    after = _tick(body)

    assert after.combat.wounds == () and after.combat.scars == ()
    assert (after.combat.atk, after.combat.def_stat, after.combat.max_hp) == (whole.combat.atk, whole.combat.def_stat, whole.combat.max_hp)
    assert after.combat.max_hp > body.combat.max_hp
    assert after.combat.hp == _tick(_body()).combat.hp  # the passive pass alone, no health for the wound


def test_it_heals_at_full_health_and_while_starving_but_not_when_dead() -> None:
    full = _body(_wound())
    full = replace(full, combat=replace(full.combat, hp=full.combat.max_hp))
    starving = replace(_body(_wound()), biological=replace(_body().biological, hunger=STARVING_LINE))
    dead = replace(_body(_wound()), combat=replace(_body(_wound()).combat, hp=0, alive=False))

    assert _tick(full).combat.wounds[0].healed_ticks == 1
    assert _tick(starving).combat.wounds[0].healed_ticks == 1
    assert _tick(dead).combat.wounds[0].healed_ticks == 0


@pytest.mark.parametrize("ending", [CombatUpdate(damage_taken=50), CombatUpdate(alive_set=False)])
def test_no_wound_heals_in_a_tick_whose_losses_end_the_body(ending: CombatUpdate) -> None:
    after = _tick(_body(_wound(left=1)), combat=ending)
    assert [w.id for w in after.combat.wounds] == ["w1"]


def test_a_wound_added_this_tick_starts_on_the_next() -> None:
    after = _tick(_body(_wound(wound_id="old")), wound_update=WoundUpdate(wounds_add=[_wound(wound_id="new")]))
    assert {w.id: w.healed_ticks for w in after.combat.wounds} == {"old": 1, "new": 0}


def test_a_level_up_on_the_healing_tick_gives_no_health_for_the_wound() -> None:
    body = _body(_wound("cut", 0.9, left=1))
    level = IdentityUpdate(evolution_level_set=body.identity.evolution_level + 1)
    healed, unhurt = _tick(body, identity=level), _tick(_body(), identity=level)

    assert healed.combat.max_hp == unhurt.combat.max_hp
    assert healed.combat.hp - body.combat.hp == unhurt.combat.hp - _body().combat.hp


def test_a_worn_thing_that_leaves_the_bag_comes_off_on_a_healing_tick() -> None:
    body = _body(_wound(left=1), sword=True)
    after = _tick(body, inventory=InventoryUpdate(items_remove=[ItemStack(SWORD, 1)]))

    assert not after.equipment.slots and not after.combat.wounds
    assert after.combat.atk == _body().combat.atk


def test_only_a_deep_wound_leaves_a_scar_of_its_share() -> None:
    wounds, scars, left = heal_wounds([_wound("bruise", 0.6, "b"), _wound("cut", 0.6, "c"), _wound("deep_wound", 0.6, "d")], (), 10**6, 7)

    assert left and wounds == ()
    assert scars == (ScarState(id="s_d", wound_kind="deep_wound", tick_created=7, atk_penalty=0.54, def_penalty=0.36, max_hp_penalty=1.8),)


def test_a_wound_still_healing_stays_beside_one_that_leaves() -> None:
    wounds, scars, left = heal_wounds([_wound(wound_id="a", left=5), _wound(wound_id="b", left=6)], (), 5, 1)
    assert left and [w.id for w in wounds] == ["b"] and scars == ()


def test_above_the_most_scars_the_weakest_goes_then_the_older_then_the_smaller_id() -> None:
    def scar(name: str, atk: float, tick: int) -> ScarState:
        return ScarState(id=name, wound_kind="deep_wound", tick_created=tick, atk_penalty=atk)

    assert wound_kinds().most_scars == 5
    strong = [scar(f"strong{i}", 2.0, 1) for i in range(4)]
    for extra, gone in (([scar("weak", 0.1, 9), scar("mid", 1.0, 1)], "weak"), ([scar("new", 1.0, 2), scar("old", 1.0, 1)], "old"),
                        ([scar("b", 1.0, 1), scar("a", 1.0, 1)], "a")):
        kept = heal_wounds((), strong + extra, 1, 10)[1]
        assert [s.id for s in kept] == [s.id for s in strong + extra if s.id != gone]


def test_each_event_is_written_once() -> None:
    body = _body(_wound("deep_wound", 0.6, left=2))
    states = [body]
    for _ in range(4):
        states.append(_tick(states[-1]))
    events = [e.event_type for before, after in zip(states, states[1:])
              for e in EventExtractor().extract(AuthoritativeState(tick=1, seed=1, entities={1: before}),
                                                AuthoritativeState(tick=2, seed=1, entities={1: after}), None, mode=None)]

    assert events.count("wound_healed") == 1 and events.count("scar_gained") == 1

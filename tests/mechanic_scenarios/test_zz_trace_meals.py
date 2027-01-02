"""Temporary trace, removed by a later commit: meals of the followed body and of the resting lodger."""
from dataclasses import replace

from src.core.inventory import ItemStack
from tests.helpers.entities import stack
from tests.helpers.scenario import run_scenario
from tests.mechanic_scenarios import test_a_body_that_backs_off_keeps_its_course as back
from tests.unit.engine.lodging_kernel import REACH, hero, kernel


def _meal(e):
    a = e.action
    return None if a is None else (a.action, a.since_tick, a.until_tick)


def test_trace():
    out = []
    for kind in back.KINDS:
        state = back._world(back._keeping_away(back._errand(back._person(back.SUBJECT, kind, back.HOME, hunger=back.HIGH_HUNGER, items=[stack("travel_ration", back.MEALS)]), (0.0, 0.0))), back._wolf(back.NEED_GAP))
        rows = run_scenario(state, ticks=back.TICKS, observe=back._turn, trace=lambda s: (s.tick, _meal(s.entities[back.SUBJECT]), back._turn(s))).trace
        seen = [(t, m, turn.held and turn.held.name, turn.food, turn.gap) for t, m, turn in rows]
        out.append((kind, [r for r, p in zip(seen, [None, *seen]) if p is None or r[1:4] != p[1:4]]))
    for beds in (1, 0):
        h = hero(1, REACH[0], debt=90.0, action="REST")
        h = replace(h, biological=replace(h.biological, hunger=97.0), inventory=replace(h.inventory, items=[ItemStack(item_id="travel_ration", quantity=3)]))
        k = kernel([h], beds=beds)
        rows = []
        try:
            for _ in range(60):
                k.tick_once()
                e = k._state.entities[1]
                rows.append((k._state.tick, e.task.payload.get("action"), _meal(e), sum(s.quantity for s in e.inventory.items), int(e.biological.hunger), e.navigation.lodged_in))
        finally:
            k.shutdown()
        out.append((f"beds={beds}", [r for r, p in zip(rows, [None, *rows]) if p is None or (r[1], r[2], r[3], r[5]) != (p[1], p[2], p[3], p[5])]))
    raise AssertionError("".join(f"\n{name}\n " + " ".join(str(r) for r in rs) for name, rs in out))

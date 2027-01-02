"""Temporary trace of the red meal scenes; a later commit removes it."""
from dataclasses import replace

import pytest

from src.core.inventory import ItemStack
from tests.mechanic_scenarios import test_a_body_that_backs_off_keeps_its_course as off
from tests.mechanic_scenarios import test_a_decaying_body_leaves_its_goods as decay
from tests.mechanic_scenarios import test_a_hungry_sleeper_gets_up_to_eat as sleeper
from tests.mechanic_scenarios import test_hunting_kill_to_meat as hunt
from tests.unit.engine.lodging_kernel import REACH, hero, kernel


def _of(e, tick):
    project = e.strategic.projects.get(e.strategic.current_project_id or "")
    rec = None if e.action is None else f"{e.action.action}@{e.action.since_tick}"
    pay = {k: v for k, v in e.task.payload.items() if k in ("action", "ended_action", "reason", "item_id")}
    what = None if project is None else f"{getattr(project.kind, 'value', project.kind)}/{getattr(project.status, 'value', project.status)}"
    return f"{tick}:L{e.navigation.lodged_in} at{tuple(int(c) for c in e.navigation.position)} g{e.inventory.gold} h{e.biological.hunger:.0f} d{e.biological.sleep_debt:.0f} {pay} {rec} {what}"


def _changes(rows, limit=30):
    """The rows whose part after the numbers differs from the row before."""
    kept, last = [], None
    for row in rows:
        head, rest = row.split(" h", 1)
        key = (head.split(":", 1)[1].split(" at")[0], head.split(" g")[1], rest.split(" ", 2)[2])
        if key != last:
            kept.append(row)
        last = key
    return " | ".join(kept[:limit])


def _lodger():
    state = sleeper._staged("human", lodges=True, bed="inn", hunger=sleeper.PRESSING, food=False, debt=sleeper.TIRED, gold=3 * sleeper.REST_PRICE_GOLD)
    return run_rows(kernel_of=lambda: state, ticks=100)


def run_rows(kernel_of, ticks):
    from src.config.profiles import PROD_SMALL  # noqa: F401
    rows = []
    sleeper.run_with_control(kernel_of, ticks=ticks, observe=lambda s: None, trace=lambda s: rows.append(_of(s.entities[1], s.tick)),
                             stage_treatment=lambda s: s, stage_control=lambda s: s, check_setup=lambda s, a: True)
    return rows[:ticks]


def _compare(beds):
    h = hero(1, REACH[0], debt=90.0, action="REST")
    h = replace(h, biological=replace(h.biological, hunger=97.0), inventory=replace(h.inventory, items=[ItemStack(item_id="travel_ration", quantity=3)]))
    k = kernel([h], beds=beds)
    rows = []
    try:
        for _ in range(45):
            k.tick_once()
            rows.append(_of(k._state.entities[1], k._state.tick))
    finally:
        k.shutdown()
    return _changes(rows)


def _hunt():
    rows, prey_id = hunt._run(hunt._stage(hunger=hunt.HUNGRY, gap=1.0), ticks=hunt.WINDOW + 60)
    out, last = [], None
    for r in rows:
        meat = [dict(v).get("raw_meat", 0) for k, v in r["corpses"].items()]
        key = (r["meal"], tuple(meat), r["prey_alive"], r["carried"])
        if key != last:
            out.append(f"{r['tick']}:meal{r['meal']} meat{meat} alive{r['prey_alive']} carried{r['carried']} h{r['hunger']:.0f}")
        last = key
    return " | ".join(out[:20])


def _decay(offset, first):
    run = decay._meal(first + offset)
    out, last = [], None
    for tick, counts in run.trace:
        if counts != last:
            out.append(f"{tick}:{counts}")
        last = counts
    return f"off{offset} counts {out} ground {run.observed}"


def _followed(species):
    turns = off._turns_of_a_followed_body(species, hunger=off.LOW_NEED, items=[off.stack("travel_ration", off.MEALS)])
    out, last = [], None
    for t in turns:
        key = (None if t.standing is None else t.standing.name, None if t.held is None else t.held.name, t.food, t.eating)
        if key != last:
            out.append(f"{t.tick}:gap{t.gap} {key}")
        last = key
    return " | ".join(out[:20])


def test_temporary_trace():
    lines = []
    parts = [("LODGER", lambda: _changes(_lodger())), ("BED0", lambda: _compare(0)), ("BED1", lambda: _compare(1)), ("HUNT", _hunt),
             ("DWARF", lambda: _followed("dwarf"))]
    first_run = decay._meal(decay.NEVER)
    first = next(tick for tick, (_c, _w, meat) in first_run.trace if meat < 3)
    parts += [(f"DECAY first={first}", lambda o=o: _decay(o, first)) for o in (-1, 0, 1)]
    for name, part in parts:
        try:
            lines.append(f"{name} {part()}")
        except Exception as error:  # a broken part must not hide the others
            lines.append(f"{name} ERROR {type(error).__name__}: {error}"[:400])
    pytest.fail("\n".join(lines), pytrace=False)

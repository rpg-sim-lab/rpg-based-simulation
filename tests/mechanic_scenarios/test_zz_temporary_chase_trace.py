"""Temporary trace; removed before the report."""
from dataclasses import replace

import pytest

from src.engine.carcass import CORPSE_ID_BASE
from tests.helpers.scenario import run_scenario
from tests.mechanic_scenarios.test_a_hunter_goes_to_the_prey_its_blow_killed import SEED, _hunt, _until_the_kill

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("mechanic_scenario")]


def _row(s, hid, pid):
    h = s.entities[hid]
    c = s.corpses.get(CORPSE_ID_BASE + pid)
    return (f"t{s.tick} {h.navigation.position} hg={h.biological.hunger:.0f} {h.task.work_kind} {h.task.payload.get('reason')} "
            f"tgt={h.navigation.target} corpse={None if c is None else (c.position, [(i.item_id, i.quantity) for i in c.items])}")


def test_trace():
    out = []
    for fed in (False, True):
        state, hid, pid = _hunt("spider", 4)
        now = _until_the_kill(state, hid, pid)
        if fed:
            h = now.entities[hid]
            now = replace(now, entities={**now.entities, hid: replace(h, biological=replace(h.biological, hunger=0.0))})
        out.append(f"fed={fed} KILL {_row(now, hid, pid)}")
        seen = []
        run_scenario(now, ticks=60, seed=SEED, observe=lambda s: seen.append(_row(s, hid, pid)))
        out.extend(seen[:8] + seen[8::6])
    raise AssertionError("\n" + "\n".join(out))

"""TCK-20261228-RUNNING-COSTS-BREATH: a hunter whose trot costs no breath catches a quarry that has run itself out of breath.

The real kernel and default flags, midday, open ground with no harm in it. A hungry wolf that has chosen to hunt a small plant eater starts three tiles behind it; the first blow has
come, so the plant eater knows its hunter. The control is the same scene with nobody able to run: the quarry is caught sooner."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.state import AuthoritativeState
from tests.helpers.chase import (
    apart,
    body,
    legs_of,
    nobody_runs,
    open_ground,
    read_trace,
)
from tests.helpers.chosen_fight import choosing, struck_by
from tests.helpers.scenario import Arm, run_with_control

pytestmark = [pytest.mark.domain("movement"), pytest.mark.level("mechanic_scenario")]

HUNTER, QUARRY = 1, 2
TICKS = 200
GAP = 3.0


def _scene(seed: int) -> AuthoritativeState:
    hunter = body(HUNTER, "wolf", "wild_beast_pack", (100.0, 100.0), hp=200, max_hp=200, atk=10)
    hunter = choosing(replace(hunter, biological=replace(hunter.biological, hunger=85.0)), QUARRY)
    quarry = body(QUARRY, "small_plant_eater", "wild_beast_pack", (100.0 + GAP, 100.0), hp=200, max_hp=200, atk=2)
    return open_ground(seed, hunter, struck_by(quarry, HUNTER, tick=1))


@pytest.mark.parametrize("seed", [42, 7])
def test_the_quarry_runs_until_it_is_out_of_breath_and_only_then_is_struck(seed: int) -> None:
    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        assert state.entities[HUNTER].biological.hunger == 85.0
        assert all(e.stamina.current == e.stamina.max_stamina for e in state.entities.values())
        return True

    result = run_with_control(lambda: _scene(seed), ticks=TICKS, observe=legs_of, trace=legs_of, stage_treatment=lambda s: s,
                              control_rule_off=nobody_runs, check_setup=check_setup, seed=seed)

    report = []
    traces = {}
    for name, run in (("run", result.treatment), ("control", result.control)):
        gaps = [apart(row, HUNTER, QUARRY) for row in run.trace]
        traces[name] = {eid: read_trace(run, eid) for eid in (HUNTER, QUARRY)}
        report.append(f"{name}: hunter={traces[name][HUNTER]} quarry={traces[name][QUARRY]} widest_gap={max(gaps)} last_gap={gaps[-1]}")
    text = "\n".join(report)
    print(text)

    hunter, quarry = traces["run"][HUNTER], traces["run"][QUARRY]
    assert quarry.run > 0 and hunter.run == 0, text
    assert quarry.out_at is not None and quarry.first_hurt_at is not None and quarry.first_hurt_at > quarry.out_at, text
    assert quarry.ran_out_of_breath == 0, text
    walked = traces["control"][QUARRY]
    assert walked.run == 0 and walked.out_at is None, text
    assert walked.first_hurt_at is not None and walked.first_hurt_at < quarry.first_hurt_at, text

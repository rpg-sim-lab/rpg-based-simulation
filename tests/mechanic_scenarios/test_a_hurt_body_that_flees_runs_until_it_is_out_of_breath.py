"""TCK-20261228-RUNNING-COSTS-BREATH: a hurt body runs from its enemy while it has the breath; a wolf's trot costs none.

The real kernel and default flags, midday, open ground with no harm in it. A badly hurt goblin, just struck, three tiles from an orc that has chosen to fight it. A wolf goes after a
hurt person the same way. The control is the same scene with nobody able to run."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.state import AuthoritativeState, EntityState, StatusEffectState
from tests.helpers.chase import (
    apart,
    body,
    legs_of,
    nobody_runs,
    open_ground,
    read_trace,
)
from tests.helpers.chosen_fight import choosing, struck_by
from tests.helpers.scenario import Arm, ScenarioRun, run_scenario, run_with_control

pytestmark = [pytest.mark.domain("movement"), pytest.mark.level("mechanic_scenario")]

ENEMY, FLEER = 1, 2
TICKS = 200
GAP = 3.0


def _hurt(built: EntityState) -> EntityState:
    return replace(built, combat=replace(built.combat, status_effects=[StatusEffectState(kind="injured", source="health_share")]))


def _scene(seed: int, *, enemy: str, enemy_side: str, fleer: str, fleer_side: str) -> AuthoritativeState:
    chaser = choosing(body(ENEMY, enemy, enemy_side, (200.0, 200.0), hp=200, max_hp=200, atk=10), FLEER)
    hurt = _hurt(body(FLEER, fleer, fleer_side, (200.0 + GAP, 200.0), hp=50, max_hp=200, atk=2))
    return open_ground(seed, chaser, struck_by(hurt, ENEMY, tick=1))


def _report(run: ScenarioRun) -> str:
    traces = {eid: read_trace(run.initial_state, run.trace, eid) for eid in (ENEMY, FLEER)}
    gaps = [apart(row, ENEMY, FLEER) for row in run.trace]
    return f"enemy={traces[ENEMY]} fleer={traces[FLEER]} widest_gap={max(gaps)} last_gap={gaps[-1]} fleer_hp={run.trace[-1][FLEER].hp}"


@pytest.mark.parametrize("seed", [42, 7])
def test_a_hurt_goblin_runs_from_an_orc_and_stops_running_when_out_of_breath(seed: int) -> None:
    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        assert state.entities[FLEER].combat.hp == 50
        return True

    result = run_with_control(lambda: _scene(seed, enemy="orc", enemy_side="town_council", fleer="goblin", fleer_side="goblin_tribe"), ticks=TICKS, observe=legs_of,
                              trace=legs_of, stage_treatment=lambda s: s, control_rule_off=nobody_runs, check_setup=check_setup, seed=seed)
    text = f"run: {_report(result.treatment)}\ncontrol: {_report(result.control)}"
    print(text)

    fleer = read_trace(result.treatment.initial_state, result.treatment.trace, FLEER)
    assert fleer.run > 0 and fleer.lowest_stamina < fleer.start_stamina, text
    assert fleer.ran_out_of_breath == 0, text
    for eid in (ENEMY, FLEER):
        walked_only = read_trace(result.control.initial_state, result.control.trace, eid)
        assert walked_only.run == 0 and walked_only.out_at is None, text


def test_a_wolf_after_a_person_runs_no_tile_and_is_never_out_of_breath() -> None:
    state = _scene(42, enemy="wolf", enemy_side="wild_beast_pack", fleer="human", fleer_side="town_council")
    run = run_scenario(state, ticks=TICKS, observe=legs_of, trace=legs_of)
    text = _report(run)
    print(text)

    wolf = read_trace(run.initial_state, run.trace, ENEMY)
    assert wolf.walked > 0 and wolf.run == 0 and wolf.out_at is None, text

"""The pair rule of the born-with-a-trait finish line is a real birth (TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR): every seed has a litter of two, and for the first seed of each
kind the staged pair bears two children through the real kernel. The control is the same pair at the same check with the mate still a child."""
import dataclasses
from functools import partial

import pytest

from src.core.state import AuthoritativeState, LifeStage
from tests.helpers import brother_pairs
from tests.helpers.scenario import run_with_control

FLAGS = {"no_frame_pacing": True, "no_replay": True}


def _mate_is_a_child(state: AuthoritativeState) -> AuthoritativeState:
    mate = state.entities[brother_pairs.MATE]
    child = dataclasses.replace(mate, identity=dataclasses.replace(mate.identity, life_stage=LifeStage.CHILD),
                                lifecycle=dataclasses.replace(mate.lifecycle, age_ticks=0))
    return dataclasses.replace(state, entities={**state.entities, brother_pairs.MATE: child})


@pytest.mark.parametrize("seed, kind", brother_pairs.pairs(brother_pairs.FINISH_SEEDS) + brother_pairs.pairs(brother_pairs.SHARE_SEEDS))
def test_every_seed_of_the_finish_line_has_a_litter_of_two(seed: int, kind: str) -> None:
    """The rule finds a check for every seed, without a run."""
    assert brother_pairs.conception_tick(seed, kind) >= brother_pairs.FIRST_LOOK


@pytest.mark.parametrize("seed, kind", brother_pairs.pairs(brother_pairs.FINISH_SEEDS)[:2])
def test_the_staged_pair_bears_two_and_not_with_a_child(seed: int, kind: str) -> None:
    """The first human pair and the first goblin pair through the real kernel."""

    def check_setup(state: AuthoritativeState, arm: str) -> bool:
        assert state.tick == brother_pairs.conception_tick(seed, kind) - 1 and not brother_pairs.brothers(state)
        return True

    runs = run_with_control(
        partial(brother_pairs.staged_pair, seed, kind), ticks=brother_pairs.run_ticks(kind), observe=lambda state: state,
        stage_treatment=lambda state: state, stage_control=_mate_is_a_child, check_setup=check_setup,
        until=lambda state: bool(brother_pairs.brothers(state)), seed=seed, flags=FLAGS,
    )

    assert not brother_pairs.brothers(runs.control.final_state)
    assert [body.kind for body in brother_pairs.brothers(runs.treatment.final_state)] == [kind, kind]

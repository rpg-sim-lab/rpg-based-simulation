"""Look near before far, BOUNDED (designer ruling 2026-12-09, the look-wait bound; recommendation for the owner bundle Q-near): a look target in tier k opens once every cell of the tiers below k is swept OR the body holds at
least ``search_look_wait_cells`` unexpired marks in those tiers. The raider on main (a goblin 31 tiles from the only place it can reach) is the case the bound is for; the forest worker (food near) is the case it must not break."""
from __future__ import annotations

from dataclasses import replace

import src.core.registries  # noqa: F401
from src.ai.goals.base import OpeningStepKind
from src.ai.goals.opening_steps import SEEK_WORK_CLOSED, first_open_step
from src.content.perception_settings import perception_settings
from src.core.state import ResourceNodeState
from src.engine import search_cells as sc
from src.engine.known_places import perceive_places, with_known_places
from tests.unit.ai.test_search_step import (
    _coin_keeper,
    _search,
    _seek_work,
    _two_region_state,
)

S = perception_settings()


def _with_marks(entity, cells, tick=500):
    spatial = replace(entity.cognition.memory.spatial, swept_cells={cell: tick for cell in cells})
    return replace(entity, cognition=replace(entity.cognition, memory=replace(entity.cognition.memory, spatial=spatial)))


def test_the_wait_value_is_three_cells():
    assert S.search_look_wait_cells == 3


def test_a_far_look_target_stays_closed_after_two_marks_in_tier_0_and_opens_after_the_third():
    """A coin keeper in r_a (tier 0: 25 cells, no food known), the town centre (50, 20) in tier 1."""
    keeper = _coin_keeper((20.0, 20.0))
    state = _two_region_state(keeper)
    cells = sorted(sc.area_tiers(state, keeper, S)[0][0])
    assert len(cells) >= 6
    assert sc.look_open_reason(state, keeper, S, (50.0, 20.0)) is None
    two = _with_marks(keeper, cells[:2])
    # 2026-12-10, rpg-planner decision (owner Q1(a) #1045 7580116693, S2b-i): SEEK_WORK is closed for good (reason SEEK_WORK_CLOSED, no target: it no longer walks to the true town centre); a body that knows no hiring or buying place runs the SEARCH step.
    assert not _seek_work(two, state).available and _seek_work(two, state).reason == SEEK_WORK_CLOSED   # the look-wait bound itself (``look_open_reason``) is asserted below, on the function
    assert _search(two, state).available                                     # it keeps sweeping its own tier
    three = _with_marks(keeper, cells[:3])
    assert sc.look_open_reason(state, three, S, (50.0, 20.0)) == sc.LOOK_WAIT_SPENT
    opened = _seek_work(three, state)
    assert not opened.available and opened.reason == SEEK_WORK_CLOSED and opened.target_pos is None


def test_marks_that_have_expired_do_not_count_towards_the_wait():
    keeper = _coin_keeper((20.0, 20.0))
    state = replace(_two_region_state(keeper), tick=500 + S.search_cell_forget_ticks + 100)
    cells = sorted(sc.area_tiers(state, keeper, S)[0][0])
    old = _with_marks(keeper, cells[:3], tick=100)                            # 2500 ticks ago: expired
    assert sc.look_open_reason(state, old, S, (50.0, 20.0)) is None


def test_a_look_target_in_tier_0_and_a_fully_swept_nearer_tier_open_with_their_own_reason():
    keeper = _coin_keeper((20.0, 20.0))
    state = _two_region_state(keeper)
    assert sc.look_open_reason(state, keeper, S, (10.0, 10.0)) == sc.LOOK_LOWER_TIERS_SWEPT   # tier 0: nothing nearer
    swept = _with_marks(keeper, sc.area_tiers(state, keeper, S)[0][0])
    assert sc.look_open_reason(state, swept, S, (50.0, 20.0)) == sc.LOOK_LOWER_TIERS_SWEPT


def test_with_food_perceivable_from_the_first_tier_0_cell_the_body_finds_it_before_the_look_step_opens():
    """The v9 order holds: food 3 tiles from the start is known after the first perception, and FORAGE comes before SEEK_WORK."""
    keeper = _coin_keeper((20.0, 20.0))
    berries = ResourceNodeState(id=10, kind="berry_thicket", position=(23.0, 20.0), yields_item="wild_berries", remaining_charges=4, max_charges=8, required_ticks=8)
    state = replace(_two_region_state(keeper), resource_nodes={10: berries})
    assert not _seek_work(keeper, state).available
    knowing = with_known_places(keeper, list(perceive_places(state, keeper).places), 8)
    assert first_open_step(knowing, state).kind is OpeningStepKind.FORAGE

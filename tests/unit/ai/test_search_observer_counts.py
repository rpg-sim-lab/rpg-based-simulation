"""The SEARCH liveness counters (S2a; owner #1045 7539283229, 7539420806): STUCK and SLOW_SEARCH skip ticks while SEARCH is closed TOO_DARK or NO_SEARCHABLE_FOOD, the typed closes are counted per world and kind, a kind with no sense
profile gets a named row, and the non-searchable (kind, class) pairs are listed."""
from __future__ import annotations

import src.core.registries  # noqa: F401
from src.content.perception_settings import perception_settings
from src.core.builder import V2EntityBuilder
from src.engine.known_places import CLASS_CARCASS, non_searchable_pairs
from tests.helpers.search_observer import NO_SEARCHABLE_FOOD, OPEN, TOO_DARK, SearchTick, closed_counts, no_profile_rows, search_counts

S = perception_settings()


def test_a_night_held_body_is_not_stuck_or_slow_but_the_same_ticks_open_would_be():
    night = [SearchTick(TOO_DARK)] * (S.search_stuck_ticks + 50)
    held = search_counts(night, stall=S.search_stall_ticks, stuck=S.search_stuck_ticks)
    assert (held.slow, held.stuck, held.too_dark_ticks, held.open_ticks) == (0, 0, S.search_stuck_ticks + 50, 0)
    opened = search_counts([SearchTick(OPEN)] * (S.search_stuck_ticks + 50), stall=S.search_stall_ticks, stuck=S.search_stuck_ticks)
    assert (opened.slow, opened.stuck) == (1, 1)                  # one count per gap, not one per tick


def test_closed_ticks_neither_advance_nor_reset_the_gap_and_a_mark_resets_it():
    stall = S.search_stall_ticks
    ticks = [SearchTick(OPEN)] * (stall - 1) + [SearchTick(TOO_DARK)] * 500 + [SearchTick(OPEN)] + [SearchTick(OPEN, marked=True)] + [SearchTick(OPEN)] * (stall - 1)
    counts = search_counts(ticks, stall=stall, stuck=S.search_stuck_ticks)
    assert counts.slow == 1 and counts.stuck == 0                 # the closed ticks were skipped: the gap reached stall only once, before the mark; the second run stops short of it


def test_the_typed_closes_are_counted_per_world_and_kind_and_a_kind_with_no_profile_is_named():
    rows = [("w1", "small_plant_eater", TOO_DARK)] * 3 + [("w1", "wolf", OPEN)] * 2 + [("w2", "ghost_kind", NO_SEARCHABLE_FOOD)] + [("w2", "human", NO_SEARCHABLE_FOOD)]
    assert closed_counts(rows) == {("w1", "small_plant_eater", TOO_DARK): 3, ("w2", "ghost_kind", NO_SEARCHABLE_FOOD): 1, ("w2", "human", NO_SEARCHABLE_FOOD): 1}
    assert no_profile_rows(rows, lambda kind: kind != "ghost_kind") == (("w2", "ghost_kind"),)


def test_the_non_searchable_table_lists_each_kind_and_class_pair_a_body_cannot_search_for():
    human = V2EntityBuilder(1).kind("human").location(28.0, 28.0).build()
    assert ("human", CLASS_CARCASS) in non_searchable_pairs(human, S)

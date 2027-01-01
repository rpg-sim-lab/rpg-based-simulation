"""Temporary check; never in the last commit. The human chaser without the return between blows: does its body fall behind while its target stays on the quarry?"""
from contextlib import nullcontext

from tests.helpers.swing import one_tick_swings, stamina_returns_between_blows
from tests.mechanic_scenarios import test_entity_target_navigation_tracks_live_position_through_kernel as nav
from unittest import mock


def _rows(setting):
    stamina = {}
    tick_once = nav.Kernel.tick_once

    def traced(kernel):
        tick_once(kernel)
        stamina[len(stamina)] = round(kernel.state.entities[nav.FIRST].stamina.current, 1)

    with one_tick_swings(), setting, mock.patch.object(nav.Kernel, "tick_once", traced):
        (samples, *_), _, _ = nav._chase(nav.FIRST)
    return [(tick, int(nav._off(own, foe)), int(nav._off(target, foe)), stamina[tick]) for tick, eid, target, foe, own in samples if eid == nav.FIRST]


def test_the_gap_is_breath():
    tired, fresh = _rows(nullcontext()), _rows(stamina_returns_between_blows())
    behind = [row for row in tired if row[1] > nav.MAX_BODY_GAP]
    same_ticks = [r for r in fresh if r[0] in {row[0] for row in behind}]
    assert False, (f"(tick, gap, target off, stamina) behind {behind[:5]}\nfresh, same ticks {same_ticks[:5]}\n"
                   f"worst target off {max(r[2] for r in tired)}, fresh behind {len([r for r in fresh if r[1] > nav.MAX_BODY_GAP])}")

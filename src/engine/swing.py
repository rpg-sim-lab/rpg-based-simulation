"""The start of a swing (ch02): how long it lasts and the record that keeps the time. Combat lands the hit at its end (`domain.combat_actions`). Read-only."""
from __future__ import annotations

import math
from typing import TYPE_CHECKING, Optional

from src.content.actions import swing_length
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.busy import last_working_tick
from src.engine.blow_time import bar_rate, ticks_between_blows

if TYPE_CHECKING:
    from src.core.state import EntityState

#: The action row every blow, shot and direct spell runs on.
BLOW_ROW = "blow"


def swing_of(attacker: "EntityState", target_id: int, tick: int, *, what: str = "", own_share: Optional[float] = None) -> Optional[ActionRecord]:
    """The record of a swing begun at ``tick``, or None when it lasts one tick and so lands at once. ``what`` is the id of the skill or of the normal attack's row, ``own_share`` a skill's ``swing_share``."""
    between = ticks_between_blows(bar_rate(attacker))
    if not math.isfinite(between):  # a bar that gains nothing has no time to take a share of
        return None
    length = swing_length(BLOW_ROW, int(between), own_share)
    if length <= 1:
        return None
    return ActionRecord(action=BLOW_ROW, target=ActionTarget(TargetSort.BODY, target_id), since_tick=tick,
                        until_tick=last_working_tick(tick, length), what=what)

"""Staging for a body that takes no part: it stands where it is put and strikes nobody.

A step takes time and no readiness (docs/engine, the walking clock), so an empty bar alone holds no body still: the time of its next step must be ahead too."""
from __future__ import annotations

from dataclasses import replace

from src.core.state import EntityState

NEVER_DUE = 1_000_000.0  # a step-ready tick no run reaches


def no_step(body: EntityState) -> EntityState:
    """``body`` with its next step never due: it is neither walked, swapped nor displaced by another's step."""
    return replace(body, navigation=replace(body.navigation, step_ready_tick=NEVER_DUE))


def neither_steps_nor_strikes(body: EntityState) -> EntityState:
    """``body`` with an empty bar that never fills and a next step that is never due."""
    return no_step(replace(body, combat=replace(body.combat, readiness=0.0, readiness_speed=0.0)))

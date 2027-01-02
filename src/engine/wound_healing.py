"""Wounds heal with time (Bible ch01 section 6). Pure: it reads the kind's row and the settings from the warmed catalog and changes no record.

The apply step (`ApplyPath._compute_entity_changes`) is the only caller: it works out ``amount``, so natural healing never goes through an EntityUpdate."""
from __future__ import annotations

from dataclasses import replace
from typing import Sequence, Tuple

from src.content.wound_kinds import row_of, wound_kinds
from src.core.derived_stats import without_float_noise
from src.core.state import ScarState, WoundState


def heal_wounds(wounds: Sequence[WoundState], scars: Sequence[ScarState], amount: int, tick: int) -> Tuple[tuple, tuple, bool]:
    """``wounds`` and ``scars`` after each wound has healed ``amount`` more ticks -> ``(wounds, scars, one left)``.

    A wound that reaches its row's ``heal_ticks`` leaves the list; with ``scar_share`` above 0 a scar takes its place. Above the most scars of the settings the
    weakest goes, among equals the older one, then the smaller id."""
    kept: list[WoundState] = []
    marks = list(scars)
    for wound in wounds:
        row = row_of(wound.kind)
        healed = wound.healed_ticks + amount
        if healed < row.heal_ticks:
            kept.append(replace(wound, healed_ticks=healed))
        elif row.scar_share > 0:
            marks.append(_scar_of(wound, row.scar_share, tick))
    return tuple(kept), _strongest(marks, wound_kinds().most_scars), len(kept) < len(wounds)


def _scar_of(wound: WoundState, share: float, tick: int) -> ScarState:
    return ScarState(
        id=f"s_{wound.id}",
        wound_kind=wound.kind,
        tick_created=tick,
        atk_penalty=without_float_noise(wound.atk_penalty * share),
        def_penalty=without_float_noise(wound.def_penalty * share),
        speed_penalty=without_float_noise(wound.speed_penalty * share),
        max_hp_penalty=without_float_noise(wound.max_hp_penalty * share),
    )


def _strongest(scars: list[ScarState], most: int) -> tuple:
    """The ``most`` strongest scars, in the order they stood."""
    extra = len(scars) - most
    if extra <= 0:
        return tuple(scars)
    weakest_first = sorted(scars, key=lambda s: (without_float_noise(s.atk_penalty + s.def_penalty + s.speed_penalty + s.max_hp_penalty), s.tick_created, s.id))
    gone = {s.id for s in weakest_first[:extra]}
    return tuple(s for s in scars if s.id not in gone)

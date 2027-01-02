"""Staged sleep debt (SURV-02, owner decision 41): weakened first, then collapse where it stands; health is never lost to lack of sleep.

Past a high sleep debt a subject weakens (it recovers more slowly and fights worse); at the collapse line it falls asleep on the tile it
occupies, takes no action, and wakes once enough of the debt is slept off. The old rule (1 HP per tick at debt 98 or more) killed a standing
subject about 100 ticks after the line, still walking (LB-S19).

Every stage is derived from ``BiologicalComponent.sleep_debt`` alone: no new state field. The collapse itself is a held ``SLEEP`` task
(``collapse_update``) that the actions phase keeps until ``is_rested_enough``. ``SLEEP_DEBT`` is the one place these values are tuned.

Values (owner decision 33: they follow the fiction, never fitted to an outcome; ruled by the designer, D41 / LB-S19, applying SURV-07):
  - ``weakened_line`` 80: the pre-existing EXHAUSTION line in ``combat.py``; recovery at ``recovery_scale`` 0.5 (decision 36's scale), confirmed.
  - ``collapse_line`` 98: the pre-existing drain line in ``apply.py`` that decision 41 turns into a collapse.
  - ``wake_line``: the rested debt (data, 5; owner #1093 7652019492): the debt below which a sleep ends and the body DECIDES (decision 32). Before it
    was SURV-07's onset (about 59), which gave several short sleeps a day.
  - ``rest_factor`` 2: while asleep the debt falls at twice the kind's own accrual rate (people 0.1 a tick against 0.05; animals by their own
    profile, decision 42), for a collapse and for a voluntary sleep alike. A collapse from 98 then lasts about 930 ticks (a little over 9 hours).
    A bed still improves quality; it has no separate rate.
  - ``bed_reach``: how far a tired subject walks for a bed (data, 30 tiles: about half an hour at 36 s a tick).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.content.activity_settings import is_rested_enough, sleep_numbers  # noqa: F401  (is_rested_enough is defined in content so systems may use it)
from src.core.movement_modes import MovementMode
from src.core.updates import EntityUpdate, NavigationUpdate, TaskUpdate
from src.engine.biological_needs import need_rates


@dataclass(frozen=True, slots=True)
class SleepDebtTable:
    """The stage lines and effects, tuned in this one place."""
    weakened_line: float = 80.0   # debt above which the body weakens: recovery and attack are scaled
    collapse_line: float = 98.0   # debt at which the subject falls asleep where it stands
    rest_factor: float = 2.0      # while asleep the debt falls at this multiple of the kind's own accrual rate
    recovery_scale: float = 0.5   # stamina and readiness regeneration while weakened

    @property
    def wake_line(self) -> float:
        """Debt below which a sleeper is rested and its sleep ends (data: `activity_settings.yaml` sleep.rested_debt)."""
        return sleep_numbers().rested_debt

    @property
    def start_line(self) -> float:
        """Debt from which a rest starts, new or taken up again (data: `activity_settings.yaml` sleep.rest_start_debt)."""
        return sleep_numbers().rest_start_debt

    @property
    def bed_reach(self) -> float:
        """Tiles a tired subject will walk for a bed (data: `activity_settings.yaml` sleep.bed_reach_tiles)."""
        return sleep_numbers().bed_reach_tiles

    @property
    def door_clearance(self) -> int:
        """Tiles a body resting without a bed keeps from every door tile, where it can (data: sleep.door_clearance_tiles)."""
        return sleep_numbers().door_clearance_tiles

    @property
    def rest_search(self) -> int:
        """How far a body with no bed looks for a tile to rest on (data: sleep.rest_search_tiles)."""
        return sleep_numbers().rest_search_tiles


SLEEP_DEBT = SleepDebtTable()
COLLAPSE_LINE = SLEEP_DEBT.collapse_line
COLLAPSE_FLAG = "collapse"  # marks a SLEEP task that began as a collapse (a key other than `reason`, which the outcome annotation drops)
from src.core.lodging_rules import SLEEP_ACTIONS  # noqa: E402,F401  (defined in core beside the lodger stay rule: the actions that put a subject to sleep, each held until the debt is below the wake line)


def is_weakened(sleep_debt: float) -> bool:
    """True above the weakened line (debt 80)."""
    return sleep_debt > SLEEP_DEBT.weakened_line


def must_collapse(sleep_debt: float) -> bool:
    """True from the collapse line (debt 98) upward."""
    return sleep_debt >= SLEEP_DEBT.collapse_line


def recovery_scale(sleep_debt: float) -> float:
    """Multiplier on stamina and readiness regeneration: 1.0 unless weakened."""
    return SLEEP_DEBT.recovery_scale if is_weakened(sleep_debt) else 1.0


def stays_awake(entity: Any, ticks: float) -> bool:
    """True when the sleep debt stays under the collapse line for ``ticks`` more ticks awake: asked before a shift and a meal, which a collapse would end."""
    return not must_collapse(entity.biological.sleep_debt + ticks * debt_change_per_tick(need_rates(entity)[1], asleep=False))


def collapse_update(entity: Any) -> EntityUpdate:
    """The decision of a subject whose debt has reached the collapse line: stop where it stands and sleep (a held SLEEP task, no navigation target)."""
    return EntityUpdate(
        entity_id=entity.id,
        navigation=NavigationUpdate(target_clear=True, movement_mode_set=MovementMode.HOLD),
        task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "SLEEP", COLLAPSE_FLAG: True}),
    )


def is_asleep(entity: Any) -> bool:
    """True when the subject's task is a sleep (a collapse, a rest in place or a rest at a bed): the debt then falls instead of accruing."""
    return entity.task.work_kind == "ENTITY_ACT" and entity.task.payload.get("action") in SLEEP_ACTIONS


def debt_change_per_tick(accrual_rate: float, asleep: bool) -> float:
    """The change in sleep debt per tick: +the kind's accrual rate awake, -rest_factor x that rate asleep."""
    return -SLEEP_DEBT.rest_factor * accrual_rate if asleep else accrual_rate


def sleep_rules() -> tuple[Any, ...]:
    """``(is_asleep, is_rested_enough, hunger_is_pressing, COLLAPSE_FLAG)``: the engine's own sleep tests, handed to observability through ``Kernel.sleep_rules`` (read-only,
    TCK-20260627-P2G-KERNEL-FACADE)."""
    from src.engine.need_pull import hunger_is_pressing  # noqa: PLC0415  (a module-top edit would collide with the day/night change to this file's imports)
    return is_asleep, is_rested_enough, hunger_is_pressing, COLLAPSE_FLAG

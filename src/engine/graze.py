"""The one piece of luck in a blow: it may only graze (Mechanics Bible 02).

The chance is the struck body's stored ``evasion`` (``src.content.blow_settings.graze_chance``). Who is never grazed is a list of condition names in
``data/content/combat/blow_settings.yaml``; each name stands once, in ``CONDITIONS`` here. The draw is keyed (no stream is shared and nothing is stored), so the same seed gives
the same grazes whatever order or process resolves the blows. Every estimate of a blow uses the full damage: no body foresees luck."""
from __future__ import annotations

from typing import Any, Callable, Dict, Optional, Tuple

from src.content.blow_settings import blow_settings
from src.content.body_states import is_out_of_breath
from src.content.settings_schema import BLOW_SETTINGS_FILE, BlowSettingsError
from src.core.enums import Domain
from src.engine.sleep_debt import is_asleep
from src.platform.rng import DeterministicRNG

#: The sorts of blow: two blows of one attacker at one body in one tick of different sorts are two draws.
PLAIN_BLOW, SKILL_BLOW, AREA_BLOW, SPLASH_BLOW = range(4)
_BLOW_SORTS = 4

#: What a draw is for: a second sort of luck takes its own number here and never shares a draw.
GRAZE_PURPOSE = 0
ORDER_PURPOSE = 1  # which of two blows of one tick with exactly equal leftover goes first
_PURPOSES = 4

_SUB_IDS = 65536  # a sub-id must stay below the bits of the entity id in the composite seed; a repeated draw by the remainder is still repeatable


def _holds_effect(kind: str) -> Callable[[Any], bool]:
    return lambda body: any(effect.kind == kind for effect in body.combat.status_effects)


CONDITIONS: Dict[str, Callable[[Any], bool]] = {
    "asleep": is_asleep,  # a collapsed body is asleep
    "frozen": _holds_effect("frozen"),
    "stunned": _holds_effect("stunned"),
    "out_of_breath": is_out_of_breath,  # the id of its body state row
}


def _condition(name: str) -> Callable[[Any], bool]:
    predicate = CONDITIONS.get(name)
    if predicate is None:
        raise BlowSettingsError(f"{BLOW_SETTINGS_FILE}: never_grazed names {name!r}; the code knows {sorted(CONDITIONS)}")
    return predicate


def check_graze_conditions(catalog: Optional[Any] = None) -> None:
    """Refuse, at load, a condition name the code does not know."""
    for name in blow_settings(catalog).never_grazed:
        _condition(name)


def luck_draw(when: Tuple[int, int], actor_id: int, other_id: int, sort: int, purpose: int) -> float:
    """The keyed number in [0, 1) of one piece of luck between two bodies; ``when`` is (seed, tick)."""
    seed, tick = when
    sub_id = ((other_id * _BLOW_SORTS + sort) * _PURPOSES + purpose) % _SUB_IDS
    return DeterministicRNG(seed).get_float(Domain.COMBAT, tick, actor_id, sub_id)


def grazes(attacker: Any, defender: Any, seed: int, tick: int, sort: int) -> bool:
    """Whether this blow of ``attacker`` only grazes ``defender``."""
    chance = defender.combat.evasion
    if chance <= 0.0 or any(_condition(name)(defender) for name in blow_settings().never_grazed):
        return False
    return bool(luck_draw((seed, tick), attacker.id, defender.id, sort, GRAZE_PURPOSE) < chance)

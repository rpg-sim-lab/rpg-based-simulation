"""Bodies for the scored brain's tests: compiled bodies of a gate world (``test_power_judgement``), made hostile by the typed hit record so that no test
depends on a faction table."""
from __future__ import annotations

from dataclasses import replace

from tests.unit.engine.test_power_judgement import DAY, body, state_of

ME, FOE, OTHER = 1, 2, 3


def fighter(templates, ident, x, *, band=1, hp=10, max_hp=10, known=()):
    """A compiled human with a melee reach, at (x, 10)."""
    made = body(templates["human"], ident, x, band=band, hp=hp, max_hp=max_hp, known=known)
    return replace(made, combat=replace(made.combat, range=1, status_effects=[], fight_record=None, last_hit_tick=None, last_hit_attackers=(), last_hit_damages=()))


def struck(me, *attackers, ago=0):
    return replace(me, combat=replace(me.combat, last_hit_tick=DAY - ago, last_hit_attackers=tuple(attackers)))


def scene(world, *bodies):
    return state_of(world, *bodies, when=DAY)

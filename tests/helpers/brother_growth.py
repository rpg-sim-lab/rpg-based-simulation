"""The finish line of born with a trait (TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR): brothers born through the kernel, grown to level 10, and one pair fighting.

The pairs and their seeds are ``tests.helpers.brother_pairs``. Both brothers are grown at once by the normal level-up: their experience is set to what levels 1 to 9 ask for,
the level-up (``EvolutionSystem``) places every point, and the authoritative apply works their stats out again.
"""
from __future__ import annotations

import dataclasses
from collections import Counter
from contextlib import contextmanager
from functools import lru_cache, partial
from typing import Any, Iterator, List, Tuple

import pytest

from src.content.life_stages import life_stages
from src.content.progression_settings import ProgressionSettings, progression_settings
from src.content.settings_schema import ATTRIBUTE_NAMES
from src.content_semantics import birth_talent
from src.core.state import AuthoritativeState, EntityState, LifeStage
from src.core.updates import EntityUpdate, IdentityUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.blow_numbers import ordinary_blow
from src.engine.evolution import EvolutionSystem
from src.progression.leveling import LevelingService
from tests.helpers import brother_pairs
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import run_scenario

FLAGS = {"no_frame_pacing": True, "no_replay": True}
LEVEL = 10
APART = 0.10
ME, FOE = 1, 2
FIGHT_TICKS = 300
#: The same enemy for both brothers: a hungry wolf three tiles off.
FOE_STATS = {"hp": 260, "max_hp": 260, "atk": 30, "def_stat": 4}


@lru_cache(maxsize=None)
def born(seed: int, kind: str) -> AuthoritativeState:
    """The state in which the pair of ``seed`` has just borne its two, through the real kernel."""
    run = run_scenario(brother_pairs.staged_pair(seed, kind), ticks=brother_pairs.run_ticks(kind), observe=lambda s: None, seed=seed, flags=FLAGS,
                       until=lambda s: bool(brother_pairs.brothers(s)))
    assert len(brother_pairs.brothers(run.final_state)) == 2, f"seed {seed}: no two brothers"
    return run.final_state


def grown(state: AuthoritativeState) -> List[EntityState]:
    """Both brothers of ``state`` at level ``LEVEL``, by one level-up and one apply."""
    xp = sum(LevelingService.get_xp_required(level, progression_settings()) for level in range(1, LEVEL))
    young = [dataclasses.replace(body, identity=dataclasses.replace(body.identity, evolution_points=xp)) for body in brother_pairs.brothers(state)]
    state = dataclasses.replace(state, entities={**state.entities, **{body.id: body for body in young}})
    update = StateUpdate(entity_updates={body.id: EntityUpdate(entity_id=body.id, identity=IdentityUpdate()) for body in young})
    after = ApplyPath.apply_generation(state, EvolutionSystem.evaluate(state, update))
    bodies = [after.entities[body.id] for body in young]
    assert [body.identity.evolution_level for body in bodies] == [LEVEL, LEVEL]
    return bodies


@contextmanager
def placing_alone() -> Iterator[None]:
    """Every rank's extra points read as 0 and every trait's share as 0: what is left is where the points were placed."""
    real = birth_talent.progression_settings

    def shareless() -> ProgressionSettings:
        settings = real()
        return dataclasses.replace(settings, birth_traits=tuple(dataclasses.replace(row, share=0.0) for row in settings.birth_traits))

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(birth_talent, "progression_settings", shareless)
        patch.setattr("src.engine.level_up_choice.extra_points", lambda gift, settings=None: 0)
        yield


def numbers(body: EntityState) -> Tuple[int, float]:
    """(full health, the attack of the body's ordinary blow)."""
    return body.combat.max_hp, ordinary_blow(body).attack


def gap(one: EntityState, other: EntityState) -> float:
    """The larger of the two differences (health, attack), each as a share of the smaller number."""
    return max(abs(a - b) / min(a, b) for a, b in zip(numbers(one), numbers(other)))


def apart(one: EntityState, other: EntityState) -> bool:
    """Whether the pair is apart by the finish line's rule."""
    return round(gap(one, other), 9) >= APART


def row(seed: int, kind: str) -> str:
    """One pair as a table row: as born and grown, then with the placing alone."""
    state = born(seed, kind)
    young = brother_pairs.brothers(state)
    cells = [str(seed), kind]
    for before, body in zip(young, grown(state)):
        gift = body.lifecycle.birth_gift
        placed = {name[:3]: getattr(body.attributes, name) - getattr(before.attributes, name) for name in ATTRIBUTE_NAMES}
        health, attack = numbers(body)
        cells.append(f"{gift.rank} {'+'.join(gift.traits) or '-'}; " + " ".join(f"{k}{v}" for k, v in placed.items() if v) + f"; hp {health}; atk {attack:g}")
    one, other = grown(state)
    cells.append(f"{gap(one, other):.1%} {'APART' if apart(one, other) else 'not'}")
    with placing_alone():
        one, other = grown(state)
        cells.append(f"hp {numbers(one)[0]}/{numbers(other)[0]} atk {numbers(one)[1]:g}/{numbers(other)[1]:g} {gap(one, other):.1%} {'APART' if apart(one, other) else 'not'}")
    return "| " + " | ".join(cells) + " |"


def count_apart(seeds: Tuple[int, ...]) -> Tuple[int, int]:
    """How many pairs of ``seeds`` are apart: as grown, and with the placing alone."""
    as_is = alone = 0
    for seed, kind in brother_pairs.pairs(seeds):
        state = born(seed, kind)
        as_is += apart(*grown(state))
        with placing_alone():
            alone += apart(*grown(state))
    return as_is, alone


def most_different() -> Tuple[int, str]:
    """``(seed, kind)`` of the finish-line pair with the largest gap."""
    return max(brother_pairs.pairs(brother_pairs.FINISH_SEEDS), key=lambda pair: gap(*grown(born(*pair))))


def _arena(body: EntityState, seed: int) -> AuthoritativeState:
    stages = life_stages(body.kind)
    assert stages is not None
    fighter = dataclasses.replace(
        body, id=ME,
        identity=dataclasses.replace(body.identity, life_stage=LifeStage.ADULT),
        lifecycle=dataclasses.replace(body.lifecycle, age_ticks=stages.adult_ticks),
        navigation=dataclasses.replace(body.navigation, position=(10.0, 10.0)),
        combat=dataclasses.replace(body.combat, hp=body.combat.max_hp, readiness=100.0),
        biological=dataclasses.replace(body.biological, hunger=0.0, sleep_debt=0.0),
    )
    foe = make_entity(FOE, kind="wolf", pos=(13.0, 10.0), readiness=100, hunger=85.0, sleep_debt=0.0,
                      properties={"faction_id": "wild_beast_pack", "archetype_id": "hungry_wolf"}, **FOE_STATS)
    return make_state(entities=[fighter, foe], tick=20, seed=seed, world_time=1200)


def fight(body: EntityState, seed: int) -> str:
    """What ``body`` did alone against the enemy, in one line."""
    landed: List = []
    real = ApplyPath.apply_generation

    def spy(prior_state: AuthoritativeState, update: StateUpdate, *args: Any, **kwargs: Any) -> AuthoritativeState:
        for entity_update in update.entity_updates.values():
            if entity_update.combat:
                landed.extend(entity_update.combat.fight_blows)
        return real(prior_state, update, *args, **kwargs)

    def seen(state: AuthoritativeState) -> Tuple[Any, ...]:
        me, foe = state.entities[ME], state.entities[FOE]
        project = me.strategic.projects.get(me.strategic.current_project_id or "")
        payload = me.task.payload or {}
        return (state.tick, me.navigation.position, foe.navigation.position, me.combat.hp, me.combat.alive, foe.combat.alive,
                project.kind.value if project else "none", str(payload.get("action", "")), str(payload.get("skill_id", "")))

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(ApplyPath, "apply_generation", staticmethod(spy))
        run = run_scenario(_arena(body, seed), ticks=FIGHT_TICKS, observe=lambda s: None, seed=seed, flags=FLAGS, trace=seen,
                           until=lambda s: not (s.entities[ME].combat.alive and s.entities[FOE].combat.alive))

    def distance(a: Tuple[float, float], b: Tuple[float, float]) -> float:
        return max(abs(a[0] - b[0]), abs(a[1] - b[1]))

    steps = steps_back = 0
    for was, now in zip(run.trace, run.trace[1:]):
        if now[1] != was[1]:
            steps += 1
            steps_back += distance(now[1], was[2]) > distance(was[1], was[2])
    mine = [blow for blow in landed if blow.attacker_id == ME]
    theirs = [blow for blow in landed if blow.defender_id == ME]
    projects = Counter(entry[6] for entry in run.trace)
    left = next((entry for entry in run.trace if entry[6] == "combat_retreat"), None)
    last = run.trace[-1]
    return (
        f"blows {len(mine)} for {sum(b.damage for b in mine)} (skills {dict(Counter(b.skill_id or 'plain' for b in mine))}); "
        f"taken {len(theirs)} for {sum(b.damage for b in theirs)}; steps {steps}, back {steps_back}; ticks per project {dict(projects)}; "
        + (f"left at tick {left[0]} with {left[3]}/{body.combat.max_hp} hp; " if left else "never left; ")
        + f"end tick {last[0]}: {'alive' if last[4] else 'dead'} with {max(last[3], 0)} hp, enemy {'alive' if last[5] else 'dead'}"
    )


def table(pairs: Tuple[Tuple[int, str], ...]) -> List[str]:
    """The table of ``pairs``, one line a pair under its head."""
    return ["| seed | kind | first brother | second brother | as grown | placing alone |", "|---|---|---|---|---|---|", *(row(*pair) for pair in pairs)]


def fights() -> List[str]:
    """The two fights of the pair that differs most."""
    pair = most_different()
    return [f"pair of seed {pair[0]} ({pair[1]}):", *(f"brother {n}: {fight(body, pair[0])}" for n, body in enumerate(grown(born(*pair)), 1))]


finish_pairs = partial(brother_pairs.pairs, brother_pairs.FINISH_SEEDS)

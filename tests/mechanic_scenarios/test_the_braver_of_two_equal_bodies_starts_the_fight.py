"""TCK-20261227-THE-BRAVERY-TEST-CANNOT-TELL-ITS-LIMIT-FROM-CHANCE: of two bodies that differ only in bravery, the braver one starts the fight.

One body and one foe of a people it may attack, 5 tiles apart by day on open ground with room to walk away, nobody hurt, full stamina. The foe neither steps nor
strikes, so only the observer can start anything. The odds are the band gap the observer itself judges (``judge_power``): the foe's true power and what the observer
believes about its kind are set to the same band, as it judges by the belief before it has seen the foe and by the power after.
WINNING     the foe is weaker: bravery 0 and bravery 1 both start.
HOPELESS    the widest gap to a stronger foe: neither starts.
IN BETWEEN  the gap where the game's own comparison (``beats_keeping_away``) answers bravery 0 and 1 differently, so a retune moves the gap and not the scene:
            bravery 1 starts, bravery 0 does not, and over the steps between them the choice switches once and never back.
CONTROL 1   equal bravery, the equal run.
CONTROL 2   the two bravery weights of the decision data at 0: the in-between row shows no difference.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache
from typing import NamedTuple, Optional, Tuple

import pytest

from src.content import decision_settings as decision_settings_module
from src.content.power_settings import band_of, power_settings
from src.content.schema import COMMON_KNOWLEDGE_DANGER_LEVELS
from src.content_semantics.faction import get_faction_semantics_service
from src.core.builder import V2EntityBuilder
from src.core.decision_bids import BidRules
from src.core.held_intent import HeldAction
from src.core.self_model import LearnedRating
from src.core.species import species_of
from src.core.state import (
    AuthoritativeState,
    EntityState,
    PersonalityComponent,
    RegionState,
)
from src.core.strategic import GoalKind, same_kind
from src.domains.combat_engagement.power import true_power
from src.engine.decision.danger_reading import read_danger
from src.engine.decision.decide import beats_keeping_away
from src.engine.power_judgement import judge_power
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.held_still import neither_steps_nor_strikes
from tests.helpers.scenario import run_scenario

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("mechanic_scenario")]

KINDS = ("human", "goblin", "orc")
SIDES = {"human": ("town_council", "goblin"), "goblin": ("goblin_warband", "human"), "orc": ("orc_clan", "human")}  # the observer's side, the foe's kind
FACTION_OF = {"human": "town_council", "goblin": "goblin_warband"}
START, TICKS = 117, 30  # just before the bodies' goal pass
FOE, SUBJECT = 1, 2
HERE, APART = (30.0, 30.0), 5.0  # inside the distance a contextual enemy is one
STEPS = (0.0, 0.25, 0.5, 0.75, 1.0)


class Row(NamedTuple):
    """The observer's choice about the foe after one tick."""

    fight_project: bool
    holds: Optional[HeldAction]
    struck: bool
    apart: float


def _story(rows: Tuple[Row, ...]) -> str:
    """The ticks at which the observer's choice or a blow changed, short enough to read in a failure: tick after the start, fight project, held intent, blow, tiles apart."""
    changes = [(n, row) for n, row in enumerate(rows) if n == 0 or row[:3] != rows[n - 1][:3]]
    return " | ".join(f"{n}: fight={row.fight_project} holds={row.holds and row.holds.value} struck={row.struck} apart={row.apart}" for n, row in changes)


@dataclass(frozen=True)
class _UnweightedRules(BidRules):
    """The data's rules with the two weights of bravery (resolve and motive) at 0."""

    def __post_init__(self) -> None:
        object.__setattr__(self, "resolve_bravery_weight", 0.0)
        object.__setattr__(self, "engage_motive_bravery_weight", 0.0)


def _body(eid: int, kind: str, faction_id: str, x: float, *, bravery: float, atk: int = 20) -> EntityState:
    bucket = get_faction_semantics_service().get_legacy_faction_bucket(faction_id)
    body = (V2EntityBuilder(eid).kind(kind).location(x, HERE[1])
            .identity(faction=bucket, properties={"species_id": kind, "faction_id": faction_id}, personality=PersonalityComponent(bravery=bravery))
            .lifecycle(active=True).inventory(gold=0)
            .combat(hp=100, max_hp=100, atk=atk, def_stat=0, attack_range=1, alive=True, readiness=100.0).build())  # atk 20 is power band 1: room for a weaker foe and two stronger
    return replace(body, stamina=replace(body.stamina, current=body.stamina.max_stamina))


def _foe(foe_kind: str, level: str) -> EntityState:
    """A foe whose true power is in the band ``level`` names. Once the observer has seen it, it judges it by that power and no longer by its belief about
    the kind, so the two must say the same."""
    cuts = power_settings().band_cuts
    rank = COMMON_KNOWLEDGE_DANGER_LEVELS.index(level)
    edges = (0.0, *cuts, 2 * cuts[-1])
    rest = true_power(_body(FOE, foe_kind, FACTION_OF[foe_kind], HERE[0] + APART, bravery=0.5, atk=0))  # what its health alone is worth
    atk = max(1, round((edges[rank] + edges[rank + 1]) / 2 - rest))
    foe = _body(FOE, foe_kind, FACTION_OF[foe_kind], HERE[0] + APART, bravery=0.5, atk=atk)
    assert band_of(true_power(foe), cuts) == rank, f"no attack puts the foe in band {rank}: {true_power(foe)} against {cuts}"
    return neither_steps_nor_strikes(foe)


def _scene(kind: str, level: str, bravery: float) -> AuthoritativeState:
    """The two bodies, the foe as dangerous as ``level`` says, and the observer believing so of its kind."""
    side, foe_kind = SIDES[kind]
    foe = _foe(foe_kind, level)
    me = _body(SUBJECT, kind, side, HERE[0], bravery=bravery)
    rating = LearnedRating("danger", species_of(foe), "hurt_by", START, level)
    me = replace(me, self_model=me.self_model.with_learned({rating.key: rating}))
    return AuthoritativeState(tick=START, seed=42, entities={FOE: foe, SUBJECT: me}, world_time=DAY_WORLD_TIME,
                              regions={"field": RegionState(id="field", name="Field", bounds=(0, 0, 60, 60))})


def _gap(kind: str, level: str) -> int:
    """The observer's power band minus the band it gives the foe."""
    state = _scene(kind, level, 0.0)
    judged = judge_power(state.entities[SUBJECT], state.entities[FOE], state)
    return judged.own_band - judged.perceived_band


def _would_start(kind: str, level: str, bravery: float) -> bool:
    state = _scene(kind, level, bravery)
    me = state.entities[SUBJECT]
    return beats_keeping_away(me, state.entities[FOE], state, read_danger(me, state))


@lru_cache(maxsize=None)
def _level_in_between(kind: str) -> str:
    answers = {level: (_would_start(kind, level, 0.0), _would_start(kind, level, 1.0)) for level in COMMON_KNOWLEDGE_DANGER_LEVELS}
    for level, answer in answers.items():
        if answer == (False, True):
            return level
    by_gap = {_gap(kind, level): answer for level, answer in answers.items()}
    raise AssertionError(f"{kind}: at no gap does bravery decide; (bravery 0 starts, bravery 1 starts) per gap: {by_gap}")


def _read(state: AuthoritativeState) -> Row:
    me, foe = state.entities[SUBJECT], state.entities[FOE]
    fight = any(same_kind(p, GoalKind.COMBAT_ENGAGE) for p in me.strategic.projects.values())
    intent = me.task.held_intent
    a, b = me.navigation.position, foe.navigation.position
    return Row(fight, None if intent is None else intent.action, foe.combat.hp < foe.combat.max_hp, abs(a[0] - b[0]) + abs(a[1] - b[1]))


def _run(kind: str, level: str, bravery: float) -> Tuple[Row, ...]:
    return run_scenario(_scene(kind, level, bravery), ticks=TICKS, observe=_read, trace=_read).trace


def _starts(rows: Tuple[Row, ...]) -> bool:
    """False: no fight project and no blow in the whole run. True: the first choice about the foe is the fight."""
    if not any(row.fight_project or row.struck for row in rows):
        return False
    first = next(row for row in rows if row.fight_project or row.holds is not None)
    assert first.fight_project or first.holds is HeldAction.STRIKE, f"it made another choice about the foe before it started the fight: {_story(rows)}"
    return True


@pytest.mark.parametrize("kind", KINDS)
def test_at_winning_odds_the_bravest_and_the_least_brave_both_start(kind: str) -> None:
    """A weaker foe is fought at any bravery."""
    level = COMMON_KNOWLEDGE_DANGER_LEVELS[0]
    assert _gap(kind, level) > 0, "the scene needs a foe the observer judges weaker"
    for bravery in (0.0, 1.0):
        rows = _run(kind, level, bravery)
        assert _starts(rows), f"bravery {bravery}: {_story(rows)}"


@pytest.mark.parametrize("kind", KINDS)
def test_at_odds_in_between_only_the_brave_one_starts(kind: str) -> None:
    """The row bravery decides."""
    level = _level_in_between(kind)
    brave, timid = _run(kind, level, 1.0), _run(kind, level, 0.0)
    assert _starts(brave), f"gap {_gap(kind, level)}: {_story(brave)}"
    assert not _starts(timid), f"gap {_gap(kind, level)}: {_story(timid)}"


@pytest.mark.parametrize("kind", KINDS)
def test_over_the_steps_of_bravery_the_choice_switches_once_and_never_back(kind: str) -> None:
    """One threshold of bravery: no start below it, a start from it upwards."""
    level = _level_in_between(kind)
    started = [_starts(_run(kind, level, bravery)) for bravery in STEPS]
    assert not started[0] and started[-1] and started == sorted(started), dict(zip(STEPS, started))


@pytest.mark.parametrize("bravery", [0.0, 1.0])
@pytest.mark.parametrize("kind", KINDS)
def test_equal_bravery_gives_the_equal_choice(kind: str, bravery: float) -> None:
    """Control 1: with no difference in bravery there is no difference in the run."""
    level = _level_in_between(kind)
    assert _run(kind, level, bravery) == _run(kind, level, bravery)


@pytest.mark.parametrize("kind", KINDS)
def test_without_the_weight_of_bravery_the_in_between_row_shows_no_difference(kind: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """Control 2: the in-between row is red without bravery's weights, so the scene can fail."""
    level = _level_in_between(kind)  # found with the real weights, before they are taken away
    # Every kernel warms a new catalog and the settings are bound again from it, so the change is made where they are bound, not in the cached value.
    monkeypatch.setattr(decision_settings_module, "BidRules", _UnweightedRules)
    monkeypatch.setattr(decision_settings_module, "_BOUND", None)

    brave, timid = _run(kind, level, 1.0), _run(kind, level, 0.0)

    rules = decision_settings_module.decision_settings()
    assert (rules.resolve_bravery_weight, rules.engage_motive_bravery_weight) == (0.0, 0.0), "the changed settings were not in force during the runs"
    assert _starts(brave) == _starts(timid), f"bravery still decides: {_story(brave)} / {_story(timid)}"


@pytest.mark.parametrize("kind", KINDS)
def test_at_hopeless_odds_with_a_way_out_neither_starts(kind: str) -> None:
    """The strongest foe is not started on at any bravery."""
    level = COMMON_KNOWLEDGE_DANGER_LEVELS[-1]
    assert _gap(kind, level) == min(_gap(kind, other) for other in COMMON_KNOWLEDGE_DANGER_LEVELS) < 0, "the scene needs the widest gap to a stronger foe"
    for bravery in (0.0, 1.0):
        rows = _run(kind, level, bravery)
        assert not _starts(rows), f"bravery {bravery}: {_story(rows)}"

"""TCK-20261226-A-CORNERED-BODY-HIT-FROM-BEYOND-ITS-REACH-DOES-NOTHING: a body with no way out answers whoever has just hit it, at whatever distance.

A lizardfolk with a reach of 5 stands 4 tiles west of a wolf or a townsperson it has just struck, and has chosen to fight it. The blow is staged as the two
typed records a landed hit writes (the hit record and the open fight's damage taken); everything after it is the real kernel with a region.

Every row runs twice. ``widened`` is the code as it is. ``reach_test`` is the control: only the old reach test of the cornered question is put back.
Every decision of the subject is printed (-s) and recorded as a junit property: tick, winning action, its target, distance to the archer, tile.
"""
from __future__ import annotations

from dataclasses import replace
from itertools import takewhile
from typing import Any, Callable

import pytest

import src.engine.decision.decide as decide_module
import src.engine.tactical as tactical_module
from src.core.decision_bids import ThreatStanding
from src.core.fight import FightOpponent, FightRecord
from src.core.self_model import LearnedRating
from src.core.species import species_of
from src.core.state import AuthoritativeState, EntityState, RegionState
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
from src.engine.decision.danger_reading import read_danger
from src.engine.tactical_hold import in_swing_reach
from tests.helpers.clock import DAY_WORLD_TIME
from tests.mechanic_scenarios.test_a_council_town_refuses_an_orc_and_pays_its_own_through_kernel import (
    FIGHT_START,
    LIZARDFOLK_ID,
    _body,
    _kernel,
    _struck,
)

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]

SUBJECT_ID, BESIDE_ID = 9003, 9004
BLOW_TICK = FIGHT_START - 1
TICKS = 40
ARCHER_REACH, FAR = 5, 4
KINDS = {"wolf": "wild_beast_pack", "human": "town_council"}
ARMS = ["widened", "reach_test"]
EDGE, OPEN = (40.0, 20.0), (20.0, 20.0)  # the region is 0..40, so x = 40 is the world's east edge

# (tick, winning action, struck id, distance to the archer, tile) per comparison; (tile, distance to the archer, hp) per tick.
Decisions = list[tuple[int, str | None, int | None, float, tuple[float, float]]]
Ticks = list[tuple[tuple[float, float], float, int]]


def _restore_the_reach_test(monkeypatch: pytest.MonkeyPatch, arm: str) -> None:
    if arm == "reach_test":
        monkeypatch.setattr(decide_module, "_cornered_by", lambda entity, state, candidate: (
            candidate.standing is ThreatStanding.ENGAGED and in_swing_reach(state, entity, candidate.body)))


def _hit_by(body: EntityState, *attacker_ids: int) -> EntityState:
    """``body`` just struck by each of ``attacker_ids``, with the open fight's damage taken (a lizardfolk can eat a wolf)."""
    struck = _struck(body, attacker_ids[0], BLOW_TICK)
    taken = struck.combat.last_hit_damage
    record = FightRecord(tuple(FightOpponent(i, 1, None, taken=taken) for i in attacker_ids), started_tick=BLOW_TICK, last_blow_tick=BLOW_TICK,
                         own_level=1, own_band=None)
    return replace(struck, combat=replace(struck.combat, last_hit_attackers=attacker_ids, last_hit_damages=(taken,) * len(attacker_ids), fight_record=record))


def _lizardfolk(eid: int, pos: tuple[float, float], reach: int, quarry: int) -> EntityState:
    """A lizardfolk that has chosen to fight ``quarry``."""
    body = _body(eid, "lizardfolk", "swamp_tribe", pos)
    objective = ObjectiveState(id="step", kind=ObjectiveKind.DEFEAT_ENEMY, target=str(quarry), target_entity_id=quarry, status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p", kind=GoalKind.COMBAT_ENGAGE, status=ProjectStatus.ACTIVE, score=100.0, objectives=[objective], active_objective_id="step")
    return replace(body, combat=replace(body.combat, range=reach),
                   identity=replace(body.identity, personality=replace(body.identity.personality, bravery=1.0)),
                   strategic=replace(body.strategic, projects={"p": project}, current_project_id="p", current_objective_id="step"))


def _scene(  # noqa: PLR0913 -- one keyword per way a row's scene differs
    kind: str, spot: tuple[float, float], *, gap: int = FAR, reach: int = ARCHER_REACH, beside: bool = False, walls: bool = False, stronger: bool = False,
) -> AuthoritativeState:
    x, y = spot
    subject = _body(SUBJECT_ID, kind, KINDS[kind], spot)
    subject = _hit_by(subject, LIZARDFOLK_ID, BESIDE_ID) if beside else _hit_by(subject, LIZARDFOLK_ID)
    archer = _lizardfolk(LIZARDFOLK_ID, (x - gap, y), reach, SUBJECT_ID)
    if stronger:  # stronger really, and as the subject believes of its kind
        archer = replace(archer, combat=replace(archer.combat, hp=1000, max_hp=1000))
        rating = LearnedRating("danger", species_of(archer), "hurt_by", FIGHT_START, "extreme")
        subject = replace(subject, self_model=subject.self_model.with_learned({rating.key: rating}))
    bodies = {SUBJECT_ID: subject, LIZARDFOLK_ID: archer}
    if beside:
        bodies[BESIDE_ID] = _lizardfolk(BESIDE_ID, (x, y + 1.0), 1, SUBJECT_ID)
    land = RegionState(id="land", name="Land", bounds=(0, 0, 40, 40))
    blocked = {(int(x) - 1, int(y)), (int(x) + 1, int(y)), (int(x), int(y) - 1), (int(x), int(y) + 1)} if walls else set()
    return AuthoritativeState(tick=FIGHT_START, seed=1, entities=bodies, world_time=DAY_WORLD_TIME, regions={land.id: land}, blocked_tiles=blocked)


def _run(monkeypatch: pytest.MonkeyPatch, record_property: Callable[[str, object], None], arm: str, state: AuthoritativeState) -> tuple[Decisions, Ticks]:
    """One row per comparison of the subject, and (tile, distance to the archer, hp) after each tick."""
    _restore_the_reach_test(monkeypatch, arm)
    decisions, ticks = [], []

    def note(build_row: Callable[[], dict[str, Any]]) -> None:
        row = build_row()
        if row["entity_id"] != SUBJECT_ID:
            return
        strike = [p for p in row["proposals"] if p["action"] == "STRIKE" and row["winner"] == "STRIKE"]
        target = max(strike, key=lambda p: p["total"])["subject"]["ids"][0] if strike else None
        here = current[0].entities[SUBJECT_ID].navigation.position
        there = current[0].entities[LIZARDFOLK_ID].navigation.position
        decisions.append((row["tick"], row["winner"], target, abs(here[0] - there[0]) + abs(here[1] - there[1]), here))
        print(arm, decisions[-1])

    monkeypatch.setattr(tactical_module, "note_comparison", note)
    kernel = _kernel(state)
    current = [kernel.state]
    try:
        for _ in range(TICKS):
            current[0] = kernel.state
            kernel.tick_once()
            body, archer = kernel.state.entities[SUBJECT_ID], kernel.state.entities[LIZARDFOLK_ID]
            here, there = body.navigation.position, archer.navigation.position
            ticks.append((here, abs(here[0] - there[0]) + abs(here[1] - there[1]), body.combat.hp))
    finally:
        kernel.shutdown()
    record_property("decisions", " ".join(f"{t}:{w}:{target}:{dist:g}:{here[0]:g},{here[1]:g}" for t, w, target, dist, here in decisions))
    return decisions, ticks


def _changes(decisions: Decisions) -> int:
    """How often the decision went from fleeing to striking or back."""
    seen = [winner for _, winner, *_ in decisions if winner in ("FLEE", "STRIKE")]
    return sum(a != b for a, b in zip(seen, seen[1:]))


def _struck_from_afar(decisions: Decisions) -> Decisions:
    return [row for row in decisions if row[1] == "STRIKE" and row[3] > 1]


@pytest.mark.parametrize("arm", ARMS)
@pytest.mark.parametrize("kind", list(KINDS))
def test_at_the_worlds_edge_the_body_closes_on_an_equal_archer(monkeypatch: pytest.MonkeyPatch, record_property: Callable[[str, object], None], kind: str, arm: str) -> None:
    """At most two changes between fleeing and striking, then it closes in."""
    decisions, ticks = _run(monkeypatch, record_property, arm, _scene(kind, EDGE))
    assert decisions, "the subject never compared"
    if arm == "reach_test":
        assert not _struck_from_afar(decisions), decisions
        assert min(dist for _, dist, _ in ticks) == FAR, ticks
        assert ticks[-1][2] < 92, f"the archer never shot again, so the scene shows nothing: {ticks[-1]}"
        return
    assert _struck_from_afar(decisions), decisions
    assert _changes(decisions) <= 2, f"back and forth, rows for rpg-designer: {decisions}"
    assert min(dist for _, dist, _ in ticks) <= 1, ticks


@pytest.mark.parametrize("arm", ARMS)
@pytest.mark.parametrize("kind", list(KINDS))
def test_with_a_way_out_the_body_flees_as_before(monkeypatch: pytest.MonkeyPatch, record_property: Callable[[str, object], None], kind: str, arm: str) -> None:
    """The same attacker with open land behind the body."""
    decisions, ticks = _run(monkeypatch, record_property, arm, _scene(kind, OPEN))
    assert decisions and decisions[0][1] == "FLEE", decisions
    assert max(here[0] for here, _, _ in ticks) > OPEN[0], ticks


@pytest.mark.parametrize("arm", ARMS)
@pytest.mark.parametrize("kind", list(KINDS))
def test_the_body_still_closes_on_an_archer_two_bands_stronger(monkeypatch: pytest.MonkeyPatch, record_property: Callable[[str, object], None], kind: str, arm: str) -> None:
    """Being much the weaker does not stop a cornered body."""
    state = _scene(kind, EDGE, stronger=True)
    reading = read_danger(state.entities[SUBJECT_ID], state)
    assert [t.band_gap <= -2 for t in reading.threats] == [True], f"the scene's archer is not two bands stronger: {reading.inputs}"
    decisions, ticks = _run(monkeypatch, record_property, arm, state)
    if arm == "reach_test":
        assert not _struck_from_afar(decisions), decisions
        assert min(dist for _, dist, _ in ticks) == FAR, ticks
        return
    assert _struck_from_afar(decisions), decisions
    assert min(dist for _, dist, _ in ticks) < FAR, ticks


@pytest.mark.parametrize("arm", ARMS)
@pytest.mark.parametrize("kind", list(KINDS))
def test_an_archer_that_has_walked_out_of_its_range_is_left_alone(monkeypatch: pytest.MonkeyPatch, record_property: Callable[[str, object], None], kind: str, arm: str) -> None:
    """The archer is staged where it has walked to: past the engaged distance and its own reach, after the blow."""
    state = _scene(kind, EDGE, gap=9)
    entities = dict(state.entities)
    entities[LIZARDFOLK_ID] = _body(LIZARDFOLK_ID, "lizardfolk", "swamp_tribe", entities[LIZARDFOLK_ID].navigation.position)
    decisions, _ = _run(monkeypatch, record_property, arm, replace(state, entities=entities))
    assert not [row for row in decisions if row[1] in ("STRIKE", "FLEE")], decisions


@pytest.mark.parametrize("arm", ARMS)
@pytest.mark.parametrize("kind", list(KINDS))
def test_the_attacker_beside_it_is_struck_before_the_one_at_range(monkeypatch: pytest.MonkeyPatch, record_property: Callable[[str, object], None], kind: str, arm: str) -> None:
    """Among several, the one in reach comes first."""
    decisions, _ = _run(monkeypatch, record_property, arm, _scene(kind, EDGE, beside=True))
    struck = [target for _, winner, target, *_ in decisions if winner == "STRIKE"]
    assert struck and struck[0] == BESIDE_ID, decisions


@pytest.mark.parametrize("arm", ARMS)
@pytest.mark.parametrize("kind", list(KINDS))
def test_a_walled_in_body_stays_where_it_is(monkeypatch: pytest.MonkeyPatch, record_property: Callable[[str, object], None], kind: str, arm: str) -> None:
    """Blocked tiles, not terrain walls: they stop a step and not the archer's sight."""
    decisions, ticks = _run(monkeypatch, record_property, arm, _scene(kind, OPEN, walls=True))
    assert {here for here, _, _ in ticks} == {OPEN}, ticks
    assert len(decisions) <= TICKS, decisions
    assert bool(_struck_from_afar(decisions)) is (arm == "widened"), decisions


@pytest.mark.parametrize("kind", list(KINDS))
def test_a_melee_attacker_in_reach_is_answered_exactly_as_before(
    monkeypatch: pytest.MonkeyPatch, record_property: Callable[[str, object], None], kind: str,
) -> None:
    """Both arms take the same decisions."""
    runs = []
    for arm in ARMS:
        with monkeypatch.context() as patch:
            runs.append(_run(patch, record_property, arm, _scene(kind, EDGE, gap=1, reach=1)))
    # The claim is about an attacker in reach: the decisions up to the first one taken with it out of reach.
    widened, reach_test = (list(takewhile(lambda row: row[3] <= 1, decisions)) for decisions, _ in runs)
    assert any(winner == "STRIKE" for _, winner, *_ in widened), runs[0][0]
    assert widened == reach_test

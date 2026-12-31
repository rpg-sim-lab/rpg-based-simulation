"""TCK-20261226-A-CORNERED-BODY-HIT-FROM-BEYOND-ITS-REACH-DOES-NOTHING: a body with no way out answers whoever has just hit it, at whatever distance.

A lizardfolk with a reach of 5 stands 4 tiles west of a wolf or a townsperson it has just struck, and has chosen to fight it. The blow is staged as the two
typed records a landed hit writes (the hit record and the open fight's damage taken); everything after it is the real kernel with a region.

The first rows run twice. ``widened`` is the code as it is. ``reach_test`` is the control: the old reach test of "on the body" is put back, for the
cornered question and for the ranking that asks it too.
The way-out rows (a flight point counts only when it is out of every engaged attacker's reach) run as ``ruled`` and, as their control, as
``point_only``: any flight point is a way out again. The pursuer rows run as ``ruled`` and ``engaged_only``: every engaged threat counts, hit or not.
The ranking row (which body the strike is aimed at) runs as ``ruled`` and ``old_ranking``: being on the body does not order the candidates.
Every decision of the subject is printed (-s) and recorded as a junit property: tick, winning action, its target, distance to the archer, tile, the
archer's tile.
"""
from __future__ import annotations

from dataclasses import replace
from itertools import takewhile
from typing import Any, Callable

import pytest

import src.engine.decision.decide as decide_module
import src.engine.tactical as tactical_module
from src.content.decision_settings import decision_settings
from src.core.decision_bids import ThreatStanding
from src.core.fight import FightOpponent, FightRecord
from src.core.held_intent import HeldAction, HeldIntent, IntentSubject, SubjectKind
from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import purpose_of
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
from src.engine.decision.danger_reading import read_danger, within_engaged_reach
from src.engine.decision.strike_candidates import may_start_on, pair_permitted
from src.engine.legality import LegalityServiceV2
from src.engine.tactical_destinations import retreat_destination
from src.engine.tactical_hold import in_swing_reach
from src.engine.tile_distance import manhattan_tile_distance
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.held_still import neither_steps_nor_strikes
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
LONG_REACH = 20  # longer than a flight step, so a flight point can clear the attacker beside and not the archer
KINDS = {"wolf": "wild_beast_pack", "human": "town_council"}
PEOPLES = {"human": "town_council", "goblin": "goblin_warband"}  # kinds a lizardfolk may not eat, so they may start on it without a blow
ARMS = ["widened", "reach_test"]
WAY_OUT_ARMS = ["ruled", "point_only"]
EDGE, OPEN = (40.0, 20.0), (20.0, 20.0)  # the region is 0..40, so x = 40 is the world's east edge

NEAR_EDGE, FURTHER_IN = (37.0, 20.0), (32.0, 20.0)  # 3 and 8 tiles from the east edge

# (tick, winning action, struck id, distance to the archer, tile, archer's tile) per comparison; (tile, distance to the archer, hp, archer's tile, archer's hp) per tick.
Decisions = list[tuple[int, str | None, int | None, float, tuple[float, float], tuple[float, float]]]
Ticks = list[tuple[tuple[float, float], float, int, tuple[float, float], int]]


def _restore_the_reach_test(monkeypatch: pytest.MonkeyPatch, arm: str) -> None:
    if arm == "reach_test":
        monkeypatch.setattr(decide_module, "_candidate_on_me", lambda entity, state, reading, candidate: (
            candidate.standing is ThreatStanding.ENGAGED and in_swing_reach(state, entity, candidate.body)))


def _any_point_is_a_way_out(monkeypatch: pytest.MonkeyPatch, arm: str) -> None:
    if arm == "point_only":
        monkeypatch.setattr(decide_module, "within_engaged_reach", lambda spot, attacker, rules: False)


def _hit_by(body: EntityState, *attacker_ids: int) -> EntityState:
    """``body`` just struck by each of ``attacker_ids``, with the open fight's damage taken (a lizardfolk can eat a wolf)."""
    struck = _struck(body, attacker_ids[0], BLOW_TICK)
    taken = struck.combat.last_hit_damage
    record = FightRecord(tuple(FightOpponent(i, 1, None, taken=taken) for i in attacker_ids), started_tick=BLOW_TICK, last_blow_tick=BLOW_TICK,
                         own_level=1, own_band=None)
    return replace(struck, combat=replace(struck.combat, last_hit_attackers=attacker_ids, last_hit_damages=(taken,) * len(attacker_ids), fight_record=record))


def _lizardfolk(eid: int, pos: tuple[float, float], reach: int, quarry: int) -> EntityState:
    """A lizardfolk that has chosen to fight ``quarry`` and has lost hp to it in the open fight, so it may start on a foe it could not overcome."""
    body = _body(eid, "lizardfolk", "swamp_tribe", pos)
    objective = ObjectiveState(id="step", kind=ObjectiveKind.DEFEAT_ENEMY, target=str(quarry), target_entity_id=quarry, status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p", kind=GoalKind.COMBAT_ENGAGE, status=ProjectStatus.ACTIVE, score=100.0, objectives=[objective], active_objective_id="step")
    record = FightRecord((FightOpponent(quarry, 1, None, taken=1),), started_tick=BLOW_TICK, last_blow_tick=BLOW_TICK, own_level=1, own_band=None)
    return replace(body, combat=replace(body.combat, range=reach, fight_record=record),
                   identity=replace(body.identity, personality=replace(body.identity.personality, bravery=1.0)),
                   strategic=replace(body.strategic, projects={"p": project}, current_project_id="p", current_objective_id="step"))


def _around(spot: tuple[float, float]) -> list[tuple[int, int]]:
    """The four tiles beside ``spot``."""
    x, y = int(spot[0]), int(spot[1])
    return [(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)]


def _flight_point(state: AuthoritativeState, *attacker_ids: int) -> tuple[float, float] | None:
    """Where the subject's flight from ``attacker_ids`` would head."""
    subject = state.entities[SUBJECT_ID]
    return retreat_destination(state, subject, [state.entities[i] for i in attacker_ids], purpose_of(subject, None, MovementMode.RETREAT))


def _clears(state: AuthoritativeState, point: tuple[float, float], attacker_id: int) -> bool:
    return not within_engaged_reach(point, state.entities[attacker_id], decision_settings())


def _scene(  # noqa: PLR0913 -- one keyword per way a row's scene differs
    kind: str, spot: tuple[float, float], *, gap: int = FAR, reach: int = ARCHER_REACH, beside: bool = False, walls: bool = False, stronger: bool = False,
    hit: bool = True,
) -> AuthoritativeState:
    x, y = spot
    subject = _body(SUBJECT_ID, kind, (KINDS | PEOPLES)[kind], spot)
    if hit:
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
    blocked = set(_around(spot)) - {(int(b.navigation.position[0]), int(b.navigation.position[1])) for b in bodies.values()} if walls else set()
    return AuthoritativeState(tick=FIGHT_START, seed=1, entities=bodies, world_time=DAY_WORLD_TIME, regions={land.id: land}, blocked_tiles=blocked)


def _fleeing(state: AuthoritativeState) -> AuthoritativeState:
    """The subject already holds a flight from the lizardfolk."""
    subject = state.entities[SUBJECT_ID]
    held = HeldIntent(HeldAction.FLEE, IntentSubject(SubjectKind.BODY, (LIZARDFOLK_ID,)), FIGHT_START - 5)
    return replace(state, entities={**state.entities, SUBJECT_ID: replace(subject, task=replace(subject.task, held_intent=held))})


def _run(monkeypatch: pytest.MonkeyPatch, record_property: Callable[[str, object], None], arm: str, state: AuthoritativeState) -> tuple[Decisions, Ticks]:
    """One row per comparison of the subject, and (tile, distance to the archer, hp, archer's tile) after each tick."""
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
        decisions.append((row["tick"], row["winner"], target, abs(here[0] - there[0]) + abs(here[1] - there[1]), here, there))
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
            ticks.append((here, abs(here[0] - there[0]) + abs(here[1] - there[1]), body.combat.hp, there, archer.combat.hp))
    finally:
        kernel.shutdown()
    record_property("decisions", " ".join(
        f"{t}:{w}:{target}:{dist:g}:{here[0]:g},{here[1]:g}:{there[0]:g},{there[1]:g}" for t, w, target, dist, here, there in decisions))
    return decisions, ticks


def _changes(decisions: Decisions) -> int:
    """How often the decision went from fleeing to striking or back while the archer's tile had not changed."""
    seen = [(row[1], row[5]) for row in decisions if row[1] in ("FLEE", "STRIKE")]
    return sum(a != b and was == now for (a, was), (b, now) in zip(seen, seen[1:]))


def _struck_from_afar(decisions: Decisions) -> Decisions:
    return [row for row in decisions if row[1] == "STRIKE" and row[3] > 1]


@pytest.mark.parametrize("arm", ARMS)
@pytest.mark.parametrize("kind", list(KINDS))
def test_at_the_worlds_edge_the_body_closes_on_an_equal_archer(monkeypatch: pytest.MonkeyPatch, record_property: Callable[[str, object], None], kind: str, arm: str) -> None:
    """At most two changes between fleeing and striking, then it closes in."""
    state = _scene(kind, EDGE)
    assert may_start_on(state.entities[LIZARDFOLK_ID], state.entities[SUBJECT_ID], state), "the archer may not start on this foe"
    decisions, ticks = _run(monkeypatch, record_property, arm, state)
    assert decisions, "the subject never compared"
    if arm == "reach_test":
        assert not _struck_from_afar(decisions), decisions
        assert min(row[1] for row in ticks) == FAR, ticks
        assert ticks[-1][2] < 92, f"the archer never shot again, so the scene shows nothing: {ticks[-1]}"
        return
    assert _struck_from_afar(decisions), decisions
    assert _changes(decisions) <= 2, f"back and forth, rows for rpg-designer: {decisions}"
    assert min(row[1] for row in ticks) <= 1, ticks


@pytest.mark.parametrize("arm", ARMS)
@pytest.mark.parametrize("kind", list(KINDS))
def test_with_a_way_out_the_body_flees_as_before(monkeypatch: pytest.MonkeyPatch, record_property: Callable[[str, object], None], kind: str, arm: str) -> None:
    """The same attacker with open land behind the body."""
    decisions, ticks = _run(monkeypatch, record_property, arm, _scene(kind, OPEN))
    assert decisions and decisions[0][1] == "FLEE", decisions
    assert max(row[0][0] for row in ticks) > OPEN[0], ticks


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
        assert min(row[1] for row in ticks) == FAR, ticks
        return
    assert _struck_from_afar(decisions), decisions
    assert _changes(decisions) <= 2, f"back and forth, rows for rpg-designer: {decisions}"
    landed = ticks[-1][4] < state.entities[LIZARDFOLK_ID].combat.hp
    assert landed or ticks[-1][1] <= 1, f"it neither reached the archer nor landed a blow: {ticks}"


@pytest.mark.parametrize("arm", ARMS)
@pytest.mark.parametrize("kind", list(KINDS))
def test_an_archer_that_has_walked_out_of_its_range_is_left_alone(monkeypatch: pytest.MonkeyPatch, record_property: Callable[[str, object], None], kind: str, arm: str) -> None:
    """The archer is staged where it has walked to, past the engaged distance and its own reach, after the blow, and held there by blocked tiles."""
    state = _scene(kind, EDGE, gap=9)
    entities = dict(state.entities)
    entities[LIZARDFOLK_ID] = _body(LIZARDFOLK_ID, "lizardfolk", "swamp_tribe", entities[LIZARDFOLK_ID].navigation.position)
    spot = entities[LIZARDFOLK_ID].navigation.position
    state = replace(state, entities=entities, blocked_tiles=set(_around(spot)))
    assert not within_engaged_reach(entities[SUBJECT_ID].navigation.position, entities[LIZARDFOLK_ID], decision_settings())
    decisions, ticks = _run(monkeypatch, record_property, arm, state)
    assert {row[3] for row in ticks} == {spot}, f"the archer did not stand still: {ticks}"
    beyond = list(takewhile(lambda row: row[1] > FAR, ticks))
    assert beyond, ticks
    # one comparison is made on the state at the start of each of those ticks, and one more on the state the last of them left
    last = FIGHT_START + len(beyond)
    assert not [row for row in decisions if row[0] <= last and row[1] in ("STRIKE", "FLEE")], decisions


@pytest.mark.parametrize("arm", ARMS)
@pytest.mark.parametrize("kind", list(KINDS))
def test_the_attacker_beside_it_is_struck_before_the_one_at_range(monkeypatch: pytest.MonkeyPatch, record_property: Callable[[str, object], None], kind: str, arm: str) -> None:
    """Among several, the one in reach comes first."""
    state = _scene(kind, EDGE, beside=True, walls=True)
    open_tiles = [tile for tile in _around(EDGE) if LegalityServiceV2.verify_occupancy(tile, state, ignore_entity_id=SUBJECT_ID)[0]]
    assert not open_tiles, f"there is a way out: {open_tiles}"
    decisions, _ = _run(monkeypatch, record_property, arm, state)
    struck = [target for _, winner, target, *_ in decisions if winner == "STRIKE"]
    assert struck and struck[0] == BESIDE_ID, decisions


@pytest.mark.parametrize("arm", ARMS)
@pytest.mark.parametrize("kind", list(KINDS))
def test_a_walled_in_body_stays_where_it_is(monkeypatch: pytest.MonkeyPatch, record_property: Callable[[str, object], None], kind: str, arm: str) -> None:
    """Blocked tiles, not terrain walls: they stop a step and not the archer's sight."""
    decisions, ticks = _run(monkeypatch, record_property, arm, _scene(kind, OPEN, walls=True))
    assert {row[0] for row in ticks} == {OPEN}, ticks
    assert decisions and len({row[0] for row in decisions}) == len(decisions), f"one comparison a tick at most: {decisions}"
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


def _start_of_a_melee_blow(kind: str, spot: tuple[float, float]) -> tuple[AuthoritativeState, tuple[float, float]]:
    """A melee lizardfolk beside the body, west of it, and the point a flight from it would head to."""
    state = _scene(kind, spot, gap=1, reach=1)
    point = _flight_point(state, LIZARDFOLK_ID)
    assert point == EDGE, f"the flight must head to the world's edge: {point}"
    assert may_start_on(state.entities[SUBJECT_ID], state.entities[LIZARDFOLK_ID], state), "the body has no strike to make"
    return state, point


@pytest.mark.parametrize("arm", WAY_OUT_ARMS)
@pytest.mark.parametrize("kind", list(KINDS))
def test_three_tiles_from_the_edge_the_body_turns_on_a_melee_attacker(
    monkeypatch: pytest.MonkeyPatch, record_property: Callable[[str, object], None], kind: str, arm: str,
) -> None:
    """The flight point is 4 tiles from the attacker and it stays engaged at 4: a run into a dead end is no way out."""
    state, point = _start_of_a_melee_blow(kind, NEAR_EDGE)
    attacker = state.entities[LIZARDFOLK_ID]
    assert manhattan_tile_distance(point, attacker.navigation.position) == 4 and not _clears(state, point, LIZARDFOLK_ID)
    _any_point_is_a_way_out(monkeypatch, arm)
    decisions, _ = _run(monkeypatch, record_property, "widened", state)
    assert decisions, "the subject never compared"
    if arm == "point_only":
        assert decisions[0][1] == "FLEE", decisions
        return
    assert (decisions[0][1], decisions[0][2]) == ("STRIKE", LIZARDFOLK_ID), decisions
    standing = list(takewhile(lambda row: row[5] == attacker.navigation.position, decisions))
    assert "FLEE" not in [row[1] for row in standing], decisions


@pytest.mark.parametrize("arm", WAY_OUT_ARMS)
@pytest.mark.parametrize("kind", list(KINDS))
def test_eight_tiles_from_the_edge_the_body_flees_a_melee_attacker(
    monkeypatch: pytest.MonkeyPatch, record_property: Callable[[str, object], None], kind: str, arm: str,
) -> None:
    """The same scene further in: the flight point is out of the attacker's reach."""
    state, point = _start_of_a_melee_blow(kind, FURTHER_IN)
    assert _clears(state, point, LIZARDFOLK_ID)
    _any_point_is_a_way_out(monkeypatch, arm)
    decisions, ticks = _run(monkeypatch, record_property, "widened", state)
    assert decisions and decisions[0][1] == "FLEE", decisions
    assert max(row[0][0] for row in ticks) > FURTHER_IN[0], ticks


def test_with_no_strike_possible_the_body_still_runs_the_few_tiles(monkeypatch: pytest.MonkeyPatch, record_property: Callable[[str, object], None]) -> None:
    """A wolf already fleeing a lizardfolk beside it that has not hit it: it could be eaten and has taken no hp, so it has nobody it may start on.
    After a blow it would: the blow writes the hp taken into its fight record."""
    state = _fleeing(_scene("wolf", NEAR_EDGE, gap=1, reach=1, hit=False))
    subject, hunter = state.entities[SUBJECT_ID], state.entities[LIZARDFOLK_ID]
    assert in_swing_reach(state, subject, hunter) and not may_start_on(subject, hunter, state), "the scene's wolf may start on the lizardfolk"
    point = _flight_point(state, LIZARDFOLK_ID)
    assert point == EDGE and not _clears(state, point, LIZARDFOLK_ID), point
    decisions, ticks = _run(monkeypatch, record_property, "widened", state)
    assert decisions and decisions[0][1] == "FLEE", decisions
    assert max(row[0][0] for row in ticks) > NEAR_EDGE[0], ticks


@pytest.mark.parametrize("arm", ["ruled", "engaged_only"])
@pytest.mark.parametrize("landed", [False, True], ids=["no_blow", "one_blow"])
@pytest.mark.parametrize("kind", list(PEOPLES))
def test_in_flight_at_the_edge_the_body_turns_only_on_a_pursuer_that_has_hit_it(
    monkeypatch: pytest.MonkeyPatch, record_property: Callable[[str, object], None], kind: str, landed: bool, arm: str,
) -> None:
    """A pursuer stepping closer holds the flight whether or not it has hit; only a blow makes it one to go for from beyond swing reach.
    Every row has the same place and pursuer; the blow's records on the subject are the only difference. The pursuer has no readiness and regains
    none, and its next step is never due, so after the staged blow it neither steps nor strikes."""
    state = _fleeing(_scene(kind, NEAR_EDGE, reach=LONG_REACH, stronger=True, hit=landed))
    subject, pursuer = state.entities[SUBJECT_ID], state.entities[LIZARDFOLK_ID]
    x, y = pursuer.navigation.position
    pursuer = neither_steps_nor_strikes(replace(pursuer, navigation=replace(pursuer.navigation, last_position=(x - 1.0, y), last_moved_tick=FIGHT_START)))
    state = replace(state, entities={**state.entities, LIZARDFOLK_ID: pursuer})
    assert may_start_on(subject, pursuer, state) and pair_permitted(subject, pursuer, state), "the body has no strike to make"
    assert not in_swing_reach(state, subject, pursuer)
    assert [t.standing for t in read_danger(subject, state).threats] == [ThreatStanding.ENGAGED], "the held flight must keep the pursuer engaged"
    point = _flight_point(state, LIZARDFOLK_ID)
    assert point is None or not _clears(state, point, LIZARDFOLK_ID), point
    if arm == "engaged_only":
        monkeypatch.setattr(decide_module, "_on_me", lambda entity, state, threat: threat.standing is ThreatStanding.ENGAGED)
    decisions, ticks = _run(monkeypatch, record_property, "widened", state)
    assert decisions, "the subject never compared"
    if landed or arm == "engaged_only":
        assert (decisions[0][1], decisions[0][2]) == ("STRIKE", LIZARDFOLK_ID), decisions
        return
    assert decisions[0][1] == "FLEE", decisions
    # No blow and never within the body's own reach, so a strike at any point of the window could only be the rule broken.
    assert {(row[3], row[2]) for row in ticks} == {((x, y), subject.combat.hp)}, f"the pursuer moved or landed a blow: {ticks}"
    assert min(row[1] for row in ticks) > subject.combat.range, ticks
    assert "STRIKE" not in [row[1] for row in decisions], decisions


@pytest.mark.parametrize("arm", WAY_OUT_ARMS)
@pytest.mark.parametrize("kind", list(KINDS))
def test_a_flight_point_that_clears_only_one_of_two_attackers_is_no_way_out(
    monkeypatch: pytest.MonkeyPatch, record_property: Callable[[str, object], None], kind: str, arm: str,
) -> None:
    """Open land: the point is out of reach of the one beside the body and inside the long reach of the archer."""
    state = _scene(kind, OPEN, reach=LONG_REACH, beside=True)
    point = _flight_point(state, LIZARDFOLK_ID, BESIDE_ID)
    assert point is not None and _clears(state, point, BESIDE_ID) and not _clears(state, point, LIZARDFOLK_ID), point
    _any_point_is_a_way_out(monkeypatch, arm)
    decisions, _ = _run(monkeypatch, record_property, "widened", state)
    assert decisions, "the subject never compared"
    assert decisions[0][1] == ("FLEE" if arm == "point_only" else "STRIKE"), decisions


def _rank_without_on_me(monkeypatch: pytest.MonkeyPatch) -> None:
    """The old ranking: "on me" answers no while the defence candidate is picked, and only then."""
    pick = decide_module._defence_candidate

    def old(*args: Any) -> Any:
        with monkeypatch.context() as patch:
            patch.setattr(decide_module, "_candidate_on_me", lambda entity, state, reading, candidate: False)
            return pick(*args)

    monkeypatch.setattr(decide_module, "_defence_candidate", old)


def _aimed_at(state: AuthoritativeState) -> list[int]:
    """The bodies the subject's strike proposals are aimed at."""
    subject = state.entities[SUBJECT_ID]
    scored = decide_module.decide(subject, state, read_danger(subject, state)).choice.scored
    return [s.proposal.subject.ids[0] for s in scored if s.proposal.action is HeldAction.STRIKE]


def _with_a_weaker_pursuer(kind: str) -> AuthoritativeState:
    """A flight held from a body 2 tiles west that has just stepped closer and never hit, and a stronger archer 4 tiles west that has."""
    state = _scene(kind, EDGE, reach=LONG_REACH, stronger=True)
    other = next(k for k in PEOPLES if k != kind)
    x, y = EDGE[0] - 2, EDGE[1]
    pursuer = _body(BESIDE_ID, other, PEOPLES[other], (x, y))
    pursuer = replace(pursuer, navigation=replace(pursuer.navigation, last_position=(x - 1.0, y), last_moved_tick=FIGHT_START))
    subject = state.entities[SUBJECT_ID]
    held = HeldIntent(HeldAction.FLEE, IntentSubject(SubjectKind.BODY, (BESIDE_ID,)), FIGHT_START - 5)
    subject = replace(subject, task=replace(subject.task, held_intent=held))
    return replace(state, entities={**state.entities, SUBJECT_ID: subject, BESIDE_ID: pursuer})


@pytest.mark.parametrize("arm", ["ruled", "old_ranking"])
@pytest.mark.parametrize("kind", list(PEOPLES))
def test_the_archer_that_hit_is_gone_for_ahead_of_a_weaker_pursuer_that_never_did(
    monkeypatch: pytest.MonkeyPatch, record_property: Callable[[str, object], None], kind: str, arm: str,
) -> None:
    """Both are engaged and beyond swing reach. Without "on me" in the ranking the strike goes to the pursuer, no danger is put on it, and nothing wins."""
    state = _with_a_weaker_pursuer(kind)
    subject = state.entities[SUBJECT_ID]
    threats = {t.body.id: t for t in read_danger(subject, state).threats}
    assert {i: t.standing for i, t in threats.items()} == {LIZARDFOLK_ID: ThreatStanding.ENGAGED, BESIDE_ID: ThreatStanding.ENGAGED}
    assert threats[BESIDE_ID].band_gap > threats[LIZARDFOLK_ID].band_gap, "the pursuer is not the weaker of the two"
    for other in (LIZARDFOLK_ID, BESIDE_ID):
        body = state.entities[other]
        assert may_start_on(subject, body, state) and pair_permitted(subject, body, state) and not in_swing_reach(state, subject, body)
    point = _flight_point(state, LIZARDFOLK_ID, BESIDE_ID)
    assert point is None or not _clears(state, point, LIZARDFOLK_ID), point
    with monkeypatch.context() as patch:
        _rank_without_on_me(patch)
        assert _aimed_at(state) == [BESIDE_ID], "the pursuer would not otherwise win"
    if arm == "old_ranking":
        _rank_without_on_me(monkeypatch)
    decisions, _ = _run(monkeypatch, record_property, "widened", state)
    assert decisions, "the subject never compared"
    if arm == "old_ranking":
        assert decisions[0][1] is None, decisions
        return
    assert (decisions[0][1], decisions[0][2]) == ("STRIKE", LIZARDFOLK_ID), decisions

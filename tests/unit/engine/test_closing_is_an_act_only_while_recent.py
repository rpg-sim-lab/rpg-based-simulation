"""TCK-20261130-A-STILL-OR-SLEEPING-HOSTILE-ACTS-ON-A-SUBJECT-FOREVER-AFTER-ONE-CLOSING-STEP (HARD, M1; designer rulings f8a5b984).

Closing is an act only while recent: `closed_the_distance(other, subject, tick)` is True only when the geometry holds (last step closed the distance, within THREAT_RANGE) AND `other` moved within
`closing_recent_ticks` (data, 10) of `tick`. A hostile that closed and then stands still, or sleeps, stops acting on the subject, so it stops holding a pressing need back (`need_yields`), stops
engaging the pair (`is_engaged`: the stored-step hold, the 2-tick wake) and stops being "coming for" the subject (the TARGETED term). A hit inside its window still acts. No tick, or a body that never stepped,
reads not closing. Each row is red on main (closing read unbounded) except the live-mover and hit rows, which pin what must NOT change.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.engine.behavior_consumers import configure_behavior_consumers, reset_behavior_consumers
from src.engine.candidate_selector import MovementCandidateSelector as MCS
from src.engine.engagement_hold import closing_recent_ticks
from src.engine.hostility import is_engaged
from src.engine.decision.threat_reading import ThreatTerm, read_threats
from src.engine.tactical_threat import closed_the_distance, coming_for, hostile_acts_on, need_yields
from tests.helpers.judgement import clock

NOW = 100
W = 10  # the shipped data value; test_the_shipped_window_is_ten pins it, so a retune names this file


@pytest.fixture(scope="module", autouse=True)
def _consumers():
    from src.content.repository import CatalogRepository

    repo = CatalogRepository("data/content")
    repo.load_all()
    configure_behavior_consumers(repo)
    yield
    reset_behavior_consumers()


def _subject(pos=(10.0, 10.0)):
    return (V2EntityBuilder(1).kind("hero").location(*pos).identity(role=EntityRole.HERO, faction=Faction.HERO_GUILD)
            .combat(hp=100, max_hp=100, attack_range=1, readiness=100.0, alive=True).lifecycle(active=True).build())


def _closer(moved, pos=(10.0, 13.0), came_from=(10.0, 14.0)):
    """A monster whose last step brought it from ``came_from`` to ``pos`` (nearer the subject), made at tick ``moved`` (None: it never stepped)."""
    m = (V2EntityBuilder(2).kind("monster").location(*pos).identity(role=EntityRole.MONSTER, faction=Faction.MONSTER_HORDE)
         .combat(hp=100, max_hp=100, attack_range=1, readiness=100.0, alive=True).lifecycle(active=True).build())
    return replace(m, navigation=replace(m.navigation, last_position=came_from, last_moved_tick=moved))


def _all_four_read(subject, hostile, tick=NOW):
    return {
        "acts": hostile_acts_on(hostile, subject, tick),
        "need_yields": need_yields(subject, [hostile], tick),
        "engaged": is_engaged(subject, hostile, tick),
        "targeted": ThreatTerm.TARGETED in read_threats(subject, [hostile], clock(tick=tick)).terms,
    }


def test_the_shipped_window_is_ten():
    assert closing_recent_ticks() == W


def test_1_a_hostile_that_closed_and_stood_longer_than_the_window_is_not_acting_engaged_or_targeting():
    stale = _closer(moved=NOW - 40)
    assert _all_four_read(_subject(), stale) == {"acts": False, "need_yields": False, "engaged": False, "targeted": False}


@pytest.mark.parametrize("age,reads", [(0, True), (W - 1, True), (W, True), (W + 1, False)])
def test_2_the_window_is_inclusive_at_exactly_w_and_over_at_w_plus_one(age, reads):
    got = _all_four_read(_subject(), _closer(moved=NOW - age))
    assert set(got.values()) == {reads}, got


def test_3_a_body_asleep_after_a_close_is_not_acting():
    """Asleep by its task (a rest in place: `sleep_debt.is_asleep`), on its tile (not lodged): it closed once, 40 ticks ago, and has slept since. Its closing stays recent for W ticks of the sleep and then lapses."""
    from src.core.state import TaskComponent
    from src.engine.sleep_debt import is_asleep

    def sleeping(moved):
        body = _closer(moved=moved)
        return replace(body, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "REST"}))

    asleep = sleeping(NOW - 40)
    assert is_asleep(asleep) and asleep.navigation.lodged_in is None  # the setup is real: asleep by task, on a tile
    assert not hostile_acts_on(asleep, _subject(), NOW) and not need_yields(_subject(), [asleep], NOW)
    assert hostile_acts_on(sleeping(NOW - 1), _subject(), NOW)  # the same sleeper, one tick after its step: still an act (the rule bounds the step, not the task)


def test_4_a_live_mover_closing_every_step_still_acts():
    """Green on main and after: a body that steps every tick has last_moved_tick = tick - 1 each time, so it always reads recent."""
    subject = _subject()
    for tick in range(NOW, NOW + 30):
        mover = _closer(moved=tick - 1)
        got = _all_four_read(subject, mover, tick)
        assert set(got.values()) == {True}, (tick, got)


def test_5_a_hit_inside_its_window_still_acts_after_the_closing_has_lapsed():
    subject = _subject()
    stale = _closer(moved=NOW - 40)
    struck = replace(subject, combat=replace(subject.combat, last_hit_tick=NOW - 3, last_hit_attackers=(stale.id,)))
    assert not closed_the_distance(stale, struck, NOW)
    assert hostile_acts_on(stale, struck, NOW) and coming_for(stale, struck, NOW)


def test_6_a_body_that_never_stepped_reads_not_closing():
    """last_moved_tick None (a checkpoint restored from before the field, or a body that never moved): closing is not read until it next moves."""
    assert not closed_the_distance(_closer(moved=None), _subject(), NOW)


def test_7_a_still_hostile_beside_the_subject_no_longer_holds_the_pair_engaged_so_the_decision_32_wake_returns():
    walker = _subject()
    names_walker = _closer(moved=0, pos=(10.0, 11.0), came_from=(10.0, 12.0))
    names_walker = replace(names_walker, task=replace(names_walker.task, payload={"action": "ATTACK", "target_id": 1}))
    ents = {1: walker, 2: names_walker}
    recent = MCS.unengaged_adjacent_hostile(walker, ents, context=clock(False, 1))
    lapsed = MCS.unengaged_adjacent_hostile(walker, ents, context=clock(False, W + 1))
    assert recent is False  # it just came up beside the walker: engaged, held (CONFLICT-04)
    assert lapsed is True  # it closed once and has stood since: unengaged, so the brain is woken within the cooldown


def test_8_no_tick_reads_no_closing():
    closer = _closer(moved=NOW - 1)
    assert closed_the_distance(closer, _subject(), NOW)
    assert not closed_the_distance(closer, _subject(), None)
    assert not coming_for(closer, _subject(), None)
    assert not is_engaged(_subject(), closer, None)
    assert ThreatTerm.TARGETED not in read_threats(_subject(), [closer], clock()).terms

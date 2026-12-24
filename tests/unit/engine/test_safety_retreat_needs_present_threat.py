"""TCK-20261007-SAFETY-DISPOSITION-TRIGGERS-RETREAT-ON-SIGHT-AGENCY-07.

World Rule AGENCY-07 (the flight is now the scored brain's FLEE_THREAT): a cautious disposition lowers the bar at which a threat makes a subject run and never
makes it run by itself. Before this ticket the SAFETY_PRESSURE_RETREAT branch fired on `hostiles and
safety_pressure > 0.75`, so every `high`-safety entity fled the moment any hostile was perceived, at full
health, with the hostile far away and not targeting it. These tests pin the present-threat gate.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content.repository import CatalogRepository
from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.state import AuthoritativeState, RegionState
from src.engine.behavior_consumers import configure_behavior_consumers, reset_behavior_consumers
from src.engine.tactical import TacticalDecisionSystem
from src.engine.decision.threat_reading import ThreatTerm, read_threats
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.judgement import clock
from src.domains.combat_engagement.memory_store import opponent_subject_key
from src.domains.combat_engagement.schema import OpponentModel


@pytest.fixture(scope="module", autouse=True)
def _consumers():
    repo = CatalogRepository("data/content")
    repo.load_all()
    configure_behavior_consumers(repo)
    yield
    reset_behavior_consumers()


def _entity(eid, faction, pos, *, hp=100, max_hp=100, atk=None, **props):
    e = (
        V2EntityBuilder(eid).kind("hero" if faction == Faction.HERO_GUILD else "monster")
        .location(float(pos[0]), float(pos[1])).identity(faction=faction)
        .combat(hp=hp, max_hp=max_hp, alive=True, tactical_role="VANGUARD", readiness=100.0)
        .lifecycle(active=True).build()
    )
    if atk is not None:
        e = replace(e, combat=replace(e.combat, atk=atk))
    if props:
        e = replace(e, identity=replace(e.identity, properties={**(e.identity.properties or {}), **props}))
    return e


def _acquainted(subject, hostile):
    """A clever subject (a human) that holds a memory entry for ``hostile``, so it reads the hostile's band (OBSERVED), never the kind's belief."""
    entry = OpponentModel(subject_key=opponent_subject_key(hostile.id), estimated_power=1.0, uncertainty=0.5, confidence=0.5, outcomes=())
    memory = replace(subject.cognition.memory, combat=replace(subject.cognition.memory.combat, opponent_stats={opponent_subject_key(hostile.id): entry}))
    return replace(subject, kind="human", identity=replace(subject.identity, properties={**(subject.identity.properties or {}), "species_id": "human"}),
                   cognition=replace(subject.cognition, memory=memory))


def _strong_hostile():
    return _hostile((3.0, 0.0), atk=80, max_hp=400, hp=400)


def _cautious(pos=(0.0, 0.0), **kw):
    # cautious_commoner: a `high` safety drive, so safety_pressure 0.9 (data/content/living/drive_profiles.yaml)
    return _entity(1, Faction.HERO_GUILD, pos, drive_profile_id="cautious_commoner", **kw)


def _hostile(pos, *, targeting=None, last_position=None, **kw):
    m = _entity(2, Faction.MONSTER_HORDE, pos, **kw)
    if targeting is not None:
        m = replace(m, task=replace(m.task, payload={"target_id": targeting}))
    if last_position is not None:
        m = replace(m, navigation=replace(m.navigation, last_position=last_position, last_moved_tick=0))  # the step was made at tick 0, recent at the tick 1 these rows read (closing is an act only while recent)
    return m


def _payload(subject, hostile, regions=None):
    state = AuthoritativeState(world_time=DAY_WORLD_TIME, tick=1, seed=1, entities={subject.id: subject, hostile.id: hostile}, regions=regions or {})
    update = TacticalDecisionSystem.evaluate_entity_intent(state, subject)
    return (update.task.payload_set or {}) if update is not None and update.task is not None else {}


def _reason(subject, hostile):
    return _payload(subject, hostile).get("reason")


# --- the defect: a trait must not decide flight on sight ------------------------------------------------------

def test_a_cautious_subject_at_full_health_does_not_flee_a_distant_untargeting_hostile():
    reason = _reason(_cautious(), _hostile((8.0, 0.0)))
    assert reason != "FLEE_THREAT"


def _struck(subject, tick=1):
    """The subject felt a hit from hostile 2 at ``tick`` (the typed hit record: observable, unlike the hostile's task)."""
    return replace(subject, combat=replace(subject.combat, last_hit_tick=tick, last_hit_attackers=(2,)))


def _ranged(hostile):
    """The same hostile with a range that covers the distance it struck from."""
    return replace(hostile, combat=replace(hostile.combat, range=8))


def test_the_same_subject_does_flee_once_that_distant_hostile_has_struck_it():
    """Positive control: the hostile is perceived and the branch is reachable at this distance. PERC-02b: 'coming for it' is a hit it felt or a closing step within THREAT_RANGE, not the hostile's task."""
    assert _payload(_struck(_cautious()), _ranged(_hostile((8.0, 0.0))), _OPEN_GROUND).get("reason") == "FLEE_THREAT"


def test_a_hitter_out_of_its_own_range_and_beyond_threat_range_is_not_fled():
    assert _payload(_struck(_cautious()), _hostile((8.0, 0.0)), _OPEN_GROUND).get("reason") != "FLEE_THREAT"


def test_a_still_targeter_at_that_distance_is_not_a_present_threat_and_the_subject_does_not_flee_it():
    """PERC-02b known limit (divergence 2.211): a hostile whose task names the subject but which has neither closed nor struck is not coming for it yet."""
    assert _reason(_cautious(), _hostile((8.0, 0.0), targeting=1)) != "FLEE_THREAT"


@pytest.mark.parametrize("name,subject,hostile,reason", [
    ("wounded", _cautious(hp=60), _hostile((8.0, 0.0)), "KEEP_DISTANCE"),
    ("adjacent", _cautious(), _hostile((1.0, 0.0)), "KEEP_DISTANCE"),
    ("targeted", _struck(_cautious()), _ranged(_hostile((8.0, 0.0))), "FLEE_THREAT"),
    ("closing", _cautious(), _hostile((4.0, 0.0), last_position=(6.0, 0.0)), "FLEE_THREAT"),
])
def test_each_present_threat_makes_a_cautious_subject_move_away(name, subject, hostile, reason):
    assert _payload(subject, hostile, _OPEN_GROUND).get("reason") == reason, name


# A region gives the subject somewhere to go: without one it is cornered and a stranger that does nothing gets no answer.
_OPEN_GROUND = {"open": RegionState(id="open", name="open", bounds=(-50, -50, 50, 50))}


def test_a_stronger_stranger_standing_idle_is_kept_at_a_distance():
    subject, hostile = _acquainted(_cautious(), _strong_hostile()), _strong_hostile()
    payload = _payload(subject, hostile, _OPEN_GROUND)
    assert payload.get("reason") == "KEEP_DISTANCE"
    (hx, hy), (sx, sy), (tx, ty) = hostile.navigation.position, subject.navigation.position, payload["target_position"]
    assert abs(tx - hx) + abs(ty - hy) > abs(sx - hx) + abs(sy - hy)


def test_the_same_stranger_closing_is_fled():
    subject = _acquainted(_cautious(), _strong_hostile())
    hostile = _hostile((3.0, 0.0), atk=80, max_hp=400, hp=400, last_position=(5.0, 0.0))
    assert _payload(subject, hostile, _OPEN_GROUND).get("reason") == "FLEE_THREAT"


# --- the terms -------------------------------------------------------------------------------------------------

def test_no_term_holds_for_a_healthy_subject_and_a_distant_untargeting_hostile():
    assert list(read_threats(_cautious(), [_hostile((8.0, 0.0))], clock()).terms) == []


def test_each_term_is_reported_by_name():
    assert list(read_threats(_cautious(hp=60), [_hostile((8.0, 0.0))], clock()).terms) == [ThreatTerm.WOUNDED]
    assert read_threats(_cautious(), [_hostile((1.0, 0.0))], clock()).terms[0] == ThreatTerm.ADJACENT
    assert list(read_threats(_cautious(), [_hostile((8.0, 0.0), last_position=(9.0, 0.0))], clock(tick=1)).terms) == []  # closing, but beyond THREAT_RANGE: not coming for the subject
    struck = replace(_cautious(), combat=replace(_cautious().combat, last_hit_tick=5, last_hit_attackers=(2,)))
    assert list(read_threats(struck, [_hostile((8.0, 0.0))], clock(tick=6)).terms) == [ThreatTerm.TARGETED]  # it struck the subject within the window
    assert list(read_threats(struck, [_hostile((8.0, 0.0))], clock()).terms) == []  # no tick: neither half reads
    assert list(read_threats(_cautious(), [_hostile((4.0, 0.0), last_position=(6.0, 0.0))], clock(tick=1)).terms) == [ThreatTerm.TARGETED, ThreatTerm.CLOSING]  # one observable, two terms inside the range
    assert ThreatTerm.OUTMATCHED in read_threats(_acquainted(_cautious(), _strong_hostile()), [_strong_hostile()], clock()).terms
    # the same hostile as a stranger is read at the kind-belief default, whatever its stats: not outmatched (the design: stats are read only as far as the subject knows the body)
    assert ThreatTerm.OUTMATCHED not in read_threats(_cautious(), [_strong_hostile()], clock()).terms


def test_a_hostile_stepping_away_or_beyond_range_is_not_closing():
    assert list(read_threats(_cautious(), [_hostile((4.0, 0.0), last_position=(3.0, 0.0))], clock(tick=1)).terms) == []
    assert list(read_threats(_cautious(), [_hostile((6.0, 0.0), last_position=(8.0, 0.0))], clock(tick=1)).terms) == []


def test_a_strong_hostile_beyond_threat_range_does_not_outmatch_the_subject():
    assert list(read_threats(_cautious(), [_hostile((9.0, 0.0), atk=80, max_hp=400, hp=400)], clock()).terms) == []


def test_a_bystander_targeted_by_the_hostile_is_not_a_threat_to_the_subject():
    assert list(read_threats(_cautious(), [_hostile((8.0, 0.0), targeting=99)], clock()).terms) == []


def test_a_hostile_whose_task_names_the_subject_but_has_not_closed_or_struck_is_not_targeted():
    assert list(read_threats(_cautious(), [_hostile((8.0, 0.0), targeting=1)], clock()).terms) == []

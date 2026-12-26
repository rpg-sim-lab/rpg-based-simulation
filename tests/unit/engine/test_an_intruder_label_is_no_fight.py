"""TCK-20261226-AN-INTRUDER-LABEL-IS-READ-AS-A-FIGHT-ALREADY-ON: the two hostile lists ask the pair's real engagement, so a body whose only
label is "intruder" is listed once it is coming for the subject or has hit it, and not while it only stands there."""
from dataclasses import replace

import pytest

from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.content_semantics.faction import are_entities_hostile, get_faction_semantics_service
from src.core.state import AuthoritativeState, NavigationComponent
from src.engine.cognition import AppraisalSystem
from src.engine.danger_reports import _end_cause, danger_settings
from src.engine.perceived_neighbours import perceived_hostiles
from src.engine.perceived_neighbours import SensoryFilter
from src.engine.side_defence import noticing_context
from src.engine.tactical_threat import perceived_threats
from src.systems.strategic_systems import intelligence
from src.systems.world_systems.intake import ConcernIntakeSystem
from tests.unit.combat.test_tactical_destinations import _entity, _state

# Observer faction and the other's: each pair is hostile by the intruder label alone.
PAIRS = [("wild_beast_pack", "town_council"), ("swamp_tribe", "merchant_league")]


def _body(eid, faction, pos):
    bucket = get_faction_semantics_service().get_legacy_faction_bucket(faction)
    body = _entity(eid, bucket, pos=pos)
    return replace(body, identity=replace(body.identity, properties={**body.identity.properties, "faction_id": faction}))


def _listed(me, other):
    state = _state(me, other)
    return ([b.id for b in perceived_threats(me, [other], state)], [b.id for b in perceived_hostiles(me, state)])


@pytest.mark.parametrize("observer,stranger", PAIRS)
def test_a_stranger_that_only_stands_there_is_on_neither_list(observer, stranger):
    me = _body(1, observer, (20.0, 20.0))
    other = _body(2, stranger, (20.0, 28.0))
    assert _listed(me, other) == ([], [])


@pytest.mark.parametrize("observer,stranger", PAIRS)
def test_one_that_closes_in_is_on_both(observer, stranger):
    me = _body(1, observer, (20.0, 20.0))
    other = _body(2, stranger, (20.0, 23.0))
    other = replace(other, navigation=NavigationComponent(position=(20.0, 23.0), last_position=(20.0, 24.0), last_moved_tick=0))
    assert _listed(me, other) == ([2], [2])


@pytest.mark.parametrize("observer,stranger", PAIRS)
def test_one_that_struck_is_on_both(observer, stranger):
    me = _body(1, observer, (20.0, 20.0))
    other = _body(2, stranger, (20.0, 26.0))
    me = replace(me, combat=replace(me.combat, last_hit_attackers=(2,), last_hit_damages=(3,), last_hit_tick=0))
    assert _listed(me, other) == ([2], [2])


@pytest.mark.parametrize("observer,stranger", PAIRS)
def test_the_six_noticing_sites_give_one_answer(observer, stranger):
    for gap, last, expected in ((8.0, None, False), (3.0, None, False), (3.0, 4.0, True)):  # 3 idle: inside the concern scan's reach
        me = _body(1, observer, (20.0, 20.0))
        other = _body(2, stranger, (20.0, 20.0 + gap))
        if last is not None:
            other = replace(other, navigation=NavigationComponent(position=(20.0, 20.0 + gap), last_position=(20.0, 20.0 + last), last_moved_tick=0))
        state = _state(me, other)
        friend = _body(3, observer, (20.0, 22.0))
        ranked = SensoryFilter.filter_saliency(me, [(2, other), (3, friend)], max_targets=2, tick=state.tick, bodies=state.entities)
        salient = are_entities_hostile(me, other, noticing_context(me, other, distance=gap, tick=state.tick, bodies=state.entities))
        concern = any(c.kind == "danger" for c in ConcernIntakeSystem.evaluate_salience(me, [(2, other)], state))
        assert [b.id for b in ranked] == ([2, 3] if expected else [3, 2])  # the hostility term puts it before the nearer friend
        assert salient is expected
        assert _listed(me, other) == (([2], [2]) if expected else ([], []))
        assert intelligence._threat_resolved(me, state) is not expected  # the end of a retreat: it ends with an idle intruder in view
        assert concern is expected


def test_a_threat_row_counts_beyond_five_tiles_as_before():
    me = _body(1, "town_council", (20.0, 20.0))
    other = _body(2, "wild_beast_pack", (20.0, 28.0))
    assert _listed(me, other) == ([2], [2])
    assert not intelligence._threat_resolved(me, _state(me, other))


@pytest.mark.parametrize("stranger,adds", [("merchant_league", False), ("goblin_warband", True)])
def test_an_idle_intruder_adds_no_panic_when_outnumbering_and_a_real_enemy_does(stranger, adds):
    me = _body(1, "swamp_tribe" if not adds else "town_council", (20.0, 20.0))
    others = [_body(i, stranger, (20.0, 24.0 + i)) for i in (2, 3, 4)]
    alone = AppraisalSystem.evaluate_emotional_state(me, [], context=AuthoritativeState(tick=1, seed=42)).panic_level
    assert (AppraisalSystem.evaluate_emotional_state(me, others, context=AuthoritativeState(tick=1, seed=42)).panic_level > alone) is adds


def _told(me, victim_id, sense, tick):
    """``me`` holding a report that body 2 attacked ``victim_id`` at ``me``'s own tile (so ``me`` has arrived at it)."""
    report = DangerReport(kind=DangerKind.ATTACK, affected_id=victim_id, place=me.navigation.position, first_tick=tick, last_tick=tick, sense=sense, source_id=2)
    return replace(me, cognition=replace(me.cognition, memory=replace(me.cognition.memory, dangers=(report,))))


@pytest.mark.parametrize("sense", [DangerSense.SEEN, DangerSense.HEARD])
@pytest.mark.parametrize("observer,stranger", PAIRS)
def test_an_intruder_reported_as_attacking_a_fellow_is_listed_and_one_reported_for_another_is_not(observer, stranger, sense):
    other = _body(2, stranger, (20.0, 26.0))
    fellow, outsider = _body(3, observer, (20.0, 21.0)), _body(4, stranger, (21.0, 20.0))
    for victim, expected in ((fellow, True), (outsider, False)):
        me = _told(_body(1, observer, (20.0, 20.0)), victim.id, sense, 0)
        state = _state(me, other, victim)
        assert perceived_threats(me, [other], state) == ([other] if expected else [])
        assert (2 in [b.id for b in perceived_hostiles(me, state)]) is expected


@pytest.mark.parametrize("observer,stranger", PAIRS)
def test_a_report_does_not_keep_itself_alive_with_the_attacker_idle_in_view(observer, stranger):
    forget = danger_settings().danger_report_forget_ticks
    me = _told(_body(1, observer, (20.0, 20.0)), 3, DangerSense.SEEN, 0)
    state = _state(me, _body(2, stranger, (20.0, 23.0)), _body(3, observer, (20.0, 21.0)))
    report = me.cognition.memory.dangers[0]
    assert _end_cause(replace(state, tick=1), me, report, danger_settings()) is None
    assert _end_cause(replace(state, tick=forget + 1), me, report, danger_settings()) == "forgotten"

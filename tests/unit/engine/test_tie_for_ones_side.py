"""AGENCY-07, standing for one's side: a tie is enough against the body a held report names as having struck one's side, in the relation and in ``may_start_on``,
for a body with a help value; one whose help value is 0 keeps the old test."""
import dataclasses

import pytest

import src.core.registries  # noqa: F401
from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.core.state import LifeStage
from src.engine.appraisal import Relation, can_overcome, strong_enough_to_stand
from src.engine.decision import strike_candidates
from src.engine.hostility import attack_allowed, relation
from src.engine.power_judgement import judge_power
from src.engine.side_defence import attacked_my_side, struck_my_side
from tests.helpers.entities import make_entity, make_state

HOLDER, OTHER, VICTIM = 1, 2, 3
WOLF, TOWN, BANDIT = ("wolf", "wild_beast_pack"), ("human", "town_council"), ("human", "bandit_company")
SMALL_ANIMAL = ("small_plant_eater", "wild_fauna")
# A kind with a help value, and one that never stands for its side (help value 0).
HELPS, NEVER = "frontier_guard", "wild_small_plant_eater"
# By true power against a kind believed of medium danger: a weaker body, an equal and a stronger one.
ATK = {-1: 4, 0: 16, 1: 40}


def _body(body_id, who, x=0.0, *, atk=ATK[0], **properties):
    kind, faction = who
    return make_entity(body_id, kind=kind, pos=(x, 0.0), properties={"faction_id": faction, **properties}, hp=45, max_hp=45, atk=atk, def_stat=0)


def _knowing(body):
    report = DangerReport(kind=DangerKind.ATTACK, affected_id=VICTIM, place=(5.0, 0.0), first_tick=1, last_tick=1, sense=DangerSense.SEEN, source_id=OTHER)
    return dataclasses.replace(body, cognition=dataclasses.replace(body.cognition, memory=dataclasses.replace(body.cognition.memory, dangers=(report,))))


def _scene(holder, other, victim_kind):
    state = make_state(entities=(holder, other, _body(VICTIM, victim_kind, 5.0)), tick=100, world_time=1200)
    return holder, other, state


def _gap(holder, other, state):
    judged = judge_power(holder, other, state)
    return judged.own_band - judged.perceived_band


@pytest.mark.parametrize("gap, archetype, stands", [(-1, HELPS, False), (0, HELPS, True), (1, HELPS, True), (0, NEVER, False), (1, NEVER, True)],
                         ids=["weaker", "tie", "stronger", "tie_no_help_value", "stronger_no_help_value"])
def test_the_relation_needs_only_a_tie_and_can_overcome_still_needs_more(gap, archetype, stands):
    holder, other, state = _scene(_knowing(_body(HOLDER, TOWN, atk=ATK[gap], archetype_id=archetype)), _body(OTHER, WOLF, 3.0), TOWN)
    assert _gap(holder, other, state) == gap
    assert strong_enough_to_stand(holder, other, state) is stands and can_overcome(holder, other, state) is (gap > 0)
    assert (relation(holder, other, state=state) is Relation.SIDE_ATTACKER) is stands


def test_a_tie_gives_no_relation_without_a_report():
    holder, other, state = _scene(_body(HOLDER, TOWN, archetype_id=HELPS), _body(OTHER, WOLF, 3.0), TOWN)
    assert _gap(holder, other, state) == 0 and relation(holder, other, state=state) is not Relation.SIDE_ATTACKER


@pytest.mark.parametrize("named, x, gap, archetype, allowed",
                         [(True, 3.0, 0, HELPS, True), (True, 3.0, -1, HELPS, False), (False, 3.0, 0, HELPS, False), (True, 60.0, 0, HELPS, False),
                          (True, 3.0, 0, NEVER, False)],
                         ids=["tie", "weaker", "no_report", "not_perceived", "tie_no_help_value"])
def test_a_body_that_could_eat_me_and_struck_my_side_may_be_started_on_at_a_tie(monkeypatch, named, x, gap, archetype, allowed):
    monkeypatch.setattr(strike_candidates, "can_eat", lambda eater, body: eater.id == OTHER)
    holder = _body(HOLDER, TOWN, atk=ATK[gap], archetype_id=archetype)
    holder, other, state = _scene(_knowing(holder) if named else holder, _body(OTHER, BANDIT, x), TOWN)
    assert strike_candidates.may_start_on(holder, other, state, band_gap=gap) is allowed


def test_struck_my_side_asks_no_wild_creature():
    holder, other, state = _scene(_knowing(_body(HOLDER, TOWN)), _body(OTHER, BANDIT, 3.0), TOWN)
    assert struck_my_side(holder, other, state.entities) and not attacked_my_side(holder, other, state.entities)


def test_a_small_animal_with_no_help_value_does_not_stand_at_a_tie_with_a_wolf_that_struck_its_kind():
    holder = _knowing(_body(HOLDER, SMALL_ANIMAL, archetype_id=NEVER))
    holder, wolf, state = _scene(holder, _body(OTHER, WOLF, 3.0), SMALL_ANIMAL)
    assert _gap(holder, wolf, state) == 0 and attacked_my_side(holder, wolf, state.entities)

    assert relation(holder, wolf, state=state) is not Relation.SIDE_ATTACKER
    assert not strike_candidates.may_start_on(holder, wolf, state)


@pytest.mark.parametrize("stage, archetype, stands", [(LifeStage.CHILD, HELPS, False), (LifeStage.ADULT, None, False), (LifeStage.ADULT, HELPS, True)],
                         ids=["child", "no_archetype", "grown"])
def test_a_child_and_a_body_with_no_archetype_do_not_stand_at_a_tie(stage, archetype, stands):
    holder = _knowing(_body(HOLDER, TOWN, **({"archetype_id": archetype} if archetype else {})))
    holder = dataclasses.replace(holder, identity=dataclasses.replace(holder.identity, life_stage=stage))
    holder, other, state = _scene(holder, _body(OTHER, WOLF, 3.0), TOWN)
    assert _gap(holder, other, state) == 0
    assert strong_enough_to_stand(holder, other, state) is stands and (relation(holder, other, state=state) is Relation.SIDE_ATTACKER) is stands


def test_a_report_between_people_gives_neither_the_relation_nor_the_permission():
    """The same report about a wolf gives both: fights between people stay the factions' matter."""
    knowing = _knowing(_body(HOLDER, TOWN, archetype_id=HELPS))
    for other, given in ((_body(OTHER, BANDIT, 3.0), False), (_body(OTHER, WOLF, 3.0), True)):
        holder, other, state = _scene(knowing, other, TOWN)
        assert struck_my_side(holder, other, state.entities)
        assert (relation(holder, other, state=state) is Relation.SIDE_ATTACKER) is given
        assert attack_allowed(holder, other, False, state=state) is given

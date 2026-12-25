"""``FightOpponent.hits_since_fleeing``: the blows that took hp since the body first held a flight from that opponent. Nothing sets a held intent yet, so it stays 0 in a run."""
import dataclasses
import pickle

from src.core.builder import V2EntityBuilder
from src.core.fight import FightOpponent, FightRecord
from src.core.held_intent import HeldAction, HeldIntent, IntentSubject, SubjectKind
from src.core.state import AuthoritativeState, RegionState
from src.core.updates import CombatUpdate, EntityUpdate, FightBlow, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.checkpoint_fields import FIELD_RULES, fill_missing_fields
from src.engine.pipeline_phases.fight_record import FightRecordPhase

WOLF, GUARD, BOAR = 1, 2, 3
FLIGHT = HeldIntent(HeldAction.FLEE, IntentSubject(SubjectKind.BODY, (WOLF,)), 90)


def _body(eid, held=None):
    body = V2EntityBuilder(eid).kind("guard").location(float(eid), 1.0).combat(hp=50, max_hp=50, alive=True).lifecycle(active=True).build()
    return dataclasses.replace(body, task=dataclasses.replace(body.task, held_intent=held))


def _state(held=None):
    bodies = (_body(WOLF), _body(GUARD, held), _body(BOAR))
    return AuthoritativeState(tick=100, seed=42, entities={b.id: b for b in bodies}, regions={"town": RegionState(id="town", name="Town", bounds=(0, 0, 200, 200))})


def _strike(state, attacker=WOLF, damage=4):
    """One blow on the guard, resolved and applied; returns the next state."""
    tick = state.tick + 1
    blow = FightBlow(attacker_id=attacker, defender_id=GUARD, damage=damage, tick=tick, attacker_level=1, attacker_band="small", defender_level=1, defender_band="small")
    hit = EntityUpdate(entity_id=GUARD, combat=CombatUpdate(attacker_id=attacker, damage_taken=damage, hp_delta=-damage, hit_tick_set=tick, fight_blows=(blow,)))
    update = FightRecordPhase.resolve(state, StateUpdate(entity_updates={GUARD: hit}))
    return ApplyPath.apply_generation(state, update, tick, tick)


def _count(state, opponent=WOLF, body=GUARD):
    return {o.opponent_id: o.hits_since_fleeing for o in state.entities[body].combat.fight_record.opponents}[opponent]


def _holding(state, held):
    guard = state.entities[GUARD]
    guard = dataclasses.replace(guard, task=dataclasses.replace(guard.task, held_intent=held))
    return dataclasses.replace(state, entities={**state.entities, GUARD: guard})


def test_without_a_held_flight_nothing_is_counted():
    assert _count(_strike(_strike(_state()))) == 0


def test_a_blow_taken_while_fleeing_its_dealer_counts_and_keeps_counting_after_the_flight_ends():
    first = _strike(_state(FLIGHT))
    assert _count(first) == 1
    assert _count(first, opponent=GUARD, body=WOLF) == 0
    assert _count(_strike(_holding(first, None))) == 2


def test_a_blow_from_another_opponent_is_not_counted():
    after = _strike(_strike(_state(FLIGHT)), attacker=BOAR)
    assert (_count(after), _count(after, opponent=BOAR)) == (1, 0)


def test_a_blow_that_takes_no_hp_is_not_counted():
    assert _count(_strike(_state(FLIGHT), damage=0)) == 0


def test_zero_is_left_out_of_the_canonical_form():
    assert "hits_since_fleeing" not in FightOpponent(WOLF, 1, "small").to_dict()
    assert FightOpponent(WOLF, 1, "small", hits_since_fleeing=2).to_dict()["hits_since_fleeing"] == 2


def test_round_trip_and_an_older_save_without_the_field(monkeypatch):
    after = _strike(_state(FLIGHT))
    back = pickle.loads(pickle.dumps(after))
    fill_missing_fields(back)
    assert _count(back) == 1

    monkeypatch.setattr(FightOpponent, "__getstate__",
                        lambda self: [getattr(self, f.name) for f in dataclasses.fields(self) if f.name != "hits_since_fleeing"], raising=False)
    record = FightRecord(opponents=(FightOpponent(WOLF, 1, "small"),), started_tick=90, last_blow_tick=95, own_level=1, own_band="small")
    old = dataclasses.replace(_body(GUARD), combat=dataclasses.replace(_body(GUARD).combat, fight_record=record))
    blob = pickle.dumps(dataclasses.replace(_state(), entities={GUARD: old}))
    monkeypatch.undo()
    loaded = pickle.loads(blob)
    fill_missing_fields(loaded)
    assert _count(loaded) == 0
    assert any(r.field == "hits_since_fleeing" and r.record == "FightOpponent" and r.ruling for r in FIELD_RULES)

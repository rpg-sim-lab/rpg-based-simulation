"""TCK-20261229-LEAVING-A-FIGHT-IS-AN-ORDINARY-STEP: "I got away from X" is written when a held flight ends well, by the brain's own update.

Pure unit reads of `with_flight_ended`: a held FLEE on one or two bodies, and the brain's new choice. No step writes it.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.cognition import CausalMemory, CausalMemoryEntry
from src.core.enums import EntityRole, Faction
from src.core.held_intent import HeldAction, HeldIntent, IntentSubject, SubjectKind
from src.core.state import AuthoritativeState
from src.core.update_models.body import TaskUpdate
from src.core.updates import EntityUpdate
from src.engine.decision.flight_end import with_flight_ended

ME, A, B = 1, 2, 3
FAR, BESIDE = (40.0, 10.0), (11.0, 10.0)


def _body(eid, pos, faction, alive=True):
    return (V2EntityBuilder(eid).kind("actor").location(*pos)
            .identity(role=EntityRole.HERO if faction is Faction.HERO_GUILD else EntityRole.MONSTER, faction=faction)
            .combat(hp=100 if alive else 0, max_hp=100, alive=alive, readiness=100.0).lifecycle(active=True).build())


def _flee(*ids):
    return HeldIntent(HeldAction.FLEE, IntentSubject(SubjectKind.BODY, tuple(ids)), 1)


def _scene(others, flags="ON"):
    me = _body(ME, (10.0, 10.0), Faction.HERO_GUILD)
    me = replace(me, task=replace(me.task, held_intent=_flee(*(o.id for o in others))))
    state = AuthoritativeState(tick=10, seed=42, entities={ME: me, **{o.id: o for o in others}}, feature_flags={"ENABLE_COMBAT_ENGAGEMENT": flags})
    return state, me


def _ends(state, me, new=None):
    update = EntityUpdate(entity_id=ME, task=TaskUpdate(held_intent_set=new, held_intent_clear=new is None))
    return with_flight_ended(state, me, update), update


def _fled_about(update):
    stats = update.cognition_bundle_set.memory.combat.opponent_stats
    return sorted(key for key, model in stats.items() if model.outcomes and model.outcomes[-1] == "FLED")


def _monster(eid, pos, alive=True):
    return _body(eid, pos, Faction.MONSTER_HORDE, alive)


def test_far_from_every_fled_body_one_memory_and_one_escape_record_each():
    state, me = _scene([_monster(A, FAR), _monster(B, (40.0, 12.0))])
    out, _ = _ends(state, me)
    assert out.property_updates["combat_escape"] == {"tick": 10, "fled": [A, B]}
    assert _fled_about(out) == [f"entity.{A}", f"entity.{B}"]


def test_the_learning_flag_off_keeps_the_record_and_learns_nothing():
    state, me = _scene([_monster(A, FAR)], flags="OFF")
    out, _ = _ends(state, me)
    assert out.property_updates["combat_escape"]["fled"] == [A] and out.cognition_bundle_set is None


def test_a_flight_from_fewer_bodies_writes_only_the_one_left_behind():
    state, me = _scene([_monster(A, FAR), _monster(B, BESIDE)])
    out, _ = _ends(state, me, _flee(B))
    assert out.property_updates["combat_escape"]["fled"] == [A]


def test_a_fled_body_no_longer_seen_counts_as_got_away_from():
    state, me = _scene([_monster(A, (500.0, 10.0))])
    out, _ = _ends(state, me)
    assert out.property_updates["combat_escape"]["fled"] == [A]


def test_a_flight_taken_up_again_is_a_new_flight_and_is_remembered_again():
    state, me = _scene([_monster(A, FAR)])
    first, _ = _ends(state, me)
    again = replace(me, cognition=first.cognition_bundle_set)
    second, _ = _ends(replace(state, tick=50, entities={**state.entities, ME: again}), again)
    assert second.property_updates["combat_escape"] == {"tick": 50, "fled": [A]} != first.property_updates["combat_escape"]
    stats = second.cognition_bundle_set.memory.combat.opponent_stats
    assert stats[f"entity.{A}"].outcomes.count("FLED") == 2


def test_the_flight_memory_keeps_another_cognition_write_of_the_same_tick():
    state, me = _scene([_monster(A, FAR)])
    entry = CausalMemoryEntry(event_id="earlier-1", event_kind="combat_loss", interpreted_causes=("strong_enemy",), confidence=0.6,
                              future_advice=("avoid_enemy",), tick=10)
    earlier = replace(me.cognition, memory=replace(me.cognition.memory, causal=CausalMemory(entries=(entry,))))
    update = EntityUpdate(entity_id=ME, task=TaskUpdate(held_intent_clear=True), cognition_bundle_set=earlier)
    out = with_flight_ended(state, me, update)
    assert out.cognition_bundle_set.memory.causal.entries == (entry,)
    assert _fled_about(out) == [f"entity.{A}"]


@pytest.mark.parametrize("case", ["caught", "turned_to_strike", "pursuer_dead", "unchanged", "still_fleeing"])
def test_nothing_is_written_when_the_flight_did_not_end_well(case):
    """Each pursuer stands beside the body: caught (it is still on it), turned to strike, dead beside it, and the two no-change cases."""
    state, me = _scene([_monster(A, BESIDE, alive=case != "pursuer_dead")])
    new = {"turned_to_strike": HeldIntent(HeldAction.STRIKE, IntentSubject(SubjectKind.BODY, (A,)), 10), "still_fleeing": _flee(A)}.get(case)
    if case == "unchanged":
        update = EntityUpdate(entity_id=ME)
        assert with_flight_ended(state, me, update) is update
        return
    out, update = _ends(state, me, new)
    assert out is update


def test_a_body_that_died_writes_nothing():
    state, me = _scene([_monster(A, FAR)])
    me = replace(me, combat=replace(me.combat, alive=False, hp=0))
    out, update = _ends(state, me)
    assert out is update

"""Kernel scenario (divergence 2.202): a hurt, cautious fighter engaged with a hostile whose felt blow exceeds its hp does not flee into the free swing.

Arena and staging are the CONFLICT-04 scenario's (`mechanic_scenario_combat_judgement_withdrawal`, F beside H), in this file's rows with the region enlarged so there is room to leave. Control arm: nothing weighs the free swing (the decision's chance to get away and the step
guard of divergence 2.204 are both switched off), so the same fighter leaves and pays the opportunity attack (CP-S18's control). Guard arm: it stays on its tile, takes no
opportunity attack, and answers H. Backstop arm: with only the decision's read off, the step guard in `resolve_move` holds the flight.
(The control was edited by TCK-20261110-A-NON-FLIGHT-MOVE-OFF-ENGAGEMENT-WALKS-INTO-A-KNOWN-LETHAL-FREE-SWING because that ticket changes its premise: the step guard now also
stops the flight the flight guard no longer withholds. It is not an edit to pass a gate.)
"""
from __future__ import annotations

from dataclasses import replace

import src.engine.decision.decide as decide_module
import src.engine.movement as movement
from src.core.enums import ReasonCode
from src.domains.combat_engagement.memory_store import opponent_subject_key
from src.domains.combat_engagement.schema import OpponentModel
from src.engine.movement import MovementSystem
from tests.helpers.scenario import compile_world, empty_inventories
from tests.mechanic_scenarios.test_conflict04_fighter_holds_between_blows import ADJ, CAUTIOUS, F, F_POS, H, WORLD_ID, _stage, _trace, assert_room_to_leave

HP, FELT = 40, 60


def _state(*, roomy: bool = False):  # the small arena is the default: other test files import this scene
    state = _stage(empty_inventories(compile_world(WORLD_ID)), h_pos=ADJ, need_profile=CAUTIOUS, readiness=100.0, hp=HP, roomy=roomy)
    f = state.entities[F]
    felt = replace(f, combat=replace(f.combat, last_attacker_id=H, last_hit_tick=0, last_hit_damage=FELT, last_hit_attackers=(H,), last_hit_damages=(FELT,)))
    object.__setattr__(state, "entities", {**state.entities, F: felt})
    return state


def _state_beside_a_stronger_hitter():
    """The same scene with H far stronger than F and remembered by it: a fighter that can win strikes, and only one that cannot would flee."""
    state = _state(roomy=True)
    assert_room_to_leave(state, F, H)
    f, h = state.entities[F], state.entities[H]
    entry = OpponentModel(subject_key=opponent_subject_key(H), estimated_power=1.0, uncertainty=0.5, confidence=0.5, outcomes=())
    memory = replace(f.cognition.memory, combat=replace(f.cognition.memory.combat, opponent_stats={opponent_subject_key(H): entry}))
    entities = {**state.entities, F: replace(f, cognition=replace(f.cognition, memory=memory)),
                H: replace(h, combat=replace(h.combat, hp=5000, max_hp=5000, def_stat=200))}
    object.__setattr__(state, "entities", entities)
    return state


def test_control_without_the_guard_the_fighter_flees_into_the_free_swing(monkeypatch):
    monkeypatch.setattr(decide_module, "felt_lethal_attacker", lambda state, entity: None)
    monkeypatch.setattr(movement, "felt_lethal_attacker", lambda state, entity: None)  # nothing guards the free swing
    out = _trace(_state_beside_a_stronger_hitter(), 12)
    assert {r["f_pos"] for r in out["rows"]} != {F_POS}, "the cautious fighter did not leave"
    assert len(out["oa_on_f"]) >= 1, "leaving paid no opportunity attack"


def test_with_only_the_decisions_read_off_the_step_guard_holds_the_flight(monkeypatch):
    monkeypatch.setattr(decide_module, "felt_lethal_attacker", lambda state, entity: None)
    real = MovementSystem.__dict__["resolve_move"].__func__
    held = []

    def spy(state, entity, target, *a, **kw):
        res = real(state, entity, target, *a, **kw)
        upd = res.get(entity.id)
        if entity.id == F and upd is not None and upd.navigation is not None and upd.navigation.failure_reason == ReasonCode.FELT_LETHAL_FREE_SWING:
            held.append(state.tick)
        return res

    monkeypatch.setattr(MovementSystem, "resolve_move", staticmethod(spy))
    out = _trace(_state_beside_a_stronger_hitter(), 12)
    assert held, "the step guard never held the flight"
    assert {r["f_pos"] for r in out["rows"]} == {F_POS}, "the fighter stepped off the engagement"
    assert out["oa_on_f"] == [], "a free swing landed on the held fighter"


def test_guard_the_fighter_stands_and_answers_the_hostile_it_has_felt(monkeypatch):
    state = _state(roomy=True)
    assert_room_to_leave(state, F, H)
    with monkeypatch.context() as mutant:  # the claim below can fail: with the guards off the same fighter leaves
        mutant.setattr(decide_module, "felt_lethal_attacker", lambda state, entity: None)
        mutant.setattr(movement, "felt_lethal_attacker", lambda state, entity: None)
        unguarded = _trace(_state(roomy=True), 12)
    assert {r["f_pos"] for r in unguarded["rows"]} != {F_POS}, "mutant: without the guards the fighter still did not leave"
    out = _trace(state, 12)
    assert {r["f_pos"] for r in out["rows"]} == {F_POS}, "the fighter stepped off the engagement"
    assert out["oa_on_f"] == [], "an opportunity attack landed on the holding fighter"
    assert any(d["eid"] == F and d["action"] == "ATTACK" for d in out["decisions"]), "the fighter never answered the hostile"


def test_guard_two_runs_are_identical():
    a, b = _trace(_state(roomy=True), 12), _trace(_state(roomy=True), 12)
    assert [(r["f_pos"], r["f_hp"], r["h_hp"]) for r in a["rows"]] == [(r["f_pos"], r["f_hp"], r["h_hp"]) for r in b["rows"]]

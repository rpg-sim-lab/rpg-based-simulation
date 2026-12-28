"""The fight record and its close (levelling step 2, TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES).

The resolve sites put a FightBlow on the defender's CombatUpdate; FightRecordPhase routes it to BOTH bodies' EntityUpdate.fight_blows (the attacker gets no
CombatUpdate: rpg-planner B2), FightRecordPatch writes CombatComponent.fight_record, and the phase closes an ended fight with one FIGHT_XP transfer to a living
body (AC 2), which resource_transactions and evolution turn into XP and a level (AC 1). Design and rulings: the ticket's plan.md (B1, B2, S1-S3, the triggers).
"""
from __future__ import annotations

import dataclasses
import pickle

import pytest

from src.content.progression_settings import progression_settings
from src.core.builder import V2EntityBuilder
from src.core.dirty import DirtySet
from src.core.fight import FightOpponent, FightRecord
from src.core.state import AuthoritativeState, RegionState
from src.core.updates import CombatUpdate, EntityUpdate, FightBlow, ResourceTransferIntent, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.checkpoint_fields import FIELD_RULES, fill_missing_fields
from src.engine.economy import ResourceTransactionSystem
from src.engine.evolution import EvolutionSystem
from src.engine.phase_graph import PhaseDependencyGraph
from src.engine.pipeline_phases.fight_record import FIGHT_XP, FightRecordPhase, fight_xp_triggers_phase
from src.engine.pipeline_phases.trust import TrustBoundaryPhase
from src.progression.combat_xp import fight_xp

GOBLIN, ORC, HUMAN = 1, 2, 3


def _body(eid, kind, level=1, points=0, alive=True, active=True, record=None):
    body = (V2EntityBuilder(eid).kind(kind).identity(evolution_level=level, evolution_points=points).location(float(eid), 1.0)
            .combat(hp=50, max_hp=50, alive=alive).lifecycle(active=active).build())
    return dataclasses.replace(body, combat=dataclasses.replace(body.combat, fight_record=record)) if record is not None else body


def _state(*bodies, tick=100):
    return AuthoritativeState(tick=tick, seed=42, entities={b.id: b for b in bodies}, regions={"town": RegionState(id="town", name="Town", bounds=(0, 0, 200, 200))})


def _blow(attacker=GOBLIN, defender=ORC, damage=4, tick=100, a_level=1, a_band="small", d_level=1, d_band="large"):
    return FightBlow(attacker_id=attacker, defender_id=defender, damage=damage, tick=tick, attacker_level=a_level, attacker_band=a_band,
                     defender_level=d_level, defender_band=d_band)


def _hit(blow, alive_set=None):
    """The defender's update as a resolve site leaves it: the blow on its CombatUpdate."""
    return EntityUpdate(entity_id=blow.defender_id, combat=CombatUpdate(attacker_id=blow.attacker_id, damage_taken=blow.damage, hp_delta=-blow.damage,
                                                                        hit_tick_set=blow.tick, alive_set=alive_set, fight_blows=(blow,)))


def _record(*opponents, started=90, last=95, own_level=1, own_band="small"):
    return FightRecord(opponents=tuple(opponents), started_tick=started, last_blow_tick=last, own_level=own_level, own_band=own_band)


# --- carriers and merge ------------------------------------------------------------------------------------------------------------------------------

def test_two_merged_updates_keep_both_blows_on_either_carrier():
    a, b = _blow(damage=3), _blow(damage=5)
    assert CombatUpdate(fight_blows=(a,)).merge(CombatUpdate(fight_blows=(b,))).fight_blows == (a, b)
    merged = EntityUpdate(entity_id=GOBLIN, fight_blows=(a,)).merge(EntityUpdate(entity_id=GOBLIN, fight_blows=(b,), fight_record_clear=True))
    assert merged.fight_blows == (a, b) and merged.fight_record_clear
    assert not EntityUpdate(entity_id=GOBLIN, fight_blows=(a,)).is_noop() and not EntityUpdate(entity_id=GOBLIN, fight_record_clear=True).is_noop()
    assert not CombatUpdate(fight_blows=(a,)).is_noop()


# --- routing (B2, S2) --------------------------------------------------------------------------------------------------------------------------------

def test_a_blow_is_routed_to_both_bodies_and_the_attacker_gets_no_combat_update():
    blow = _blow()
    out = FightRecordPhase.resolve(_state(_body(GOBLIN, "goblin"), _body(ORC, "orc")), StateUpdate(entity_updates={ORC: _hit(blow)}))
    assert out.entity_updates[GOBLIN].fight_blows == (blow,) and out.entity_updates[GOBLIN].combat is None
    assert out.entity_updates[ORC].fight_blows == (blow,)


def test_one_blow_leaves_the_attacker_out_of_the_pre_apply_combat_and_strategic_sets():
    state = _state(_body(GOBLIN, "goblin"), _body(ORC, "orc"))
    out = FightRecordPhase.resolve(state, StateUpdate(entity_updates={ORC: _hit(_blow())}))
    dirty = DirtySet.from_update(state, out)
    assert GOBLIN not in dirty.combat_entities and GOBLIN not in dirty.strategic_entities   # as on main: the attacker has no CombatUpdate
    assert ORC in dirty.combat_entities


def test_a_body_that_dies_this_tick_is_routed_no_blow_and_the_attacker_s_side_is():
    blow = _blow()
    out = FightRecordPhase.resolve(_state(_body(GOBLIN, "goblin"), _body(ORC, "orc")), StateUpdate(entity_updates={ORC: _hit(blow, alive_set=False)}))
    assert out.entity_updates[ORC].fight_blows == ()
    assert out.entity_updates[GOBLIN].fight_blows == (blow,)


def test_a_blow_carried_on_another_body_s_update_is_not_routed_twice():
    blow = _blow()
    stray = EntityUpdate(entity_id=GOBLIN, combat=CombatUpdate(fight_blows=(blow,)))   # not its defender: ignored
    out = FightRecordPhase.resolve(_state(_body(GOBLIN, "goblin"), _body(ORC, "orc")), StateUpdate(entity_updates={ORC: _hit(blow), GOBLIN: stray}))
    assert out.entity_updates[GOBLIN].fight_blows == (blow,) and out.entity_updates[ORC].fight_blows == (blow,)


# --- the record (FightRecordPatch) -------------------------------------------------------------------------------------------------------------------

def test_the_first_blow_opens_both_records_with_each_side_s_snapshot():
    state = _state(_body(GOBLIN, "goblin"), _body(ORC, "orc", level=3))
    blow = _blow(damage=4, d_level=3)
    after = ApplyPath.apply_generation(state, FightRecordPhase.resolve(state, StateUpdate(entity_updates={ORC: _hit(blow)})), 101, 101)
    g, o = after.entities[GOBLIN].combat.fight_record, after.entities[ORC].combat.fight_record
    assert g == _record(FightOpponent(ORC, 3, "large", dealt=4, taken=0), started=100, last=100, own_level=1, own_band="small")
    assert o == _record(FightOpponent(GOBLIN, 1, "small", dealt=0, taken=4), started=100, last=100, own_level=3, own_band="large")


def test_later_blows_extend_the_record_and_keep_the_first_blow_s_levels():
    state = _state(_body(GOBLIN, "goblin", record=_record(FightOpponent(ORC, 1, "large", dealt=4, taken=0), started=90, last=95)), _body(ORC, "orc"))
    upd = StateUpdate(entity_updates={GOBLIN: EntityUpdate(entity_id=GOBLIN, fight_blows=(_blow(damage=2, tick=100, d_level=4), _blow(GOBLIN, HUMAN, 1, 100, d_band="medium"),
                                                                                         _blow(ORC, GOBLIN, 6, 100, 4, "large", 1, "small")))})
    rec = ApplyPath.apply_generation(state, upd, 101, 101).entities[GOBLIN].combat.fight_record
    assert rec.opponents == (FightOpponent(ORC, 1, "large", dealt=6, taken=6), FightOpponent(HUMAN, 1, "medium", dealt=1, taken=0))
    assert (rec.started_tick, rec.last_blow_tick, rec.own_level) == (90, 100, 1)


def test_a_clear_is_applied_before_the_same_update_s_blows():
    state = _state(_body(GOBLIN, "goblin", record=_record(FightOpponent(HUMAN, 1, "medium"))), _body(ORC, "orc"))
    upd = StateUpdate(entity_updates={GOBLIN: EntityUpdate(entity_id=GOBLIN, fight_record_clear=True, fight_blows=(_blow(tick=100),))})
    rec = ApplyPath.apply_generation(state, upd, 101, 101).entities[GOBLIN].combat.fight_record
    assert [o.opponent_id for o in rec.opponents] == [ORC] and rec.started_tick == 100


# --- the close (AC 2, B1, S1) ------------------------------------------------------------------------------------------------------------------------

def _close(body_record, *others, tick, goblin_upd=None):
    state = _state(_body(GOBLIN, "goblin", record=body_record), *others, tick=tick)
    upd = StateUpdate(entity_updates={GOBLIN: goblin_upd} if goblin_upd else {})
    return FightRecordPhase.resolve(state, upd).entity_updates.get(GOBLIN)


def test_a_fight_closes_at_exactly_the_quiet_window_and_not_one_tick_before():
    quiet = progression_settings().fight_quiet_ticks
    rec = _record(FightOpponent(ORC, 1, "large"), last=100)
    assert _close(rec, _body(ORC, "orc"), tick=100 + quiet - 1) is None
    upd = _close(rec, _body(ORC, "orc"), tick=100 + quiet)
    (t,) = upd.resource_transfers
    assert upd.fight_record_clear and t.transfer_kind == FIGHT_XP and t.source_kind == "COMBAT" and not t.is_group_required
    assert t.source_id == f"fight:{GOBLIN}:90" and t.xp_reward == t.xp_grant.amount == 60     # 40 x min(2.25, 1.5) = 60


def test_a_fight_closes_when_every_opponent_is_gone():
    rec = _record(FightOpponent(ORC, 1, "large"), FightOpponent(HUMAN, 1, "medium"), last=99)
    assert _close(rec, _body(ORC, "orc", alive=False), _body(HUMAN, "human"), tick=100) is None
    upd = _close(rec, _body(ORC, "orc", alive=False), _body(HUMAN, "human", active=False), tick=100)
    assert upd.fight_record_clear and upd.resource_transfers[0].xp_reward == 60            # 40 x min(2.25 + 1.5, 1.5) = 60
    assert _close(rec, tick=100).fight_record_clear                                         # both absent


def test_a_body_with_a_blow_this_tick_is_still_fighting():
    rec = _record(FightOpponent(ORC, 1, "large"), last=1)
    upd = _close(rec, _body(ORC, "orc", alive=False), tick=500, goblin_upd=None)
    assert upd is not None   # sanity: it would close
    state = _state(_body(GOBLIN, "goblin", record=rec), _body(ORC, "orc"), tick=500)
    out = FightRecordPhase.resolve(state, StateUpdate(entity_updates={GOBLIN: _hit(_blow(ORC, GOBLIN, 3, 500, 1, "large", 1, "small"))}))
    assert not out.entity_updates[GOBLIN].fight_record_clear and not out.entity_updates[GOBLIN].resource_transfers


@pytest.mark.parametrize("dead", ["not_alive", "inactive", "dies_this_tick"])
def test_a_dead_participant_is_cleared_with_no_grant(dead):
    rec = _record(FightOpponent(ORC, 1, "large"), last=1)
    body = _body(GOBLIN, "goblin", alive=dead != "not_alive", active=dead != "inactive", record=rec)
    upd = StateUpdate(entity_updates={GOBLIN: EntityUpdate(entity_id=GOBLIN, combat=CombatUpdate(alive_set=False))} if dead == "dies_this_tick" else {})
    out = FightRecordPhase.resolve(_state(body, _body(ORC, "orc"), tick=500), upd).entity_updates[GOBLIN]
    assert out.fight_record_clear and not out.resource_transfers


def test_with_a_fight_base_of_0_a_close_clears_the_record_and_emits_no_transfer(monkeypatch):
    import src.engine.pipeline_phases.fight_record as fr
    zero = dataclasses.replace(progression_settings(), fight_xp_base=0)
    monkeypatch.setattr(fr, "progression_settings", lambda *a, **k: zero)  # the phase's own binding (imported at its module top)
    upd = _close(_record(FightOpponent(ORC, 5, "large"), last=1), _body(ORC, "orc"), tick=500)
    assert upd.fight_record_clear and upd.resource_transfers == []


# --- triggers, and the chain to a level (AC 1) -------------------------------------------------------------------------------------------------------

def test_the_triggers_wake_resource_transactions_and_evolution_only_for_a_paid_close():
    paid = EntityUpdate(entity_id=GOBLIN, resource_transfers=[ResourceTransferIntent(source_id="fight:1:90", source_kind="COMBAT", transfer_kind=FIGHT_XP, xp_reward=5)])
    assert fight_xp_triggers_phase("resource_transactions", StateUpdate(entity_updates={GOBLIN: paid}))
    assert not fight_xp_triggers_phase("evolution", StateUpdate(entity_updates={GOBLIN: paid}))
    assert not fight_xp_triggers_phase("resource_transactions", StateUpdate(entity_updates={GOBLIN: EntityUpdate(entity_id=GOBLIN, fight_record_clear=True)}))
    assert not fight_xp_triggers_phase("evolution", StateUpdate(entity_updates={GOBLIN: EntityUpdate(entity_id=GOBLIN, fight_record_clear=True)}))   # a death's clear
    assert not fight_xp_triggers_phase("shop", StateUpdate(entity_updates={GOBLIN: paid}))


def _grant_only_tick(points):
    """A tick where nothing but the close happens, with an empty dirty set (every dirty-gated phase would be skipped), run phase by phase."""
    state = _state(_body(GOBLIN, "goblin", points=points, record=_record(FightOpponent(ORC, 2, "small"), last=1)), tick=500)   # 40 x min(2, 1.5) = 60; ORC gone
    update = FightRecordPhase.resolve(state, StateUpdate(entity_updates={}, dirty_set=DirtySet()))
    assert PhaseDependencyGraph.should_run_phase("resource_transactions", state, update)
    update = ResourceTransactionSystem.resolve_all(state, update)
    assert PhaseDependencyGraph.should_run_phase("evolution", state, update)
    return ApplyPath.apply_generation(state, EvolutionSystem.evaluate(state, update), 501, 501).entities[GOBLIN]


@pytest.mark.parametrize("points, level, remainder", [(95, 2, 55), (90, 2, 50), (10, 1, 70)])
def test_on_a_grant_only_tick_evolution_runs_and_a_grant_crossing_the_threshold_levels_the_body(points, level, remainder):
    body = _grant_only_tick(points)
    assert (body.identity.evolution_level, body.identity.evolution_points) == (level, remainder)
    assert body.combat.fight_record is None


def test_a_closed_record_grants_once():
    state = _state(_body(GOBLIN, "goblin", record=_record(FightOpponent(ORC, 1, "small"), last=1)), tick=500)
    first = FightRecordPhase.resolve(state, StateUpdate(entity_updates={}))
    after = ApplyPath.apply_generation(state, ResourceTransactionSystem.resolve_all(state, first), 501, 501)
    assert after.entities[GOBLIN].combat.fight_record is None
    assert FightRecordPhase.resolve(dataclasses.replace(after, tick=501), StateUpdate(entity_updates={})).entity_updates == {}


def test_every_grant_s_terms_recompute_its_amount():
    rec = _record(FightOpponent(ORC, 3, "large"), FightOpponent(HUMAN, 1, "medium"), own_level=2)
    grant = fight_xp(rec)
    total = sum(t.base * t.level_factor * t.band_factor for t in grant.terms)
    expected = total if grant.factor_sum_cap is None else min(total, grant.factor_sum_cap * grant.terms[0].base)   # the grant's own cap (fight_xp_max_factor_sum; owner #1045 7410894649)
    assert grant.amount == max(1, int(expected + 0.5))


# --- trust, checkpoint, digest -----------------------------------------------------------------------------------------------------------------------

def test_a_raw_worker_cannot_write_the_record_or_pay_fight_xp():
    raw = EntityUpdate(entity_id=GOBLIN, fight_blows=(_blow(),), fight_record_clear=True,
                       resource_transfers=[ResourceTransferIntent(source_id="x", source_kind="COMBAT", transfer_kind=FIGHT_XP, xp_reward=999)])
    out = TrustBoundaryPhase.strip(StateUpdate(entity_updates={GOBLIN: raw})).entity_updates[GOBLIN]
    assert out.fight_blows == () and not out.fight_record_clear and out.resource_transfers == []


def test_a_record_on_a_body_in_no_dirty_set_survives_a_checkpoint_round_trip_and_is_in_the_digest():
    # rpg-planner's ruling on the audit guard: an attacker whose only change is fight_record is not in the pre-apply dirty set; the checkpoint and digest still hold it.
    state = _state(_body(GOBLIN, "goblin"), _body(ORC, "orc"))
    update = FightRecordPhase.resolve(state, StateUpdate(entity_updates={ORC: _hit(_blow())}))
    assert GOBLIN not in DirtySet.from_update(state, update).all_dirty_entities
    after = ApplyPath.apply_generation(state, update, 101, 101)
    back = pickle.loads(pickle.dumps(after))
    fill_missing_fields(back)
    assert back.entities[GOBLIN].combat.fight_record == after.entities[GOBLIN].combat.fight_record is not None
    assert CanonicalStateHasher.to_canonical_data(back) == CanonicalStateHasher.to_canonical_data(after)
    assert CanonicalStateHasher.to_canonical_data(after) != CanonicalStateHasher.to_canonical_data(state)


def test_an_older_checkpoint_without_the_field_is_filled_with_none(monkeypatch):
    from src.core.state import CombatComponent
    # The old state predates fight_record, and so also base_range, which was appended after it.
    monkeypatch.setattr(CombatComponent, "__getstate__", lambda self: [getattr(self, f.name) for f in dataclasses.fields(self) if f.name not in ("fight_record", "base_range")], raising=False)
    blob = pickle.dumps(_state(_body(GOBLIN, "goblin")))
    monkeypatch.undo()
    old = pickle.loads(blob)
    fill_missing_fields(old)
    assert old.entities[GOBLIN].combat.fight_record is None
    assert any(r.field == "fight_record" and r.record == "CombatComponent" and r.ruling for r in FIELD_RULES)


def test_the_record_is_in_the_canonical_dict():
    rec = _record(FightOpponent(ORC, 2, "large", 3, 4))
    assert _body(GOBLIN, "goblin", record=rec).combat.to_canonical_dict()["fight_record"] == {
        "opponents": [{"opponent_id": ORC, "level": 2, "band": "large", "dealt": 3, "taken": 4}], "started_tick": 90, "last_blow_tick": 95,
        "own_level": 1, "own_band": "small"}
    assert "fight_record" not in _body(GOBLIN, "goblin").combat.to_canonical_dict()


# The keys of CombatComponent.to_canonical_dict on main 078210b4b, in order (src/core/state.py there).
MAIN_COMBAT_KEYS = ["base_hp", "base_atk", "base_def", "base_evasion", "permanent_max_hp_bonus", "last_attacker_id", "last_hit_tick", "last_hit_damage",
                    "last_hit_attackers", "last_hit_damages", "hp", "max_hp", "atk", "def_stat", "speed", "range", "evasion", "move_cost", "tactical_role",
                    "action_style", "alive", "readiness", "readiness_speed", "wounds", "scars", "status_effects", "latest_result"]


def test_a_body_with_no_open_fight_has_main_s_canonical_shape_byte_for_byte():
    # rpg-planner's ruling (b), the pregnancy precedent: the record is hashed only when set, so the digest scheme stays flat-sha256-v5.
    import json
    from src.engine.checkpoint import PROOF_DIGEST_SCHEME
    body = _body(GOBLIN, "goblin").combat
    d = body.to_canonical_dict()
    assert list(d) == MAIN_COMBAT_KEYS
    with_record = dataclasses.replace(body, fight_record=_record(FightOpponent(ORC, 1, "large"))).to_canonical_dict()
    assert json.dumps({k: v for k, v in with_record.items() if k != "fight_record"}, default=str) == json.dumps(d, default=str)
    assert PROOF_DIGEST_SCHEME == "flat-sha256-v5"


def _events(shaper, state, update):
    # The shapers keep per-run class state (ProgressionShaper's plateau sets); each call starts from a fresh run, so two calls compare like with like.
    if hasattr(type(shaper), "reset_run_state"):
        type(shaper).reset_run_state()
    return sorted((e.event_type, e.entity_id, repr(sorted((e.payload or {}).items()))) for e in shaper.shape(state, update, 100))


def test_the_event_shapers_emit_nothing_new_for_a_routed_blow():
    # B2 (rpg-planner ruling ii): the attacker carries the blow on EntityUpdate.fight_blows only; no shaper reads that copy (CombatShaper reads the defender's
    # CombatUpdate.fight_blows, the hit itself), and ProgressionShaper's plateau check skips an update holding nothing but fight bookkeeping.
    from src.observability.event_shapers import CombatShaper, ProgressionShaper
    state = _state(_body(GOBLIN, "goblin"), _body(ORC, "orc"))
    routed = FightRecordPhase.resolve(state, StateUpdate(entity_updates={ORC: _hit(_blow())}))
    assert routed.entity_updates[GOBLIN].fight_blows  # the attacker's own update exists, carrying only the blow
    bare_orc = routed.entity_updates[ORC]
    bare = StateUpdate(entity_updates={ORC: dataclasses.replace(bare_orc, fight_blows=())})
    try:
        for shaper in (CombatShaper(), ProgressionShaper()):
            assert _events(shaper, state, routed) == _events(shaper, state, bare)
    finally:
        ProgressionShaper.reset_run_state()


def test_a_body_with_a_real_update_beside_its_blow_still_gets_the_plateau_check():
    # The skip is only for a bookkeeping-only update: the same attacker with another change this tick is checked as on main (here: no XP for 100 ticks).
    from src.observability.event_shapers import ProgressionShaper
    state = _state(_body(GOBLIN, "goblin"), _body(ORC, "orc"))
    moved = EntityUpdate(entity_id=GOBLIN, new_position=(2.0, 1.0))
    routed = FightRecordPhase.resolve(state, StateUpdate(entity_updates={ORC: _hit(_blow()), GOBLIN: moved}))
    assert routed.entity_updates[GOBLIN].fight_blows
    try:
        with_blow = _events(ProgressionShaper(), state, routed)
        on_main = _events(ProgressionShaper(), state, StateUpdate(entity_updates={ORC: _hit(_blow()), GOBLIN: moved}))  # the same hit and move, no routing
        assert with_blow == on_main and any(t == "progression_plateau_detected" and e == GOBLIN for t, e, _ in with_blow)
    finally:
        ProgressionShaper.reset_run_state()

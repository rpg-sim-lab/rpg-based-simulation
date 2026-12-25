"""What a decisive encounter teaches a body about a species' danger (M1 item 2, TCK-20260913-NO-MECHANISM-RECORDS-PER-ENEMY-KIND-DANGER).

Bodies are compiled bodies of a gate world, re-statted. ``atk`` sets the band: true_power is atk + 10 (max_hp 100, no defence), against the shipped cuts 16, 32, 64.
A body starts with no knowledge, so what it believes about a species is medium (1) until a fight teaches it.
"""
from __future__ import annotations

import dataclasses
import pickle

import pytest

from src.api.presenters.state_presenter import StatePresenter
from src.cognition.common_knowledge import believed_danger_rank
from src.cognition.knowledge_model import KnowledgeModelService
from src.core.fight import FightOpponent, FightRecord
from src.core.self_model import KnowledgeModelComponent, LearnedRating, SelfModelBundle
from src.core.species import species_of
from src.core.state import AuthoritativeState, RegionState
from src.core.updates import CombatUpdate, EntityUpdate, FightBlow, StateUpdate
from src.domains.campaigns.state import EntityCarryForward
from src.domains.campaigns.survivor_rebuild import _base_body
from src.engine.apply import ApplyPath
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.checkpoint_fields import fill_missing_fields
from src.engine.pipeline_phases.fight_record import FightRecordPhase
from src.engine.pipeline_phases.trust import TrustBoundaryPhase
from src.world.providers.information import InformationResponse
from tests.helpers.scenario import compile_world

A, B, C, D = 1, 2, 3, 4
ATK = (1, 10, 30, 70)  # one atk per band
MEDIUM = 1


@pytest.fixture(scope="module")
def templates():
    world = compile_world("frontier_living_world", 42)
    return {name: next(e for e in world.entities.values() if species_of(e) == name) for name in ("human", "wolf")}


def _body(templates, ident, species="human", *, band=1, hp=100, record=None):
    template = templates[species]
    return dataclasses.replace(
        template,
        id=ident,
        combat=dataclasses.replace(template.combat, atk=ATK[band], def_stat=0, max_hp=100, hp=hp, alive=True, fight_record=record),
        navigation=dataclasses.replace(template.navigation, position=(float(ident), 10.0), last_position=None, lodged_in=None),
        self_model=SelfModelBundle(),
    )


def _state(*bodies, tick=100):
    return AuthoritativeState(tick=tick, seed=42, entities={b.id: b for b in bodies},
                              regions={"town": RegionState(id="town", name="Town", bounds=(0, 0, 200, 200))})


def _update(state, *hits, dead=(), outcome="KILL"):
    """The tick's update as the resolve sites leave it: each (attacker, defender, damage) on the defender's CombatUpdate; ``dead`` ids die."""
    blows = {}
    for attacker, defender, damage in hits:
        a, d = state.entities[attacker], state.entities[defender]
        blows.setdefault(defender, []).append(FightBlow(
            attacker_id=attacker, defender_id=defender, damage=damage, tick=state.tick, attacker_level=1, attacker_band=None,
            defender_level=1, defender_band=None, attacker_species=species_of(a), defender_species=species_of(d)))
    updates = {}
    for defender in set(blows) | set(dead):
        taken = sum(b.damage for b in blows.get(defender, []))
        updates[defender] = EntityUpdate(entity_id=defender, combat=CombatUpdate(
            damage_taken=taken, hp_delta=-taken, fight_blows=tuple(blows.get(defender, [])),
            alive_set=False if defender in dead else None, outcome_kind=outcome if defender in dead else "SURVIVE"))
    return StateUpdate(entity_updates=updates)


def _tick(state, *hits, **kwargs):
    update = FightRecordPhase.resolve(state, _update(state, *hits, **kwargs))
    return dataclasses.replace(ApplyPath.apply_generation(state, update, state.tick + 1, state.tick + 1), tick=state.tick + 1)


def _learned(state, ident):
    return {key: (r.level, r.outcome) for key, r in state.entities[ident].self_model.knowledge.learned.items()}


# --- direction ---------------------------------------------------------------------------------------------------------------------------------------

def test_a_body_above_the_believed_level_records_the_kill_and_moves_nothing(templates):
    state = _state(_body(templates, A, band=2), _body(templates, B, "wolf"))
    assert _learned(_tick(state, (A, B, 100), dead=(B,)), A) == {"danger.wolf": ("medium", "killed")}


def test_a_body_at_the_believed_level_learns_one_level_down(templates):
    state = _state(_body(templates, A, band=1), _body(templates, B, "wolf"))
    assert _learned(_tick(state, (A, B, 100), dead=(B,)), A) == {"danger.wolf": ("low", "killed")}


def test_only_the_attacker_that_dealt_more_than_half_learns_the_kill(templates):
    state = _state(_body(templates, A), _body(templates, C), _body(templates, B, "wolf"))
    after = _tick(state, (A, B, 60), (C, B, 40), dead=(B,))
    assert _learned(after, A) == {"danger.wolf": ("low", "killed")} and _learned(after, C) == {}


@pytest.mark.parametrize("first, second", [(A, C), (C, A)])
def test_a_blow_counts_only_the_hp_the_victim_still_had_when_it_landed(templates, first, second):
    state = _state(_body(templates, A), _body(templates, C), _body(templates, B, "wolf"))
    after = _tick(state, (first, B, 60), (second, B, 60), dead=(B,))
    assert _learned(after, first) == {"danger.wolf": ("low", "killed")} and _learned(after, second) == {}


def test_a_costly_win_moves_the_level_up(templates):
    state = _state(_body(templates, A), _body(templates, B, "wolf"))
    after = _tick(state, (A, B, 100), (B, A, 60), dead=(B,))
    assert _learned(after, A) == {"danger.wolf": ("high", "hurt_by")}


@pytest.mark.parametrize("damage, learned", [(50, {}), (51, {"danger.wolf": ("high", "hurt_by")})])
def test_a_loss_is_strictly_more_than_half(templates, damage, learned):
    state = _state(_body(templates, A), _body(templates, B, "wolf"))
    assert _learned(_tick(state, (B, A, damage)), A) == learned


def test_a_loss_does_not_raise_a_level_above_the_own_band(templates):
    state = _state(_body(templates, A, band=0), _body(templates, B, "wolf"))
    assert _learned(_tick(state, (B, A, 60)), A) == {"danger.wolf": ("medium", "hurt_by")}


@pytest.mark.parametrize("band, held, hits, dead, expected", [
    (3, "extreme", ((B, A, 60),), (), "extreme"),
    (0, "low", ((A, B, 100),), (B,), "low"),
])
def test_the_level_stays_inside_the_scale(templates, band, held, hits, dead, expected):
    learner = _body(templates, A, band=band)
    rating = LearnedRating("danger", "wolf", "killed", 1, held)
    learner = dataclasses.replace(learner, self_model=SelfModelBundle(knowledge=KnowledgeModelComponent(learned={rating.key: rating})))
    after = _tick(_state(learner, _body(templates, B, "wolf")), *hits, dead=dead)
    assert after.entities[A].self_model.knowledge.learned["danger.wolf"].level == expected


# --- one move per species per fight -------------------------------------------------------------------------------------------------------------------

def test_a_loss_is_summed_over_one_species_and_each_species_has_its_own_record(templates):
    state = _state(_body(templates, A), _body(templates, B, "wolf"), _body(templates, C, "wolf"), _body(templates, D, "human"))
    after = _tick(state, (B, A, 26), (C, A, 25), (A, D, 100), dead=(D,))
    assert _learned(after, A) == {"danger.wolf": ("high", "hurt_by"), "danger.human": ("low", "killed")}


def test_a_loss_after_a_kill_applies_to_the_level_before_the_fight(templates):
    state = _state(_body(templates, A), _body(templates, B, "wolf"), _body(templates, C, "wolf"))
    killed = _tick(state, (A, B, 100), dead=(B,))
    assert _learned(killed, A) == {"danger.wolf": ("low", "killed")}
    hurt = _tick(killed, (C, A, 60))
    assert _learned(hurt, A) == {"danger.wolf": ("high", "hurt_by")}
    assert [(m.level_before, m.outcome) for m in hurt.entities[A].combat.fight_record.moves] == [("medium", "hurt_by")]


@pytest.mark.parametrize("first, second, expected", [
    (((B, A, 60),), ((A, B, 100),), ("high", "hurt_by")),
    (((A, B, 100),), ((A, C, 100),), ("low", "killed")),
])
def test_a_fight_moves_a_species_once(templates, first, second, expected):
    state = _state(_body(templates, A), _body(templates, B, "wolf"), _body(templates, C, "wolf"))
    once = _tick(state, *first, dead=(B,) if first[0][1] == B else ())
    again = _tick(once, *second, dead=(second[0][1],))
    assert _learned(again, A) == {"danger.wolf": expected}


def test_a_second_fight_moves_again(templates):
    state = _state(_body(templates, A), _body(templates, B, "wolf"))
    once = _tick(state, (A, B, 100), dead=(B,))
    assert _learned(once, A) == {"danger.wolf": ("low", "killed")}
    closed = dataclasses.replace(once.entities[A], combat=dataclasses.replace(once.entities[A].combat, fight_record=None, hp=100))
    again = _tick(_state(closed, _body(templates, C, "wolf"), tick=500), (C, A, 60))
    # One up from the level the first fight left (low), not from the level held before it (medium, which would give high).
    assert _learned(again, A) == {"danger.wolf": ("medium", "hurt_by")}
    assert again.entities[A].self_model.knowledge.learned["danger.wolf"].tick == 500


# --- what teaches nothing ----------------------------------------------------------------------------------------------------------------------------

def test_finishing_a_half_dead_body_teaches_nothing(templates):
    state = _state(_body(templates, A), _body(templates, B, "wolf", hp=40))
    assert _learned(_tick(state, (A, B, 80), dead=(B,)), A) == {}


def test_two_bodies_that_each_dealt_more_than_half_of_a_healed_body_both_learn(templates):
    past = FightRecord(opponents=(FightOpponent(B, 1, None, dealt=60, species="wolf"),), started_tick=90, last_blow_tick=99, own_level=1, own_band=None)
    state = _state(_body(templates, A, record=past), _body(templates, C, record=past), _body(templates, B, "wolf", hp=10))
    after = _tick(state, dead=(B,))
    assert _learned(after, A) == _learned(after, C) == {"danger.wolf": ("low", "killed")}


def test_a_bystander_and_a_body_that_dies_this_tick_learn_nothing(templates):
    state = _state(_body(templates, A), _body(templates, B, "wolf"), _body(templates, C))
    after = _tick(state, (B, A, 100), dead=(A,))
    assert _learned(after, A) == {} and _learned(after, C) == {}


def test_a_death_by_hazard_teaches_no_kill(templates):
    state = _state(_body(templates, A), _body(templates, B, "wolf"))
    assert _learned(_tick(state, (A, B, 80), dead=(B,), outcome="HAZARD"), A) == {}


def test_an_opponent_with_no_species_teaches_nothing(templates):
    record = FightRecord(opponents=(FightOpponent(B, 1, None, taken=90, species=None),), started_tick=99, last_blow_tick=99, own_level=1, own_band=None)
    state = _state(_body(templates, A, record=record), _body(templates, B, "wolf"))
    assert _learned(_tick(state, (B, A, 5)), A) == {}


# --- reading, keeping, carrying ----------------------------------------------------------------------------------------------------------------------

def test_the_resolve_mutates_nothing(templates):
    state = _state(_body(templates, A), _body(templates, B, "wolf"))
    before = CanonicalStateHasher.to_canonical_data(state)
    out = FightRecordPhase.resolve(state, _update(state, (B, A, 60)))
    assert out.entity_updates[A].learned_set and CanonicalStateHasher.to_canonical_data(state) == before


def test_the_learned_level_is_read_before_the_common_belief(templates):
    state = _state(_body(templates, A), _body(templates, B, "wolf"))
    after = _tick(state, (B, A, 60))
    assert believed_danger_rank(state.entities[A], state.entities[B]) == MEDIUM
    assert believed_danger_rank(after.entities[A], after.entities[B]) == MEDIUM + 1


def test_provider_knowledge_and_a_worker_bundle_keep_what_was_learned(templates):
    after = _tick(_state(_body(templates, A), _body(templates, B, "wolf")), (B, A, 60))
    learner = after.entities[A]
    response = InformationResponse(answer_kind="known")
    assert KnowledgeModelService.assimilate(learner, response, after.tick).learned == learner.self_model.knowledge.learned
    forged = SelfModelBundle(knowledge=KnowledgeModelComponent(learned={"danger.wolf": LearnedRating("danger", "wolf", "killed", 1, "low")}))
    update = StateUpdate(entity_updates={A: EntityUpdate(entity_id=A, self_model_bundle_set=forged)})
    assert _learned(ApplyPath.apply_generation(after, update, after.tick + 1, after.tick + 1), A) == {"danger.wolf": ("high", "hurt_by")}


def test_a_worker_cannot_write_a_learned_rating(templates):
    state = _state(_body(templates, A), _body(templates, B, "wolf"))
    proposal = FightRecordPhase.resolve(state, _update(state, (B, A, 60))).entity_updates[A]
    stripped = TrustBoundaryPhase.strip(StateUpdate(entity_updates={A: proposal}))
    assert not stripped.entity_updates.get(A, EntityUpdate(entity_id=A)).learned_set


def test_a_body_that_learned_nothing_has_the_canonical_shape_it_had(templates):
    plain = _body(templates, A)
    assert "learned" not in plain.self_model.knowledge.to_canonical_dict()
    assert "species" not in FightOpponent(B, 1, None).to_dict()
    assert "moves" not in FightRecord(opponents=(), started_tick=1, last_blow_tick=1, own_level=1, own_band=None).to_dict()


def test_the_entity_view_lists_what_was_learned(templates):
    after = _tick(_state(_body(templates, A), _body(templates, B, "wolf")), (B, A, 60))
    assert StatePresenter.present_entity(after.entities[A])["learned_danger"] == [
        {"species": "wolf", "level": "high", "outcome": "hurt_by", "tick": 100}]


def test_a_campaign_survivor_keeps_what_it_learned_and_a_record_without_it_is_unchanged():
    rating = LearnedRating("danger", "wolf", "hurt_by", 7, "high")
    carried = EntityCarryForward(entity_id=A, level=1, xp=0, equipment={}, reputation=0.5, alive=True, kind="human", learned=(rating.to_canonical_dict(),))
    back = EntityCarryForward.from_dict(carried.to_dict())
    assert _base_body(A, back).self_model.knowledge.learned == {"danger.wolf": rating}
    assert "learned" not in dataclasses.replace(carried, learned=()).to_dict()


def test_a_checkpoint_from_before_the_three_fields_restores_with_their_defaults(templates, monkeypatch):
    record = FightRecord(opponents=(FightOpponent(B, 1, None),), started_tick=1, last_blow_tick=1, own_level=1, own_band=None)
    # an older save lacks each new field and every field appended after it: FightOpponent.hits_since_fleeing came after species
    for cls, names in ((KnowledgeModelComponent, ("learned",)), (FightOpponent, ("species", "hits_since_fleeing")), (FightRecord, ("moves",))):
        monkeypatch.setattr(cls, "__getstate__",
                            lambda self, names=names: [getattr(self, f.name) for f in dataclasses.fields(self) if f.name not in names], raising=False)
    blob = pickle.dumps(_state(_body(templates, A, record=record)))
    monkeypatch.undo()
    old = pickle.loads(blob)
    fill_missing_fields(old)
    body = old.entities[A]
    assert body.self_model.knowledge.learned == {} and body.cognition.subjective.knowledge.learned == {}
    assert body.combat.fight_record.moves == () and body.combat.fight_record.opponents[0].species is None


@pytest.mark.parametrize("hits", [(), ((B, A, 60),)], ids=["no-blow", "with-a-blow"])
def test_the_event_shapers_emit_nothing_new_for_a_learner(templates, hits):
    # design-fit F5: learning is bookkeeping, so it must not make a body eligible for the plateau check or any other event.
    from src.observability.event_shapers import CombatShaper, ProgressionShaper

    past = FightRecord(opponents=(FightOpponent(B, 1, None, dealt=60, species="wolf"),), started_tick=90, last_blow_tick=99, own_level=1, own_band=None)
    state = _state(_body(templates, A, record=past), _body(templates, B, "wolf", hp=10))
    learning = FightRecordPhase.resolve(state, _update(state, *hits, dead=() if hits else (B,)))
    assert learning.entity_updates[A].learned_set
    # Without learning, a body whose update carried nothing but what it learned would have had no update at all.
    stripped = {ident: dataclasses.replace(update, learned_set=()) for ident, update in learning.entity_updates.items()}
    only_learned = {ident for ident, update in learning.entity_updates.items() if update.learned_set and stripped[ident].is_noop()}
    bare = dataclasses.replace(learning, entity_updates={ident: update for ident, update in stripped.items() if ident not in only_learned})

    def events(shaper, update):
        ProgressionShaper.reset_run_state()
        return sorted((e.event_type, e.entity_id, repr(sorted((e.payload or {}).items()))) for e in shaper.shape(state, update, state.tick))

    try:
        for shaper in (CombatShaper(), ProgressionShaper()):
            assert events(shaper, learning) == events(shaper, bare)
    finally:
        ProgressionShaper.reset_run_state()

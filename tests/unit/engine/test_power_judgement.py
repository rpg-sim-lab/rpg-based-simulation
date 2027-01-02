"""The one "can I win?" judgement (M1 item 2, ``src/engine/power_judgement.py``): a pure read.

Bodies are compiled bodies of a gate world, moved and re-statted; every case passes its own settings, so retuning the data file turns nothing red.
``atk`` alone sets a body's band here: true_power is atk + 1 (max_hp 10, no defence), against the cuts 16, 32 and 64.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.cognition.common_knowledge import believed_danger_rank
from src.content.power_settings import PowerSettings, power_settings
from src.core.calendar import is_night
from src.core.species import species_of
from src.domains.combat_engagement.memory_store import opponent_subject_key
from src.domains.combat_engagement.schema import OpponentModel
from src.engine import hostility, power_judgement
from src.engine.body_verdicts import perceives, source_identity
from src.engine.observed_acts import ATTACKED_RECENTLY_WINDOW_TICKS
from src.engine.perceived_neighbours import UncappedPerceived, uncapped_perceived
from src.engine.power_judgement import PowerBasis, judge_power
from src.engine.tactical_avoid import classify_neighbours
from tests.helpers.scenario import compile_world

RULES = PowerSettings(
    band_cuts=(16.0, 32.0, 64.0), band_step=1.5, observed_confidence=0.7, fought_confidence=0.9, kind_belief_confidence=0.4,
    condition_fraction=0.5, company_radius_tiles=4, company_enemy_radius_tiles=6, company_min_bodies=2, outmatch_ratio=1.5, avoid_ratio=1.5,
    decisive_hp_fraction=0.5,
)
ATK = (1, 20, 40, 80)  # one atk per band
DAY = next(t for t in range(0, 4800, 100) if not is_night(t))
NIGHT = next(t for t in range(0, 4800, 100) if is_night(t))


@pytest.fixture(scope="module")
def world():
    return compile_world("frontier_living_world", 42)


@pytest.fixture(scope="module")
def templates(world):
    return {name: next(e for e in world.entities.values() if species_of(e) == name) for name in ("human", "wolf")}


def body(template, ident, x, *, band=1, hp=10, max_hp=10, faction="town", fought=(), known=()):
    """A compiled body at (x, 10) with the given band, hp and faction, and memory of the ids in ``fought`` (an outcome) and ``known`` (none)."""
    stats = {
        opponent_subject_key(i): OpponentModel(subject_key=opponent_subject_key(i), estimated_power=1.0, uncertainty=0.5, confidence=0.5, outcomes=outcomes)
        for ids, outcomes in ((fought, ("FLED",)), (known, ()))
        for i in ids
    }
    combat_memory = replace(template.cognition.memory.combat, opponent_stats=stats)
    return replace(
        template,
        id=ident,
        combat=replace(template.combat, atk=ATK[band], def_stat=0, max_hp=max_hp, hp=hp, alive=True),
        navigation=replace(template.navigation, position=(float(x), 10.0), last_position=None, lodged_in=None),
        identity=replace(template.identity, properties={**(template.identity.properties or {}), "faction_id": faction}),
        cognition=replace(template.cognition, memory=replace(template.cognition.memory, combat=combat_memory)),
    )


def state_of(world, *bodies, when=DAY):
    return replace(world, entities={b.id: b for b in bodies}, world_time=when, tick=when, _spatial_grid_cache=None, _readonly_entities_cache=None)


def judge(world, observer, other, *company, when=DAY, **kwargs):
    state = state_of(world, observer, other, *company, when=when)
    kwargs.setdefault("settings", RULES)
    result = judge_power(observer, other, state, **kwargs)
    rules = kwargs["settings"] or power_settings()
    counted = 1 if result.company_count >= rules.company_min_bodies else 0
    assert result.perceived_band == max(0, min(3, result.base_band + result.condition_delta + counted))
    assert result.own_band == max(0, min(3, result.own_base_band + result.own_condition_delta + result.own_company_delta))
    assert result.can_overcome == (result.own_band > result.perceived_band)
    return result


def watched(world, templates, *, own=1, theirs=1, **other):
    """A clever observer that perceives the other and remembers it: basis OBSERVED."""
    observer = body(templates["human"], 1, 10, band=own, known=(2,))
    return observer, body(templates["human"], 2, 12, band=theirs, **other)


@pytest.mark.parametrize("own", range(4))
@pytest.mark.parametrize("theirs", range(4))
def test_only_a_strictly_higher_band_overcomes(world, templates, own, theirs):
    result = judge(world, *watched(world, templates, own=own, theirs=theirs))
    assert (result.basis, result.own_band, result.perceived_band) == (PowerBasis.OBSERVED, own, theirs)
    assert result.can_overcome is (own > theirs)


def test_a_small_witted_wolf_overcomes_a_wounded_person_it_believes_medium(world, templates):
    wolf = body(templates["wolf"], 1, 10, faction="wild_beast_pack")
    person = body(templates["human"], 2, 12, hp=4)
    assert believed_danger_rank(wolf, person) == 1
    result = judge(world, wolf, person)
    assert (result.basis, result.perceived_band, result.own_band, result.can_overcome) == (PowerBasis.KIND_BELIEF, 0, 1, True)


def test_the_band_is_clamped_once_after_every_modifier(world, templates):
    assert judge(world, *watched(world, templates, theirs=0, hp=1)).perceived_band == 0
    assert judge(world, *watched(world, templates, own=0, theirs=1)).own_band == 0
    observer, other = watched(world, templates, theirs=3, hp=1)
    mates = [body(templates["human"], i, 13) for i in (3, 4)]
    assert judge(world, observer, other, *mates).perceived_band == 3  # 3 - 1 + 1, not clamp(3 + 1) - 1


@pytest.mark.parametrize("hp, max_hp, worn", [(5, 10, False), (4, 10, True), (5, 11, True), (6, 11, False)])
def test_exactly_the_fraction_is_not_worn_on_either_side(world, templates, hp, max_hp, worn):
    observer, other = watched(world, templates, hp=hp, max_hp=max_hp)
    assert judge(world, observer, other).condition_delta == (-1 if worn else 0)
    observer = replace(observer, combat=replace(observer.combat, hp=hp, max_hp=max_hp))
    assert judge(world, observer, other).own_condition_delta == (-1 if worn else 0)


def test_small_wits_read_only_the_kind_belief_even_after_a_fight(world, templates):
    wolf = body(templates["wolf"], 1, 10, faction="wild_beast_pack", fought=(2,))
    assert judge(world, wolf, body(templates["human"], 2, 12, band=3)).basis is PowerBasis.KIND_BELIEF


def test_observed_needs_both_a_memory_entry_and_perception_now(world, templates):
    person = body(templates["human"], 2, 12, band=3)
    stranger = body(templates["human"], 1, 10)
    assert judge(world, stranger, person).basis is PowerBasis.KIND_BELIEF
    acquainted = body(templates["human"], 1, 10, known=(2,))
    assert judge(world, acquainted, person).basis is PowerBasis.OBSERVED  # whenever the entry was written
    assert judge(world, acquainted, body(templates["human"], 2, 200, band=3)).basis is PowerBasis.KIND_BELIEF


@pytest.mark.parametrize("hit_by, known, age, basis", [
    (2, (2,), 1, PowerBasis.OBSERVED),
    (2, (), 1, PowerBasis.KIND_BELIEF),
    (3, (2,), 1, PowerBasis.KIND_BELIEF),
    (2, (2,), ATTACKED_RECENTLY_WINDOW_TICKS + 1, PowerBasis.KIND_BELIEF),
], ids=["a foe it met just hit it", "a stranger hit it", "another body hit it", "the hit is old"])
def test_a_fresh_hit_keeps_the_strength_of_a_foe_out_of_sight(world, templates, hit_by, known, age, basis):
    """A body that runs with its back turned does not take the foe that strikes it for an average one of its kind."""
    runner = body(templates["human"], 1, 10, known=known)
    runner = replace(runner, combat=replace(runner.combat, last_hit_attackers=(hit_by,), last_hit_tick=DAY - age))
    foe = body(templates["human"], 2, 200, band=3)
    result = judge(world, runner, foe)
    assert result.basis is basis
    assert (result.base_band == 3) is (basis is PowerBasis.OBSERVED)
    assert (result.condition_delta, result.company_count) == (0, 0), "what is out of sight is still not read"


def test_a_fight_outcome_gives_the_current_true_band_even_unperceived_and_without_condition_or_company(world, templates):
    observer = body(templates["human"], 1, 10, fought=(2,))
    person = body(templates["human"], 2, 200, band=3, hp=1)  # grown since the fight, hurt, and out of sight
    mates = [body(templates["human"], i, 201) for i in (3, 4)]
    result = judge(world, observer, person, *mates)
    assert (result.basis, result.perceived_band, result.condition_delta, result.company_count) == (PowerBasis.FOUGHT, 3, 0, 0)


def test_the_kind_belief_does_not_move_with_the_other_bodys_stats(world, templates):
    observer = body(templates["human"], 1, 10)
    weak = judge(world, observer, body(templates["human"], 2, 12, band=0))
    strong = judge(world, observer, body(templates["human"], 2, 12, band=3, hp=100, max_hp=100))
    assert weak.perceived_band == strong.perceived_band == weak.base_band == strong.base_band


@pytest.mark.parametrize("count, offset, counted", [(1, 4, False), (2, 4, True), (2, 5, False)])
def test_company_counts_two_bodies_within_the_radius(world, templates, count, offset, counted):
    observer, other = watched(world, templates, theirs=1)
    mates = [body(templates["human"], 3 + i, 12 + offset) for i in range(count)]  # the far side: farther still from the observer
    result = judge(world, observer, other, *mates)
    assert (result.perceived_band == 2) is counted


@pytest.mark.parametrize(
    "other_x, x, counted",
    [
        (12, 4, 2),  # 8 from the other, 6 from the observer
        (12, 3, 0),  # 7 from the observer
        (13, 17, 2),  # 4 from the other, 7 from the observer
        (12, 17, 0),  # 5 from the other, 7 from the observer
    ],
)
def test_the_others_company_is_near_the_other_or_near_the_observer(world, templates, other_x, x, counted):
    observer = body(templates["human"], 1, 10, known=(2,))
    other = body(templates["human"], 2, other_x, faction="orc_clan")
    mates = [body(templates["human"], i, x, faction="orc_clan") for i in (3, 4)]
    result = judge(world, observer, other, *mates)
    assert result.company_count == counted
    assert result.perceived_band == result.base_band + (1 if counted else 0)


def test_company_is_not_cut_off_by_the_saliency_cap_and_does_not_depend_on_order(world, templates):
    rules = replace(RULES, company_min_bodies=8)
    observer, other = watched(world, templates)
    mates = [body(templates["human"], 3 + i, 13) for i in range(8)]
    forward = judge(world, observer, other, *mates, settings=rules)
    backward = judge(world, observer, other, *reversed(mates), settings=rules)
    assert forward == backward
    assert forward.company_count == 8


def test_dead_lodged_and_out_of_sight_bodies_are_not_company(world, templates):
    observer, other = watched(world, templates)
    dead, lodged, mate = (body(templates["human"], i, 13) for i in (3, 4, 5))
    dead = replace(dead, combat=replace(dead.combat, alive=False, hp=0))
    lodged = replace(lodged, navigation=replace(lodged.navigation, lodged_in=1))
    unseen = body(templates["human"], 6, 200)
    assert judge(world, observer, other, dead, lodged, mate, unseen).company_count == 1


def test_a_mixed_crowd_counts_only_near_living_alike_bodies_in_either_order(world, templates):
    rules = replace(RULES, company_min_bodies=8)
    observer, other = watched(world, templates)  # the other stands at x 12, the radius is 4
    dead = body(templates["human"], 7, 13)
    crowd = [
        body(templates["human"], 3, 13), body(templates["human"], 4, 16),  # in: near, and exactly on the radius
        body(templates["human"], 5, 17),  # perceived, past the radius
        body(templates["wolf"], 6, 13, faction="wild_beast_pack"),  # near, reads unlike
        replace(dead, combat=replace(dead.combat, alive=False, hp=0)),
        body(templates["human"], 8, 200),  # out of sight
    ]
    forward = judge(world, observer, other, *crowd, settings=rules)
    backward = judge(world, observer, other, *reversed(crowd), settings=rules)
    assert forward == backward
    assert forward.company_count == 2


def test_company_shares_the_others_faction_or_species(world, templates, monkeypatch):
    # Both verdicts are held equal for every body, so only the faction-or-species clause can tell them apart.
    monkeypatch.setattr(power_judgement, "faction_hostile_in", lambda observer_, x, context, **_: False)
    monkeypatch.setattr(power_judgement, "can_eat", lambda x, observer_: False)
    observer, other = watched(world, templates)
    same_faction = body(templates["wolf"], 3, 13)
    same_species = body(templates["human"], 3, 13, faction="wild_beast_pack")
    neither = body(templates["wolf"], 4, 13, faction="wild_beast_pack")
    assert judge(world, observer, other, same_faction, neither).company_count == 1
    assert judge(world, observer, other, same_species, neither).company_count == 1


@pytest.mark.parametrize("verdict", ["faction_hostile_in", "can_eat"])
def test_a_body_the_observer_reads_differently_is_not_company(world, templates, monkeypatch, verdict):
    observer, other = watched(world, templates)
    mates = [body(templates["human"], i, 13) for i in (3, 4)]
    if verdict == "faction_hostile_in":
        monkeypatch.setattr(power_judgement, "faction_hostile_in", lambda observer_, x, context, **_: x.id == 3)
    else:
        monkeypatch.setattr(power_judgement, verdict, lambda x, observer_: x.id == 3)
    assert judge(world, observer, other, *mates).company_count == 1


def test_an_unseen_body_that_only_felt_hit_the_observer_is_not_company(world, templates, monkeypatch):
    # D2: the hit record puts the attacker in the uncapped perceived set, but a counted body must also pass the gate.
    observer, other = watched(world, templates)
    observer = replace(observer, combat=replace(observer.combat, last_hit_tick=DAY, last_hit_attackers=(3,)))
    mates = [body(templates["human"], i, 13) for i in (3, 4)]
    state = state_of(world, observer, other, *mates)
    assert {b.id for b in uncapped_perceived(observer, state)} >= {2, 3, 4}
    real = power_judgement.perceives
    monkeypatch.setattr(power_judgement, "perceives", lambda o, x, **kw: x.id != 3 and real(o, x, **kw))
    assert judge_power(observer, other, state, settings=RULES).company_count == 1


def test_company_compares_every_body_in_one_relation_context(world, templates, monkeypatch):
    # D1: the target and each counted body are rated at the target's distance from the observer, never engaged,
    # even when the observer targets one of them.
    observer, other = watched(world, templates)
    observer = replace(observer, task=replace(observer.task, payload={"target_id": 3}))
    mates = [body(templates["human"], i, 13) for i in (3, 4)]
    seen = []
    monkeypatch.setattr(power_judgement, "faction_hostile_in", lambda o, x, context, **_: seen.append((x.id, context.distance, context.combat_engaged)) or False)
    judge(world, observer, other, *mates)
    assert seen and {(d, e) for _, d, e in seen} == {(2.0, False)}


def test_a_body_lost_to_the_night_is_neither_observed_nor_company(world, templates):
    observer = body(templates["human"], 1, 10, known=(2,))
    far = next(
        d for d in range(1, 30)
        if perceives(observer, body(templates["human"], 2, 10 + d), night=False, tick=DAY) and not perceives(observer, body(templates["human"], 2, 10 + d), night=True, tick=NIGHT)
    )
    person = body(templates["human"], 2, 10 + far)
    assert judge(world, observer, person).basis is PowerBasis.OBSERVED
    assert judge(world, observer, person, when=NIGHT).basis is PowerBasis.KIND_BELIEF


@pytest.mark.parametrize("basis", list(PowerBasis))
def test_the_confidence_is_the_data_value_for_the_basis(world, templates, basis):
    rules = replace(RULES, observed_confidence=0.11, fought_confidence=0.22, kind_belief_confidence=0.33)
    memory = {PowerBasis.OBSERVED: {"known": (2,)}, PowerBasis.FOUGHT: {"fought": (2,)}, PowerBasis.KIND_BELIEF: {}}[basis]
    result = judge(world, body(templates["human"], 1, 10, **memory), body(templates["human"], 2, 12), settings=rules)
    assert (result.basis, result.confidence) == (basis, getattr(rules, f"{basis.value}_confidence"))


def test_a_caller_may_pass_the_perceived_set(world, templates):
    observer, other = watched(world, templates)
    mates = [body(templates["human"], i, 13) for i in (3, 4)]
    state = state_of(world, observer, other, *mates, when=DAY)
    held = uncapped_perceived(observer, state)
    assert judge(world, observer, other, *mates, perceived=held) == judge(world, observer, other, *mates)


def test_a_capped_or_hand_built_list_is_refused_by_the_seam(world, templates):
    observer, other = watched(world, templates)
    mates = [body(templates["human"], i, 13) for i in (3, 4)]
    with pytest.raises(TypeError):
        judge(world, observer, other, *mates, perceived=[other, *mates])
    with pytest.raises(TypeError):
        UncappedPerceived([other, *mates])


def test_with_no_settings_argument_the_shipped_record_is_read(world, templates):
    observer, other = watched(world, templates)
    assert judge(world, observer, other, settings=None).confidence == power_settings().observed_confidence


def test_a_relation_that_judges_uses_the_perceived_set_it_is_handed(world, templates, monkeypatch):
    monkeypatch.setattr(hostility, "faction_hostile", lambda *a, **k: False)  # so the appraisal, which judges, is asked
    wolf = body(templates["wolf"], 1, 10, band=3, faction="wild_beast_pack")
    wolf = replace(wolf, biological=replace(wolf.biological, hunger=80.0))
    person = body(templates["human"], 2, 12, band=0)
    state = state_of(world, wolf, person)
    perceived = uncapped_perceived(wolf, state)
    expected = classify_neighbours(wolf, [person], source_identity(wolf), state)
    assert expected.hostiles == [person]

    def reread(*_):
        raise AssertionError("the perceived set was read again")

    monkeypatch.setattr(power_judgement, "uncapped_perceived", reread)
    assert classify_neighbours(wolf, [person], source_identity(wolf), state, perceived) == expected


def test_judging_writes_nothing(world, templates):
    observer, other = watched(world, templates)
    mates = [body(templates["human"], i, 13) for i in (3, 4)]
    state = state_of(world, observer, other, *mates)
    before = [e.to_canonical_dict() for e in state.entities.values()]
    first = judge_power(observer, other, state, settings=RULES)
    assert judge_power(observer, other, state, settings=RULES) == first
    assert [e.to_canonical_dict() for e in state.entities.values()] == before

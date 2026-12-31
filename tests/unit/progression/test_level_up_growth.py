"""
TCK-20261203-LEVEL-UP-GAINS-STILL-BRANCH-ON-THE-HERO-ROLE, TCK-20261227-A-BODY-CHOOSES-WHERE-ITS-LEVEL-UP-POINTS-GO

A level reads no role. The body places the points of the open attributes itself, by its kind, temperament, taste, remembered fights and
flights, recorded wounds and a small seeded chance. Levels are granted in one place, and the level_up event carries what was granted.
TCK-20261229-ENDURANCE-AND-AGILITY-TAKE-LEVEL-UP-POINTS, TCK-20261229-PERCEPTION-LENGTHENS-THE-SENSES,
TCK-20261229-SPIRIT-TAKES-LEVEL-UP-POINTS: six attributes are open and the 12 points of a level are all placed, 3, 3, 2, 2, 1, 1 with no reason.
Spirit's word on a species row is willpower.

The rounding is held still here, so the splits show the reasons alone; the stepped rounding is in test_level_up_rounding.py.
"""
from __future__ import annotations

import math
from dataclasses import replace

import pytest

from src.content.progression_settings import progression_settings
from src.content.settings_schema import ATTRIBUTE_NAMES
from src.core.builder import V2EntityBuilder
from src.core.enums import Domain, EntityRole, LevelUpReason
from src.core.state import AuthoritativeState, PersonalityComponent, WoundState
from src.core.updates import (
    EntityUpdate,
    GrowthReason,
    IdentityUpdate,
    LevelGrowth,
    RewardUpdate,
    StateUpdate,
)
from src.domains.combat_engagement.schema import OpponentModel
from src.engine.apply import ApplyPath
from src.engine.behavior_consumers import get_kind_properties
from src.engine.evolution import EvolutionSystem
from src.engine.level_up_choice import (
    _draw,
    _flights_signal,
    _lasting_pushes,
    _place_points,
    choose_level_up_growth,
)
from src.observability.event_shapers import ProgressionShaper
from src.platform.rng import DeterministicRNG
from src.progression.leveling import LevelingService
from tests.helpers.level_up import (
    STILL,
    hold_rounding_still,
    settings_with_only,
    settings_with_two_closed,
)

SEED = 1
OPEN = ("strength", "vitality", "endurance", "agility", "perception", "spirit")
AS_WRITTEN = (3, 3, 2, 2, 1, 1)
#: The 20 points of a dragonkin, the one kind with large wits, by the same weights.
DRAGONKIN = (5, 5, 3, 3, 2, 2)


def _body(kind: str = "human", bravery: float = 0.5, role: EntityRole = EntityRole.MONSTER, *, entity_id: int = 1,
          outcomes: tuple[str, ...] = (), wounds: int = 0, healed: bool = False, **attributes: int):
    body = (V2EntityBuilder(entity_id).kind(kind).location(0.0, 0.0)
            .identity(role=role, evolution_level=1, personality=PersonalityComponent(bravery=bravery))
            .aptitude(vit_apt=1.0, str_apt=1.0, end_apt=1.0, agi_apt=1.0)
            .lifecycle(active=True).build())
    memory = body.cognition.memory
    if outcomes:
        model = OpponentModel(subject_key="entity.9", estimated_power=1.0, uncertainty=0.5, confidence=0.5, outcomes=outcomes)
        body = replace(body, cognition=replace(body.cognition, memory=replace(memory, combat=replace(memory.combat, opponent_stats={"entity.9": model}))))
    if wounds:
        recorded = tuple(WoundState(id=f"w{i}", kind="SLASH", severity=0.5, tick_inflicted=1, healed=healed) for i in range(wounds))
        body = replace(body, combat=replace(body.combat, wounds=recorded))
    return replace(body, attributes=replace(body.attributes, **attributes)) if attributes else body


def _grow(body, settings=None, *, levels: int = 1, seed: int = SEED) -> LevelGrowth:
    return choose_level_up_growth(body, settings or progression_settings(), seed, levels)


def _split(body, settings=None, **how) -> tuple[int, int]:
    points = dict(_grow(body, settings, **how).points)
    return points["strength"], points["vitality"]


def _four(body, settings=None, **how) -> tuple[int, ...]:
    points = dict(_grow(body, settings, **how).points)
    return tuple(points[name] for name in OPEN)


@pytest.fixture(autouse=True)
def still_rounding(monkeypatch):
    hold_rounding_still(monkeypatch)


@pytest.fixture
def bravery_alone(monkeypatch):
    """The evolution step reads settings in which only bravery moves a point."""
    settings = settings_with_only(LevelUpReason.TEMPERAMENT)
    monkeypatch.setattr("src.engine.evolution.progression_settings", lambda: settings)
    return settings


def _level_up(body, levels: int = 1) -> EntityUpdate:
    xp = sum(LevelingService.get_xp_required(level) for level in range(1, 1 + levels))
    state = AuthoritativeState(tick=1, seed=SEED, entities={1: body})
    update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, identity=IdentityUpdate(evolution_points_delta=xp))})
    return EvolutionSystem.evaluate(state, update).entity_updates[1]


def _points(update) -> tuple[int, ...]:
    return tuple(getattr(update.attributes, f"{name}_delta") for name in OPEN)


def test_control_todays_split_at_1001_braveries():
    """With bravery alone and the two attributes closed, the formula on main before the choice read a body's life, for one to five levels."""
    settings = settings_with_only(LevelUpReason.TEMPERAMENT, base=settings_with_two_closed())
    for i in range(1001):
        bravery = i / 1000
        strength = math.floor(5 * (1 + 0.6 * (2 * bravery - 1)) + 0.5)
        body = _body("human", bravery)
        for levels in range(1, 6):
            points = dict(_grow(body, settings, levels=levels).points)
            assert points == {"strength": levels * strength, "vitality": levels * (10 - strength), "endurance": levels * 2}, (bravery, levels)


def test_control_small_wits_and_an_undeclared_species_grow_as_written_without_taste_or_chance():
    settings = settings_with_only(LevelUpReason.TEMPERAMENT)
    # A kind without a number of its own and a kind nobody declares have the general 12 points, a wolf 11.
    for kind in ("spider", "no_such_kind"):
        assert _four(_body(kind, 0.9), settings, levels=5) == (15, 15, 10, 10, 5, 5)
    assert _four(_body("wolf", 0.9), settings, levels=5) == (15, 10, 10, 10, 5, 5)


def test_the_same_body_and_world_give_the_same_points():
    assert _grow(_body(bravery=0.7), levels=5) == _grow(_body(bravery=0.7), levels=5)


def test_the_taste_is_the_same_at_every_level():
    settings = settings_with_only(LevelUpReason.TASTE)
    for entity_id in range(1, 11):
        body = _body(entity_id=entity_id)
        later = replace(body, identity=replace(body.identity, evolution_level=30))
        assert _grow(body, settings).points == _grow(later, settings).points


def _taste(seed: int, entity_id: int, attribute: str) -> float:
    return _draw(DeterministicRNG(seed), 0, entity_id, attribute, 0)


def test_another_world_or_body_gives_another_taste():
    ids = range(1, 51)
    assert sum(_taste(1, i, "strength") != _taste(2, i, "strength") for i in ids) > 40
    assert sum(_taste(1, i, "strength") != _taste(1, i + 1, "strength") for i in ids) > 40
    assert all(-1.0 <= _taste(1, i, a) <= 1.0 for i in ids for a in ("strength", "vitality"))


def test_worlds_44_and_46_do_not_swap_a_bodys_two_tastes():
    for i in range(1, 51):
        assert _taste(44, i, "strength") != _taste(46, i, "vitality")
        assert _taste(44, i, "vitality") != _taste(46, i, "strength")


def test_the_numbers_of_the_attributes_draws_are_pinned():
    assert ATTRIBUTE_NAMES == ("strength", "agility", "vitality", "endurance", "intelligence", "spirit", "wisdom", "perception", "charisma")
    rng = DeterministicRNG(7)
    assert _draw(rng, 0, 3, "strength", 0) == 2 * rng.get_float(Domain.PROGRESSION, 0, 3, 256) - 1
    assert _draw(rng, 4, 3, "vitality", 1) == 2 * rng.get_float(Domain.PROGRESSION, 4, 3, 769) - 1


def test_the_progression_stream_is_appended_and_moves_no_other():
    assert [(d.name, d.value) for d in Domain] == [
        ("DEFAULT", 0), ("SPAWN", 1), ("WORLD", 2), ("CALAMITY", 3), ("SOCIAL", 4), ("STRATEGIC", 5), ("TACTICAL", 6), ("ECONOMY", 7),
        ("QUEST", 8), ("COMBAT", 9), ("LOOT", 10), ("INIT", 11), ("PROGRESSION", 12)]


def test_bravery_alone_moves_points():
    on = settings_with_only(LevelUpReason.TEMPERAMENT)
    assert _four(_body(bravery=1.0), on) == (5, 2, 2, 1, 1, 1) and _four(_body(bravery=0.0), on) == (1, 4, 2, 3, 1, 1)
    assert _four(_body(bravery=1.0), settings_with_only()) == AS_WRITTEN


@pytest.mark.parametrize("outcomes,stronger", [(("WON_EASY",) * 3, True), (("NEAR_DEATH",) * 3, False), (("LOST",) * 3, False)])
def test_fights_alone_move_points(outcomes, stronger):
    body = _body("dragonkin", outcomes=outcomes)  # large wits: at medium wits this push alone rounds back
    strength, vitality = _split(body, settings_with_only(LevelUpReason.FIGHTS))
    assert (strength > vitality) is stronger and strength != vitality
    assert _split(body, settings_with_only()) == (5, 5)


def test_flights_alone_move_points_to_endurance_and_agility():
    body = _body("dragonkin", outcomes=("FLED",) * 3)  # large wits read a flight at its full push
    assert _four(body, settings_with_only(LevelUpReason.FLIGHTS)) == (4, 5, 4, 3, 2, 2)
    assert _four(body, settings_with_only()) == DRAGONKIN


def test_flights_are_named_for_endurance():
    growth = _grow(_body("dragonkin", outcomes=("FLED",) * 3), settings_with_only(LevelUpReason.FLIGHTS))
    assert growth.reasons == (GrowthReason(LevelUpReason.FLIGHTS, "endurance"),)


def test_a_medium_wits_body_needs_more_than_flights_to_move_a_point():
    """At half strength the flights push alone rounds back to the base split."""
    assert _four(_body("human", outcomes=("FLED",) * 3), settings_with_only(LevelUpReason.FLIGHTS)) == AS_WRITTEN


def test_a_flight_is_no_bad_end_of_a_fight():
    """A flight pushes nothing through the fights reason, so it no longer moves a point to vitality."""
    assert _four(_body("dragonkin", outcomes=("FLED",) * 3), settings_with_only(LevelUpReason.FIGHTS)) == DRAGONKIN


def test_flights_are_a_share_of_every_remembered_outcome():
    assert _flights_signal([], 3) == 0.0
    assert _flights_signal(["FLED"], 3) == pytest.approx(1 / 3)
    assert _flights_signal(["FLED", "WON_EASY", "WON_EASY", "LOST"], 3) == 0.25


def test_the_order_of_the_open_attributes_breaks_a_tie():
    assert progression_settings().level_up_choice.open_attributes == OPEN
    assert _place_points(dict.fromkeys(OPEN, 1.0), 2, dict.fromkeys(OPEN, STILL)) == {"strength": 1, "vitality": 1, "endurance": 0, "agility": 0, "perception": 0, "spirit": 0}


def test_unhealed_wounds_alone_move_points_to_vitality():
    on = settings_with_only(LevelUpReason.WOUNDS)
    strength, vitality = _split(_body("dragonkin", wounds=3), on)  # large wits: at medium wits this push alone rounds back
    assert vitality > strength
    assert _split(_body("dragonkin", wounds=3, healed=True), on) == (5, 5)
    assert _split(_body("dragonkin", wounds=3), settings_with_only()) == (5, 5)


def _with_kind_push(settings, **words: float):
    rules = settings.level_up_choice
    return replace(settings, level_up_choice=replace(rules, kind_push={**rules.kind_push, **words}))


def test_the_kinds_word_alone_moves_points():
    # A spider's strength row is "medium", it has none for vitality. 0.3 alone no longer tells the two apart at six open attributes.
    on = _with_kind_push(settings_with_only(LevelUpReason.KIND), medium=0.6)
    strength, vitality = _split(_body("spider"), on)
    assert strength > vitality
    assert _split(_body("spider"), _with_kind_push(on, medium=0.0)) == (3, 3)


def _kind_only(**rules):
    on = _with_kind_push(settings_with_only(LevelUpReason.KIND), high=1.0, medium=0.0)
    return replace(on, level_up_choice=replace(on.level_up_choice, **rules))


def test_the_kinds_word_for_spirit_is_read_under_the_name_in_the_data():
    """A dwarf's willpower is high and no species row has a word for spirit, so only the map lets the kind push it."""
    spirit = OPEN.index("spirit")
    on = _kind_only()
    # Whole points hide the push at a dwarf's medium wits, so the test stages it larger: the kind reads at full strength.
    wits = {band: {**row, LevelUpReason.KIND: 1.0} for band, row in on.level_up_choice.wits.items()}
    named = _four(_body("dwarf"), replace(on, level_up_choice=replace(on.level_up_choice, wits=wits)), levels=5)
    unnamed = _four(_body("dwarf"), replace(on, level_up_choice=replace(on.level_up_choice, wits=wits, kind_word={})), levels=5)
    assert named[spirit] > unnamed[spirit], (named, unnamed)


def test_a_kind_without_the_word_gets_no_push_on_spirit():
    """A troll has no willpower word: its kind pushes spirit neither way, where a dwarf's pushes it up and a spider's down."""
    settings = progression_settings()
    rules = settings.level_up_choice

    def pushed(kind):
        species, _ = get_kind_properties(kind)
        pushes = _lasting_pushes(_body(kind), rules, rules.wits["medium"], species.attribute_tendencies, DeterministicRNG(42))
        return pushes[LevelUpReason.KIND]["spirit"]

    assert pushed("dwarf") > 0.0 > pushed("spider")
    assert pushed("troll") == 0.0


def test_dwarves_place_more_spirit_than_humans_on_average():
    """300 calculated bodies, five levels, each once as a dwarf and once as a human: the same id has the same taste and chance, so only the kind differs."""
    spirit = OPEN.index("spirit")
    dwarves, humans = (sum(_four(_body(kind, entity_id=i), levels=5)[spirit] for i in range(1, 301)) for kind in ("dwarf", "human"))
    assert dwarves > humans, (dwarves, humans)


@pytest.mark.parametrize("reason,field", [(LevelUpReason.TASTE, "taste"), (LevelUpReason.CHANCE, "chance")])
def test_taste_and_chance_alone_move_points(reason, field):
    on = settings_with_only(reason)
    if reason is LevelUpReason.CHANCE:
        # The data's 0.15 alone can no longer move a point: the last point placed leads the next by 1.4, and 1.15 / 0.85 is less.
        assert all(_four(_body(entity_id=i), on) == AS_WRITTEN for i in range(1, 21))
        on = replace(on, level_up_choice=replace(on.level_up_choice, chance=0.5))
    zero = replace(on, level_up_choice=replace(on.level_up_choice, **{field: 0.0}))
    bodies = [_body(entity_id=i) for i in range(1, 21)]
    assert any(_four(body, on) != AS_WRITTEN for body in bodies)
    assert all(_four(body, zero) == AS_WRITTEN for body in bodies)
    if reason is LevelUpReason.TASTE:  # two bodies of one kind and another taste place perception differently
        assert len({_four(body, on)[OPEN.index("perception")] for body in bodies}) > 1
        assert len({_four(body, on)[OPEN.index("spirit")] for body in bodies}) > 1


@pytest.mark.parametrize("life", [{"bravery": 1.0}, {"outcomes": ("WON_EASY",) * 3}, {"outcomes": ("FLED",) * 3}, {"wounds": 3}],
                         ids=["bravery", "wins", "flights", "wounds"])
def test_small_wits_read_no_bravery_fight_or_wound(life):
    for entity_id in range(1, 11):
        plain = _grow(_body("wolf", entity_id=entity_id), levels=5)
        assert _grow(_body("wolf", entity_id=entity_id, **life), levels=5).points == plain.points


def test_an_attribute_over_three_times_the_other_gets_fewer_points():
    on = settings_with_only(LevelUpReason.TEMPERAMENT)
    without = replace(on, level_up_choice=replace(on.level_up_choice, height_ratio=1000.0))
    tall = _body(bravery=1.0, strength=40, vitality=5)
    assert _split(tall, without) == (5, 2)
    assert _split(tall, on)[0] < 5


def test_attributes_of_zero_split_like_attributes_of_one():
    zero, one = _four(_body(**dict.fromkeys(OPEN, 0))), _four(_body(**dict.fromkeys(OPEN, 1)))
    assert zero == one and min(zero) > 0


@pytest.mark.parametrize("levels", [1, 3, 5])
def test_every_point_of_a_level_is_placed(levels):
    for entity_id in range(1, 11):
        body = _body(bravery=0.9, entity_id=entity_id, outcomes=("LOST", "FLED"), wounds=2)
        assert sum(_four(body, levels=levels)) == 12 * levels


def test_five_levels_at_once_equal_five_one_by_one():
    for entity_id in range(1, 11):
        start = body = _body(bravery=0.9, entity_id=entity_id)
        for _ in range(5):
            points = dict(_grow(body).points)
            body = replace(body, identity=replace(body.identity, evolution_level=body.identity.evolution_level + 1),
                           attributes=replace(body.attributes, **{a: getattr(body.attributes, a) + points[a] for a in OPEN}))
        together = dict(_grow(start, levels=5).points)
        assert together == {a: getattr(body.attributes, a) - getattr(start.attributes, a) for a in OPEN}


def test_another_total_in_the_settings_is_all_placed():
    settings = replace(progression_settings(), attribute_gain_per_level={"strength": 8, "vitality": 6, "endurance": 1, "agility": 1, "perception": 1, "spirit": 1})
    assert sum(_four(_body(), settings)) == 18


def test_the_number_of_points_is_apart_from_the_weights():
    assert sum(_place_points({"strength": 5.0, "vitality": 5.0}, 13, {"strength": STILL, "vitality": STILL}).values()) == 13


def test_a_third_open_attribute_works_through_the_evolution_step(monkeypatch):
    data = settings_with_two_closed()
    rules = data.level_up_choice
    opened = replace(rules, open_attributes=("strength", "vitality", "agility"), push={reason: {**row, "agility": 0.0} for reason, row in rules.push.items()})
    settings = replace(data, level_up_choice=opened, attribute_gain_per_level={"strength": 5, "vitality": 5, "agility": 3, "endurance": 2})
    monkeypatch.setattr("src.engine.evolution.progression_settings", lambda: settings)
    body = _body()
    update = _level_up(body)
    deltas = update.attributes
    assert deltas.agility_delta > 0 and deltas.strength_delta + deltas.vitality_delta + deltas.agility_delta == 13 and deltas.endurance_delta == 2
    assert ApplyPath._apply_entity_update(body, update).attributes.agility == body.attributes.agility + deltas.agility_delta


def test_at_most_two_reasons_and_each_names_an_attribute_that_got_more_than_its_share():
    lives = [(), ("WON_EASY",) * 3, ("NEAR_DEATH",) * 3, ("FLED",) * 3]
    named_counts = set()
    for entity_id in range(1, 41):
        growth = _grow(_body(bravery=(entity_id % 5) / 4, entity_id=entity_id, outcomes=lives[entity_id % 4], wounds=entity_id % 3), levels=2)
        points = dict(growth.points)
        share = {a: 2 * progression_settings().attribute_gain_per_level[a] for a in OPEN}
        raised = {a for a in OPEN if points[a] > share[a]} or set(OPEN)
        assert len(growth.reasons) <= 2
        assert all(named.attribute in raised and named.reason is not LevelUpReason.CHANCE for named in growth.reasons)
        named_counts.add(len(growth.reasons))
    assert 2 in named_counts


def test_the_kind_is_named_when_no_reason_is_strong():
    assert _grow(_body(), settings_with_only()).reasons == (GrowthReason(LevelUpReason.KIND, "strength"),)


def test_a_kind_with_its_own_number_names_no_reason_for_its_usual_share():
    """A dragonkin's 20 points put more than 3, 3, 2, 2, 1, 1 everywhere; with no push at all that is the usual share, so nothing is named."""
    assert _grow(_body("dragonkin"), settings_with_only()).reasons == ()
    assert _grow(_body("goblin"), settings_with_only()).reasons == ()  # 11 points
    assert _grow(_body("dragonkin", 0.9), settings_with_only(LevelUpReason.TEMPERAMENT)).reasons == (GrowthReason(LevelUpReason.TEMPERAMENT, "strength"),)


def test_the_kind_is_not_named_for_points_it_pushes_away_from():
    """A kind that pushes strength down, and chance alone gives strength, and nothing else, more than its share."""
    on = _with_kind_push(settings_with_only(LevelUpReason.KIND, LevelUpReason.CHANCE), medium=-0.05, medium_high=0.0, high=0.0, low=0.0)  # a spider's strength word is "medium"
    on = replace(on, level_up_choice=replace(on.level_up_choice, chance=0.5))
    share = progression_settings().attribute_gain_per_level
    against = [g for g in (_grow(_body("spider", entity_id=i), on) for i in range(1, 301))
               if [a for a in OPEN if dict(g.points)[a] > share[a]] == ["strength"]]
    assert against and all(growth.reasons == () for growth in against)


def test_the_evolution_step_hands_on_the_worlds_seed():
    got = []
    for seed in (1, 2):
        body = _body(entity_id=3)
        state = AuthoritativeState(tick=1, seed=seed, entities={3: body})
        xp = LevelingService.get_xp_required(1)
        update = StateUpdate(entity_updates={3: EntityUpdate(entity_id=3, identity=IdentityUpdate(evolution_points_delta=xp))})
        grown = EvolutionSystem.evaluate(state, update).entity_updates[3]
        assert grown.identity.level_growth == _grow(body, seed=seed)
        got.append(grown.identity.level_growth.points)
    unseeded = _grow(_body(entity_id=3), seed=0).points
    assert got[0] != got[1] and any(points != unseeded for points in got), (got, unseeded)


def test_the_role_changes_the_skills_and_not_the_points(bravery_alone):
    hero = _level_up(_body("human", 0.9, EntityRole.HERO))
    other = _level_up(_body("human", 0.9, EntityRole.GUARD))
    assert _points(hero) == _points(other) == (4, 2, 2, 2, 1, 1)
    assert hero.identity.unspent_ap_delta == other.identity.unspent_ap_delta == 0
    assert hero.identity.learned_skills == ["power_strike"] and other.identity.learned_skills == []


def test_three_levels_at_once_give_three_times_the_split(bravery_alone):
    assert _points(_level_up(_body("human", 0.9), levels=3)) == (12, 6, 6, 6, 3, 3)


def test_the_growth_survives_a_merge():
    growth = LevelGrowth(points=(("strength", 7), ("vitality", 3), ("endurance", 2)), bravery=0.9, levels_gained=1)
    assert IdentityUpdate(level_growth=growth).merge(IdentityUpdate(evolution_points_delta=1)).level_growth == growth
    assert IdentityUpdate(evolution_points_delta=1).merge(IdentityUpdate(level_growth=growth, evolution_level_set=2)).level_growth == growth


def test_the_level_up_event_carries_the_points_the_bravery_and_the_reasons(bravery_alone):
    body = _body("human", 0.9)
    update = StateUpdate(entity_updates={1: _level_up(body)})
    events = ProgressionShaper().shape(AuthoritativeState(tick=1, seed=SEED, entities={1: body}), update, 1)
    payload = next(e.payload for e in events if e.event_type == "level_up")
    assert payload == {"new_level": 2, "strength": 4, "vitality": 2, "endurance": 2, "agility": 2, "perception": 1, "spirit": 1, "levels_gained": 1, "bravery": 0.9,
                       "reasons": [{"reason": "temperament", "attribute": "strength"}]}


def test_the_leveling_service_counts_xp_and_grants_no_level():
    update = LevelingService.process_progression(_body("human", 0.5).identity, 10_000)
    assert update == IdentityUpdate(evolution_points_delta=10_000)


def test_an_inactive_body_keeps_its_points_and_levels_at_its_next_update_once_active():
    body = _body("human", 0.5)
    asleep = replace(body, lifecycle=replace(body.lifecycle, active=False))
    xp = LevelingService.get_xp_required(1)
    reward = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, reward=RewardUpdate(xp_gain=xp))})
    skipped = EvolutionSystem.evaluate(AuthoritativeState(tick=1, seed=SEED, entities={1: asleep}), reward)
    kept = ApplyPath._apply_entity_update(asleep, skipped.entity_updates[1])
    assert (kept.identity.evolution_level, kept.identity.evolution_points) == (1, xp)

    awake = replace(kept, lifecycle=replace(kept.lifecycle, active=True))
    nothing_new = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, identity=IdentityUpdate())})
    levelled = EvolutionSystem.evaluate(AuthoritativeState(tick=2, seed=SEED, entities={1: awake}), nothing_new)
    after = ApplyPath._apply_entity_update(awake, levelled.entity_updates[1])
    assert (after.identity.evolution_level, after.identity.evolution_points) == (2, 0)

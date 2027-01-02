"""Decisions 44-50 (commit ii): relations are derived from declared properties, never from a predator/prey label.

Generic synthetic kinds stand in for the archetypes (no real species, no exact figures): every case asserts a band relation or a
precedence, never a number. The same-faction setup makes the faction path say "not hostile", so only the appraisal speaks.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content.schema import CommonKnowledgeDefinition
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.core.need_lines import STARVING_LINE
from src.core.state import TaskComponent
from src.engine import appraisal, behavior_consumers
from src.engine.appraisal import THREAT_RANGE, WARY_DISTANCE, Relation
from src.engine.hostility import perceived_hostile as _perceived_hostile, relation as _relation
from src.engine.legality import LegalityServiceV2
from src.content.common_knowledge_seed import seeded_knowledge
from src.core.self_model import SelfModelBundle
from src.core.species import species_of
from tests.helpers.judgement import clock, with_kind_band

HUNGRY, SATED = 99.0, 0.0


def _kind(repo, kind_id, *, power, danger, diet, edible_as, base="wolf"):
    body = repo.body_models["quadruped_predator"].model_copy(
        update={"id": f"{kind_id}_body", "diet": diet, "edible_as": edible_as, "size": "medium"})
    repo.body_models[body.id] = body
    repo.species[kind_id] = repo.species[base].model_copy(update={
        "id": kind_id, "body_model": body.id, "power": power, "wits": "small",
        "common_knowledge": CommonKnowledgeDefinition(danger=danger) if danger else None})


@pytest.fixture(scope="module", autouse=True)
def _kinds():
    from src.content.repository import CatalogRepository

    repo = CatalogRepository("data/content")
    repo.load_all()
    _kind(repo, "meat_eater_medium", power="medium", danger="medium", diet=["meat"], edible_as=["meat"])
    _kind(repo, "meat_eater_large", power="large", danger="high", diet=["meat"], edible_as=["meat"])
    _kind(repo, "meat_eater_small", power="small", danger="low", diet=["meat"], edible_as=["meat"])
    _kind(repo, "plant_eater_small", power="small", danger="low", diet=["plant"], edible_as=["meat"])
    _kind(repo, "plant_eater_medium", power="medium", danger="medium", diet=["plant"], edible_as=["meat"])
    _kind(repo, "plant_eater_unknown", power="medium", danger=None, diet=["plant"], edible_as=["meat"])
    _kind(repo, "inedible_large", power="large", danger="extreme", diet=["plant"], edible_as=[])
    behavior_consumers.configure_behavior_consumers(repo)
    yield
    behavior_consumers.reset_behavior_consumers()


CLOSING_READ_TICK = 50  # the tick the closing rows read at (the same tick as the hit rows below)


def _entity(eid, species, pos, *, hunger=SATED, faction=None, payload=None, last_position=None):
    # Two distinct, mutually non-hostile factions by default, so only the appraisal speaks (a faction never hunts its own).
    faction = faction or (Faction.NEUTRAL if eid == 1 else Faction.TOWN_COUNCIL)
    catalog = behavior_consumers._catalog
    builder = (V2EntityBuilder(eid).kind(species).location(*pos)
               .identity(role=EntityRole.MONSTER, faction=faction, properties={"species_id": species})
               .combat(hp=100, max_hp=100, attack_range=1, readiness=100.0, alive=True)
               .lifecycle(active=True).biological(hunger=hunger)
               .replace_self_model(SelfModelBundle(knowledge=seeded_knowledge(catalog))))
    if last_position is not None:
        builder = builder.navigation(last_position=last_position)
    entity = with_kind_band(builder.build())
    if last_position is not None:  # the closing step is dated the tick before the one these tests read at (CLOSING_READ_TICK): closing is an act only while recent
        entity = replace(entity, navigation=replace(entity.navigation, last_moved_tick=CLOSING_READ_TICK - 1))
    return replace(entity, task=TaskComponent(work_kind="ENTITY_ACT", payload=payload or {}))


def test_predation_needs_hunger_an_overlapping_diet_and_a_believed_advantage():
    prey = _entity(2, "plant_eater_small", (10.0, 12.0))
    assert relation(_entity(1, "meat_eater_medium", (10.0, 10.0), hunger=HUNGRY), prey) is Relation.PREDATION
    assert relation(_entity(1, "meat_eater_medium", (10.0, 10.0), hunger=SATED), prey) is not Relation.PREDATION
    # the diet gate: a plant diet never overlaps another plant-eater's meat-only edibility
    assert relation(_entity(1, "plant_eater_medium", (10.0, 10.0), hunger=HUNGRY), prey) is Relation.NONE
    # an inedible body feeds nobody
    assert relation(_entity(1, "meat_eater_large", (10.0, 10.0), hunger=HUNGRY), _entity(2, "inedible_large", (10.0, 12.0))) is Relation.NONE


def test_overcoming_is_a_strict_comparison_of_own_power_against_the_believed_danger():
    eater = lambda species: _entity(1, species, (10.0, 10.0), hunger=HUNGRY)  # noqa: E731
    equal = _entity(2, "plant_eater_medium", (10.0, 12.0))
    assert appraisal.can_overcome(eater("meat_eater_medium"), equal, clock()) is False  # a tie is "cannot"
    assert appraisal.can_overcome(eater("meat_eater_large"), equal, clock()) is True  # large beats a medium belief
    assert appraisal.can_overcome(eater("meat_eater_small"), _entity(2, "plant_eater_small", (10.0, 12.0)), clock()) is False  # small beats nothing
    assert appraisal.can_overcome(eater("meat_eater_large"), _entity(2, "inedible_large", (10.0, 12.0)), clock()) is False  # extreme is never overcome
    unknown = _entity(2, "plant_eater_unknown", (10.0, 12.0))
    assert appraisal.can_overcome(eater("meat_eater_medium"), unknown, clock()) == appraisal.can_overcome(eater("meat_eater_medium"), equal, clock())  # no belief = medium


@pytest.mark.parametrize("species, hunger, takes_it_on", [("meat_eater_medium", STARVING_LINE, True), ("meat_eater_medium", STARVING_LINE - 1.0, False),
                                                           ("plant_eater_medium", STARVING_LINE, False)],
                         ids=["starving", "hungry", "starving_plant_eater"])
def test_a_tie_is_enough_only_for_a_starving_body_that_can_eat_the_other(species, hunger, takes_it_on):
    eater = _entity(1, species, (10.0, 10.0), hunger=hunger)
    equal = _entity(2, "plant_eater_medium", (10.0, 12.0))

    assert appraisal.strong_enough_to_start(eater, equal, clock()) is takes_it_on
    assert (relation(eater, equal) is Relation.PREDATION) is takes_it_on
    assert appraisal.can_overcome(eater, equal, clock()) is False


def test_wary_reads_what_the_other_is_and_never_the_subjects_hunger():
    meat_eater = _entity(2, "meat_eater_medium", (10.0, 16.0))
    for hunger in (SATED, HUNGRY):
        assert relation(_entity(1, "plant_eater_medium", (10.0, 10.0), hunger=hunger), meat_eater) is Relation.WARY
    # a creature the meat-eater cannot eat is no concern, and one the subject can overcome is not worrying
    assert relation(_entity(1, "inedible_large", (10.0, 10.0)), meat_eater) is Relation.NONE
    assert relation(_entity(1, "meat_eater_large", (10.0, 10.0)), meat_eater) is Relation.NONE


HIT_TICK = 50  # PERC-02b: a hit the subject felt is observable; the other's task is not


def _struck_by(entity, attacker_id, tick=HIT_TICK):
    return replace(entity, combat=replace(entity.combat, last_hit_tick=tick, last_hit_attackers=(attacker_id,)))


def test_threatening_needs_proximity_and_either_a_recent_hit_or_a_closing_step():
    """PERC-02b: 'coming for me' reads what the subject can observe (a closing step, a hit it felt), never the other's task. The same scenarios as before, driven by 'hit recently'."""
    me = _entity(1, "plant_eater_medium", (10.0, 10.0))
    near, far = (10.0, 10.0 + THREAT_RANGE), (10.0, 10.0 + THREAT_RANGE + 2)
    assert _relation(_struck_by(me, 2), _entity(2, "meat_eater_medium", near), state=clock(False, HIT_TICK)) is Relation.THREATENING
    closing = _entity(2, "meat_eater_medium", near, last_position=(near[0], near[1] + 1.0))
    assert relation(me, closing, tick=CLOSING_READ_TICK) is Relation.THREATENING
    assert relation(me, _entity(2, "meat_eater_medium", near)) is Relation.WARY  # near but idle: wary only
    assert _relation(_struck_by(me, 2), _entity(2, "meat_eater_medium", far), state=clock(False, HIT_TICK)) is Relation.WARY  # hit by it but not near
    # a still targeter: its task names the subject but it neither closed nor struck, so it is not coming for the subject yet (known limit, divergence 2.211)
    assert relation(me, _entity(2, "meat_eater_medium", near, payload={"target_id": 1})) is Relation.WARY
    # a hit older than the window no longer counts
    assert _relation(_struck_by(me, 2, tick=HIT_TICK - 11), _entity(2, "meat_eater_medium", near), state=clock(False, HIT_TICK)) is Relation.WARY


def test_a_faction_verdict_beats_predation():
    hero = _entity(1, "meat_eater_medium", (10.0, 10.0), hunger=HUNGRY, faction=Faction.HERO_GUILD)
    prey = _entity(2, "plant_eater_small", (10.0, 12.0), faction=Faction.MONSTER_HORDE)
    assert relation(hero, prey) is Relation.FACTION_HOSTILE


def test_a_plant_eater_never_gets_a_meat_eater_in_its_hostile_list():
    me = _entity(1, "plant_eater_medium", (10.0, 10.0), hunger=HUNGRY)
    meat_eater = _entity(2, "meat_eater_medium", (10.0, 11.0), last_position=(10.0, 12.0))  # closed the distance on its last step
    assert relation(me, meat_eater, tick=CLOSING_READ_TICK) is Relation.THREATENING
    assert perceived_hostile(me, meat_eater) is False
    still = _entity(2, "meat_eater_medium", (10.0, 11.0), payload={"target_id": 1})  # names the subject but has not closed or struck: not THREATENING yet
    assert relation(me, still) is Relation.WARY


def test_predation_permits_the_attack_when_factions_refuse_and_a_sated_one_does_not():
    prey = _entity(2, "plant_eater_small", (10.0, 11.0))
    hungry = _entity(1, "meat_eater_medium", (10.0, 10.0), hunger=HUNGRY)
    sated = _entity(1, "meat_eater_medium", (10.0, 10.0), hunger=SATED)
    assert perceived_hostile(hungry, prey) is True
    assert perceived_hostile(sated, prey) is False
    from src.content_semantics.relation import RelationContext
    context = RelationContext(combat_engaged=True)
    assert _attack_allowed(hungry, prey, context) is True
    assert _attack_allowed(sated, prey, context) is False


def relation(entity, other, tick=None):
    """The appraisal tests judge by day (night False) and undated signals (tick None) unless a row reads a closing step, which needs the tick it is recent at: both are passed, never defaulted."""
    return _relation(entity, other, state=clock(False, tick))


def perceived_hostile(entity, other):
    return _perceived_hostile(entity, other, state=clock(False, None))


def _attack_allowed(attacker, target, context):
    """The faction rule or, failing it, appetite or defence: the two checks `verify_attack_legality` applies in turn."""
    from src.engine.hostility import attack_allowed
    return attack_allowed(attacker, target, LegalityServiceV2._attack_permitted(attacker, target, context), state=clock(False, None))


def test_wary_distance_exceeds_the_threat_range():
    assert WARY_DISTANCE > THREAT_RANGE


def test_two_members_of_a_people_faction_do_not_prey_on_each_other_through_the_declared_food_taboo():
    """Item 6 stage R2 keeps the old behaviour by data: town_council declares `own_faction`, so the diet gate refuses a member of one's own faction (divergence 2.277).
    A faction that declares no such taboo no longer protects its members (the control below); the old name-free veto was a string equality on every pair."""
    hungry = _entity(1, "meat_eater_large", (10.0, 10.0), hunger=HUNGRY, faction=Faction.TOWN_COUNCIL)
    kin = _entity(2, "plant_eater_small", (10.0, 12.0), faction=Faction.TOWN_COUNCIL)
    other = _entity(2, "plant_eater_small", (10.0, 12.0), faction=Faction.NEUTRAL)
    assert relation(hungry, kin) is Relation.NONE
    assert relation(hungry, other) is Relation.PREDATION


def test_a_faction_that_declares_no_food_taboo_does_not_protect_its_members_from_each_other():
    """The deliberate opening of item 6 stage R2 (spider and wolf of one wild faction): the neutral faction declares no `own_faction`, so only the diet gate decides."""
    hungry = _entity(1, "meat_eater_large", (10.0, 10.0), hunger=HUNGRY, faction=Faction.NEUTRAL)
    kin = _entity(2, "plant_eater_small", (10.0, 12.0), faction=Faction.NEUTRAL)
    assert relation(hungry, kin) is Relation.PREDATION


def test_a_kind_never_hunts_its_own_species_whatever_its_faction():
    hungry = _entity(1, "meat_eater_large", (10.0, 10.0), hunger=HUNGRY, faction=Faction.NEUTRAL)
    same_kind = _entity(2, "meat_eater_large", (10.0, 12.0), faction=Faction.TOWN_COUNCIL)
    assert relation(hungry, same_kind) is Relation.NONE


def test_prey_and_hunter_are_each_permitted_to_strike_the_other_whether_or_not_it_is_hunting():
    from src.content_semantics.relation import RelationContext
    context = RelationContext(combat_engaged=True)
    hunter = _entity(1, "meat_eater_medium", (10.0, 10.0), hunger=HUNGRY, payload={"target_id": 2})
    prey = _entity(2, "plant_eater_small", (10.0, 11.0))
    assert _attack_allowed(hunter, prey, context) is True
    assert _attack_allowed(prey, hunter, context) is True  # counter-attack against its hunter
    idle = replace(hunter, task=TaskComponent(work_kind="ENTITY_ACT", payload={}))
    assert _attack_allowed(prey, idle, context) is True  # permitted: whether it strikes first is the decision layer's choice (Step B: only if it judges it can win), not a permission rule (CONFLICT-03)


def test_a_hungry_wolf_gets_predation_on_the_plant_eater_as_compiled_from_content():
    """Positive end-to-end relation from compiled content: no synthetic kinds. The plant-eater shares no faction with the wolf (it would silently
    stop every hunt), is hostile to nobody by faction, and the wolf's relation is the appraisal's PREDATION, while the plant-eater is WARY of the wolf."""
    from tests.helpers.scenario import compile_world

    state = compile_world("frontier_living_world", 42)
    wolf = next(e for e in state.entities.values() if species_of(e) == "wolf")
    eater = next(e for e in state.entities.values() if species_of(e) == "small_plant_eater")
    x, y = wolf.navigation.position
    wolf = replace(wolf, biological=replace(wolf.biological, hunger=HUNGRY))
    eater = replace(eater, navigation=replace(eater.navigation, position=(x + 2.0, y)))
    assert wolf.identity.properties["faction_id"] != eater.identity.properties["faction_id"]
    assert relation(wolf, eater) is Relation.PREDATION
    assert relation(replace(wolf, biological=replace(wolf.biological, hunger=SATED)), eater) is not Relation.PREDATION
    assert relation(eater, wolf) is Relation.WARY


def test_a_still_eater_inside_threat_range_is_not_threatening_once_its_closing_step_has_lapsed():
    """TCK-20261130-A-STILL-OR-SLEEPING-HOSTILE-ACTS-ON-A-SUBJECT-FOREVER-AFTER-ONE-CLOSING-STEP (iii): the same rule as the acting test: a closing step is an act only within `closing_recent_ticks` of the
    tick read, so an eater that closed and has stood since is WARY (the subject cannot overcome it), no longer THREATENING, and the flight from it ends."""
    from src.engine.engagement_hold import closing_recent_ticks

    me = _entity(1, "plant_eater_medium", (10.0, 10.0))
    near = (10.0, 10.0 + THREAT_RANGE)
    closer = _entity(2, "meat_eater_medium", near, last_position=(near[0], near[1] + 1.0))
    window = closing_recent_ticks()

    def read_at(age):
        stepped = replace(closer, navigation=replace(closer.navigation, last_moved_tick=CLOSING_READ_TICK - age))
        return relation(me, stepped, tick=CLOSING_READ_TICK)

    assert read_at(window) is Relation.THREATENING  # exactly the window: still an act
    assert read_at(window + 1) is Relation.WARY  # one tick over: a still eater inside THREAT_RANGE is wary, not threatening

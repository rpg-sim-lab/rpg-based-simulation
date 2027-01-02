"""SURV-07 LAW P precedence grid (TCK-20261031-AN-ENGAGEMENT-OVERRIDES-A-PRESSING-NEED).

At every site that weighs a need past its escalation onset against another goal or act, the need wins unless a hostile ACTS on the subject (`need_yields` =
`acting_threat_to`, memo row 88). One grid: {need pressing: yes / no} x {no hostile / perceived only / present, not acting / acting} x site -> winner.
A threat takes the meal or the rest only when something answers it: flight when there is a way out, a strike when it is engaged and in reach. With no way out a
closing hostile gets no strike (ruling F3), so the meal is all that is left. A hostile merely in view, or near and not acting with no way out, does not hold the
meal back, pressing or not.
Sites in this file: the hunger arrival and the fatigue arrival with a hostile in sight; tactical_rest in-place rest, which keeps the full AGENCY-07 terms (memo row 88, S1).
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.engine.service_prices import REST_PRICE_GOLD
from tests.meal_values import EAT_PRICE_GOLD
from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.state import RegionState
from src.core.movement_modes import MovementMode
from src.core.state import AuthoritativeState, BuildingState, TaskComponent
from src.core.strategic import GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus
from src.engine import tactical as tactical_module
from src.content.activity_settings import sleep_numbers
from src.engine.need_pull import ESCALATION_ONSET, HUNGER_LINE, SLEEP_LINE
from src.engine.tactical import TacticalDecisionSystem
from src.engine.decision.danger_reading import read_danger
from src.engine.decision.decide import comparison_row, decide, eat_here_proposal
from src.core.held_intent import IntentSubject, SubjectKind
from src.domains.combat_engagement.memory_store import opponent_subject_key
from src.domains.combat_engagement.schema import OpponentModel
from src.engine.tactical_rest import rest_in_place_update
from tests.helpers.clock import DAY_WORLD_TIME

INN = (40.0, 31.0)
INN_ID = 20003
PRESSING_HUNGER, CALM_HUNGER = 80.0, 40.0
PRESSING_DEBT, CALM_DEBT = 90.0, 50.0


def test_the_fixture_values_sit_on_the_right_side_of_the_onset():
    assert PRESSING_HUNGER >= ESCALATION_ONSET * HUNGER_LINE > CALM_HUNGER
    assert PRESSING_DEBT >= sleep_numbers().pull_onset * SLEEP_LINE > CALM_DEBT


# ---- site 1: tactical.py presence skip (`if not hostiles:` gates the hunger arrival) -------------------------------------------------------------------------

def _hungry_hero(hunger, hostile_at=None, hostile_task=None, hero_at=(39.0, 31.0)):
    hero = (V2EntityBuilder(1).kind("human").location(*hero_at).identity(faction=Faction.HERO_GUILD)
            .combat(hp=85, max_hp=85, atk=10, def_stat=5, alive=True, readiness=100.0)
            .navigation(movement_mode=MovementMode.WANDER, target=INN).lifecycle(active=True).build())
    hero = replace(hero, biological=replace(hero.biological, hunger=hunger, sleep_debt=0.0), inventory=replace(hero.inventory, gold=EAT_PRICE_GOLD))  # [TAG A FUND] holds the meal's price: these rows are about SURV-07 precedence, not payment (decision 73) (a coin-keeping kind: D43, 2.224)
    objective = ObjectiveState(id="hunger_20003", kind=ObjectiveKind.REACH_LOCATION, target="20003", status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="proj_hunger_1", kind="hunger", status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id=objective.id)
    hero = replace(hero, strategic=replace(hero.strategic, projects={project.id: project}, current_project_id=project.id, current_objective_id=objective.id))
    entities = {1: hero}
    if hostile_at is not None:
        monster = (V2EntityBuilder(2).kind("MONSTER").location(*hostile_at).identity(faction=Faction.MONSTER_HORDE)
                   .combat(hp=300, max_hp=300, atk=60, def_stat=5, alive=True, readiness=100.0)
                   .navigation(movement_mode=MovementMode.WANDER).lifecycle(active=True).build())
        if hostile_task is not None:
            monster = _with_task(monster, hostile_task)
        entities[2] = monster
    inn = BuildingState(id=INN_ID, kind="inn", position=INN, functional=True)
    return AuthoritativeState(world_time=DAY_WORLD_TIME, tick=1, seed=1, entities=entities, buildings={INN_ID: inn}, blocked_tiles={(40, 31)}, building_tiles={}, terrain={}), hero


def _with_way_out(state):
    """A region round the scene, so that there is somewhere to flee to."""
    return replace(state, regions={"field": RegionState(id="field", name="Field", bounds=(0, 0, 80, 80))})


def _struck(state, hero, damage=5):
    """The hostile's blow landed this tick: it is engaged with the hero."""
    hit = replace(hero, combat=replace(hero.combat, last_attacker_id=2, last_hit_tick=state.tick, last_hit_damage=damage, last_hit_attackers=(2,), last_hit_damages=(damage,)))
    return replace(state, entities={**state.entities, hit.id: hit}), hit


ATTACKS_THE_HERO = TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": 1})
# PERC-02b (divergence 2.211): a hostile ACTS on the hero by what the hero can observe, a closing step (or a hit), never by its task. So the "acting" rows give the hostile
# ATTACKS_THE_HERO and a last step that closed the distance (one tile farther north than it stands); NAMES_THE_HERO is the still targeter: the same task, no closing step.
NAMES_THE_HERO = TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": 1, "still": True})


def _with_task(monster, task):
    """The hostile with ``task``; ATTACKS_THE_HERO also carries the closing step that makes it an observable act."""
    monster = replace(monster, task=task)
    if task is ATTACKS_THE_HERO:
        x, y = monster.navigation.position
        monster = replace(monster, navigation=replace(monster.navigation, last_position=(x, y - 1.0), last_moved_tick=0))  # the step was made at tick 0: recent at the tick 1 these states read (closing is an act only while recent)
    return monster


ROWS_266 = [
    # (hunger, hostile position, hostile task, label, the winner)
    (PRESSING_HUNGER, None, None, "pressing, no hostile", "need"),
    (PRESSING_HUNGER, (39.0, 26.0), None, "pressing, hostile perceived only", "need"),
    (PRESSING_HUNGER, (39.0, 30.0), None, "pressing, hostile adjacent but not acting", "need"),
    (PRESSING_HUNGER, (39.0, 30.0), ATTACKS_THE_HERO, "pressing, hostile closing, no way out", "wait"),
    (CALM_HUNGER, None, None, "calm, no hostile", "need"),
    (CALM_HUNGER, (39.0, 26.0), None, "calm, hostile perceived only", "need"),
    (CALM_HUNGER, (39.0, 30.0), None, "calm, hostile adjacent but not acting, no way out", "need"),
    (CALM_HUNGER, (39.0, 30.0), ATTACKS_THE_HERO, "calm, hostile closing, no way out", "wait"),
    (PRESSING_HUNGER, (39.0, 30.0), NAMES_THE_HERO, "pressing, hostile adjacent and targeting but not closing or striking", "need"),
]


@pytest.mark.parametrize("hunger,hostile_at,hostile_task,label,winner", ROWS_266, ids=[r[3] for r in ROWS_266])
def test_the_presence_skip_row(monkeypatch, hunger, hostile_at, hostile_task, label, winner):
    seen = {"pursue_called": 0}
    real_pursue = tactical_module.pursue_objective

    def spy_pursue(*a, **k):
        seen["pursue_called"] += 1
        return real_pursue(*a, **k)

    monkeypatch.setattr(tactical_module, "pursue_objective", spy_pursue)
    state, hero = _hungry_hero(hunger, hostile_at, hostile_task)
    assert len(read_danger(hero, state).threats) == (0 if hostile_at is None else 1), "the row's hostile must be perceived"
    update = TacticalDecisionSystem.evaluate_entity_intent(state, hero)
    payload = (update.task.payload_set if update.task is not None else None) or {}

    if winner == "wait":  # no meal begins while an enemy that can strike the body acts against it; it eats once the enemy is no longer acting
        assert payload == {}, (label, payload)
        still, hero = _hungry_hero(hunger, hostile_at)
        payload = _payload(still, hero)
    assert payload.get("action") == "EAT" and payload.get("target_id") == INN_ID, label


def test_a_closing_hostile_with_a_way_out_is_fled_and_the_meal_is_left():
    state, hero = _hungry_hero(PRESSING_HUNGER, hostile_at=(39.0, 30.0), hostile_task=ATTACKS_THE_HERO)
    state = _with_way_out(state)
    payload = TacticalDecisionSystem.evaluate_entity_intent(state, hero).task.payload_set or {}
    assert payload.get("action") != "EAT" and payload.get("reason") == "FLEE_THREAT", payload


@pytest.mark.parametrize(
    "hunger, one_band_stronger, gap, flight_bid, fled, foe_y",
    [(PRESSING_HUNGER, False, 0, 150.0, True, 30.0), (100.0, False, 0, 150.0, False, 29.0), (100.0, True, -1, 180.0, True, 30.0)],
    ids=["pressing_equal_closer", "starving_equal_closer", "starving_stronger_closer"],
)
def test_a_meal_against_a_closing_hostile_with_a_way_out_goes_by_the_two_bids(hunger, one_band_stronger, gap, flight_bid, fled, foe_y):
    """An equal foe that only closes bids a flight of 150, under a starving body's meal of 160; one band stronger bids 180 and is fled. The eating row's foe
    is still out of its own reach: from inside it no meal would begin at all."""
    state, hero = _hungry_hero(hunger, hostile_at=(39.0, foe_y), hostile_task=ATTACKS_THE_HERO)
    if one_band_stronger:
        hero = replace(hero, identity=replace(hero.identity, properties={**(hero.identity.properties or {}), "species_id": "human"}))
        key = opponent_subject_key(2)
        entry = OpponentModel(subject_key=key, estimated_power=1.0, uncertainty=0.5, confidence=0.5, outcomes=())
        memory = hero.cognition.memory
        hero = replace(hero, cognition=replace(hero.cognition, memory=replace(memory, combat=replace(memory.combat, opponent_stats={key: entry}))))
        monster = state.entities[2]
        state = replace(state, entities={1: hero, 2: replace(monster, combat=replace(monster.combat, atk=10))})
    state = _with_way_out(state)
    reading = read_danger(hero, state)
    assert [t.band_gap for t in reading.threats] == [gap], "setup: the band gap of the row"
    meal = eat_here_proposal(hero, IntentSubject(SubjectKind.PLACE, (INN_ID,)))
    bids = {p["action"]: p["bid"] for p in comparison_row(1, state.tick, decide(hero, state, reading, (meal,)))["proposals"]}
    assert bids["FLEE"] == pytest.approx(flight_bid), bids
    payload = TacticalDecisionSystem.evaluate_entity_intent(state, hero).task.payload_set or {}
    if fled:
        assert payload.get("reason") == "FLEE_THREAT" and payload.get("action") != "EAT", payload
    else:
        assert payload.get("action") == "EAT" and payload.get("target_id") == INN_ID, payload


@pytest.mark.parametrize("hunger", [PRESSING_HUNGER, 100.0], ids=["pressing", "starving"])
def test_an_engaged_hostile_in_reach_with_no_way_out_is_struck_and_the_meal_is_left(hunger):
    state, hero = _struck(*_hungry_hero(hunger, hostile_at=(39.0, 30.0)))
    payload = TacticalDecisionSystem.evaluate_entity_intent(state, hero).task.payload_set or {}
    assert payload.get("action") == "ATTACK" and payload.get("target_id") == 2, payload


def test_an_equal_idle_hostile_beside_it_with_a_way_out_is_kept_away_from_before_a_meal_at_hunger_30():
    """The plan's meal table: keeping away from an equal near foe bids 38, the meal 30."""
    state, hero = _hungry_hero(30.0, hostile_at=(39.0, 30.0))
    hero = replace(hero, identity=replace(hero.identity, properties={**(hero.identity.properties or {}), "species_id": "human"}))
    key = opponent_subject_key(2)
    entry = OpponentModel(subject_key=key, estimated_power=1.0, uncertainty=0.5, confidence=0.5, outcomes=())
    memory = hero.cognition.memory
    hero = replace(hero, cognition=replace(hero.cognition, memory=replace(memory, combat=replace(memory.combat, opponent_stats={key: entry}))))
    monster = state.entities[2]
    monster = replace(monster, combat=replace(monster.combat, atk=hero.combat.atk, def_stat=hero.combat.def_stat, hp=hero.combat.hp, max_hp=hero.combat.max_hp))
    state = _with_way_out(replace(state, entities={1: hero, 2: monster}))
    reading = read_danger(hero, state)
    assert [t.band_gap for t in reading.threats] == [0], "setup: the two must be equals"
    meal = eat_here_proposal(hero, IntentSubject(SubjectKind.PLACE, (INN_ID,)))
    bids = {p["action"]: p["bid"] for p in comparison_row(1, state.tick, decide(hero, state, reading, (meal,)))["proposals"]}
    assert bids["KEEP_AWAY"] == pytest.approx(37.5) and bids["EAT_HERE"] == pytest.approx(30.0) and "STRIKE" not in bids
    payload = TacticalDecisionSystem.evaluate_entity_intent(state, hero).task.payload_set or {}
    assert payload.get("reason") == "KEEP_DISTANCE", payload


def test_a_pressing_follower_strikes_the_hostile_engaged_with_it_and_otherwise_takes_no_part_in_the_groups_target():
    """The hostile is the group's shared target (leader 3 is fighting it). The pressing follower eats while the hostile only stands or closes on it with no way
    out, and strikes it once it has landed a blow and is in reach."""
    from src.core.state import GroupRecord

    for at, task, struck, eats in (((39.0, 27.0), None, False, True), ((39.0, 27.0), ATTACKS_THE_HERO, False, True), ((39.0, 30.0), None, True, False)):
        state, hero = _hungry_hero(PRESSING_HUNGER, hostile_at=at, hostile_task=task)  # 27, not 26: the closing step acts only within THREAT_RANGE (4) of the hero at y=31
        hero = replace(hero, identity=replace(hero.identity, group_id=7))
        if struck:
            state, hero = _struck(state, hero)
        leader = (V2EntityBuilder(3).kind("HERO").location(38.0, 26.0).identity(faction=Faction.HERO_GUILD)
                  .combat(hp=85, max_hp=85, atk=10, def_stat=5, alive=True, readiness=100.0).lifecycle(active=True).build())
        group = GroupRecord(id=7, leader_id=3, member_ids={1, 3}, anchor=(38.0, 26.0), shared_target_id=2)
        state = AuthoritativeState(world_time=DAY_WORLD_TIME, tick=1, seed=1, entities={**state.entities, 1: hero, 3: leader}, buildings=state.buildings, blocked_tiles=state.blocked_tiles,
                                   building_tiles={}, terrain={}, groups={7: group})
        update = TacticalDecisionSystem.evaluate_entity_intent(state, hero)
        payload = update.task.payload_set or {}
        if eats:
            assert payload.get("action") == "EAT", (at, task)
        else:
            assert payload.get("action") == "ATTACK" and payload.get("target_id") == 2, payload


def test_unit_case_13_16_a_subject_at_hunger_80_pursuing_a_fleeing_scout_that_never_attacks_it_keeps_its_hunger_project():
    """ENG item 7, built from the recorded values (s44 trace t1605-1610: subject 13 at hunger 80, past onset, pursues scout 16, which flees and never acts on it)."""
    fleeing = TaskComponent(work_kind="ENTITY_MOVE", payload={"target_position": (39.0, 5.0), "reason": "FLEE_THREAT"})
    state, hero = _hungry_hero(PRESSING_HUNGER, hostile_at=(45.0, 26.0), hostile_task=fleeing, hero_at=(45.0, 31.0))
    hero = replace(hero, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": 2}))   # 13 is in ATTACK on 16
    state = AuthoritativeState(tick=1, seed=1, entities={1: hero, 2: state.entities[2]}, buildings=state.buildings, blocked_tiles=state.blocked_tiles,
                               building_tiles={}, terrain={})
    update = TacticalDecisionSystem.evaluate_entity_intent(state, hero)
    assert update.navigation is not None and update.navigation.target_set == INN        # walks to the inn, keeps its hunger objective
    assert not (update.task and (update.task.payload_set or {}).get("action") == "ATTACK")
    assert update.strategic is None, "the hunger project must not be suspended for a hostile that is not acting on the subject"


# ---- site 1b: the fatigue arrival under the pressing-need path ------------------------------------------------------------------------------------------------

def _sleepy_arrival(beds, hostile_at, hostile_task=None):
    """A hero at sleep_debt 90 (past the onset) one tile from an inn with a fatigue project on it, a hostile at `hostile_at`; `beds` is the inn's declared beds."""
    hero = (V2EntityBuilder(1).kind("human").properties({"species_id": "human"}).location(39.0, 31.0).identity(faction=Faction.HERO_GUILD)   # a person: it keeps coin, so a bed can be delivered
            .combat(hp=85, max_hp=85, atk=10, def_stat=5, alive=True, readiness=100.0)
            .navigation(movement_mode=MovementMode.WANDER, target=INN).lifecycle(active=True).build())
    hero = replace(hero, biological=replace(hero.biological, hunger=0.0, sleep_debt=PRESSING_DEBT), inventory=replace(hero.inventory, gold=REST_PRICE_GOLD))  # [TAG A FUND] holds the bed's price: these rows are about SURV-07 precedence, not payment; a keeps_coin hero without it correctly ends the arrival WAY_CLOSED (TCK-20261029-A-SERVICE-DISPATCH-THAT-FAILS-EVERY-TICK-NEVER-BECOMES-A-BLOCKER, divergence 2.227)
    objective = ObjectiveState(id="fatigue_20003", kind=ObjectiveKind.REACH_LOCATION, target="20003", status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="proj_fatigue_1", kind="fatigue", status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id=objective.id)
    hero = replace(hero, strategic=replace(hero.strategic, projects={project.id: project}, current_project_id=project.id, current_objective_id=objective.id))
    monster = (V2EntityBuilder(2).kind("MONSTER").location(*hostile_at).identity(faction=Faction.MONSTER_HORDE)
               .combat(hp=300, max_hp=300, atk=60, def_stat=5, alive=True, readiness=100.0)
               .navigation(movement_mode=MovementMode.WANDER).lifecycle(active=True).build())
    if hostile_task is not None:
        monster = _with_task(monster, hostile_task)
    inn = BuildingState(id=INN_ID, kind="inn", position=INN, functional=True, beds=beds)
    state = AuthoritativeState(world_time=DAY_WORLD_TIME, tick=1, seed=1, entities={1: hero, 2: monster}, buildings={INN_ID: inn}, blocked_tiles={(40, 31)}, building_tiles={}, terrain={})
    return state, hero


FATIGUE_ROWS = [
    # (beds, hostile position, hostile task, label, dispatches REST)
    (2, (39.0, 30.0), None, "fatigue arrival, the REST lodges, hostile adjacent but not acting", True),
    (2, (39.0, 26.0), None, "fatigue arrival, the REST lodges, hostile perceived only", True),
    (0, (39.0, 26.0), None, "fatigue arrival, no-bed building, AGENCY-07 terms clear", True),
    (0, (39.0, 30.0), None, "fatigue arrival, no-bed building, AGENCY-07 terms true (adjacent)", False),
    (2, (39.0, 30.0), ATTACKS_THE_HERO, "fatigue arrival, the REST lodges, hostile closing, no way out", True),
    (2, (39.0, 30.0), NAMES_THE_HERO, "fatigue arrival, the REST lodges, hostile adjacent and targeting but not closing or striking", True),
]


@pytest.mark.parametrize("beds,hostile_at,hostile_task,label,rests", FATIGUE_ROWS, ids=[r[3] for r in FATIGUE_ROWS])
def test_the_fatigue_arrival_row(beds, hostile_at, hostile_task, label, rests):
    state, hero = _sleepy_arrival(beds, hostile_at, hostile_task)
    assert len(read_danger(hero, state).threats) == 1, "the row must have its hostile in sight"
    update = TacticalDecisionSystem.evaluate_entity_intent(state, hero)
    payload = (update.task.payload_set if update.task is not None else None) or {}
    if rests:
        assert payload.get("action") == "REST" and payload.get("target_id") == INN_ID, label
    else:                        # the wait: nothing dispatched, the project stays current (no end, no suspension)
        assert update.task is None and update.strategic is None and update.navigation is None, label


def test_a_closing_hostile_with_a_way_out_is_fled_and_the_bed_is_left():
    state, hero = _sleepy_arrival(2, (39.0, 30.0), ATTACKS_THE_HERO)
    state = _with_way_out(state)
    payload = TacticalDecisionSystem.evaluate_entity_intent(state, hero).task.payload_set or {}
    assert payload.get("action") != "REST" and payload.get("reason") == "FLEE_THREAT", payload


def test_an_engaged_hostile_in_reach_with_no_way_out_is_struck_and_the_bed_is_left():
    state, hero = _struck(*_sleepy_arrival(2, (39.0, 30.0)))
    payload = TacticalDecisionSystem.evaluate_entity_intent(state, hero).task.payload_set or {}
    assert payload.get("action") == "ATTACK" and payload.get("target_id") == 2, payload


# ---- site 2: tactical_rest rest in place -------------------------------------------------------------------------------------------------------------------

def _sleepy_hero(sleep_debt):
    hero = (V2EntityBuilder(1).kind("hero").location(0.0, 0.0).identity(faction=Faction.HERO_GUILD)
            .combat(hp=100, max_hp=100, alive=True, readiness=100.0).lifecycle(active=True).build())
    hero = replace(hero, biological=replace(hero.biological, sleep_debt=sleep_debt))
    objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target="20003", status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p1", kind=GoalKind.FATIGUE, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id="o1")
    return replace(hero, strategic=replace(hero.strategic, projects={"p1": project}, current_project_id="p1", current_objective_id="o1"))


def _hostile(pos, task=None):
    m = (V2EntityBuilder(2).kind("monster").location(float(pos[0]), float(pos[1])).identity(faction=Faction.MONSTER_HORDE)
         .combat(hp=100, max_hp=100, alive=True, readiness=100.0).lifecycle(active=True).build())
    return replace(m, task=task) if task is not None else m


def _rest_state(hero, *others):
    return AuthoritativeState(tick=500, seed=1, entities={e.id: e for e in (hero, *others)}, buildings={INN_ID: BuildingState(id=INN_ID, kind="inn", position=(200.0, 0.0), functional=True)})


def _rests(update):
    return update is not None and (update.task.payload_set or {}).get("action") == "REST"


@pytest.fixture(scope="module", autouse=True)
def _consumers():
    from src.content.repository import CatalogRepository
    from src.engine.behavior_consumers import configure_behavior_consumers, reset_behavior_consumers

    repo = CatalogRepository("data/content")
    repo.load_all()
    configure_behavior_consumers(repo)
    yield
    reset_behavior_consumers()


def test_rest_in_place_pressing_rows_keep_the_agency_07_terms():
    """Memo row 88 (S1): resting or eating in place keeps the FULL AGENCY-07 terms, pressing or not (widening them is SURV-06's question, the owner's). So at
    sleep_debt 90 an adjacent hostile that is not acting, and a hostile targeting by payload alone, still block the rest; only a far, untargeting one does not."""
    hero = _sleepy_hero(PRESSING_DEBT)
    assert _rests(rest_in_place_update(_rest_state(hero), hero, []))                                                   # no hostile
    assert _rests(rest_in_place_update(_rest_state(hero, _hostile((12, 0))), hero, [_hostile((12, 0))]))               # perceived only
    assert rest_in_place_update(_rest_state(hero, _hostile((1, 0))), hero, [_hostile((1, 0))]) is None                 # adjacent, not acting: AGENCY-07 holds it back
    attacking = _hostile((1, 0), TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": 1}))
    assert rest_in_place_update(_rest_state(hero, attacking), hero, [attacking]) is None                              # acting: the threat wins


def test_rest_in_place_a_hostile_targeting_by_payload_alone_is_neither_acting_nor_blocking_the_rest():
    """PERC-02b: the old row (a payload target at distance 9, past the onset) no longer blocked only because of the payload. A hostile that names the hero but has not closed or struck
    is neither acting (`acting_threat_to` False, `need_yields` False) nor a TARGETED threat, so the rest goes ahead; once its last step closes the distance the TARGETED term holds and
    it blocks the rest again (the original expectation, driven by the observable)."""
    from src.ai.goals.present_threat import acting_threat_to

    hero = _sleepy_hero(PRESSING_DEBT)
    targeting = replace(_hostile((9, 0)), task=replace(_hostile((9, 0)).task, payload={"target_id": 1}))
    state = _rest_state(hero, targeting)
    assert not acting_threat_to(hero, state)
    assert _rests(rest_in_place_update(state, hero, [targeting]))
    near = replace(_hostile((4, 0)), navigation=replace(_hostile((4, 0)).navigation, last_position=(5.0, 0.0), last_moved_tick=499))  # closing within THREAT_RANGE
    assert rest_in_place_update(_rest_state(hero, near), hero, [near]) is None


# ---- owner readings 2 and 3 (#715 6697054601), unit rows ---------------------------------------------------------------------------------------------------

def test_reading_2_the_served_meal_on_arrival_is_taken_below_the_consequence_line_with_a_non_acting_hostile_in_sight():
    """Hunger 80 is past the escalation onset and below the consequence line (95). The hero stands one tile from the inn the hunger project names, a hostile that is
    not acting on it stands beside it: on arrival the project's served meal (EAT at the inn) is taken."""
    assert PRESSING_HUNGER < 95.0
    state, hero = _hungry_hero(PRESSING_HUNGER, hostile_at=(39.0, 30.0))
    update = TacticalDecisionSystem.evaluate_entity_intent(state, hero)
    payload = (update.task.payload_set if update.task is not None else None) or {}
    assert payload.get("action") == "EAT" and payload.get("target_id") == INN_ID, f"got {payload}"



def _hurt_hero(hunger, hp, hostile_at=(39.0, 30.0)):
    state, hero = _hungry_hero(hunger, hostile_at=hostile_at)
    hurt = replace(hero, combat=replace(hero.combat, hp=hp))
    return replace(state, entities={**state.entities, 1: hurt}), hurt


def _payload(state, hero):
    update = TacticalDecisionSystem.evaluate_entity_intent(state, hero)
    return (update.task.payload_set if update.task is not None else None) or {}


def test_reading_3_past_the_consequence_line_a_badly_hurt_subject_with_nothing_acting_takes_the_need_path():
    """Owner reading 3 (#715 6697054601, corrected 6697215821): hp 8 of 85 (under 15%), hunger 96 (past the line), a hostile not acting on it: the need path, EAT."""
    payload = _payload(*_hurt_hero(96.0, 8))
    assert payload.get("action") == "EAT" and payload.get("target_id") == INN_ID, f"got {payload}"


def test_reading_3_below_the_consequence_line_a_badly_hurt_subject_with_nothing_acting_eats():
    """Row 88 (5) and the closed gap (TCK-20261028-LOW-HP-RETREAT-BRANCH-HOLDS-A-STARVING-SUBJECT-IN-PLACE-BESIDE-A-NON-ACTING-HOSTILE, rpg-designer scope 2(c)): hp 8 of 85,
    hunger 80 (pressing, below the line), a hostile not acting on it, no way out: the need path, EAT at the inn."""
    payload = _payload(*_hurt_hero(PRESSING_HUNGER, 8))
    assert payload.get("action") == "EAT" and payload.get("target_id") == INN_ID, f"got {payload}"


@pytest.mark.parametrize("hp", [20, 30])
def test_control_not_reading_3_above_the_panic_health_a_pressing_subject_eats(hp):
    """Control, not part of reading 3: a less hurt subject takes the need path too (hunger 80)."""
    payload = _payload(*_hurt_hero(PRESSING_HUNGER, hp))
    assert payload.get("action") == "EAT" and payload.get("target_id") == INN_ID, f"got {payload}"

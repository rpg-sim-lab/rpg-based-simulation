"""TCK-20261109-STATE-TOWN-CENTER-DEFAULT-IS-A-SENTINEL-A-RETREAT-CAN-AIM-AT: with no town there is no town goal and no walk to a sentinel point; the body still acts.

frontier_living_world with the real kernel and default flags, one subject (a human, the one kind here a town serves, or a wolf, which has no use for one) away from the origin with a full bag.
The result is judged over a window longer than the wait before an idle body is next asked: with a town the human ends nearer to it (the control), without one nobody takes a town goal or walks to
where the town was. The buildings stay, only the town is gone (the hungry human walks to the shop at (10, 14)): a walk to a former town tile is allowed only as the own target of the goal it holds, or held one tick before. Each body has more health than a blow, so the free-swing rule does not hold it. Each tick's tile, goal and target are printed (-s)."""
from __future__ import annotations

from dataclasses import replace
from functools import lru_cache

import pytest

from src.core.combat_constants import ENTITY_TARGET_PERCEPTION_RADIUS
from src.core.models.inventory import ItemStack
from src.core.state import AuthoritativeState, TaskComponent
from src.core.strategic import GoalKind
from src.engine.legality import LegalityServiceV2
from src.engine.spatial_query import SpatialQueryService
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.scenario import compile_world, run_scenario, run_with_control
from tests.helpers.staging import at, at_time, pick_body, stage, with_needs

pytestmark = [pytest.mark.domain("strategic_cognition"), pytest.mark.level("mechanic_scenario")]

SEED = 42
TICKS = 60
MAX_HP = 1000
SPOT, BESIDE = (90.0, 50.0), (91.0, 50.0)
GONE = (120.0, 50.0)  # 30 tiles east, away from the town: past the 10-tile decision view and under the perception threshold both ways
TOWN_GOALS = {GoalKind.TOWN_RETURN, GoalKind.COMBAT_RETREAT}
FOE_OF = {"human": "goblin", "wolf": "human"}


@lru_cache(maxsize=1)
def _compiled() -> AuthoritativeState:
    return compile_world("frontier_living_world", SEED)


def _scene(species: str, hp_percent: int, hunger: float, *, foe: bool, foe_at=BESIDE):
    """The stage and the two ids: the subject, and the foe (None) that is acting on it."""
    state = _compiled()
    body_id = pick_body(state, species=species)
    foe_id = pick_body(state, species=FOE_OF[species]) if foe else None

    def arrange(world: AuthoritativeState) -> AuthoritativeState:
        body = world.entities[body_id]
        slots = max(body.inventory.max_slots, 1)
        body = replace(body, inventory=replace(body.inventory, max_slots=slots, items=[ItemStack(item_id="wood", quantity=1) for _ in range(slots)]),
                       combat=replace(body.combat, hp=MAX_HP * hp_percent // 100, max_hp=MAX_HP))
        entities = {body_id: body}
        if foe_id is not None:
            enemy = world.entities[foe_id]
            entities[foe_id] = replace(enemy, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": body_id}))
            entities[body_id] = replace(body, combat=replace(body.combat, last_attacker_id=foe_id, last_hit_attackers=(foe_id,), last_hit_tick=world.tick))
        return replace(world, entities=entities)

    steps = [arrange, at(body_id, SPOT), with_needs(body_id, hunger=hunger, sleep_debt=0.0), at_time(DAY_WORLD_TIME)]
    if foe_id is not None:
        steps.append(at(foe_id, foe_at))
    return stage(*steps), body_id, foe_id


def _without_town(world: AuthoritativeState) -> AuthoritativeState:
    return replace(world, town_center=None, town_tiles=set())


def _trace(body_id: int, foe_id):
    def read(state: AuthoritativeState):
        body = state.entities[body_id]
        project = body.strategic.projects.get(body.strategic.current_project_id or "")
        objective = next((o for o in project.objectives if o.id == project.active_objective_id), None) if project else None
        foe = state.entities.get(foe_id) if foe_id is not None else None
        row = {
            "tick": state.tick, "tile": body.navigation.position, "goal": project.kind if project else None,
            "goal_target": objective.target_position if objective else None, "walk_target": body.navigation.target,
            "action": (body.task.payload or {}).get("action"), "alive": body.combat.alive,
            "foe_beside": bool(foe and foe.combat.alive and LegalityServiceV2.get_manhattan_dist(body.navigation.position, foe.navigation.position) <= 1),
            "foe_hp": foe.combat.hp if foe else None,
            "foe_gap": LegalityServiceV2.get_manhattan_dist(body.navigation.position, foe.navigation.position) if foe else None,
            "goal_adopted": [p.kind for p in body.strategic.projects.values()],
        }
        print(row)
        return row
    return read


def _adopted(rows) -> set:
    return {kind for row in rows for kind in row["goal_adopted"]}


def _assert_no_sentinel(rows, state: AuthoritativeState) -> None:
    for row in rows:
        assert row["goal_target"] != (0.0, 0.0) and row["walk_target"] != (0.0, 0.0), row
        if row["goal_target"] is not None:
            assert SpatialQueryService.get_region_at(state, row["goal_target"]) is not None, f"a goal target outside every region: {row}"


def _run_pair(species: str, hp_percent: int, hunger: float, *, foe: bool, foe_at=BESIDE):
    arrange, body_id, foe_id = _scene(species, hp_percent, hunger, foe=foe, foe_at=foe_at)

    def check_setup(state: AuthoritativeState, arm: str) -> bool:
        assert (state.town_center is None) == (arm == "treatment")
        assert state.entities[body_id].navigation.position == SPOT and len(state.entities[body_id].inventory.items) > 0
        return True

    return run_with_control(lambda: arrange(_compiled()), ticks=TICKS, seed=SEED, observe=lambda state: None, trace=_trace(body_id, foe_id),
                            stage_treatment=_without_town, check_setup=check_setup)


SCENES = {"hurt_beside_a_foe": (20, 0.0, True), "hurt_and_hungry": (30, 61.0, False)}  # as hungry as it can be and still go home first; the pull counts the walk to the food at the hurt body's own pace
GONE_SCENE = {"hurt_by_a_foe_now_gone": (20, 0.0, True)}
WITH_TOWN = {**GONE_SCENE, "hurt_and_hungry": SCENES["hurt_and_hungry"]}  # a foe beside the body does not decide where it walks
ALL_SCENES = {**SCENES, **GONE_SCENE}


def _from_the_town(town, tile) -> float:
    return abs(tile[0] - town[0]) + abs(tile[1] - town[1])


@pytest.mark.parametrize("scene", sorted(ALL_SCENES))
@pytest.mark.parametrize("species", ["human", "wolf"])
def test_without_a_town_nobody_takes_a_town_goal_or_walks_to_where_the_town_was(species, scene):
    hp_percent, hunger, foe = ALL_SCENES[scene]
    result = _run_pair(species, hp_percent, hunger, foe=foe, foe_at=GONE if scene in GONE_SCENE else BESIDE)
    town_tiles = result.control.initial_state.town_tiles
    rows = result.treatment.trace

    assert not (_adopted(rows) & TOWN_GOALS)
    _assert_no_sentinel(rows, result.treatment.final_state)
    for before, row in zip([None, *rows], rows):  # a goal taken up this tick moves the walk target in the next one
        walk = row["walk_target"]
        for_a_goal = any(r is not None and r["goal"] is not None and r["goal"] not in TOWN_GOALS and walk == r["goal_target"] for r in (row, before))
        assert walk is None or (int(walk[0]), int(walk[1])) not in town_tiles or for_a_goal, f"a walk to the missing town: {row}"
    if not foe:
        assert GoalKind.HUNGER in _adopted(rows), "with no town goal a hungry body goes on to look for food"


@pytest.mark.parametrize("scene", sorted(WITH_TOWN))
def test_with_a_town_the_human_ends_nearer_to_it(scene):
    hp_percent, hunger, foe = WITH_TOWN[scene]
    result = _run_pair("human", hp_percent, hunger, foe=foe, foe_at=GONE if scene in GONE_SCENE else BESIDE)
    town = result.control.initial_state.town_center
    if foe:
        assert all(row["foe_gap"] > ENTITY_TARGET_PERCEPTION_RADIUS for row in result.control.trace), "the foe came back into contact"

    end = result.control.trace[-1]["tile"]
    assert _from_the_town(town, end) < _from_the_town(town, SPOT), f"the control must head for town, or the treatment proves nothing: {result.control.trace[-1]}"
    assert _adopted(result.control.trace) & TOWN_GOALS, "the control must adopt a town goal: a wander that drifts west is not heading for town"


@pytest.mark.parametrize("hp_percent", [30, 45])
@pytest.mark.parametrize("species", ["human", "wolf"])
def test_a_calm_hurt_body_does_not_rest_beside_an_acting_foe_it_fights_or_moves(species, hp_percent):
    arrange, body_id, foe_id = _scene(species, hp_percent, 0.0, foe=True)

    run = run_scenario(_without_town(arrange(_compiled())), ticks=TICKS, seed=SEED, observe=lambda state: None, trace=_trace(body_id, foe_id))

    beside = [row for row in run.trace if row["alive"] and row["foe_beside"]]
    assert beside, "the foe must be beside the body, or nothing is shown"
    assert not [row for row in beside if row["goal"] == GoalKind.RECOVER]
    foe_hp = run.initial_state.entities[foe_id].combat.hp
    assert any(row["action"] == "ATTACK" or row["tile"] != SPOT or row["foe_hp"] < foe_hp for row in run.trace), "the body stood idle beside its attacker"

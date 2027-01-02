"""A hunt ends when its quarry is no longer prey for the hunter: here strong company has joined it. A fight already running holds the hunt."""
from dataclasses import replace
from typing import List, Tuple

from src.ai.goals.opening_steps import hunt_end
from src.ai.goals.present_threat import engagement_end_is_asked, fight_running
from src.core.state import AuthoritativeState, EntityState, RegionState
from src.core.strategic import GoalKind, ProjectEnd, ProjectStatus, same_kind
from src.engine.huntable_prey import huntable_prey, no_longer_prey
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import run_scenario

HUNTER, PREY = 1, 2
AT = (40.0, 40.0)
FAR_TOWN = (200.0, 40.0)


def _body(body_id: int, pos: Tuple[float, float], kind: str, faction: str, archetype: str, hp: int, atk: int) -> EntityState:
    return make_entity(body_id, kind=kind, pos=pos, hp=hp, max_hp=hp, atk=atk, def_stat=5, readiness=100, attack_range=1,
                       properties={"faction_id": faction, "archetype_id": archetype})


def _goblin(body_id: int, pos: Tuple[float, float]) -> EntityState:
    return _body(body_id, pos, "goblin", "goblin_clan", "goblin", 60, 12)


def _world() -> AuthoritativeState:
    wolf = _body(HUNTER, AT, "wolf", "wild_beast_pack", "hungry_wolf", 300, 30)
    wolf = replace(wolf, biological=replace(wolf.biological, hunger=65.0))
    state = make_state(entities=[wolf, _goblin(PREY, (52.0, 40.0))], tick=1, seed=42, world_time=DAY_WORLD_TIME, town_center=FAR_TOWN)
    wild = RegionState(id="wild", name="wild", bounds=(0, 0, 100, 80), kind="WILDERNESS")
    return replace(state, regions={wild.id: wild})


def _hunted(state: AuthoritativeState) -> int | None:
    """The quarry of the hunter's current hunt, None when it hunts nothing."""
    hunter = state.entities[HUNTER]
    project = hunter.strategic.projects.get(hunter.strategic.current_project_id or "")
    if project is None or not same_kind(project, GoalKind.HUNGER):
        return None
    return next((o.target_entity_id for o in project.objectives if o.id == project.active_objective_id), None)


def _row(state: AuthoritativeState) -> Tuple[int | None, Tuple[float, float]]:
    return _hunted(state), state.entities[HUNTER].navigation.position


def _ends(state: AuthoritativeState) -> List[ProjectEnd]:
    return [p.ended_by for p in state.entities[HUNTER].strategic.projects.values() if p.status == ProjectStatus.ABANDONED]


def _hunting() -> AuthoritativeState:
    started = run_scenario(_world(), ticks=100, observe=_row, trace=_row, until=lambda s: _hunted(s) == PREY)
    assert started.first_tick is not None, started.trace
    return started.final_state


def _with_company(state: AuthoritativeState) -> AuthoritativeState:
    x, y = state.entities[PREY].navigation.position
    company = {i: _goblin(i, (x + dx, y + dy)) for i, dx, dy in ((3, 1.0, 0.0), (4, 0.0, 1.0), (5, 0.0, -1.0))}
    return replace(state, entities={**state.entities, **company})


def test_prey_that_gains_strong_company_is_let_go_and_the_hunter_does_not_stand() -> None:
    joined = _with_company(_hunting())
    assert PREY not in [o.id for o in huntable_prey(joined.entities[HUNTER], joined)], "setup: with company it is no longer prey"

    run = run_scenario(joined, ticks=200, observe=_row, trace=_row)

    assert ProjectEnd.QUARRY_NOT_PREY in _ends(run.final_state), (_ends(run.final_state), run.trace[:40])
    assert sum(1 for quarry, _ in run.trace[20:] if quarry == PREY) == 0, run.trace
    assert len({at for _, at in run.trace}) > 20, "it stands where it let go"


def test_control_alone_the_prey_is_hunted_down() -> None:
    run = run_scenario(_hunting(), ticks=300, observe=_row, trace=_row, until=lambda s: not s.entities[PREY].combat.alive)

    assert run.first_tick is not None, run.trace
    assert ProjectEnd.QUARRY_NOT_PREY not in _ends(run.final_state)


def test_a_hunter_in_a_running_fight_does_not_let_go() -> None:
    def _hurt_and_asked(s: AuthoritativeState) -> bool:
        prey = s.entities[PREY].combat
        return prey.alive and prey.hp < prey.max_hp and engagement_end_is_asked(s.entities[HUNTER], s.tick)

    closed = run_scenario(_hunting(), ticks=300, observe=_row, trace=_row, until=_hurt_and_asked)
    assert closed.first_tick is not None, closed.trace
    joined = _with_company(closed.final_state)
    # The hurt prey counts for less, so company alone no longer turns it; a hunter worn down as well no longer ranks above it.
    worn = joined.entities[HUNTER]
    joined = replace(joined, entities={**joined.entities, HUNTER: replace(worn, combat=replace(worn.combat, hp=60))})
    hunter, prey = joined.entities[HUNTER], joined.entities[PREY]

    assert no_longer_prey(hunter, prey, joined), "setup: with company it is no longer prey, on a tick the hunt's end is asked"
    assert fight_running(hunter, joined, prey), "setup: the fight is running"
    assert hunt_end(hunter, joined, prey) is None
    run = run_scenario(joined, ticks=6, observe=_row, trace=_row)
    assert ProjectEnd.QUARRY_NOT_PREY not in _ends(run.final_state), run.trace

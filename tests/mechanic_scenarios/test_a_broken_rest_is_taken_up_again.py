"""SURV-07 through the real kernel: a body that went to bed stays with its rest until it is rested, and one that got up still tired goes to bed again."""
from dataclasses import replace
from typing import Optional, Tuple

import pytest

from src.core.cognition import KnownPlace, PlaceSign
from src.core.state import AuthoritativeState, BuildingState, ResourceNodeState
from src.core.strategic import BlockerState, GoalKind, ProjectStatus
from src.engine.interruption import sleeping_ids
from src.engine.known_places import with_known_places
from src.engine.sleep_debt import SLEEP_DEBT
from tests.helpers.scenario import run_scenario
from tests.unit.engine.lodging_kernel import INN_AT, INN_ID, REACH, hero, kernel

KINDS = ["human", "goblin"]  # two kinds that keep coin, so a bed serves them
ELSEWHERE = (20.0, 10.0)

Row = Tuple[Optional[int], Tuple[float, float], float, Optional[str], Optional[str]]


def _lodged(species: str, *, bed: str, debt: float, gold: int = 30) -> AuthoritativeState:
    """The body asleep in a bed of an inn or a home, its rest project current."""
    body = hero(1, REACH[0], debt=max(debt, 40.0), gold=30)
    identity = replace(body.identity, properties={**body.identity.properties, "species_id": species})
    body = replace(body, kind=species, identity=identity)
    k = kernel([body], beds=1, extra_buildings={INN_ID: BuildingState(id=INN_ID, kind=bed, position=INN_AT, functional=True, beds=1)})
    try:
        for _ in range(5):
            if k.state.entities[1].navigation.lodged_in == INN_ID:
                break
            k.tick_once()
        state = k.state
    finally:
        k.shutdown()
    body = state.entities[1]
    assert body.navigation.lodged_in == INN_ID
    body = replace(body, biological=replace(body.biological, sleep_debt=debt, hunger=0.0), inventory=replace(body.inventory, gold=gold))
    return replace(state, entities={1: body})


def _with_errand_elsewhere(state: AuthoritativeState) -> AuthoritativeState:
    """An access blocker naming a far tile: its goal bids 80, over any sleep score."""
    body = state.entities[1]
    blocker = BlockerState(id="b1", kind="access", subject=str(ELSEWHERE))
    body = replace(body, strategic=replace(body.strategic, blockers={blocker.id: blocker}))
    return replace(state, entities={1: body})


def _row(state: AuthoritativeState) -> Row:
    body = state.entities[1]
    current = body.strategic.projects.get(body.strategic.current_project_id or "")
    return (body.navigation.lodged_in, body.navigation.position, body.biological.sleep_debt,
            None if current is None else str(getattr(current.kind, "value", current.kind)),
            body.task.payload.get("action"))


@pytest.mark.parametrize("debt", [50.0, 10.0])
@pytest.mark.parametrize("bed", ["inn", "home"])
@pytest.mark.parametrize("species", KINDS)
def test_a_sleeper_keeps_its_rest_and_its_bed_until_it_is_rested(species: str, bed: str, debt: float) -> None:
    """A blocker goal outbids the sleep score and changes nothing while the body sleeps."""
    staged = _with_errand_elsewhere(_lodged(species, bed=bed, debt=debt))
    trace = run_scenario(staged, ticks=int(debt * 12), observe=_row, trace=_row,
                         until=lambda s: s.entities[1].biological.sleep_debt < SLEEP_DEBT.wake_line).trace

    assert trace[-1][2] < SLEEP_DEBT.wake_line, f"it never slept itself rested: {trace[-1]}"
    strayed = next((row for row in trace[:-1] if row[0] != INN_ID or row[3] != GoalKind.FATIGUE.value or row[4] != "REST"), None)
    assert strayed is None, f"asleep, it took up something else or left: {strayed}"


@pytest.mark.parametrize("species", KINDS)
def test_a_hit_or_a_strong_hunger_gives_the_sleeper_its_choice_back(species: str) -> None:
    """On the tick a stimulus wakes it and the next, the body is no longer one that chooses nothing."""
    staged = replace(_lodged(species, bed="inn", debt=50.0), tick=99)  # body 1 checks its hunger on the ticks that end in 9
    body = staged.entities[1]
    hit = replace(body, combat=replace(body.combat, last_hit_tick=98))
    starved = replace(body, biological=replace(body.biological, hunger=90.0))

    assert sleeping_ids(staged) == {1}
    for woken in (hit, starved):
        state = replace(staged, entities={1: woken})
        assert sleeping_ids(state) == frozenset()
        assert sleeping_ids(replace(state, tick=100)) == frozenset()
        assert sleeping_ids(replace(state, tick=101)) == {1}


BUSH = ResourceNodeState(id=1, kind="berry_thicket", position=(9.0, 16.0), yields_item="wild_berries", remaining_charges=5, max_charges=5, required_ticks=2)


def _lodged_and_hungry(species: str, bed: str, debt: float) -> AuthoritativeState:
    """The lodger asleep with a pressing hunger, coin for another bed and a berry bush it knows six tiles away."""
    state = _lodged(species, bed=bed, debt=debt)
    body = state.entities[1]
    body = replace(body, biological=replace(body.biological, hunger=70.0))
    body = with_known_places(body, [KnownPlace("node:1", BUSH.kind, BUSH.position, 1, PlaceSign(food_visible=True))], 8)
    return replace(state, entities={1: body}, resource_nodes={BUSH.id: BUSH})


def _meal_row(state: AuthoritativeState) -> Tuple[Optional[int], float, Optional[str], Tuple[ProjectStatus, ...]]:
    body = state.entities[1]
    rests = tuple(p.status for p in body.strategic.projects.values() if p.kind == GoalKind.FATIGUE)
    return body.navigation.lodged_in, body.biological.hunger, body.task.payload.get("action"), rests


def _up_and_fed(trace: Tuple[Tuple[Optional[int], float, Optional[str], Tuple[ProjectStatus, ...]], ...]) -> Tuple[int, int]:
    """The ticks (trace indexes) on which the body left its bed and had eaten."""
    up = next((i for i, row in enumerate(trace) if row[0] is None), None)
    assert up is not None, f"it never got up: {trace[-1]}"
    fed = next((i for i in range(1, len(trace)) if trace[i - 1][1] - trace[i][1] > 5.0), None)
    assert fed is not None, f"it never ate: {trace[-1]}"
    return up, fed


@pytest.mark.parametrize("bed", ["inn", "home"])
@pytest.mark.parametrize("species", KINDS)
def test_a_lodger_that_got_up_to_eat_goes_back_to_bed_and_completes_one_rest(species: str, bed: str) -> None:
    """Debt 40: up, a meal, asleep in the same bed again, and one completed rest at the end."""
    trace = run_scenario(_lodged_and_hungry(species, bed, 40.0), ticks=600, observe=_meal_row, trace=_meal_row).trace

    up, fed = _up_and_fed(trace)
    back = next((row for row in trace[max(up, fed):] if row[0] == INN_ID and row[2] == "REST"), None)
    assert back is not None, f"it did not go back to bed: {trace[-1]}"
    assert trace[-1][3] == (ProjectStatus.COMPLETED,), trace[-1]


@pytest.mark.parametrize("bed", ["inn", "home"])
@pytest.mark.parametrize("species", KINDS)
def test_a_lodger_that_slept_enough_before_its_meal_does_not_go_back(species: str, bed: str) -> None:
    """Debt 15, under the start line: the meal, no return, and the rest is over at the next decision."""
    trace = run_scenario(_lodged_and_hungry(species, bed, 15.0), ticks=90, observe=_meal_row, trace=_meal_row).trace  # 90 ticks: still under 20, so no new rest

    up, fed = _up_and_fed(trace)
    assert not any(row[0] == INN_ID and row[2] == "REST" for row in trace[max(up, fed) + 1:]), "it went back to bed"
    assert trace[min(up + 30, len(trace) - 1)][3] == (ProjectStatus.COMPLETED,), trace[min(up + 30, len(trace) - 1)]
    assert trace[-1][3] == (ProjectStatus.COMPLETED,), trace[-1]


@pytest.mark.parametrize("species", KINDS)
def test_no_fatigue_record_stays_suspended_after_the_sleep(species: str) -> None:
    """The rest it went to bed for ends as completed, with the errand still waiting."""
    staged = _with_errand_elsewhere(_lodged(species, bed="inn", debt=10.0))
    final = run_scenario(staged, ticks=120, observe=lambda s: s.entities[1].strategic.projects["p1"].status).observed

    assert final == ProjectStatus.COMPLETED

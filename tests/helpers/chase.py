"""Staging and reading for the running scenes: two bodies of real kinds on open ground, what each does with its legs and its breath, and a control in which nobody can run.

A tick's tile is a run tile when the body moved and its stamina fell by more than a walked tile can take (a walked tile costs less than a tick gives back twice over)."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace
from typing import Dict, Iterator, NamedTuple, Optional, Tuple
from unittest import mock

from src.cognition.common_knowledge import default_self_model
from src.content.body_states import is_out_of_breath
from src.content_semantics.faction import get_faction_semantics_service
from src.core.builder import V2EntityBuilder
from src.core.state import (
    AuthoritativeState,
    EntityState,
    PersonalityComponent,
    RegionState,
)
from src.engine import walking_clock
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.scenario import ScenarioRun

RUN_DROP = 3.0  # stamina points: a run tile takes more than this in one tick, a walked tile less


class Legs(NamedTuple):
    position: Tuple[float, float]
    stamina: float
    out_of_breath: bool
    hp: int


class Trace(NamedTuple):
    walked: int
    run: int
    ran_out_of_breath: int  # run tiles taken on a tick that began out of breath
    start_stamina: float
    lowest_stamina: float
    out_at: Optional[int]  # index of the first tick after which the body was out of breath
    first_hurt_at: Optional[int]


def body(entity_id: int, kind: str, faction_id: str, position: Tuple[float, float], *, hp: int, max_hp: int, atk: int) -> EntityState:
    bucket = get_faction_semantics_service().get_legacy_faction_bucket(faction_id)
    built = (V2EntityBuilder(entity_id).kind(kind).location(*position)
             .identity(faction=bucket, properties={"species_id": kind, "faction_id": faction_id}, personality=PersonalityComponent(bravery=0.5))
             .lifecycle(active=True).inventory(gold=0)
             .combat(hp=hp, max_hp=max_hp, atk=atk, def_stat=0, attack_range=1, alive=True, readiness=100.0).replace_self_model(default_self_model()).build())
    return replace(built, stamina=replace(built.stamina, current=built.stamina.max_stamina))


def open_ground(seed: int, *bodies: EntityState) -> AuthoritativeState:
    field = RegionState(id="field", name="Field", bounds=(0, 0, 400, 400), hazard_level=0.0)
    return AuthoritativeState(tick=1, seed=seed, entities={b.id: b for b in bodies}, world_time=DAY_WORLD_TIME, regions={"field": field})


def legs_of(state: AuthoritativeState) -> Dict[int, Legs]:
    return {eid: Legs((e.navigation.position[0], e.navigation.position[1]), e.stamina.current, is_out_of_breath(e), e.combat.hp)
            for eid, e in state.entities.items()}


def apart(row: Dict[int, Legs], a: int, b: int) -> float:
    return abs(row[a].position[0] - row[b].position[0]) + abs(row[a].position[1] - row[b].position[1])


def read_trace(played: ScenarioRun, eid: int) -> Trace:
    """What one body did with its legs and its breath over a run whose trace is `legs_of`."""
    assert played.initial_state is not None
    before = legs_of(played.initial_state)[eid]
    first = before
    walked = run = ran_out = 0
    lowest, out_at, hurt_at = before.stamina, None, None
    for index, row in enumerate(played.trace):
        now = row[eid]
        tiles = int(abs(now.position[0] - before.position[0]) + abs(now.position[1] - before.position[1]))
        if tiles and before.stamina - now.stamina > RUN_DROP:
            run += tiles
            ran_out += tiles if before.out_of_breath else 0
        else:
            walked += tiles
        lowest = min(lowest, now.stamina)
        out_at = index if out_at is None and now.out_of_breath else out_at
        hurt_at = index if hurt_at is None and now.hp < first.hp else hurt_at
        before = now
    return Trace(walked, run, ran_out, first.stamina, lowest, out_at, hurt_at)


@contextmanager
def nobody_runs() -> Iterator[None]:
    """The control: no body may run, everything else as it is."""
    with mock.patch.object(walking_clock, "may_run", lambda entity: False):
        yield

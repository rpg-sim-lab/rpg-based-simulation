"""The day chronicle through the REAL kernel, read through its routes (TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES).

Each test stages a starting world (reused from an existing real-kernel scenario test, named at its builder), swaps a pinned real ``Kernel`` into a
``V2EngineManager`` the way ``_build`` wires one (the manager's event listeners, ``chronicle.clear``, ``_death_tally.seed``), ticks it with
``tick_once`` + ``_after_tick_records`` as ``_run_loop`` does, and reads the rows from GET /api/v1/world-chronicle/days[/{day}] and /api/v1/stats.
No event and no row is injected. Assertions are on the route JSON only.

``tests/helpers/scenario.run_scenario`` is not used: it builds its Kernel internally and offers no hook to attach event listeners to that kernel
or to run a per-tick callback with the kernel and the pre-tick entity ids, which the manager's listener and ``_after_tick_records`` need.
"""
from __future__ import annotations

import os
import shutil
from dataclasses import replace
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.api.engine_manager import V2EngineManager
from src.api.routes import stats as stats_routes
from src.api.routes import world_chronicle as chronicle_routes
from src.config.profiles import PROD_DEFAULT, PROD_SMALL
from src.core.state import ItemStack, TaskComponent
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.observability.live.chronicle_store import SETTLE_TICKS
from src.platform.rng import DeterministicRNG
from src.world.environment import hazard_full_health_ticks
from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.repository import WorldRepository
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.mechanic_scenarios.test_combat_death_trace_encounterability import (
    _compile_world,
    _force_lethal_attack,
)
from tests.mechanic_scenarios.test_hazard_same_tick_death_attribution import (
    DRAIN,
    _state,
)
from tests.unit.engine.test_replay_chunks_are_reproducible import (
    WORLD,
    _stage_a_birth_at_the_first_tick,
)
from tests.unit.world.test_sell_is_a_chosen_act import _world

pytestmark = pytest.mark.usefixtures("blows_land_at_once")  # the staged kills are read in the first ticks

SEED = 42
RUNS = Path("data") / "runs"
GOBLIN_ID, ORC_ID = 1, 2  # the kill world's bodies (test_combat_death_trace_encounterability.GOBLIN_ID / ORC_ID)


# --- staged worlds (each reused from a real-kernel scenario test) ---

def _kill_world():
    """Goblin 1 is set to attack orc 2 at hp 1 and kills it on the first tick: ``_force_lethal_attack(_compile_world())`` from
    tests/mechanic_scenarios/test_same_tick_kill_survives_victim_action.py (builders in test_combat_death_trace_encounterability.py)."""
    return _force_lethal_attack(_compile_world())


def _two_kinds_world():
    """The kill world with the goblin also at hp DRAIN and its arena region given the hazard world's ARCANE_CORRUPTION kind (its authored
    NATURAL_TERRAIN at the same level 1.0 drained nothing here), so in the first tick the goblin kills the orc (combat) and then dies of the drain
    (hazard). Two kinds, goblin and orc, two causes. DRAIN and the hazard kind from tests/mechanic_scenarios/test_hazard_same_tick_death_attribution.py.
    The drain is a share of max_hp per tick over the configured full-health ticks, so the level is set from that setting to drain twice DRAIN."""
    state = _kill_world()
    goblin = state.entities[GOBLIN_ID]
    assert goblin.kind != state.entities[ORC_ID].kind  # the rule needs two different kinds
    arena = state.regions["judgement_arena"]
    level = 2 * DRAIN * hazard_full_health_ticks() / goblin.combat.max_hp
    return replace(state, regions={**state.regions, "judgement_arena": replace(arena, hazard_level=level, hazard_kind="ARCANE_CORRUPTION")},
                   entities={**state.entities, GOBLIN_ID: replace(goblin, combat=replace(goblin.combat, hp=DRAIN))})


def _hazard_world():
    """One goblin at hp 10 in a region whose drain is 10: ``_state(hp=DRAIN)`` from tests/mechanic_scenarios/test_hazard_same_tick_death_attribution.py."""
    return _state(hp=DRAIN)


def _birth_world():
    """frontier_living_world with a human litter of two due at the first tick: ``_stage_a_birth_at_the_first_tick`` from
    tests/unit/engine/test_replay_chunks_are_reproducible.py (it stages on a kernel, so it is applied in ``prepare``)."""
    spec, context = WorldRepository(os.path.join("data", "worlds")).load_world_with_context(WORLD)
    state, _report = WorldCompiler.compile(spec, SEED, context=context)
    return state


def _stage_birth(kernel) -> None:
    _stage_a_birth_at_the_first_tick(kernel)


def _shop_world():
    """A human with 4 wood beside a funded shop: ``_world`` from tests/unit/world/test_sell_is_a_chosen_act.py, with the SELL act that its
    ``test_the_sell_action_at_a_shop_attaches_the_sale_when_it_executes`` dispatches set as the body's task and full readiness (so the kernel lets it act)."""
    state, ent, _shop = _world([ItemStack("wood", 4)])
    ent = replace(ent, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "SELL", "target_id": 10}),
                  combat=replace(ent.combat, readiness=100.0))
    object.__setattr__(state, "entities", {ent.id: ent})
    return state


# --- harness ---

def _pinned_kernel(state, run_id: str) -> Kernel:
    """The pinned kernel of tools/test_architecture/rpg_gate_run.build_kernel, on a staged state, replay off."""
    return Kernel(PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state, DeterministicRNG(SEED),
                  governor=PinnedNormalGovernor(), executor=LocalSequentialExecutor(),
                  flags={"audit_mode": True, "no_frame_pacing": True, "no_replay": True}, run_id=run_id)


def _client(monkeypatch, manager) -> TestClient:
    app = FastAPI()
    app.include_router(chronicle_routes.router, prefix="/api/v1")
    app.include_router(stats_routes.router, prefix="/api/v1")
    monkeypatch.setattr(chronicle_routes, "get_engine_manager", lambda: manager)
    monkeypatch.setattr(stats_routes, "get_engine_manager", lambda: manager)
    return TestClient(app, raise_server_exceptions=True)


def _run(monkeypatch, tag: str, staged, ticks: int, prepare: Optional[Callable[[Any], None]] = None, listen: bool = True) -> Dict[str, Any]:
    """Tick the staged world ``ticks`` times through a manager-wired real kernel; return the route reads and the final canonical hash."""
    run_id = f"chronicle_route_{tag}_{os.getpid()}"
    shutil.rmtree(RUNS / run_id, ignore_errors=True)
    manager = V2EngineManager(PROD_DEFAULT, seed=SEED)
    built = manager._kernel
    built.shutdown()
    shutil.rmtree(RUNS / built.run_id, ignore_errors=True)
    try:
        kernel = _pinned_kernel(staged, run_id)
        if prepare is not None:
            prepare(kernel)
        manager._kernel = kernel
        if listen:
            kernel._event_listeners = manager._event_listeners
        manager.chronicle.clear(kernel.state.tick)
        manager._death_tally.seed(kernel.state)
        for _ in range(ticks):
            before = set(kernel.state.entities)
            kernel.tick_once()
            manager._after_tick_records(before, kernel.state)
        client = _client(monkeypatch, manager)
        days = client.get("/api/v1/world-chronicle/days")
        assert days.status_code == 200, days.text
        rows: List[Dict[str, Any]] = []
        for header in days.json()["days"]:
            page = client.get(f"/api/v1/world-chronicle/days/{header['day']}", params={"limit": 500})
            assert page.status_code == 200, page.text
            rows += page.json()["rows"]
        stats = client.get("/api/v1/stats")
        assert stats.status_code == 200, stats.text
        return {"days": days.json(), "rows": rows, "stats": stats.json(), "hash": CanonicalStateHasher.get_hash(kernel.state)}
    finally:
        manager.stop()
        shutil.rmtree(RUNS / run_id, ignore_errors=True)


def _of(rows, kind):
    return [r for r in rows if r["kind"] == kind]


# --- tests ---

def test_a_kill_gives_one_death_row_naming_the_killer_with_a_cause(monkeypatch):
    out = _run(monkeypatch, "kill", _kill_world(), ticks=2)
    deaths = _of(out["rows"], "death")
    assert len(deaths) == 1, out["rows"]
    (row,) = deaths
    assert row["body_id"] == ORC_ID and row["other_body_id"] == GOBLIN_ID
    assert row["cause"] == "COMBAT"


def test_two_kinds_each_dying_get_one_death_row_with_a_cause_and_count_once(monkeypatch):
    """Owner rule #1093 8030177117: a rule over every kind is checked on two different kinds, goblin (hazard) and orc (killed by the goblin)."""
    out = _run(monkeypatch, "two_kinds", _two_kinds_world(), ticks=1 + SETTLE_TICKS)  # ends past the settle window
    deaths = _of(out["rows"], "death")
    by_body = {r["body_id"]: r for r in deaths}
    assert len(deaths) == len(by_body) == 2, deaths  # one row per body
    assert by_body[ORC_ID]["cause"] == "COMBAT" and by_body[ORC_ID]["other_body_id"] == GOBLIN_ID
    assert by_body[GOBLIN_ID]["cause"] == "HAZARD" and by_body[GOBLIN_ID]["hazard_kind"] == "ARCANE_CORRUPTION"
    assert out["stats"]["total_deaths"] == 2


def test_a_hazard_death_carries_its_cause_after_the_settle_window(monkeypatch):
    out = _run(monkeypatch, "hazard", _hazard_world(), ticks=1 + SETTLE_TICKS)
    (row,) = _of(out["rows"], "death")
    assert row["body_id"] == 1
    assert row["cause"] == "HAZARD"
    assert row["hazard_kind"] == "ARCANE_CORRUPTION" and row["other_body_id"] is None


def test_a_birth_gives_birth_rows_with_parents_and_source(monkeypatch):
    out = _run(monkeypatch, "birth", _birth_world(), ticks=1, prepare=_stage_birth)
    births = _of(out["rows"], "birth")
    assert len(births) == 2, out["rows"]  # the staged litter of two
    for row in births:
        assert row["source"] == "BIRTH"
        assert len(row["parent_ids"]) == 2


def test_a_shop_sale_gives_exactly_one_trade_row(monkeypatch):
    out = _run(monkeypatch, "shop", _shop_world(), ticks=2)
    trades = _of(out["rows"], "trade")
    assert len(trades) == 1, out["rows"]  # shop_transaction only; its trade_executed twin is not a second row
    assert trades[0]["body_id"] == 1 and trades[0]["side"] == "sold"


def test_two_runs_of_one_staged_world_give_the_same_row_keys(monkeypatch):
    def keys(tag):
        return [(r["key"], r["kind"], r["body_id"], r["cause"], r["other_body_id"]) for r in _run(monkeypatch, tag, _kill_world(), ticks=3)["rows"]]
    first, second = keys("det_a"), keys("det_b")
    assert first and first == second


def test_stats_total_deaths_counts_a_body_dead_in_place_once(monkeypatch):
    out = _run(monkeypatch, "stats", _kill_world(), ticks=4)  # the corpse stays in the state for three more ticks
    assert out["stats"]["total_deaths"] == len(_of(out["rows"], "death")) == 1


def test_the_chronicle_listener_does_not_change_the_canonical_state_hash(monkeypatch):
    heard = _run(monkeypatch, "hash_on", _kill_world(), ticks=3)
    silent = _run(monkeypatch, "hash_off", _kill_world(), ticks=3, listen=False)
    assert _of(heard["rows"], "death") and not silent["rows"]  # positive control: only the listening run filled the chronicle
    assert heard["hash"] == silent["hash"]

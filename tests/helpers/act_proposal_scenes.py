"""Scenes and readers shared by the ENTITY_ACT proposal strip tests (TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE).

Every scene is a real tick: one `Kernel.tick_once()` on a state with a held ENTITY_ACT task, through BOTH the local executor and the worker route
(`ConcurrentExecutionAdapter` over a thread `WorkerManager`, which runs `worker_logic.default_simulation_worker`). The shapes are those of the executed repro scripts
(wear_quest_twice_repro, wear_quest_kept_twice_repro, wear_quest_services_stage_repro, wear_quest_strip_rows_repro) so a number here is the number those scripts read on main.
"""
from __future__ import annotations

import functools
from dataclasses import replace
from typing import Any, Dict, Iterable, List, Optional, Tuple

from src.config.profiles import PROD_SMALL
from src.content.actions import harvest_action_for
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.models.quests import QuestKind, QuestState, QuestStatus
from src.core.state import AuthoritativeState, EquipSlot, InventoryComponent, StatusEffectState
from src.core.strategic import ProjectKind, ProjectStatus
from src.engine.executor import ConcurrentExecutionAdapter, LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.engine.pipeline import AuthoritativeApplyPipeline as Pipeline
from src.engine.apply import ApplyPath
from src.platform.rng import DeterministicRNG
from tests.helpers.scenario import compile_world

ROUTES = ("local", "worker")
START_DURABILITY = 100.0
WORLD, SEED = "frontier_living_world", 42


def executor_for(route: str):
    """(executor, manager-or-None) for one route: 'local' is LocalSequentialExecutor, 'worker' is the worker-logic route on threads."""
    if route == "local":
        return LocalSequentialExecutor(), None
    from src.engine.worker_manager import WorkerManager
    manager = WorkerManager(max_workers=2, use_processes=False)
    return ConcurrentExecutionAdapter(manager), manager


class Recorder:
    """Pass-through wrappers on the real pipeline that only record: the resolver's input intents and results, the GLOBAL_PROPOSAL rejections, the ActionRouter calls."""

    def __init__(self) -> None:
        self.inputs: List[Dict[str, Any]] = []
        self.results: List[Dict[str, Any]] = []
        self.global_proposals: List[Dict[str, Any]] = []
        self.interaction_resets = 0
        self.stage_a: Dict[int, Any] = {}

    def install(self, monkeypatch) -> "Recorder":
        original_resolve = Pipeline._resolve_resource_transactions
        original_apply = ApplyPath.apply_generation

        def resolve(state, update, cadence=None):
            for eid, eu in update.entity_updates.items():
                for t in (eu.resource_transfers or ()):
                    self.inputs.append({"entity": eid, "transfer_kind": str(t.transfer_kind), "source_kind": str(t.source_kind), "source_id": t.source_id, "transaction_id": t.transaction_id})
            result = original_resolve(state, update, cadence)
            for eid, eu in result.entity_updates.items():
                for r in (eu.intent_results or ()):
                    self.results.append({"entity": eid, "accepted": r.accepted, "reason": str(r.reason), "source_kind": str(r.source_kind), "transaction_id": r.transaction_id})
            return result

        def apply_generation(state, refined, *a, **k):
            for ev in (refined.rejection_events or ()):
                if getattr(ev, "action_kind", None) == "GLOBAL_PROPOSAL":
                    self.global_proposals.append({"actor": ev.actor_id, "reason": str(ev.reason)})
            self.interaction_resets += int((refined.rejections_delta or {}).get("INTERACTION_RESET", 0))
            return original_apply(state, refined, *a, **k)

        monkeypatch.setattr(Pipeline, "_resolve_resource_transactions", staticmethod(resolve))
        monkeypatch.setattr(ApplyPath, "apply_generation", staticmethod(apply_generation))
        return self

    def accepted_for(self, entity_id: int) -> List[Dict[str, Any]]:
        return [r for r in self.results if r["entity"] == entity_id and r["accepted"]]


def tick(state: AuthoritativeState, route: str, ticks: int = 1) -> Kernel:
    """Run `ticks` real ticks of `state` on `route` and return the kernel (shut down); read `kernel._state`."""
    executor, manager = executor_for(route)
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(SEED), flags={"no_frame_pacing": True, "no_replay": True}, executor=executor)
    try:
        for _ in range(ticks):
            kernel.tick_once()
    finally:
        kernel.shutdown()
        if manager is not None:
            manager.shutdown()
    return kernel


# ---- bare combat scenes (the shape of wear_quest_twice_repro) ----

CONTROL_ID = 99
START_STAMINA = 50.0
START_TICK = 5  # regeneration at tick 0 hides a drain; the strip rows run at state tick 5 as ruled


def attacker(eid: int, pos: Tuple[float, float], payload: Dict[str, Any], *, with_skill: bool = False, hp: int = 500, atk: int = 10, stamina: float = START_STAMINA, quest_target: str = "goblin", armed: bool = True) -> Any:
    b = (V2EntityBuilder(eid).kind("hero").location(*pos).identity(faction=Faction.HERO_GUILD)
         .combat(hp=hp, max_hp=500, atk=atk, def_stat=5, readiness=100.0, attack_range=1).lifecycle(active=True).stamina(current=stamina)
         .task(work_kind="ENTITY_ACT", payload=payload))
    if armed:
        b = b.equipment(slots={EquipSlot.MAIN_HAND: "iron_sword"}, durability={EquipSlot.MAIN_HAND: START_DURABILITY})
    if with_skill:
        b = b.identity(learned_skills={"power_strike"})
    quest = QuestState(id="hunt_goblins", kind=ProjectKind.QUEST, status=ProjectStatus.ACTIVE, created_tick=0, quest_kind=QuestKind.HUNT, quest_status=QuestStatus.ACTIVE,
                       goal_value=100.0, current_value=0.0, name="hunt", metadata={"target_kind": quest_target})
    return b.strategic(projects={"hunt_goblins": quest}).build()


def victim(eid: int, pos: Tuple[float, float], hp: int) -> Any:
    return (V2EntityBuilder(eid).kind("goblin").location(*pos).identity(faction=Faction.MONSTER_HORDE)
            .combat(hp=hp, max_hp=max(hp, 1), atk=1, def_stat=0, readiness=100.0, attack_range=1).lifecycle(active=True).build())


def idle_control() -> Any:
    """A hero far from everyone with no task and the same starting stamina: its stamina after the tick is the regeneration alone, so `control - actor` is what the act drained."""
    return V2EntityBuilder(CONTROL_ID).kind("hero").location(60.0, 60.0).identity(faction=Faction.HERO_GUILD).combat(hp=500, max_hp=500, readiness=100.0).lifecycle(active=True).stamina(current=START_STAMINA).build()


def stamina_spent(state: AuthoritativeState, actor_id: int) -> float:
    return state.entities[CONTROL_ID].stamina.current - state.entities[actor_id].stamina.current


def combat_state(entities: Iterable[Any], *, combat_learning: bool = False, tick: int = START_TICK, control: bool = True) -> AuthoritativeState:
    ents = {e.id: e for e in entities}
    if control:
        ents[CONTROL_ID] = idle_control()
    state = AuthoritativeState(tick=tick, seed=SEED, entities=ents)
    # explicit in both branches: the kernel fills manager defaults and ENABLE_COMBAT_ENGAGEMENT defaults ON (feature_flags.py:42), so "not asked for" must still say OFF
    state.feature_flags["ENABLE_COMBAT_ENGAGEMENT"] = "ON" if combat_learning else "OFF"
    return state


def wear_and_quest(state: AuthoritativeState, attacker_id: int) -> Tuple[float, float]:
    """(MAIN_HAND durability, HUNT quest progress) of the attacker."""
    a = state.entities[attacker_id]
    return a.equipment.durability.get(EquipSlot.MAIN_HAND), a.strategic.projects["hunt_goblins"].current_value


def opponent_samples(state: AuthoritativeState, learner_id: int, opponent_id: int) -> int:
    """How many outcomes the learner has stored about the opponent (the length of the opponent model's outcomes)."""
    model = state.entities[learner_id].cognition.memory.combat.opponent_stats.get(f"entity.{opponent_id}")
    return 0 if model is None else len(model.outcomes)


# ---- the compiled world scenes (the shape of the kept-twice, stage and strip-rows repros) ----

@functools.lru_cache(maxsize=1)
def world() -> AuthoritativeState:
    return compile_world(WORLD, SEED)


def human_body(state: AuthoritativeState) -> Any:
    return next(e for e in state.entities.values() if e.kind == "human" and e.navigation.lodged_in is None)


def tuples(e: Any) -> Any:
    """The body with tuple wounds and scars: the read-only view empties `status_effects` when they are lists (state.py, `to_readonly`), so a stunned body must carry tuples."""
    return replace(e, combat=replace(e.combat, wounds=(), scars=()))


def stunned(e: Any) -> Any:
    return replace(e, combat=replace(e.combat, status_effects=(StatusEffectState(kind="stunned", source="test", magnitude=0.0, expires_tick=1000),)))


def staged(state: AuthoritativeState, body_updates: Dict[str, Any], pos: Tuple[float, float]) -> AuthoritativeState:
    e = tuples(human_body(state))
    e = replace(e, navigation=replace(e.navigation, position=pos, target=None, path=[], lodged_in=None), **body_updates)
    return replace(state, entities={e.id: e})


def with_task(e: Any, payload: Dict[str, Any]) -> Any:
    return replace(e, task=replace(e.task, work_kind="ENTITY_ACT", payload=payload))


def building_of(state: AuthoritativeState, kind: str) -> Any:
    return next(b for b in sorted(state.buildings.values(), key=lambda b: b.id) if b.kind == kind and b.functional)


def service_scene(kind: str, action: str, *, dx: float = 0.0, gold: int = 200, bio: Optional[Dict[str, Any]] = None, stun: bool = False, extra: Optional[Dict[str, Any]] = None,
                  items: Optional[list] = None, tick_no: Optional[int] = None) -> Tuple[AuthoritativeState, int, int]:
    """(state, building id, body id): one human on the tile of the first functional building of `kind`, `gold` coin, a held ENTITY_ACT {action}."""
    state = world()
    b = building_of(state, kind)
    e = human_body(state)
    upd: Dict[str, Any] = {"inventory": InventoryComponent(gold=gold, items=list(items or []))}
    if bio:
        upd["biological"] = replace(e.biological, **bio)
    if extra:
        upd.update(extra)
    st = staged(state, upd, (float(b.position[0]) + dx, float(b.position[1])))  # dx 0.0 stands ON the building's tile (the compactor then prunes a claim's own move); 1.0 stands beside it
    only = next(iter(st.entities.values()))
    if stun:
        only = stunned(only)
    only = with_task(only, {"action": action})
    st = replace(st, entities={only.id: only})
    if tick_no is not None:
        st = replace(st, tick=tick_no)
    return st, b.id, only.id


def gatherer(*, is_stunned: bool = False, working: bool = True) -> Tuple[AuthoritativeState, Any, Tuple[float, float]]:
    """A compiled human on resource node 10000: with `working`, a gathering record already running since tick 0; without, a held INTERACT asking for it."""
    node_id = 10000
    state = world()
    node = state.resource_nodes[node_id]
    pos = (float(node.position[0]), float(node.position[1]))
    st = staged(state, {}, pos)
    g = next(iter(st.entities.values()))
    if working:
        record = ActionRecord(action=harvest_action_for(node.kind), target=ActionTarget(TargetSort.NODE, node_id), since_tick=0, until_tick=100)
        g = replace(g, action=record, task=replace(g.task, work_kind="ENTITY_ACT", payload={}))
    else:
        g = with_task(g, {"action": "INTERACT", "target_id": node_id})
    if is_stunned:
        g = stunned(g)
    return replace(st, entities={g.id: g}), g, pos

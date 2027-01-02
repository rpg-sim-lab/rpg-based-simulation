from __future__ import annotations

from contextlib import suppress
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Callable, Mapping, cast

from src.content.blow_settings import full_readiness
from src.content.recover_settings import is_recovered
from src.content.skills import skill_of_record
from src.core.act_table import ASKS_ONLY
from src.core.action_record import ActionRecord, ActionUpdate, SwingEnd
from src.core.busy import landing_due, swinging
from src.core.combat_constants import SINGLE_TARGET_BLOWS
from src.core.enums import ReasonCode
from src.core.lodging_rules import REST_AWAKE, active_recover_project, is_resting_awake, projects_after
from src.core.movement_modes import MovementMode
from src.core.strategic import GoalKind, ProjectStatus
from src.engine.domain.action_router import ACTS_NEEDING_NO_BAR
from src.core.updates import (
    EntityUpdate,
    NavigationUpdate,
    RejectionEvent,
    StrategicUpdate,
    TaskUpdate,
)
from src.core.state import EntityState, _readonly_mapping
from src.engine.blow_time import bar_rate
from src.engine.domain.combat_actions import land_swing
from src.engine.domain_logic import SimulationDomainLogic
from src.engine.graze import ORDER_PURPOSE, PLAIN_BLOW, luck_draw
from src.engine.killed_this_tick import apply_mid_tick
from src.engine.legality import LegalityServiceV2
from src.engine.sleep_debt import SLEEP_ACTIONS, is_rested_enough, must_collapse

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState
    from src.core.updates import StateUpdate

# Failure reasons the action router reports for a dispatched action that did nothing; retrying can never help.
_UNRECOVERABLE_ANY_ACTION_REASONS = frozenset({
    ReasonCode.ACTION_NOT_THE_HELD_INTENT.value,
    ReasonCode.UNSUPPORTED_ACTION.value,
})


# Failure reasons that end a held ATTACK or SKILL: retrying the same swing cannot land. The target is dead or inactive, or it
# is out of reach, and only a fresh decision (the brain pursues when an attack is not legal) can change either.
_ENDS_HELD_ATTACK_REASONS = frozenset({
    ReasonCode.TARGET_INCAPACITATED.value,
    ReasonCode.OUT_OF_RANGE.value,
})

# Failure reasons that end a held INTERACT: the resource node it works on is gone, out of charges or yields what this body
# cannot gather, so no further tick can gather anything; or the act may not start it (out of reach, bag full). Only a fresh
# decision can change that.
_ENDS_HELD_INTERACT_REASONS = frozenset({
    ReasonCode.SOURCE_MISSING.value,
    ReasonCode.SOURCE_DEPLETED.value,
    ReasonCode.CANNOT_GATHER.value,
    ReasonCode.OUT_OF_RANGE.value,
    ReasonCode.INVENTORY_FULL.value,
})

# Failure reasons that end a held REST: no bed was free at its first execution (F3, divergence 2.155); the rest does not run there and the subject re-decides.
_ENDS_HELD_REST_REASONS = frozenset({ReasonCode.NO_BED_FREE.value})

# Failure reasons that end a held EAT (decision 73, divergence 2.218): retrying the same held EAT cannot succeed without a new decision. SOURCE_MISSING: nothing carried and no payable inn meal, or the carcass it
# aimed at is gone. SOURCE_DEPLETED: the carcass is there but yields no meal. INSUFFICIENT_GOLD: a serving inn refused the payment. Before D73 a plain EAT could not fail (the core free meal always succeeded), so a
# held EAT needed no entry; a carcass eater whose carcass vanished was already held (pre-existing). NOT here: PAYEE_MISSING, INVENTORY_FULL and the other resolver reasons (an EAT that produces a transfer is
# already a SUCCESS in this phase, which ends its task; its refusal comes later, as an intent result), and TARGET_LOCKED (an in-tick reservation, transient: the next tick may succeed).
_ENDS_HELD_EAT_REASONS = frozenset({
    ReasonCode.SOURCE_MISSING.value,
    ReasonCode.SOURCE_DEPLETED.value,
    ReasonCode.INSUFFICIENT_GOLD.value,
})

# Every failure the router reports for a BUY ends the task: the shop is not in reach, or `shop_purchase.plan_purchase` refused; only a new decision changes that.
_ENDS_HELD_BUY_REASONS = frozenset({ReasonCode.SOURCE_MISSING.value, ReasonCode.UNKNOWN_ITEM.value, ReasonCode.INSUFFICIENT_GOLD.value, ReasonCode.INVENTORY_FULL.value})

# Every failure the router reports for a LESSON ends the task: the teacher is gone or out of reach, has nothing to teach, the coin is short or today's lesson was taken.
_ENDS_HELD_LESSON_REASONS = frozenset({ReasonCode.SOURCE_MISSING.value, ReasonCode.TARGET_INVALID.value, ReasonCode.INSUFFICIENT_GOLD.value, ReasonCode.IDEMPOTENCY_VIOLATION.value})

_ENDS_HELD_REASONS_BY_ACTION = {**dict.fromkeys(SINGLE_TARGET_BLOWS, _ENDS_HELD_ATTACK_REASONS), "INTERACT": _ENDS_HELD_INTERACT_REASONS, "REST": _ENDS_HELD_REST_REASONS, REST_AWAKE: _ENDS_HELD_REST_REASONS, "EAT": _ENDS_HELD_EAT_REASONS, "EQUIP": frozenset({ReasonCode.SOURCE_MISSING.value}), "BUY": _ENDS_HELD_BUY_REASONS, "LESSON": _ENDS_HELD_LESSON_REASONS}


_SURVIVAL_ACTIONS = ("EAT", "REST", REST_AWAKE, "SLEEP", "SELL", "EQUIP", "BUY", "LESSON", *ASKS_ONLY)


def _survival_action_ends(action: str, is_survival: bool, outcome: str, held: tuple) -> bool:
    """A survival action that succeeded ends its task, except a request for a shift of work or a repair, which the action step takes up (body_actions.py), a sleep (a collapse, a
    rest in place, a rest at a bed), which is held until the debt is below the wake line (sleep_debt.py), and an awake rest (``REST_AWAKE``), which its success never ends.
    ``held`` is (the task payload, the acting entity)."""
    if not (is_survival and outcome == "SUCCESS") or action in (REST_AWAKE, *ASKS_ONLY):
        return False
    return is_rested_enough(held[1].biological.sleep_debt) if action in SLEEP_ACTIONS else True


def _combat_loss_events(state: AuthoritativeState, actor_id: int, action_updates: dict) -> list:
    """A COMBAT_LOSS world event for each defender who survives an attack and takes damage (TCK-20260824-CAUSAL-MEMORY-ROUTE-SCORING: deliberately
    NOT tied to NearDeathHardeningPhase's hp_pct<=10% threshold)."""
    from src.domains.world_emergence.schema import WorldEvent, WorldEventCategory
    events = []
    for defender_id, defender_upd in action_updates.items():
        combat_upd = defender_upd.combat
        if defender_id == actor_id or combat_upd is None or combat_upd.alive_set is False or combat_upd.damage_taken <= 0:
            continue
        defender = state.entities.get(defender_id)
        events.append(WorldEvent(category=WorldEventCategory.COMBAT_LOSS, tick=state.tick,
                                 region_id=defender.navigation.region_id if defender else None, subject=str(defender_id)))
    return events


def _hold_in_place(update: EntityUpdate) -> EntityUpdate:
    """``update`` with the entity's movement set to HOLD and its stored navigation target cleared: it stays where it is until its next decision."""
    hold = NavigationUpdate(target_clear=True, movement_mode_set=MovementMode.HOLD)
    return replace(update, navigation=update.navigation.merge(hold) if update.navigation else hold)


def _hold_ends_with_task(update: EntityUpdate, entity: EntityState) -> EntityUpdate:
    """``update`` with the movement mode reset to the navigation default (WANDER) when a HOLD is in force: a collapse's HOLD ends with its sleep, in the update
    that ends the task. Neither the typed waits nor a kill reset here: a typed wait's task ends in the tick it runs and a killing blow ends its task in the
    kill tick itself (``killing`` is part of the task-end condition below), so both HOLDs have no live task and end at the subject's next walk decision
    (``hold_mode.hold_reset_kwargs``)."""
    nav = update.navigation
    mode = nav.movement_mode_set if nav is not None and nav.movement_mode_set is not None else entity.navigation.movement_mode
    if mode != MovementMode.HOLD:
        return update
    reset = NavigationUpdate(movement_mode_set=MovementMode.WANDER)
    return replace(update, navigation=nav.merge(reset) if nav else reset)


def _collapse_hold_ends(update: EntityUpdate, entity: EntityState, action: str) -> EntityUpdate:
    """``update`` through ``_hold_ends_with_task`` when it ends a SLEEP action's task (the ending branch writes an emptied payload); any other update is returned unchanged."""
    if action in SLEEP_ACTIONS and update.task is not None and update.task.payload_set == {}:
        return _hold_ends_with_task(update, entity)
    return update


def _rested_sleep_ends_fatigue(update: EntityUpdate, entity: EntityState, action: str, outcome: str) -> EntityUpdate:
    """``update`` completing the current fatigue project when this tick ends its sleep because the body is rested; any other update is returned unchanged.

    The strategic pass completes it too, but only when it finds the debt below the wake line, and a held fatigue project rests again from that same line:
    a body whose pass never fell between waking and reaching the line again rested a few ticks, rose and rested again for as long as the project held."""
    if action not in SLEEP_ACTIONS or outcome != "SUCCESS" or not is_rested_enough(entity.biological.sleep_debt):
        return update
    strat = entity.strategic
    project = strat.projects.get(strat.current_project_id) if strat.current_project_id else None
    if project is None or project.kind != GoalKind.FATIGUE or project.status != ProjectStatus.ACTIVE:
        return update
    done = StrategicUpdate(projects_add_or_update=[replace(project, status=ProjectStatus.COMPLETED)], current_project_id_set="", current_objective_id_set="")
    return replace(update, strategic=update.strategic.merge(done) if update.strategic else done)


def _awake_rest_ends(update: EntityUpdate, entity: EntityState, action: str, outcome: str) -> EntityUpdate:
    """``update`` ending an awake rest (``REST_AWAKE``) that ``entity`` already held before this tick: with its recover project completed when the body is recovered, and with nothing
    completed when its current project is no longer a recover project. A rest taken this tick, and any other act, is returned unchanged."""
    if action != REST_AWAKE or outcome != "SUCCESS" or not is_resting_awake(entity.task):
        return update
    staged = update.strategic
    project = active_recover_project(*projects_after(entity.strategic, staged))
    ended = replace(update, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={}))
    if project is None:
        return ended
    if not is_recovered(entity):
        return update
    done = StrategicUpdate(projects_add_or_update=[replace(project, status=ProjectStatus.COMPLETED)], current_project_id_set="", current_objective_id_set="")
    return replace(ended, strategic=staged.merge(done) if staged else done)


def _held_rest_or_sleep_ends(update: EntityUpdate, began: EntityState, working: EntityState, action: str, outcome: str) -> EntityUpdate:
    """``update`` with what this tick ends of a held sleep or rest: a rested sleep completes its fatigue project and ends a collapse's HOLD, and an awake rest ends with its recover project.
    ``began`` is the body as the tick began (a rest taken this tick is not touched); ``working`` is the body with what this tick has staged."""
    slept = _collapse_hold_ends(_rested_sleep_ends_fatigue(update, working, action, outcome), working, action)
    return _awake_rest_ends(slept, began, action, outcome)


def _killing_blow(action: str, outcome: str, actor_id: int, action_updates: dict) -> bool:
    """True when a successful blow at one body by ``actor_id`` killed its target this tick (the target's combat update sets it not alive)."""
    return action in SINGLE_TARGET_BLOWS and outcome == "SUCCESS" and any(
        other_id != actor_id and upd.combat is not None and upd.combat.alive_set is False for other_id, upd in action_updates.items())


def _is_unrecoverable_action_failure(action: str, outcome: str, reason_value: object) -> bool:
    """True when retrying the same held task can never succeed, so the task must end (the caller clears it).

    ``TARGET_INCAPACITATED`` ends an ``ATTACK`` (the target is dead or inactive), and so does ``OUT_OF_RANGE``:
    the held payload is non-empty, so the scheduler never re-runs the brain for it, and re-dispatching the same
    swing every few ticks while the pair stays put never closes the range (a diagonal melee pair held 267 swings in
    one run, TCK-20261006-HELD-ATTACK-TASK-AGAINST-AN-OUT-OF-RANGE-TARGET-IS-NEVER-RE-DECIDED). Clearing it hands the
    entity back to the brain, whose tactical pass pursues whenever an attack is not legal. The router's
    ``ACTION_NOT_THE_HELD_INTENT`` / ``UNSUPPORTED_ACTION`` end the task for ANY action: the router reports
    them when it dispatched an action that did nothing (a swing the held intent does not permit, an unrecognised action).
    Left as a payload-bearing ``ENTITY_ACT`` the scheduler re-dispatches the same do-nothing action every
    tick -- measured holding one entity ~851 ticks until its target died
    (TCK-20261005-SILENT-NO-OP-RETURNS-IN-ACTIONROUTER-HOLD-THE-TASK-AND-ANNOTATE-FALSE-SUCCESS).
    """
    if outcome != "FAILURE":
        return False
    if reason_value in _UNRECOVERABLE_ANY_ACTION_REASONS:
        return True
    return reason_value in _ENDS_HELD_REASONS_BY_ACTION.get(action, ())


def _annotation_base_payload(payload: dict) -> dict:
    """The payload to annotate: drops a ``reason`` that sits beside an ``outcome``.

    That pair is an earlier annotation of this same task, not a decision-time reason, so it must not outlive
    the tick it described: left in place it labelled a later SUCCESS with the stale failure reason
    (``OUT_OF_RANGE`` from four ticks before). A decision-time ``reason`` (no ``outcome`` beside it) is kept.
    """
    return {k: v for k, v in payload.items() if not (k == "reason" and "outcome" in payload)}


def _failed_task(task: TaskUpdate, payload: dict[str, Any], reason: Any) -> TaskUpdate:
    """The actor's own ``task`` marked as refused before it ran (legality or readiness), with the reason in its payload."""
    return replace(task, payload_set={**payload, "outcome": "FAILURE", "reason": str(getattr(reason, "value", reason))})


def _with_refusal(update: StateUpdate, event: RejectionEvent) -> StateUpdate:
    """``update`` with one refused action recorded and counted under its reason."""
    key, counts = str(getattr(event.reason, "value", event.reason)), dict(update.rejections_delta)
    counts[key] = counts.get(key, 0) + 1
    return replace(update, rejection_events=[*update.rejection_events, event], rejections_delta=counts)


_BLOW_ACTIONS = (*SINGLE_TARGET_BLOWS, "AOE_ATTACK")


def blows_by_readiness(actors: list, entities: Mapping[int, EntityState], full_bar: float, tick: int = 0, seed: int = 0) -> list:
    """``actors`` (``(id, update)`` with a task, in id order) as they act in one tick: only the blows change places, among the places blows already hold, the one with more left over
    above ``full_bar`` in ``entities`` first, and of exactly equal leftovers the one with the lower draw for its striker, target and tick. Every other act keeps its place, so eating,
    resting, selling and working stay in id order. A swing that lands now has ``None`` for its update and takes part with what was left over when it started (``tick`` is then needed)."""
    places = [place for place, (_, upd) in enumerate(actors) if upd is None or (upd.task.payload_set or {}).get("action") in _BLOW_ACTIONS]

    def rank(actor: tuple) -> tuple:
        entity = entities.get(actor[0])
        if entity is None:
            return (0.0, 0.0, actor[0])
        target_id: object
        if actor[1] is None:  # the bar was paid at the start and has filled since, from the tick after it: a full bar gains nothing in the tick it is paid
            record = cast(ActionRecord, entity.action)
            over, target_id = entity.combat.readiness - bar_rate(entity) * (tick - record.since_tick - 1), record.target.number
        else:
            over, target_id = entity.combat.readiness - full_bar, (actor[1].task.payload_set or {}).get("target_id")
        other = target_id if isinstance(target_id, int) else 0  # a blow around a body names none
        return (-max(0.0, round(over, 6)), luck_draw((seed, tick), actor[0], other, PLAIN_BLOW, ORDER_PURPOSE), actor[0])

    ordered = list(actors)
    for place, actor in zip(places, sorted((actors[place] for place in places), key=rank)):
        ordered[place] = actor
    return ordered


@dataclass(frozen=True, slots=True)
class _Sliding:
    """What this pass has staged so far, and the state later actors see."""

    refined: dict
    working: dict
    state: Any

    def stage(self, actor_id: int, action_updates: dict, finish: Callable[[EntityUpdate], EntityUpdate]) -> None:
        """Merges one act's updates, ``finish`` shaping the actor's own, and shows them to later actors."""
        for action_eid, action_upd in action_updates.items():
            existing_upd = self.refined.get(action_eid, EntityUpdate(entity_id=action_eid))
            merged = existing_upd.merge(action_upd)
            if action_eid == actor_id:
                merged = finish(merged)
            self.refined[action_eid] = merged
            # Update sliding entities for later actors
            if action_eid in self.working:
                self.working[action_eid] = apply_mid_tick(self.working[action_eid], action_upd)
                with suppress(AttributeError):
                    object.__setattr__(self.state, "entities", _readonly_mapping(self.working))
                    object.__setattr__(self.state, "_spatial_grid_cache", None)
                    object.__setattr__(self.state, "_occupancy_map_cache", None)
                    object.__setattr__(self.state, "_has_hostiles_or_dead_cache", None)
                    object.__setattr__(self.state, "_readonly_entities_cache", None)


def _after_swing(record: ActionRecord, end: SwingEnd) -> TaskUpdate:
    """The task a body is left with when its swing is over, that of a resolved blow: it wakes the body to decide at once (``interruption.swing_is_over``), also when the blow was lost."""
    skill_id = skill_of_record(record.what)
    payload: dict[str, Any] = {"action": "SKILL" if skill_id else "ATTACK", "target_id": record.target.number, **({"skill_id": skill_id} if skill_id else {})}
    payload.update({"outcome": "SUCCESS"} if end is SwingEnd.LANDED else {"outcome": "FAILURE", "reason": end.value})
    return TaskUpdate(work_kind_set="ENTITY_ACT", payload_set=payload)


def _swing_turn(state: AuthoritativeState, sliding: _Sliding, entity: EntityState, ent_upd: Any, world_events: list) -> None:
    """The turn of a swinging body: at its last tick the blow lands, before that any task it was given is emptied. A striker killed or collapsed first lands nothing."""
    if ent_upd is not None:
        if (ent_upd.task.payload_set or {}).get("action"):
            sliding.refined[entity.id] = replace(sliding.refined.get(entity.id, ent_upd), task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={}))
        return
    striker, record = sliding.working[entity.id], cast(ActionRecord, entity.action)
    if not (striker.combat.alive and striker.lifecycle.active) or must_collapse(striker.biological.sleep_debt):  # a stun or freeze breaks off no swing
        return
    end, landed = land_swing(striker, sliding.working.get(record.target.number), record.what, sliding.state)
    world_events.extend(_combat_loss_events(state, entity.id, landed))
    kill = _killing_blow("SKILL" if skill_of_record(record.what) else "ATTACK", "SUCCESS", entity.id, landed)
    own = EntityUpdate(entity_id=entity.id, action=ActionUpdate(swing_end=end), task=None if kill else _after_swing(record, end))  # a kill's task stays empty and the killer holds
    updates = {**landed, entity.id: landed[entity.id].merge(own) if entity.id in landed else own}
    sliding.stage(entity.id, updates, _hold_in_place if kill else lambda merged: merged)


class ActionRoutingPhase:
    """
    Routes ENTITY_ACT task intents through authoritative domain logic.

    Must preserve:
        - sliding state awareness
        - task outcome annotation
        - rejection audit
        - deterministic entity ordering (id order; blows of one tick by what is left over, ``blows_by_readiness``)
    """

    @staticmethod
    def route(state: AuthoritativeState, update: StateUpdate) -> StateUpdate:
        """
        Law 300: Action Routing.

        Responsibilities:
            - route ENTITY_ACT tasks into authoritative domain logic
            - preserve the original task intent
            - annotate the task with SUCCESS / FAILURE
            - use sliding state so later actions in the same tick see earlier effects

        Critical law:
            If actor A kills target T earlier in this refinement pass, actor B must
            see T as incapacitated later in the same pass and must not receive a
            second kill reward.
        """

        def _normalize_reason(reason):
            """
            Normalize string/enum failure reasons into ReasonCode when possible.
            """
            if reason is None:
                return ReasonCode.UNKNOWN

            if isinstance(reason, ReasonCode):
                return reason

            if hasattr(reason, "value"):
                try:
                    return ReasonCode(reason.value)
                except Exception:
                    return reason

            reason_str = str(reason)

            if reason_str.startswith("ReasonCode."):
                reason_str = reason_str.split(".", 1)[1]

            if reason_str in ReasonCode.__members__:
                return ReasonCode[reason_str]

            try:
                return ReasonCode(reason_str)
            except Exception:
                return reason

        def _reason_key(reason):
            return reason.value if hasattr(reason, "value") else str(reason)

        def _target_for_action(payload):
            return payload.get("target_id") or payload.get("target_pos") or payload.get("target_position")

        refined_entity_updates = dict(update.entity_updates)
        new_world_events_add = list(update.world_events_add)

        # Optimization: Identify actors with ENTITY_ACT tasks early
        actors_with_tasks = [
            (eid, upd) for eid, upd in update.entity_updates.items()
            if upd.task and upd.task.work_kind_set == "ENTITY_ACT"
        ]
        
        # A swing in its last tick has no task (a busy body has none): it is taken from the stored record.
        landers = [(eid, None) for eid, e in state.entities.items() if landing_due(e, state.tick)]
        if not (actors_with_tasks or landers):
            return update
        landing_ids = {eid for eid, _ in landers}
        actors = sorted([actor for actor in actors_with_tasks if actor[0] not in landing_ids] + landers, key=lambda actor: actor[0])

        # Optimization: Use the original state as the base for action routing.
        # Passive logic is handled by the final Fused Apply pass.
        working_entities = dict(state.entities)
        for eid in sorted(update.entity_updates.keys()):
            ent_upd = update.entity_updates[eid]
            if eid in working_entities:
                working_entities[eid] = apply_mid_tick(working_entities[eid], ent_upd)

        # Create a sliding state proxy that updates its entity map.
        sliding_state = replace(state, entities=working_entities)

        sliding = _Sliding(refined_entity_updates, working_entities, sliding_state)

        for eid, ent_upd in blows_by_readiness(actors, state.entities, full_readiness(), state.tick, state.seed):
            entity = state.entities.get(eid)
            if not entity or not entity.lifecycle.active:
                continue

            if ent_upd is None or swinging(entity):  # a swing's last tick, or no other action during a swing
                _swing_turn(state, sliding, entity, ent_upd, new_world_events_add)
                update = replace(update, entity_updates=refined_entity_updates, world_events_add=new_world_events_add)
                continue

            task_upd = cast(TaskUpdate, ent_upd.task)  # actors_with_tasks holds only bodies with a task
            payload = dict(task_upd.payload_set or {})
            action = payload.get("action")
            if not action:
                continue

            # Survival actions (EAT/REST/SLEEP) bypass combat readiness —
            # biological necessity is never gated by combat cooldown.
            is_survival = action in _SURVIVAL_ACTIONS

            working_entity = working_entities.get(eid, entity)

            # A body killed earlier in this pass takes no turn: its queued action ends here, and nothing was refused, so nothing is counted as a rejection.
            if not (working_entity.combat.alive and working_entity.lifecycle.active):
                refined_entity_updates[eid] = replace(refined_entity_updates.get(eid, ent_upd), task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={}))
                continue

            legal, reason = LegalityServiceV2.verify_action_legality(
                working_entity, action, sliding_state
            )

            if not legal:
                refined_entity_updates[eid] = replace(refined_entity_updates.get(eid, ent_upd), task=_failed_task(task_upd, payload, reason))  # keep what earlier actors merged for this body this pass (a kill), change only its task
                event = RejectionEvent(tick=state.tick, actor_id=eid, action_kind=action, reason=reason, target_id=payload.get("target_id") or payload.get("target_pos"))
                update = replace(_with_refusal(update, event), entity_updates=refined_entity_updates, world_events_add=new_world_events_add)
                continue

            if action not in ACTS_NEEDING_NO_BAR:
                ready, r_reason = LegalityServiceV2.verify_readiness(working_entity)
                if not ready:
                    # A queued action waiting for readiness is a wait, not a capability gap: the task is kept and the swing lands
                    # at readiness 100, so no blocker is written (it was never resolved and fed RESOLVE_BLOCKER;
                    # verify_readiness has no other failure reason, so this was the only blocker write in the phase).
                    refined_entity_updates[eid] = replace(refined_entity_updates.get(eid, ent_upd), task=_failed_task(task_upd, payload, r_reason))  # keep what earlier actors merged for this body this pass (a kill), change only its task
                    event = RejectionEvent(tick=state.tick, actor_id=eid, action_kind=action, reason=r_reason, target_id=payload.get("target_id") or payload.get("target_pos"))
                    update = replace(_with_refusal(update, event), entity_updates=refined_entity_updates, world_events_add=new_world_events_add)
                    continue

            action_updates = SimulationDomainLogic.execute_action(
                working_entity, payload=payload, current_tick=state.tick,
                neighbor_view=SimulationDomainLogic.get_neighbor_view(sliding_state, working_entity, radius=10.0),
                context=sliding_state
            )

            # TCK-20260824-CAUSAL-MEMORY-ROUTE-SCORING: emit a COMBAT_LOSS WorldEvent for a
            # defender who survives and takes damage -- deliberately NOT tied to
            # NearDeathHardeningPhase's hp_pct<=10% threshold.
            if action in SINGLE_TARGET_BLOWS:
                new_world_events_add.extend(_combat_loss_events(state, eid, action_updates))

            actor_action_upd = action_updates.get(eid)
            outcome = "SUCCESS"
            failure_reason = None
            if actor_action_upd is None:
                outcome, failure_reason = "FAILURE", "NO_ACTION_UPDATE"
            elif actor_action_upd.navigation and actor_action_upd.navigation.failure_reason:
                outcome, failure_reason = "FAILURE", actor_action_upd.navigation.failure_reason
            elif actor_action_upd.combat and actor_action_upd.combat.outcome_kind == "REJECTED":
                outcome, failure_reason = "FAILURE", actor_action_upd.combat.failure_reason
                
            if outcome == "FAILURE":
                audit_reason = _normalize_reason(failure_reason)
                audit_key = _reason_key(audit_reason)
                new_rejection_events = list(update.rejection_events)
                new_rejections_delta = dict(update.rejections_delta)
                new_rejections_delta[audit_key] = new_rejections_delta.get(audit_key, 0) + 1
                new_rejection_events.append(RejectionEvent(
                    tick=state.tick, actor_id=eid, action_kind=action, reason=audit_reason, target_id=_target_for_action(payload)
                ))
                update = replace(update, rejection_events=new_rejection_events, rejections_delta=new_rejections_delta, world_events_add=new_world_events_add)

            reason_value = failure_reason.value if hasattr(failure_reason, "value") else failure_reason
            # Survival actions reset the task to idle on success so the brain
            # can re-evaluate on the next cadence tick (entity stays near tavern).
            #
            # ATTACK + TARGET_INCAPACITATED also resets to idle -- a real, unrecoverable failure
            # (the target is dead/inactive; retrying can never succeed). Without this, the stale
            # target_id in payload keeps the task classified ENTITY_ACT with a non-empty payload,
            # which bypasses scheduler.py's own is_idle_act/brain-cadence gate entirely (that gate
            # only applies when payload is empty) -- the same failing attack gets re-dispatched
            # every tick readiness recovers (readiness regens from execute_attack's own -50.0
            # illegal-target penalty in ~5 real ticks), forever, confirmed via live corpus trace to
            # repeat for 180+ real ticks against the same dead target with no natural end
            # (TCK-20260809-COMBAT-STUCK-ATTACK-TASK-DEAD-TARGET). OUT_OF_RANGE is reset too (a held
            # swing never closes the range: TCK-20261006-HELD-ATTACK-TASK-AGAINST-AN-OUT-OF-RANGE-
            # TARGET-IS-NEVER-RE-DECIDED); INSUFFICIENT_READINESS is NOT, because readiness regens
            # and the same swing can then land.
            is_unrecoverable_attack_failure = _is_unrecoverable_action_failure(action, outcome, reason_value)
            # The swing that killed its target ends the held attack in the same tick, and the killer stays where it is until its next decision
            # (decision 44: a kill must lead to the meal, not a held swing at a dead target for several ticks).
            killing = _killing_blow(action, outcome, eid, action_updates)
            # A HOLD success ends its task like a survival action (mode HOLD keeps the tile; a kept payload keeps the brain off for good).
            # A swing begun: the record, not the task, says what the body does.
            started = actor_action_upd is not None and actor_action_upd.action is not None and actor_action_upd.action.set_record is not None
            if _survival_action_ends(action, is_survival, outcome, (payload, working_entity)) or (action == "HOLD" and outcome == "SUCCESS") or is_unrecoverable_attack_failure or killing or started:
                # Wholesale-empty payload_set is required, not merely clearing action/target_id:
                # scheduler.py's own is_idle_act check (`work_kind=="ENTITY_ACT" and not
                # ent.task.payload`) needs a genuinely falsy payload to reclassify this entity
                # back to ENTITY_BRAIN scheduling on the next tick. Confirmed via live corpus
                # trace (TCK-20260810-COMBAT-PURSUIT-STALE-TARGET-SNAPSHOT-NEVER-RETARGETS): a
                # {"outcome":..., "reason":...}-only payload (non-empty but action/target_id-less)
                # still bypasses is_idle_act, and the stuck-retry-forever bug this reset exists to
                # prevent (TCK-20260809-COMBAT-STUCK-ATTACK-TASK-DEAD-TARGET) reoccurs -- one real
                # entity hit TARGET_INCAPACITATED 73 times in a 2000-tick run with a non-empty-but-
                # actionless payload, vs. ~4 with a genuinely empty one.
                annotated_task = replace(task_upd, payload_set={})
            else:
                base_payload = _annotation_base_payload(payload)
                annotated_task = replace(task_upd, payload_set={**base_payload, "outcome": outcome, **({"reason": reason_value} if reason_value else {})})

            def finish(merged: EntityUpdate) -> EntityUpdate:
                merged = replace(merged, task=annotated_task)
                return _hold_in_place(merged) if killing else _held_rest_or_sleep_ends(merged, entity, working_entity, action, outcome)  # a kill's task ends in the kill tick itself

            sliding.stage(eid, action_updates, finish)

            if eid not in action_updates:
                refined_entity_updates[eid] = replace(refined_entity_updates.get(eid, ent_upd), task=annotated_task)  # same rule: keep what earlier actors merged for this body

            update = replace(update, entity_updates=refined_entity_updates, world_events_add=new_world_events_add)

        return replace(
            update,
            entity_updates=refined_entity_updates,
            world_events_add=new_world_events_add,
        )

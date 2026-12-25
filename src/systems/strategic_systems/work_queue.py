# Compliance IDs: PERF-006, STRAT-PERF-001, PERF-017
from __future__ import annotations
from typing import Tuple, List, Set, Optional, TYPE_CHECKING
from src.core.state import EntityState
from src.core.strategic import ProjectStatus, ObjectiveStatus, ContractStatus
from src.ai.goals.present_threat import Weighing, sights_a_fight
from src.core.danger_report_objective import has_new_report
from src.systems.strategic_systems.entity_target_objective import project_transition_pending

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState
    from src.core.updates import StateUpdate
    from src.core.dirty import DirtySet


def _enqueue_late_urgent(  # noqa: PLR0913 -- the two tiers' lists and what they test
    state: AuthoritativeState, update: StateUpdate, entity: EntityState, dirty_strat: Set[int], dirty_tier: List[int], record_tier: List[int],
) -> bool:
    """Tier 6 (a dirty strategic entity) or 6b (F2 v2.2a C(b): a pending give-up record, which the subject's strategic pass consumes, so it is served the next pass and not left to the background sweep;
    or a body in sight it may start a fight with, asked only of a body no other tier took).
    6b is the last urgent tier; every urgent tier is served in full (only tier 7 is bounded by the budget), so it takes nothing from the tiers above it. True when the entity was queued."""
    target = dirty_tier if entity.id in dirty_strat else (record_tier if entity.navigation.giveup_records or sights_a_fight(entity, state, update.current_policy_set) else None)
    if target is None:
        return False
    target.append(entity.id)
    return True


def _sweep_order(state: AuthoritativeState, sweep: List[int], step: int) -> List[int]:
    """Tier 7 in service order: the due bodies first, then the rest in a tick rotation.

    Due bodies are those with ``(tick + id) % step == 0``. Each is ranked among all living, active bodies of its due class, stunned and frozen ones included
    (so a stun that comes and goes does not move the others), and the start rank moves by one on each of the class's due passes. With N bodies in the class
    and s sweep slots, a body that stays eligible is served within max(1, N - s + 1) of its own due passes; a birth or death in the class restarts the count.
    """
    due_class = [e_id for e_id in sorted(state.entities) if (state.tick + e_id) % step == 0
                 and state.entities[e_id].lifecycle.active and state.entities[e_id].combat.alive]
    start = state.tick // step
    place = {e_id: (rank - start) % len(due_class) for rank, e_id in enumerate(due_class)}
    due = sorted((e_id for e_id in sweep if e_id in place), key=place.__getitem__)
    rest = [e_id for e_id in sweep if e_id not in place]
    if rest:
        shift = state.tick % len(rest)
        rest = rest[shift:] + rest[:shift]
    return due + rest


def weighs_now(entity: EntityState, tick: int, woken: frozenset[int]) -> bool:
    """A new event the pass weighs off its cadence: a new danger report, or a sleeper a stimulus wakes on this tick (``woken``, from the engine)."""
    return has_new_report(entity, tick) or entity.id in woken


class StrategicWorkQueue:
    """
    Decides which entities require strategic intelligence work this tick based on urgency.
    Logic ID: STRAT-PERF-001 (Consolidated O(N) pass for strategic state)
    Milestone 17 Law: Enforces strategic budget and adaptive background sweep interval under pressure.
    """

    @staticmethod
    def build(  # noqa: PLR0913  # due_cadence is the caller's goal cadence; grouping it with budget and sweep_interval would change every caller
        state: AuthoritativeState,
        update: StateUpdate,
        dirty: Optional[DirtySet],
        budget: int = 50,
        sweep_interval: int = 1,
        due_cadence: int = 1, woken: frozenset[int] = frozenset(),
    ) -> Tuple[int, ...]:
        eligible_ids: List[int] = []
        for e_id in sorted(state.entities.keys()):
            entity = state.entities[e_id]
            if not entity.lifecycle.active or not entity.combat.alive:
                continue
            if any(s.kind in ("frozen", "stunned") for s in entity.combat.status_effects):
                continue
            eligible_ids.append(e_id)

        if update.force_full_scan or dirty is None:
            return tuple(eligible_ids)

        tier1: List[int] = []  # failed action/path, or a new danger report
        tier2: List[int] = []  # unresolved blockers
        tier3: List[int] = []  # active project transition
        tier4: List[int] = []  # biological emergency
        tier5: List[int] = []  # contract expiration
        tier6: List[int] = []  # dirty strategic entities
        tier6b: List[int] = []  # a pending give-up record (F2 v2.2a C(b)): served the next pass, inside the G4 window, whatever the sweep
        tier7: List[int] = []  # background sweep sample

        dirty_strat = dirty.strategic_entities if dirty else set()
        due_step = due_cadence * ((sweep_interval + due_cadence - 1) // due_cadence)  # goal ticks, never more often than the sweep interval

        for e_id in eligible_ids:
            entity = state.entities[e_id]
            added = False

            # 1. Failed action / path
            nav_fail = entity.navigation.wait_count >= 5 or entity.navigation.oscillation_count >= 3
            intent_fail = any(not r.accepted for r in entity.identity.latest_intent_results)
            if nav_fail or intent_fail or weighs_now(entity, state.tick, woken):
                tier1.append(e_id)
                added = True

            # 2. Unresolved blockers
            if not added and any(not b.resolved for b in entity.strategic.blockers.values()):
                tier2.append(e_id)
                added = True

            # 3. Active project transition
            if not added:
                curr_id = entity.strategic.current_project_id
                if curr_id:
                    proj = entity.strategic.projects.get(curr_id)
                    if proj is None or proj.status in (ProjectStatus.COMPLETED, ProjectStatus.ABANDONED):
                        tier3.append(e_id)
                        added = True
                    elif proj.status == ProjectStatus.ACTIVE:
                        obj = next((o for o in proj.objectives if o.id == proj.active_objective_id), None)
                        if obj is None or obj.status in (ObjectiveStatus.RESOLVED, ObjectiveStatus.FAILED):
                            tier3.append(e_id)
                            added = True
                        elif project_transition_pending(entity, state, proj, obj, Weighing(update.current_policy_set)):
                            # An objective that has ended (its entity target died, vanished or left perception, or its
                            # contract is no longer ACTIVE): a transition, evaluated now rather than at the next sweep.
                            tier3.append(e_id)
                            added = True

            # 4. Biological emergency
            if not added:
                bio = entity.biological
                stam = getattr(entity, "stamina", None)
                stam_curr = stam.current if stam else 100.0
                if bio.hunger > 80.0 or bio.sleep_debt > 80.0 or bio.rest_pressure > 80.0 or stam_curr < 20.0:
                    tier4.append(e_id)
                    added = True

            # 5. Contract expiration
            if not added and entity.strategic.contracts:
                if any(c.expiry_tick != -1 and 0 <= c.expiry_tick - state.tick <= 100 and c.status == ContractStatus.ACCEPTED for c in entity.strategic.contracts.values()):
                    tier5.append(e_id)
                    added = True

            # 6. Dirty strategic entities, then 6b. a pending give-up record (F2 v2.2a C(b), divergence 2.220)
            if not added:
                added = _enqueue_late_urgent(state, update, entity, dirty_strat, tier6, tier6b)

            # 7. Background sweep
            if not added:
                if (state.tick + e_id) % sweep_interval == 0 or (state.tick + e_id) % due_step == 0:
                    tier7.append(e_id)

        tier7 = _sweep_order(state, tier7, due_step)  # due bodies first: none is starved (TCK-20261223-A-DUE-BODY-CAN-MISS-ITS-GOAL-PASS)

        combined: List[int] = []
        seen: Set[int] = set()

        urgent = tier1 + tier2 + tier3 + tier4 + tier5 + tier6 + tier6b
        for cur_id in urgent:
            if cur_id not in seen:
                seen.add(cur_id)
                combined.append(cur_id)

        for cur_id in tier7:
            if cur_id not in seen:
                seen.add(cur_id)
                combined.append(cur_id)
                if len(combined) >= max(budget, len(urgent)):
                    break

        return tuple(combined)

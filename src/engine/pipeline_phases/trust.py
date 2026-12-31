# Compliance IDs: TOWN-150, TOWN-151, TOWN-152, TOWN-153, TOWN-154
from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from src.core.updates import (
    EntityUpdate,
    NavigationUpdate,
    QuestUpdate,
    RejectionEvent,
)
from src.core.work import packet_work_id

if TYPE_CHECKING:
    from src.core.updates import StateUpdate
    from src.core.worker_protocol import WorkerResult

# An ENTITY_ACT work item runs `execute_action` twice: as a PROPOSAL on the tick-start state (the worker's result) and again in the routing on the sliding state. What the proposal kept was
# counted twice (weapon wear, quest steps, stamina, learning, a service's transfers). The proposal keeps ONLY these fields; every other field of EntityUpdate comes back as its declared default,
# so a field added to EntityUpdate later is dropped unless it is listed here. The kernel makes the one call (Kernel._phase_resolution), for a result of an ENTITY_ACT work item only.
ACT_PROPOSAL_KEPT_FIELDS = frozenset({"entity_id", "task", "navigation", "interaction"})


def strip_act_proposal(update: EntityUpdate) -> EntityUpdate:
    """The ENTITY_ACT proposal reduced to its allowlist: the task (which keeps a blocked actor cleaned and rejected), the navigation (a swing waiting for readiness shows its failure reason through it;
    a bed claim's `lodged_in_set` stays), the interaction with its progress removed (`progress_delta=0`, an int, the field's own kind, so the merged progress stays an int; kind and reset stay, the target does not (only the routed act starts a work), so actor_validity still resets a blocked gatherer and the compactor
    does not prune an empty one) and nothing else (`resource_transfers` is `[]`). The routing makes the act's real effects once."""
    kept = {name: getattr(update, name) for name in ACT_PROPOSAL_KEPT_FIELDS}
    if kept["interaction"] is not None:
        kept["interaction"] = replace(kept["interaction"], progress_delta=0, target_node_id=None)
    return EntityUpdate(**kept)


def authoritative_result_update(result: WorkerResult, tick: int) -> EntityUpdate:
    """The update of a successful worker result as the kernel hands it to refine: an ENTITY_ACT result (its work id is the ENTITY_ACT packet id of its own entity at `tick`) is reduced to its
    allowlist by `strip_act_proposal`; every other result keeps its update, the very same object."""
    if result.work_id == packet_work_id(tick, result.entity_id, "ENTITY_ACT"):
        return strip_act_proposal(result.update)
    return result.update


class TrustBoundaryPhase:
    """
    Pipeline phase responsible for removing untrusted raw worker mutations.

    This phase is the first security/authority gate in the authoritative
    pipeline. It runs before actor-validity, contracts, actions, movement,
    resources, occupancy, lifecycle, and group resolution.

    Important law:
        Worker output is only a proposal.

    Therefore raw workers are allowed to propose semantic intent, such as:
        - task intent
        - navigation intent
        - interaction progress
        - non-authoritative resource transfer intent
    (except an ENTITY_ACT proposal's: Kernel._phase_resolution reduces it with `strip_act_proposal`, before this phase, to its task, navigation and an interaction without progress, and
    no resource transfer)

    But workers are not allowed to directly mutate authoritative world state,
    such as:
        - inventory
        - rewards
        - combat state
        - biological state
        - readiness
        - final position
        - node/building/chest/ground/corpse world state

    This phase must not perform gameplay resolution. It only strips unsafe
    mutation surfaces and records rejection/audit information when a worker
    attempted a forbidden direct mutation.
    """

    UNTRUSTED_DIRECT_MOVEMENT_REASON = "UNTRUSTED_DIRECT_MOVEMENT"

    @staticmethod
    def strip(update: StateUpdate) -> StateUpdate:
        """
        Strip unauthorized raw worker effects.

        Allowed from raw workers:
            - EntityUpdate.task
            - EntityUpdate.navigation as intent
            - EntityUpdate.interaction as progress proposal (an ENTITY_ACT's arrives already reduced: ACT_PROPOSAL_KEPT_FIELDS)
            - ResourceTransferIntent, except blocked reward/tax kinds
            - QuestUpdate.progress_delta, but not direct status_set

        Stripped from raw workers:
            - direct InventoryUpdate
            - direct RewardUpdate
            - direct CombatUpdate
            - direct BiologicalUpdate
            - direct readiness mutation
            - direct final position mutation
            - direct world object mutation
            - unauthorized quest status_set
            - unauthorized reward/tax transfer kinds

        Direct movement handling:
            Raw workers may not directly set EntityUpdate.new_position or
            EntityUpdate.moved_this_tick. Those fields represent authoritative
            movement execution results, not worker intent.

            If a worker submits direct movement, this phase:
                - clears new_position
                - resets moved_this_tick to False
                - adds NavigationUpdate.failure_reason =
                  "UNTRUSTED_DIRECT_MOVEMENT"
                - increments rejections_delta
                - adds a RejectionEvent

            Occupancy conflict is intentionally NOT emitted here. Occupancy
            conflict belongs to OccupancyPhase and applies only after an
            authoritative phase has produced final movement results.
        """
        sanitized_entity_updates = {}

        new_rejections_delta = dict(update.rejections_delta)
        new_rejection_events = list(update.rejection_events)

        blocked_transfer_kinds = {
            "QUEST_REWARD",
            "REWARD",
            "KILL_REWARD",
            "FIGHT_XP",  # levelling step 2: granted only by FightRecordPhase
            "TAX",
        }

        for entity_id, entity_update in update.entity_updates.items():
            clean_quest = entity_update.quest

            if clean_quest is not None:
                clean_quest = QuestUpdate(
                    quest_id=clean_quest.quest_id,
                    progress_delta=clean_quest.progress_delta,

                    # Quest status is authoritative. Workers may report
                    # progress but may not directly mark a quest completed,
                    # failed, or rewarded.
                    status_set=None,

                    # Preserve batched progress updates if the current model
                    # supports them.
                    multi_updates=getattr(clean_quest, "multi_updates", []),
                )

            clean_resource_transfers = [
                transfer
                for transfer in entity_update.resource_transfers
                if transfer.transfer_kind not in blocked_transfer_kinds
            ]

            # Direct final movement is not a semantic intent. It is an
            # authoritative execution result. Therefore the trust boundary
            # must reject it before movement/occupancy phases.
            had_direct_movement = (
                entity_update.new_position is not None
                or entity_update.moved_this_tick is True
            )

            clean_navigation = entity_update.navigation

            if had_direct_movement:
                reason = TrustBoundaryPhase.UNTRUSTED_DIRECT_MOVEMENT_REASON

                new_rejections_delta[reason] = (
                    new_rejections_delta.get(reason, 0) + 1
                )

                # TrustBoundaryPhase does not receive AuthoritativeState, so it
                # cannot know the real current tick. Use -1 as a sentinel
                # meaning "rejected at stateless trust boundary". Downstream
                # replay/state still receives the authoritative refined update.
                new_rejection_events.append(
                    RejectionEvent(
                        tick=-1,
                        actor_id=entity_id,
                        action_kind="GLOBAL_PROPOSAL",
                        reason=reason,
                    )
                )

                current_navigation = clean_navigation or NavigationUpdate()
                clean_navigation = replace(
                    current_navigation,
                    failure_reason=reason,
                )

            sanitized_entity_updates[entity_id] = replace(
                entity_update,

                # Direct economy/reward mutation is never trusted from raw
                # workers. These must be produced by resource/town/combat
                # systems and resolved through authoritative phases.
                inventory=None,
                reward=None,

                # Direct readiness/biological/combat mutation is not trusted.
                # Combat/action effects must come from action routing/domain
                # execution, not worker-provided mutation.
                readiness_delta=0.0, readiness_bonus=0.0,
                biological=None,
                combat=None,
                # The fight record (levelling step 2) and what a fight taught are written only from blows FightRecordPhase routes.
                fight_blows=(), learned_set=(), xp_credits=(),
                fight_record_clear=False, action=None,  # the action record is written only by the apply step

                # Direct final position mutation is not trusted. Workers may
                # submit NavigationUpdate intent, but not the final position.
                new_position=None,
                moved_this_tick=False,

                # Preserve semantic intent/navigation, with rejection reason
                # attached if direct movement was attempted.
                navigation=clean_navigation,

                # Preserve safe quest progress, but strip direct status changes.
                quest=clean_quest,

                # Preserve safe resource transfer intents, but strip direct
                # reward/tax kinds.
                resource_transfers=clean_resource_transfers,
            )

        return replace(
            update,
            entity_updates=sanitized_entity_updates,
            rejections_delta=new_rejections_delta,
            rejection_events=new_rejection_events,

            # Direct world-side effects are generated only by authoritative
            # systems. Raw workers must not directly mutate these collections.
            node_updates={},
            building_updates={},
            chest_updates={},
            ground_items_remove=[],
            corpses_remove=[],
        )
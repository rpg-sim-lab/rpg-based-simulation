# Compliance IDs: COMB-003, COMB-227, COMB-228, COMB-229, COMB-230, COMB-244, COMB-245, TOWN-006
from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from src.core.enums import ReasonCode
from src.core.lodging_rules import is_lodged
from src.core.updates import (
    EntityUpdate,
    NavigationUpdate,
    RejectionEvent,
    StaminaUpdate,
)
from src.engine.lodging import proposes_move, stays_lodged_on_refusal
from src.engine.walking_clock import claim_order_key

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState
    from src.core.updates import StateUpdate


def _without_the_step(entity_update: EntityUpdate, reason: str) -> EntityUpdate:
    """The update of a body whose step is refused: the step never happened, so it costs nothing. The position, the step time, the move stamps, the region and the last position stay as they were,
    and so does the count of back-and-forth steps. A body that paid for a step of its own (``step_stamina_paid``) gets exactly that stamina back and has waited one tick more; a body that was
    pushed aside or lodges out paid nothing. A blow's or a skill's stamina cost on the same update stays."""
    nav = stays_lodged_on_refusal(entity_update.navigation or NavigationUpdate())  # (F3: a refused leaver stays lodged)
    paid = nav.step_stamina_paid
    stamina = entity_update.stamina_update
    if paid is not None:
        stamina = replace(stamina or StaminaUpdate(), current_delta=(stamina.current_delta if stamina else 0.0) + paid)
    return replace(
        entity_update,
        new_position=None,
        moved_this_tick=False,
        stamina_update=stamina,
        navigation=replace(
            nav,
            failure_reason=reason,
            step_ready_tick_set=None,
            step_stamina_paid=None,
            moved_recently_set=None,
            last_moved_tick_set=None,
            region_id_set=None,
            last_position_set=None,
            oscillation_count_delta=0,
            wait_count_delta=nav.wait_count_delta if paid is None else 1,
        ),
    )


class OccupancyPhase:
    """
    Resolves occupancy conflicts in final proposed positions.
    Logic ID: TOWN-006 (Conflict resolution preserves one authoritative outcome per tick)
    Logic ID: COMB-003 (Occupied-tile movement is rejected)
    """

    @staticmethod
    def resolve(
        state: AuthoritativeState,
        update: StateUpdate,
    ) -> StateUpdate:
        """
        LAW:
            Final movement results must not place two active entities on the same
            tile, and must not allow movement into a tile occupied by a static
            non-moving entity.

        Why this exists:
            MovementSystem handles normal navigation-intent movement, but worker
            proposals or tests may directly provide EntityUpdate.new_position.
            The authoritative pipeline must still validate final positions before
            ApplyPath commits them.

        Determinism:
            If multiple entities claim the same destination tile, the one that started
            towards it first wins (``claim_order_key``), an equal start goes to the
            lower entity id. All other claimants are rejected with OCCUPANCY_CONFLICT.

        Static occupancy:
            If the destination is occupied by an entity that is not moving away in
            this same update, the move is rejected.
        """
        refined_entity_updates = dict(update.entity_updates)

        # Moving entities are entities that propose a concrete final position.
        moving_entity_ids = {
            entity_id
            for entity_id, entity_update in refined_entity_updates.items()
            if proposes_move(entity_update)  # (a granted lodge claim, F3, is no contender for a tile)
        }

        if not moving_entity_ids:
            return update

        # Build clean start-of-tick occupancy map directly from actual entity positions.
        # This bypasses any transient occupancy caches from prior movement phases.
        occ_map: dict[tuple[int, int], int] = {}
        for e_id, entity in state.entities.items():
            if entity.lifecycle.active and entity.combat.alive and not is_lodged(entity):  # a lodger stands on no tile (F3)
                pos = (
                    int(entity.navigation.position[0]),
                    int(entity.navigation.position[1]),
                )
                occ_map[pos] = e_id

        # Destination claims from proposed movement results.
        claims_by_tile: dict[tuple[int, int], list[int]] = {}

        for entity_id, entity_update in refined_entity_updates.items():
            if entity_update.new_position is None:
                continue

            tile = (
                int(entity_update.new_position[0]),
                int(entity_update.new_position[1]),
            )

            claims_by_tile.setdefault(tile, []).append(entity_id)

        rejected_entity_ids: set[int] = set()
        active_moving = set(moving_entity_ids)

        while True:
            newly_rejected = set()

            # Re-group active claims by tile for the current iteration
            claims_by_tile: dict[tuple[int, int], list[int]] = {}
            for entity_id in active_moving:
                entity_update = refined_entity_updates[entity_id]
                tile = (
                    int(entity_update.new_position[0]),
                    int(entity_update.new_position[1]),
                )
                claims_by_tile.setdefault(tile, []).append(entity_id)

            for tile in sorted(claims_by_tile):
                contenders = sorted(claims_by_tile[tile], key=lambda i: claim_order_key(state.entities[i], state.tick))
                existing_occupant_id = occ_map.get(tile)

                # If the tile is occupied by an entity that is not moving away
                # (either it is not in the set of moving entities, or its move
                # has already been rejected in a previous iteration).
                if (
                    existing_occupant_id is not None
                    and existing_occupant_id not in active_moving
                ):
                    newly_rejected.update(contenders)
                    continue

                # If multiple entities claim the same destination, the first of the claim order wins.
                if len(contenders) > 1:
                    for loser_id in contenders[1:]:
                        newly_rejected.add(loser_id)

            if not newly_rejected:
                break

            rejected_entity_ids.update(newly_rejected)
            active_moving.difference_update(newly_rejected)

        new_rejections_delta = dict(update.rejections_delta)
        new_rejection_events = list(update.rejection_events)

        for entity_id in sorted(rejected_entity_ids):
            entity_update = refined_entity_updates.get(
                entity_id,
                EntityUpdate(entity_id=entity_id),
            )

            reason = ReasonCode.OCCUPANCY_CONFLICT.value
            
            new_rejections_delta[reason] = new_rejections_delta.get(reason, 0) + 1
            if len(new_rejection_events) < 50:
                new_rejection_events.append(RejectionEvent(
                    tick=state.tick,
                    actor_id=entity_id,
                    action_kind="MOVE",
                    reason=reason
                ))

            refined_entity_updates[entity_id] = _without_the_step(entity_update, reason)

        return replace(
            update,
            entity_updates=refined_entity_updates,
            rejections_delta=new_rejections_delta,
            rejection_events=new_rejection_events
        )

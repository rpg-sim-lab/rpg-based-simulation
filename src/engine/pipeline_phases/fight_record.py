"""FightRecordPhase: route this tick's blows to both bodies and close ended fights with a FIGHT_XP grant.

Levelling step 2, TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES (owner #1045 7367991071, Q1 A).
Bible 01 §5 (combat experience). Runs every tick, after paid_information and just before resource_transactions, so a grant takes the same
conservation -> IdentityUpdate -> evolution path as a kill.

1. Route: each FightBlow on a defender's CombatUpdate (written by the resolve sites) goes to the top-level EntityUpdate.fight_blows of BOTH
   bodies, the one carrier FightRecordPatch writes CombatComponent.fight_record from. The attacker gets no CombatUpdate (dirty marking, the hostile
   cache and the event shapers read `combat is not None`). A body whose update sets alive_set False this tick gets no blow (it dies; S2).
2. Close, in id order, for each body holding a fight_record at the start of the tick:
   - dead (not alive or not active at the start of the tick, or alive_set False this tick): clear, no grant;
   - a blow this tick: still fighting;
   - `tick - last_blow_tick >= fight_quiet_ticks`, or every opponent absent, dead or inactive: clear, plus a FIGHT_XP transfer to the body when
     its grant is above 0 (src/progression/combat_xp.py::fight_xp; with fight_xp_base 0 the record is only cleared).
   "Survives" means alive at the start of the tick its fight closes (a starvation death decided later in the same tick is not seen).

Reads state, writes typed update fields only; no durable state is mutated here.
"""
from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Dict, List

from src.core.updates import EntityUpdate
from src.core.update_models.resources import ResourceTransferIntent

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState
    from src.core.update_models.combat import FightBlow
    from src.core.updates import StateUpdate

FIGHT_XP = "FIGHT_XP"


def fight_xp_triggers_phase(phase_name: str, update: "StateUpdate") -> bool:
    """A fight's XP must not wait on unrelated dirty state (PhaseDependencyGraph 3c, like lodging_triggers_phase):
    - resource_transactions runs on a tick whose update carries a FIGHT_XP transfer: its dirty set is refreshed only after it, and an unresolved transfer
      reaches apply as items/gold only (InventoryService.apply_transfer), so the XP would be lost;
    - evolution (gated on biological/combat/attributes/inventory) runs on a tick where a closed fight paid XP: after resolution the transfer is gone and the
      grantee holds only an IdentityUpdate, which marks none of those, so the points would land with no level rise and no well-rested multiplier.
      The signal is typed: the grantee's update has fight_record_clear and a positive evolution_points_delta (set only by a close with a grant;
      a dead body's clear carries no XP)."""
    if phase_name == "resource_transactions":
        return any(t.transfer_kind == FIGHT_XP for u in update.entity_updates.values() for t in u.resource_transfers)
    if phase_name == "evolution":
        return any(u.fight_record_clear and u.identity is not None and u.identity.evolution_points_delta > 0 for u in update.entity_updates.values())
    return False


def _dies_this_tick(upd: EntityUpdate | None) -> bool:
    return upd is not None and upd.combat is not None and upd.combat.alive_set is False


def _present(entity: "EntityState | None") -> bool:
    return entity is not None and entity.combat.alive and entity.lifecycle.active


class FightRecordPhase:
    """Routes blows and closes fights (module docstring)."""

    @staticmethod
    def resolve(state: "AuthoritativeState", update: "StateUpdate") -> "StateUpdate":
        from src.content.progression_settings import progression_settings
        from src.progression.combat_xp import fight_xp  # here, not at module top: phase_graph imports this module for fight_xp_triggers_phase

        entity_updates: Dict[int, EntityUpdate] = dict(update.entity_updates)
        routed: Dict[int, List["FightBlow"]] = {}
        for e_id in sorted(update.entity_updates):
            com = update.entity_updates[e_id].combat
            if com is None or not com.fight_blows:
                continue
            for blow in com.fight_blows:
                if blow.defender_id != e_id:
                    continue  # a blow is carried on its defender's update only
                for body_id in (blow.defender_id, blow.attacker_id):
                    if not _dies_this_tick(entity_updates.get(body_id)):
                        routed.setdefault(body_id, []).append(blow)

        changed = False
        for body_id in sorted(routed):
            prior = entity_updates.get(body_id) or EntityUpdate(entity_id=body_id)
            entity_updates[body_id] = replace(prior, fight_blows=prior.fight_blows + tuple(routed[body_id]))
            changed = True

        settings = None
        tick = state.tick
        for body_id in sorted(state.entities):
            body = state.entities[body_id]
            record = body.combat.fight_record
            if record is None:
                continue
            upd = entity_updates.get(body_id)
            if not _present(body) or _dies_this_tick(upd):
                entity_updates[body_id] = replace(upd or EntityUpdate(entity_id=body_id), fight_record_clear=True)
                changed = True
                continue
            if body_id in routed:
                continue
            settings = settings or progression_settings()
            quiet = tick - record.last_blow_tick >= settings.fight_quiet_ticks
            all_gone = all(not _present(state.entities.get(o.opponent_id)) for o in record.opponents)
            if not (quiet or all_gone):
                continue
            prior = upd or EntityUpdate(entity_id=body_id)
            grant = fight_xp(record, settings)
            transfers = list(prior.resource_transfers)
            if grant.amount > 0:
                transfers.append(ResourceTransferIntent(
                    source_id=f"fight:{body_id}:{record.started_tick}", source_kind="COMBAT",
                    transfer_kind=FIGHT_XP, xp_reward=grant.amount, is_group_required=False, xp_grant=grant))
            entity_updates[body_id] = replace(prior, fight_record_clear=True, resource_transfers=transfers)
            changed = True

        return replace(update, entity_updates=entity_updates) if changed else update

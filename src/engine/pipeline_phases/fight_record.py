"""FightRecordPhase: route this tick's blows to both bodies and close ended fights with a FIGHT_XP grant; FightRecordPatch writes the record.

Levelling step 2, TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES (owner #1045 7367991071, Q1 A).
Bible 01 §5 (Combat Experience). Runs every tick as its own run_phase, just before resource_transactions, so a grant takes the same
conservation -> IdentityUpdate -> evolution path as a kill.

1. Route: each FightBlow on a defender's CombatUpdate (written by the resolve sites) goes to the top-level EntityUpdate.fight_blows of BOTH
   bodies, the one carrier FightRecordPatch writes CombatComponent.fight_record from. The attacker gets no CombatUpdate (dirty marking, the hostile
   cache and the event shapers read `combat is not None`). A body whose update sets alive_set False this tick gets no blow (it dies).
2. Close, in id order, for each body holding a fight_record at the start of the tick:
   - dead (not alive or not active at the start of the tick, or alive_set False this tick): clear, no grant;
   - a blow this tick: still fighting;
   - `tick - last_blow_tick >= fight_quiet_ticks`, or every opponent absent, dead or inactive: clear, plus a FIGHT_XP transfer to the body when
     its grant is above 0 (src/progression/combat_xp.py::fight_xp; with fight_xp_base 0 the record is only cleared).
   "Survives" means alive at the start of the tick its fight closes (a starvation death decided later in the same tick is not seen).

Reads state, writes typed update fields only; the record itself is written by FightRecordPatch at apply.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple

from src.content.progression_settings import progression_settings
from src.core.fight import FightMove, FightOpponent, FightRecord
from src.core.held_intent import HeldAction, SubjectKind
from src.core.update_models.resources import ResourceTransferIntent
from src.core.updates import EntityUpdate
from src.engine.patches import ComponentPatch
from src.engine.pipeline_phases.kind_experience import learned_moves
from src.progression.combat_xp import fight_xp

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState
    from src.core.update_models.combat import FightBlow, LearnedMove
    from src.core.updates import StateUpdate

FIGHT_XP = "FIGHT_XP"


def fight_xp_triggers_phase(phase_name: str, update: "StateUpdate") -> bool:
    """A fight's XP must not wait on unrelated dirty state (PhaseDependencyGraph 3c, like lodging_triggers_phase).

    - resource_transactions runs on a tick whose update carries a FIGHT_XP transfer: its dirty set is refreshed only after it, and an unresolved
      transfer reaches apply as items/gold only (InventoryService.apply_transfer), so the XP would be lost;
    - evolution (gated on biological/combat/attributes/inventory) runs on a tick where a closed fight paid XP: after resolution the transfer is gone and
      the grantee holds only an IdentityUpdate, which marks none of those, so the points would land with no level rise. The signal is typed: the
      grantee's update has fight_record_clear and a positive evolution_points_delta (set together only by a close with a grant; a death's clear has no XP).
    """
    if phase_name == "resource_transactions":
        return any(t.transfer_kind == FIGHT_XP for u in update.entity_updates.values() for t in u.resource_transfers)
    if phase_name == "evolution":
        return any(u.fight_record_clear and u.identity is not None and u.identity.evolution_points_delta > 0 for u in update.entity_updates.values())
    return False


def _sides(blow: "FightBlow", me: int) -> Optional[Tuple[int, int, Optional[str], int, Optional[str], int, int]]:
    """The blow from ``me``'s side: (opponent id, opponent level, opponent band, own level, own band, dealt, taken), or None when ``me`` is neither body."""
    if blow.defender_id == me:
        return blow.attacker_id, blow.attacker_level, blow.attacker_band, blow.defender_level, blow.defender_band, 0, blow.damage
    if blow.attacker_id == me:
        return blow.defender_id, blow.defender_level, blow.defender_band, blow.attacker_level, blow.attacker_band, blow.damage, 0
    return None


def _with_blow(record: Optional[FightRecord], blow: "FightBlow", me: int, fled_from: bool) -> Optional[FightRecord]:
    """``record`` after one blow: opened at the blow's tick with ``me``'s own level and band from it, the opponent appended (level and band from the
    blow) or its dealt/taken added, and last_blow_tick the latest blow's. A blow taken that took hp adds 1 to the opponent's ``hits_since_fleeing``
    when ``fled_from`` (``me`` held a flight from it at the start of the tick) or the count is already above 0."""
    sides = _sides(blow, me)
    if sides is None:
        return record
    opp_id, opp_level, opp_band, own_level, own_band, dealt, taken = sides
    if record is None:
        record = FightRecord(opponents=(), started_tick=blow.tick, last_blow_tick=blow.tick, own_level=own_level, own_band=own_band)
    species = blow.attacker_species if blow.defender_id == me else blow.defender_species
    hit = int(blow.defender_id == me and taken > 0)
    opponents = list(record.opponents)
    index = next((i for i, o in enumerate(opponents) if o.opponent_id == opp_id), None)
    if index is None:
        opponents.append(FightOpponent(opponent_id=opp_id, level=opp_level, band=opp_band, dealt=dealt, taken=taken, species=species,
                                       hits_since_fleeing=hit if fled_from else 0))
    else:
        o = opponents[index]
        counted = hit if fled_from or o.hits_since_fleeing > 0 else 0
        opponents[index] = replace(o, dealt=o.dealt + dealt, taken=o.taken + taken, hits_since_fleeing=o.hits_since_fleeing + counted)
    return replace(record, opponents=tuple(opponents), last_blow_tick=max(record.last_blow_tick, blow.tick))


def _fled_from(entity: "EntityState", attacker_id: int) -> bool:
    """True when the body holds, at the start of the tick, a flight that names ``attacker_id``."""
    held = entity.task.held_intent
    return (held is not None and held.action is HeldAction.FLEE and held.subject is not None
            and held.subject.kind is SubjectKind.BODY and attacker_id in held.subject.ids)


def _with_move(record: FightRecord, move: "LearnedMove") -> FightRecord:
    """``record`` with this species' move set; the first ``level_before`` of the fight is kept."""
    subject = move.rating.subject
    before = next((m.level_before for m in record.moves if m.subject == subject), move.level_before)
    entry = FightMove(subject=subject, level_before=before, outcome=move.rating.outcome)
    return replace(record, moves=tuple(m for m in record.moves if m.subject != subject) + (entry,))


@dataclass(frozen=True, slots=True)
class FightRecordPatch(ComponentPatch):
    """Writes CombatComponent.fight_record from EntityUpdate.fight_blows / fight_record_clear / learned_set (its moves): the clear first (a grant or a death), then each blow this
    body dealt or took, in update order (_with_blow). Its own patch, not CombatPatch, so a blow's attacker gets no CombatUpdate. Built by extract_patches
    right after CombatPatch, so it reads the staged combat component."""

    fight_blows: Tuple[Any, ...] = ()
    fight_record_clear: bool = False
    learned_set: Tuple[Any, ...] = ()

    def is_noop(self) -> bool:
        """No blow, no clear and no move."""
        return not self.fight_blows and not self.fight_record_clear and not self.learned_set

    def merge(self, other: FightRecordPatch) -> FightRecordPatch:
        """Blows and moves concatenate; a clear in either side stays."""
        if not other or other.is_noop():
            return self
        return FightRecordPatch(entity_id=self.entity_id, fight_blows=self.fight_blows + other.fight_blows,
                                fight_record_clear=self.fight_record_clear or other.fight_record_clear, learned_set=self.learned_set + other.learned_set)

    def apply(self, entity: "EntityState", changes: Dict[str, Any]) -> None:
        """Stages the combat component with its new record (only when the record changed)."""
        combat = changes.get("combat", entity.combat)
        record = None if self.fight_record_clear else combat.fight_record
        for blow in self.fight_blows:
            record = _with_blow(record, blow, self.entity_id, _fled_from(entity, blow.attacker_id))
        if record is not None:  # a cleared record keeps no move: the fight is over
            for move in self.learned_set:
                record = _with_move(record, move)
        if record is not combat.fight_record:
            changes["combat"] = replace(combat, fight_record=record)


@dataclass(frozen=True, slots=True)
class LearnedRatingPatch(ComponentPatch):
    """The only writer of self_model.knowledge.learned. Built after SelfModelPatch, so it writes onto the staged bundle; the last write of a key wins."""
    learned_set: Tuple[Any, ...] = ()

    def is_noop(self) -> bool:
        """True when the fight taught nothing."""
        return not self.learned_set

    def merge(self, other: LearnedRatingPatch) -> LearnedRatingPatch:
        """Both sets of moves in order, so the later write of a key wins."""
        if not other or other.is_noop():
            return self
        return LearnedRatingPatch(entity_id=self.entity_id, learned_set=self.learned_set + other.learned_set)

    def apply(self, entity: EntityState, changes: Dict[str, Any]) -> None:
        """Write each move's rating under its key onto the staged self model."""
        if not self.learned_set:
            return
        bundle = changes.get("self_model", entity.self_model)
        ratings = {move.rating.key: move.rating for move in self.learned_set}
        changes["self_model"] = bundle.with_learned({**bundle.knowledge.learned, **ratings})


def _dies_this_tick(upd: Optional[EntityUpdate]) -> bool:
    return upd is not None and upd.combat is not None and upd.combat.alive_set is False


def _present(entity: "Optional[EntityState]") -> bool:
    return entity is not None and entity.combat.alive and entity.lifecycle.active


def _carried_blows(update: "StateUpdate") -> List["FightBlow"]:
    """This tick's blows in defender-id order, each taken from its defender's CombatUpdate only (where the resolve sites put it)."""
    blows: List["FightBlow"] = []
    for e_id in sorted(update.entity_updates):
        com = update.entity_updates[e_id].combat
        if com is not None:
            blows.extend(b for b in com.fight_blows if b.defender_id == e_id)
    return blows


def _route(update: "StateUpdate", entity_updates: Dict[int, EntityUpdate]) -> Dict[int, List["FightBlow"]]:
    """Each blow carried on its defender's CombatUpdate, appended to both bodies' EntityUpdate.fight_blows (in entity_updates), except a body that dies
    this tick. Returns the routed blows by body (a body in it is still fighting this tick)."""
    routed: Dict[int, List["FightBlow"]] = {}
    for blow in _carried_blows(update):
        for body_id in (blow.defender_id, blow.attacker_id):
            if not _dies_this_tick(entity_updates.get(body_id)):
                routed.setdefault(body_id, []).append(blow)
    for body_id in sorted(routed):
        prior = entity_updates.get(body_id) or EntityUpdate(entity_id=body_id)
        entity_updates[body_id] = replace(prior, fight_blows=prior.fight_blows + tuple(routed[body_id]))
    return routed


def _close(body: "EntityState", record: FightRecord, upd: Optional[EntityUpdate], fighting: bool, state: "AuthoritativeState") -> Optional[EntityUpdate]:
    """The body's update after the close check of its open ``record`` (module docstring, step 2), or None when its fight goes on."""
    prior = upd or EntityUpdate(entity_id=body.id)
    if not _present(body) or _dies_this_tick(upd):
        return replace(prior, fight_record_clear=True)
    if fighting:
        return None
    s = progression_settings()
    quiet = state.tick - record.last_blow_tick >= s.fight_quiet_ticks
    if not quiet and any(_present(state.entities.get(o.opponent_id)) for o in record.opponents):
        return None
    grant = fight_xp(record, s)
    transfers = list(prior.resource_transfers)
    if grant.amount > 0:
        transfers.append(ResourceTransferIntent(source_id=f"fight:{body.id}:{record.started_tick}", source_kind="COMBAT", transfer_kind=FIGHT_XP,
                                                xp_reward=grant.amount, is_group_required=False, xp_grant=grant))
    return replace(prior, fight_record_clear=True, resource_transfers=transfers)


def _projected(body: "EntityState", blows: List["FightBlow"]) -> Optional[FightRecord]:
    """The body's open fight as apply will leave it: the record in state plus this tick's routed blows."""
    record = body.combat.fight_record
    for blow in blows:
        record = _with_blow(record, blow, body.id, False)  # a projection for learning, never stored: it starts no count
    return record


def _learn(state: "AuthoritativeState", entity_updates: Dict[int, EntityUpdate], routed: Dict[int, List["FightBlow"]]) -> bool:
    """Adds each living body's learned danger moves to its update (kind_experience.learned_moves); True when any body learned."""
    records: Dict[int, FightRecord] = {}
    quiet_ticks = progression_settings().fight_quiet_ticks
    for body_id in sorted(state.entities):
        body = state.entities[body_id]
        if not _present(body) or _dies_this_tick(entity_updates.get(body_id)):
            continue
        record = _projected(body, routed.get(body_id, []))
        # A fight that has been quiet long enough closes this tick and teaches nothing more.
        if record is not None and state.tick - record.last_blow_tick < quiet_ticks:
            records[body_id] = record
    moves = learned_moves(state, entity_updates, records, routed)
    for body_id, learned in moves.items():
        prior = entity_updates.get(body_id) or EntityUpdate(entity_id=body_id)
        entity_updates[body_id] = replace(prior, learned_set=prior.learned_set + learned)
    return bool(moves)


class FightRecordPhase:
    """Routes blows and closes fights (module docstring)."""

    @staticmethod
    def resolve(state: "AuthoritativeState", update: "StateUpdate") -> "StateUpdate":
        """This tick's update with the blows routed, the decisive encounters learned and every ended fight closed."""
        entity_updates: Dict[int, EntityUpdate] = dict(update.entity_updates)
        routed = _route(update, entity_updates)
        changed = bool(routed)
        changed = _learn(state, entity_updates, routed) or changed
        for body_id in sorted(state.entities):
            body = state.entities[body_id]
            record = body.combat.fight_record
            if record is None:
                continue
            closed = _close(body, record, entity_updates.get(body_id), body_id in routed, state)
            if closed is not None:
                entity_updates[body_id] = closed
                changed = True
        return replace(update, entity_updates=entity_updates) if changed else update

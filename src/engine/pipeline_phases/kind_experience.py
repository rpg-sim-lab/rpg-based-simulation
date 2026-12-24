"""What a decisive encounter teaches a body about a species' danger (M1 item 2, TCK-20260913-NO-MECHANISM-RECORDS-PER-ENEMY-KIND-DANGER).

The single writer of EntityUpdate.learned_set, called by FightRecordPhase. It reads the learner's own strength, its open fight and the level it holds; it judges
no fight, mutates nothing and returns typed moves.

- Loss: the damage taken from all opponents of one species in this fight is above ``decisive_hp_fraction`` of the learner's max hp.
- Kill: an opponent dies of combat this tick and the learner's own damage against it in this fight is above that fraction of its max hp. A blow of this
  tick counts only the hp the victim still had when it landed, over all attackers, in the order FightRecordPhase applies them.
- A kill moves the level one down while it is at or above the learner's own power band; a loss one up while it is at or below it.
- One move per species per fight. A loss replaces a kill's move, from the level held before it.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Dict, List, Mapping, Optional, Tuple

from src.cognition.common_knowledge import believed_danger_level
from src.content.power_settings import band_of, power_settings
from src.content.schema import COMMON_KNOWLEDGE_DANGER_LEVELS
from src.core.combat_constants import TERMINAL_COMBAT_OUTCOME_KINDS
from src.core.self_model import LearnedRating
from src.core.update_models.combat import LearnedMove
from src.domains.combat_engagement.power import true_power

if TYPE_CHECKING:
    from src.core.fight import FightOpponent, FightRecord
    from src.core.state import AuthoritativeState, EntityState
    from src.core.update_models.combat import FightBlow
    from src.core.updates import EntityUpdate

DANGER_ASPECT = "danger"
KILLED = "killed"
HURT_BY = "hurt_by"


def _landed(me: int, victim: int, hp: int, blows: Tuple["FightBlow", ...]) -> int:
    """The damage of ``me``'s blows on ``victim`` that found hp left, taking every attacker's blows in their order from ``hp``.

    Blows resolve against start-of-tick hp; the tick's heals and hazard drain come from later phases, so none lands between two blows."""
    left, mine = max(0, hp), 0
    for blow in blows:
        if blow.defender_id != victim:
            continue
        counted = min(blow.damage, left)
        left -= counted
        if blow.attacker_id == me:
            mine += counted
    return mine


def _killed_decisively(me: int, opponent: "FightOpponent", dealt_now: int, state: "AuthoritativeState",
                       updates: Mapping[int, "EntityUpdate"]) -> bool:
    """True when ``opponent`` dies of combat this tick and the learner ``me`` dealt more than ``fraction`` of its max hp to it in this fight.

    ``dealt_now`` is the learner's own raw damage against it this tick, already counted in ``opponent.dealt``."""
    body = state.entities.get(opponent.opponent_id)
    upd = updates.get(opponent.opponent_id)
    if body is None or not body.combat.alive or upd is None or upd.combat is None:
        return False
    if upd.combat.alive_set is not False or upd.combat.outcome_kind not in TERMINAL_COMBAT_OUTCOME_KINDS:
        return False
    # Blow damage is not capped at the target's hp, so this tick's part is replaced by what each blow found left.
    dealt = opponent.dealt - dealt_now + _landed(me, body.id, body.combat.hp, upd.combat.fight_blows)
    return dealt > power_settings().decisive_hp_fraction * body.combat.max_hp


def _moved(outcome: str, level: int, own_band: int) -> int:
    """The level after one decisive encounter: toward what happened, no further than one band from the learner's own."""
    if outcome == KILLED:
        return level - 1 if level >= own_band and level > 0 else level
    return level + 1 if level <= own_band and level < len(COMMON_KNOWLEDGE_DANGER_LEVELS) - 1 else level


def _outcome(prior: Optional[str], lost: bool, killed: bool) -> Optional[str]:
    """What this tick adds to a fight's one move about a species; loss wins."""
    if lost:
        return None if prior == HURT_BY else HURT_BY
    return KILLED if killed and prior is None else None


def _by_species(record: "FightRecord") -> Dict[str, List["FightOpponent"]]:
    """The record's opponents that have a species, grouped by it in the record's order."""
    out: Dict[str, List["FightOpponent"]] = {}
    for opponent in record.opponents:
        if opponent.species is not None:
            out.setdefault(opponent.species, []).append(opponent)
    return out


def _dealt_now(me: int, blows: List["FightBlow"]) -> Dict[int, int]:
    """The damage ``me`` dealt in ``blows``, by defender."""
    out: Dict[int, int] = {}
    for blow in blows:
        if blow.attacker_id == me:
            out[blow.defender_id] = out.get(blow.defender_id, 0) + blow.damage
    return out


def _body_moves(learner: "EntityState", record: "FightRecord", state: "AuthoritativeState", updates: Mapping[int, "EntityUpdate"],
                blows: List["FightBlow"]) -> Tuple[LearnedMove, ...]:
    rules = power_settings()
    fraction = rules.decisive_hp_fraction
    dealt_now = _dealt_now(learner.id, blows)
    moves: List[LearnedMove] = []
    for species, opponents in _by_species(record).items():
        prior = next((m for m in record.moves if m.subject == species), None)
        # A loss is only crossed by a blow, so a tick with none teaches no loss.
        lost = bool(blows) and sum(o.taken for o in opponents) > fraction * learner.combat.max_hp
        killed = any(_killed_decisively(learner.id, o, dealt_now.get(o.opponent_id, 0), state, updates) for o in opponents)
        outcome = _outcome(None if prior is None else prior.outcome, lost, killed)
        if outcome is None:
            continue
        before = believed_danger_level(learner, species) if prior is None else COMMON_KNOWLEDGE_DANGER_LEVELS.index(prior.level_before)
        after = _moved(outcome, before, band_of(true_power(learner), rules.band_cuts))
        rating = LearnedRating(aspect=DANGER_ASPECT, subject=species, outcome=outcome, tick=state.tick, level=COMMON_KNOWLEDGE_DANGER_LEVELS[after])
        moves.append(LearnedMove(rating=rating, level_before=COMMON_KNOWLEDGE_DANGER_LEVELS[before]))
    return tuple(moves)


def learned_moves(state: "AuthoritativeState", updates: Mapping[int, "EntityUpdate"], records: Mapping[int, "FightRecord"],
                  blows: Mapping[int, List["FightBlow"]]) -> Dict[int, Tuple[LearnedMove, ...]]:
    """The moves of each learner in ``records`` (its fight including this tick's blows), by body id; bodies that learn nothing are left out."""
    out: Dict[int, Tuple[LearnedMove, ...]] = {}
    for body_id in sorted(records):
        moves = _body_moves(state.entities[body_id], records[body_id], state, updates, blows.get(body_id, []))
        if moves:
            out[body_id] = moves
    return out

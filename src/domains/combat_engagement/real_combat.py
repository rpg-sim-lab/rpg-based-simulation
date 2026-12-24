"""This tick's real entity-against-entity combat resolutions, read from the tick's own update. A pure read, shared by the witnessed-combat step and the danger reports."""
from __future__ import annotations

from typing import List, Optional, Tuple

from src.core.updates import StateUpdate

# outcome_kind values that never represent a real entity-vs-entity combat resolution, even when
# a CombatUpdate carries an attacker_id. Mirrors src/observability/event_extractor.py's own
# `_NON_COMBAT_OUTCOME_KINDS` check by value, not by import: src/domains/ may not import
# src/observability/ outside a small pinned allowlist this module is not on
# (tests/architecture/test_phase18_import_boundaries.py) -- the *value* is the real, shared
# contract (both CombatUpdate.outcome_kind values), not the module that first checked it.
_NON_COMBAT_OUTCOME_KINDS = ("HAZARD", "REJECTED")


def real_combat_pairs(tick_update: Optional[StateUpdate]) -> List[Tuple[int, int]]:
    """
    Real (defender_id, attacker_id) pairs from this tick's own combat resolution, per Sec 13.7:
    "combat-resolution SimulationEvents already carry participant entity_id/target_id and a tick"
    -- read directly from the real CombatUpdate this tick's action_routing already produced,
    rather than waiting for a downstream event (no new event field, matching the spec's own
    citation that positions and participant ids already exist on state the phase already has).
    """
    pairs: List[Tuple[int, int]] = []
    if tick_update is None:
        return pairs
    for defender_id, e_upd in tick_update.entity_updates.items():
        combat_upd = getattr(e_upd, "combat", None)
        if combat_upd is None:
            continue
        attacker_id = getattr(combat_upd, "attacker_id", None)
        outcome_kind = getattr(combat_upd, "outcome_kind", None)
        if attacker_id is None or outcome_kind in _NON_COMBAT_OUTCOME_KINDS:
            continue
        pairs.append((defender_id, attacker_id))
    return pairs

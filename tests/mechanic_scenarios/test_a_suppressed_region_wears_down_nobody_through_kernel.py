"""A suppressed region changes no body's attack, defence, speed or readiness (TCK-20261225-A-SUPPRESSED-REGION-NO-LONGER-WEARS-DOWN-THE-BODIES-IN-IT).

Every region of one world is given an owner and switched to suppressed; the control is the same world, owner and all, with suppression off.
"""
from __future__ import annotations

import shutil
import uuid
from dataclasses import replace
from pathlib import Path
from typing import Dict, Tuple

from src.ai.goals.kind_group import is_person
from src.core.enums import Faction
from src.observability.reporting.artifact_repository import RunArtifactRepository
from tools.test_architecture.rpg_gate_run import build_kernel

OWNER = Faction(1)  # its people and beasts are the defenders; factions 2 and 3 are strangers
TICKS = 25  # past two town passes and, at tick 0, the readiness drain's first chance


def _stats_by_tick(suppressed: bool) -> Tuple[list, Dict[int, Tuple[bool, bool]]]:
    """Per tick ``{id: (atk, def, speed, readiness)}``, and per body (stranger to the owner, a person)."""
    run_id = f"suppression_{uuid.uuid4().hex[:8]}"
    kernel = build_kernel("frontier_living_world", 42, run_id)
    try:
        state = kernel.state
        regions = {r_id: replace(r, owner_faction_id=OWNER, suppression_active=suppressed) for r_id, r in state.regions.items()}
        object.__setattr__(state, "regions", regions)
        bodies = {e.id: (e.identity.faction != OWNER, is_person(e)) for e in state.entities.values()}
        seen = []
        for _ in range(TICKS):
            kernel.tick_once()
            seen.append({e.id: (e.combat.atk, e.combat.def_stat, e.combat.speed, e.combat.readiness) for e in kernel.state.entities.values()})
        assert all(r.suppression_active is suppressed for r in kernel.state.regions.values())  # the stage held for the whole run
    finally:
        kernel.shutdown()
        shutil.rmtree(Path(RunArtifactRepository().resolve_path(run_id, "manifest")).parent, ignore_errors=True)
    return seen, bodies


def test_attack_defence_speed_and_readiness_are_as_outside_for_every_body():
    outside, bodies = _stats_by_tick(False)
    inside, _ = _stats_by_tick(True)
    assert set(bodies.values()) == {(True, True), (True, False), (False, True), (False, False)}  # stranger and defender, person and not
    assert inside == outside

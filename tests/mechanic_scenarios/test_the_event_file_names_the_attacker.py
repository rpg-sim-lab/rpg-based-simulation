"""A fight run through the real kernel writes an event file that names the attacker as well as the defender.

`mechanic_scenario_combat_judgement_withdrawal` is one goblin and one orc. The goblin is ordered to attack;
the control differs only in where the orc stands, out of the goblin's reach."""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Tuple

import pytest

from src.core.state import AuthoritativeState, TaskComponent
from src.observability.reporting.artifact_repository import RunArtifactRepository
from tests.helpers.scenario import Arm, Stage, compile_world, run_with_control

pytestmark = [pytest.mark.usefixtures("blows_land_at_once")]  # what the event names, not a swing's time

WORLD_ID = "mechanic_scenario_combat_judgement_withdrawal"
GOBLIN_ID = 1
ORC_ID = 2


def _goblin_attacks(orc_at: Tuple[float, float]) -> Stage:
    def stage(state: AuthoritativeState) -> AuthoritativeState:
        goblin = state.entities[GOBLIN_ID]
        orc = state.entities[ORC_ID]
        # Sturdy enough to outlive the orc's heavy strike of the same tick, so its own blow still counts.
        goblin = replace(goblin, navigation=replace(goblin.navigation, position=(0.0, 0.0)), combat=replace(goblin.combat, hp=200, max_hp=200),
                         task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": ORC_ID}))
        # The orc strikes back only at a body that struck it (no attack on sight): a blow already landed, which it feels would kill it, so it does
        # not flee. At thirty tiles the goblin is out of reach and the same blow engages nobody.
        orc = replace(orc, navigation=replace(orc.navigation, position=orc_at),
                      combat=replace(orc.combat, last_hit_tick=state.tick - 1, last_attacker_id=GOBLIN_ID, last_hit_attackers=(GOBLIN_ID,),
                                     last_hit_damages=(orc.combat.hp,), last_hit_damage=orc.combat.hp))
        return replace(state, entities={**state.entities, GOBLIN_ID: goblin, ORC_ID: orc})

    return stage


def test_the_event_file_names_the_attacker(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    run_roots = []
    original_init = RunArtifactRepository.__init__

    def own_run_root(self: RunArtifactRepository, base_dir: str = "data/runs") -> None:
        run_roots.append(tmp_path / f"runs_{len(run_roots)}")
        original_init(self, str(run_roots[-1]))

    monkeypatch.setattr(RunArtifactRepository, "__init__", own_run_root)

    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        goblin, orc = state.entities[GOBLIN_ID], state.entities[ORC_ID]
        apart = abs(goblin.navigation.position[0] - orc.navigation.position[0])
        assert goblin.combat.alive and orc.combat.alive and orc.combat.hp == orc.combat.max_hp, f"setup ({arm})"
        assert apart == (1.0 if arm == "treatment" else 30.0), f"setup ({arm})"
        return True

    run_with_control(lambda: compile_world(WORLD_ID), ticks=1, observe=lambda state: None,
                     stage_treatment=_goblin_attacks((1.0, 0.0)), stage_control=_goblin_attacks((30.0, 0.0)),
                     check_setup=check_setup)

    treatment, control = (
        [json.loads(line) for path in sorted(root.glob("*/simulation_events.jsonl"))
         for line in path.read_text(encoding="utf-8").splitlines()]
        for root in run_roots
    )
    engaged = [row for row in treatment if row["event_type"] == "combat_engagement_started"]

    # The orc strikes back on the same tick, so each body is once the defender and each row names the other one.
    sides = sorted((row["entity_id"], row.get("target_id")) for row in engaged)
    assert sides == [(GOBLIN_ID, ORC_ID), (ORC_ID, GOBLIN_ID)]
    assert not [row for row in control if row["event_type"] == "combat_engagement_started"]
    assert all(row["target_id"] is not None for row in treatment + control if "target_id" in row)

"""A mechanic scenario runs through the shared runner (tests/helpers/scenario.py): a file under ``tests/mechanic_scenarios/`` that calls ``Kernel`` itself fails
unless it is listed in ``KNOWN_SELF_BUILT`` with its reason. The list may only get shorter: a row whose file is gone or no longer builds a kernel fails too.
The rules a scenario follows are in ``tests/mechanic_scenarios/README.md``.

The scan reads each file's syntax tree for a call of ``Kernel`` by name, as an attribute or under an import alias.
Known limit: a helper outside the folder that builds the kernel is not seen.
"""
from __future__ import annotations

import ast
from pathlib import Path
from typing import List

REPO = Path(__file__).resolve().parents[2]
SCENARIOS = Path("tests") / "mechanic_scenarios"

OLDER = "older than the shared runner's governor setting"
HELD_STILL = "the wolf is held still by editing the state each tick, to show that a predator which does not move is no approach"

KNOWN_SELF_BUILT = {
    "tests/mechanic_scenarios/test_a_border_dispute_starts_no_fight_from_a_distance.py": OLDER,
    "tests/mechanic_scenarios/test_a_council_town_refuses_an_orc_and_pays_its_own_through_kernel.py": OLDER,
    "tests/mechanic_scenarios/test_act_proposal_origin_rule_through_the_real_tick.py": OLDER,
    "tests/mechanic_scenarios/test_action_pacing_readiness_gate.py": OLDER,
    "tests/mechanic_scenarios/test_aging_death_value_differential.py": OLDER,
    "tests/mechanic_scenarios/test_an_answered_cry_is_kept_when_the_report_list_is_full.py": OLDER,
    "tests/mechanic_scenarios/test_belief_cycle_lead_staleness.py": OLDER,
    "tests/mechanic_scenarios/test_camp_respawn_has_a_personality_through_the_real_tick.py": OLDER,
    "tests/mechanic_scenarios/test_causal_spatial_memory_gated_visit_tracking.py": OLDER,
    "tests/mechanic_scenarios/test_cognition_capacity_fatigue_lead_trim.py": OLDER,
    "tests/mechanic_scenarios/test_combat_attributes_real_fight_outcome_value_differential.py": OLDER,
    "tests/mechanic_scenarios/test_combat_death_trace_encounterability.py": OLDER,
    "tests/mechanic_scenarios/test_combat_engage_objective_kind_through_kernel.py": OLDER,
    "tests/mechanic_scenarios/test_combat_judgement_withdrawal.py": OLDER,
    "tests/mechanic_scenarios/test_combat_resolution_damage_value_differential.py": OLDER,
    "tests/mechanic_scenarios/test_conflict04_fighter_holds_between_blows.py": OLDER,
    "tests/mechanic_scenarios/test_conflict04_movement_layer.py": OLDER,
    "tests/mechanic_scenarios/test_decided_flight_holds_and_resolved_goals_do_not_pull.py": HELD_STILL,
    "tests/mechanic_scenarios/test_decision32_notice_and_decide.py": OLDER,
    "tests/mechanic_scenarios/test_emotion_near_death_hardening.py": OLDER,
    "tests/mechanic_scenarios/test_entity_death_authority_boundary.py": OLDER,
    "tests/mechanic_scenarios/test_entity_role_level_up_branch_value_differential.py": OLDER,
    "tests/mechanic_scenarios/test_entity_target_navigation_tracks_live_position_through_kernel.py": OLDER,
    "tests/mechanic_scenarios/test_evolution_xp_reward_value_differential.py": OLDER,
    "tests/mechanic_scenarios/test_forage_loop_wild_food.py": OLDER,
    "tests/mechanic_scenarios/test_grazing_on_plant_cover.py": OLDER,
    "tests/mechanic_scenarios/test_guild_join_through_kernel.py": OLDER,
    "tests/mechanic_scenarios/test_hungry_wolf_meets_a_wounded_person.py": OLDER,
    "tests/mechanic_scenarios/test_hunting_kill_to_meat.py": OLDER,
    "tests/mechanic_scenarios/test_level_up_split_follows_bravery_through_the_real_tick.py": OLDER,
    "tests/mechanic_scenarios/test_natural_aging_old_age_dispatch.py": OLDER,
    "tests/mechanic_scenarios/test_near_wild_is_survivable_deep_wild_is_not.py": OLDER,
    "tests/mechanic_scenarios/test_newborn_first_decision_through_the_kernel.py": OLDER,
    "tests/mechanic_scenarios/test_passive_death_cause_and_rebirth_defeat_lifecycle.py": OLDER,
    "tests/mechanic_scenarios/test_perception_pipeline_wiring.py": OLDER,
    "tests/mechanic_scenarios/test_plant_eater_graze_and_avoid.py": OLDER,
    "tests/mechanic_scenarios/test_quest_generation_sourcing_orphan_calibration.py": OLDER,
    "tests/mechanic_scenarios/test_region_lead_is_walked_and_searched_through_kernel.py": OLDER,
    "tests/mechanic_scenarios/test_same_tick_kill_survives_victim_action.py": OLDER,
    "tests/mechanic_scenarios/test_self_model_and_knowledge_model_gated_dormancy.py": OLDER,
    "tests/mechanic_scenarios/test_sleep_debt_collapse.py": OLDER,
    "tests/mechanic_scenarios/test_sleep_pull_nearest_open_way.py": OLDER,
    "tests/mechanic_scenarios/test_starvation_over_days.py": OLDER,
    "tests/mechanic_scenarios/test_strategic_intelligence_detour_resolution.py": OLDER,
    "tests/mechanic_scenarios/test_succession_heir_selection_value_differential.py": OLDER,
    "tests/mechanic_scenarios/test_temporal_pressure_gated_dormancy.py": OLDER,
    "tests/mechanic_scenarios/test_town_answers_an_attack.py": OLDER,
    "tests/mechanic_scenarios/test_treasury_upkeep_pays_a_town_wage.py": OLDER,
}


def calls_kernel(source: str) -> bool:
    tree = ast.parse(source)
    names = {"Kernel"} | {alias.asname for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
                          for alias in node.names if alias.name == "Kernel" and alias.asname}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if isinstance(node.func, ast.Name) and node.func.id in names:
            return True
        if isinstance(node.func, ast.Attribute) and node.func.attr == "Kernel":
            return True
    return False


def scan(repo: Path = REPO) -> List[str]:
    return sorted(path.relative_to(repo).as_posix() for path in (repo / SCENARIOS).rglob("*.py")
                  if calls_kernel(path.read_text(encoding="utf-8")))


def new_offenders(found: List[str], known: dict) -> List[str]:
    return [f for f in found if f not in known]


def stale_rows(found: List[str], known: dict) -> List[str]:
    return [f for f in known if f not in found]


def test_the_known_list_is_sorted_and_every_row_has_a_reason():
    assert list(KNOWN_SELF_BUILT) == sorted(KNOWN_SELF_BUILT)
    assert all(reason.strip() for reason in KNOWN_SELF_BUILT.values())


def test_no_new_scenario_file_builds_its_own_kernel():
    new = new_offenders(scan(), KNOWN_SELF_BUILT)
    assert not new, f"use run_scenario or run_with_control (tests/helpers/scenario.py), or list the file with its reason: {new}"


def test_the_known_list_holds_only_files_that_still_build_their_own_kernel():
    stale = stale_rows(scan(), KNOWN_SELF_BUILT)
    assert not stale, f"deleted or converted: remove from KNOWN_SELF_BUILT: {stale}"


# ---- planted cases
def _plant(repo: Path, name: str, source: str) -> str:
    path = repo / SCENARIOS / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")
    return path.relative_to(repo).as_posix()


def test_planted_every_form_of_the_call_is_a_new_offender(tmp_path):
    planted = [
        _plant(tmp_path, "test_by_name.py", "from src.engine.kernel import Kernel\nKernel(profile=p, state=s, rng=r)\n"),
        _plant(tmp_path, "test_by_attribute.py", "from src.engine import kernel\nkernel.Kernel(profile=p)\n"),
        _plant(tmp_path, "sub/test_by_alias.py", "from src.engine.kernel import Kernel as Engine\ndef run():\n    return Engine(profile=p)\n"),
    ]
    _plant(tmp_path, "test_uses_the_runner.py", "from src.engine.kernel import Kernel\ndef read(k: Kernel) -> None:\n    run_scenario(s, ticks=1)\n")
    assert new_offenders(scan(tmp_path), {}) == sorted(planted)


def test_planted_a_listed_file_passes_and_a_row_that_no_longer_applies_is_stale(tmp_path):
    listed = _plant(tmp_path, "test_listed.py", "Kernel(profile=p)\n")
    converted = _plant(tmp_path, "test_converted.py", "run_scenario(s, ticks=1)\n")
    known = {converted: OLDER, listed: OLDER, "tests/mechanic_scenarios/test_deleted.py": OLDER}
    found = scan(tmp_path)
    assert new_offenders(found, known) == []
    assert stale_rows(found, known) == [converted, "tests/mechanic_scenarios/test_deleted.py"]

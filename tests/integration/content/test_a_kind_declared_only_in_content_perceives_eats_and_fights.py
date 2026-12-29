"""The content-alone probe (roadmap 12.5 done item 1): a kind declared only in content perceives, eats and fights by its declarations.

The kind, its body, its faction and its archetype are written into a temporary copy of ``data/content`` that the kernel is pointed at; nothing under
``src/`` names it. Its body is built by the same resolver, contract and factory a compiled world uses. Each behaviour is read from typed records: the
perception gate's ``PerceptionResult``, the body's hunger and carried meat, and the struck body's hit record with the attacker's open ``FightRecord``.
Each control removes one declaration or moves one body out of sight.
"""
from __future__ import annotations

import shutil
from dataclasses import dataclass, replace
from pathlib import Path
from typing import List, Optional

import pytest
import yaml

from src.content import terrain_cost, warmup
from src.content.paths import ContentPathConfig
from src.content.resolver import EntityArchetypeResolver
from src.content_semantics import faction
from src.core.state import AuthoritativeState, EntityState
from src.engine import behavior_consumers
from src.engine.power_judgement import judge_power
from src.entities.archetype_factory import ArchetypeEntityFactory, EntitySpawnContext
from src.entities.contract_builder import resolved_archetype_to_contract
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_state
from tests.helpers.scenario import ScenarioRun, run_scenario

pytestmark = [pytest.mark.domain("content"), pytest.mark.level("integration")]

KIND, BODY, BAND, ARCHETYPE, POUCH = "thornling", "thornling_body", "thornling_band", "thornling_forager", "thornling_pouch"
OTHER = "village_worker"  # a shipped town_council human
MEAT, PIECES = "raw_meat", 2
THORN_ID, OTHER_ID = 1, 2
HUNGRY = 85.0
NEAR, FAR = 1.0, 40.0  # tiles between the two bodies
TICKS = 60  # a lone idle body decides every 20 ticks
DIET, ALIGNMENT = ["meat"], "invader"


def _append(path: Path, record: dict) -> None:
    data = yaml.safe_load(path.read_text())
    (data["items"] if isinstance(data, dict) else data).append(record)
    path.write_text(yaml.safe_dump(data, sort_keys=False))


def _declare(root: Path, diet: List[str], alignment: str) -> None:
    """The test kind's declarations, and nothing else, added to the content copy at ``root``."""
    _append(root / "living" / "body_models.yaml", {
        "id": BODY, "display_name": "Thornling Body", "traits": ["humanoid", "tool_user"], "movement_modes": ["walk"],
        "equipment_slots": ["weapon"], "size": "medium", "diet": diet, "edible_as": ["meat"], "meat_yield": 2})
    _append(root / "living" / "species.yaml", {
        "id": KIND, "display_name": "Thornling", "body_model": BODY, "need_profile": "carnivore_survival",
        "sense_profile": "normal_humanoid_senses", "active_peak_hour": 12, "rhythm_strength": 0.0, "walk_ticks": 1.25,
        "cognition_profile": "practical_humanoid", "drive_profile": "opportunistic_raider", "intelligence_tier": "high",
        "natural_traits": ["humanoid", "tool_user"]})
    _append(root / "social" / "factions.yaml", {
        "id": BAND, "display_name": "Thornling Band", "alignment_bucket": alignment, "influence_role": "challenger",
        "common_species": [KIND], "legacy_engine_bucket": "MONSTER_HORDE"})
    _append(root / "entities" / "inventory_profiles.yaml", {"id": POUCH, "starting_items": {MEAT: PIECES}, "starting_gold": 0.0})
    _append(root / "entities" / "entity_archetypes.yaml", {
        "id": ARCHETYPE, "display_name": "Thornling Forager", "species": KIND, "faction": BAND, "role": "scout",
        "stat_profile": "orc_brute_base", "combat_profile": "opportunist_raider", "cognition_profile": "practical_humanoid",
        "drive_profile": "opportunistic_raider", "inventory_profile": POUCH, "traits": ["humanoid", "tool_user"], "defend_weight": 0.0})


@pytest.fixture
def install(tmp_path, monkeypatch):
    """Point the warmup at a content copy holding the declarations; what is installed now comes back after the test."""
    for module, name in ((behavior_consumers, "_catalog"), (behavior_consumers, "_perception_gate"), (behavior_consumers, "_pressure_resolver"),
                         (faction, "_semantics_service_cache"), (terrain_cost, "_terrain_cache")):
        monkeypatch.setattr(module, name, getattr(module, name))

    def apply(arm: str, *, diet: Optional[List[str]] = None, alignment: str = ALIGNMENT) -> None:
        root = tmp_path / arm
        shutil.copytree("data/content", root)
        _declare(root, DIET if diet is None else diet, alignment)
        monkeypatch.setattr(warmup, "ContentPathConfig", lambda: ContentPathConfig(content_root=str(root)))
        warmup.ContentWarmupService.warmup()

    return apply


def _body(body_id: int, archetype_id: str, x: float) -> EntityState:
    """One body of the archetype, by the spawner's own two steps (resolve, then build)."""
    contract = resolved_archetype_to_contract(EntityArchetypeResolver(behavior_consumers.get_catalog()).resolve(archetype_id))
    return ArchetypeEntityFactory().build_entity(body_id, contract, EntitySpawnContext(position=(x, 0.0)), seed=42)


def _hungry(body: EntityState, hunger: float) -> EntityState:
    return replace(body, biological=replace(body.biological, hunger=hunger))


def _world(*bodies: EntityState) -> AuthoritativeState:
    return make_state(entities=bodies, tick=1, seed=42, world_time=DAY_WORLD_TIME)


@dataclass(frozen=True)
class _Seen:
    hunger: float
    meat: int
    other_hit_by: Optional[int]
    fighting: bool


def _look(state: AuthoritativeState) -> _Seen:
    thorn, other = state.entities[THORN_ID], state.entities.get(OTHER_ID)
    return _Seen(thorn.biological.hunger, sum(s.quantity for s in thorn.inventory.items if s.item_id == MEAT),
                 None if other is None else other.combat.last_attacker_id, thorn.combat.fight_record is not None)


def _run(state: AuthoritativeState) -> ScenarioRun:
    return run_scenario(state, ticks=TICKS, observe=_look, trace=_look)


def test_the_kind_is_named_nowhere_under_src():
    named = [str(p) for p in Path("src").rglob("*") if p.is_file() and "__pycache__" not in p.parts
             and KIND.encode() in p.read_bytes().lower()]
    assert not named, named


def test_it_perceives_by_its_declared_senses(install):
    install("treatment")

    def sight(distance: float):
        thorn, other = _body(THORN_ID, ARCHETYPE, 10.0), _body(OTHER_ID, OTHER, 10.0 + distance)
        return behavior_consumers.get_perception_gate().can_perceive(
            thorn, behavior_consumers.get_entity_signals(other, 1), {"distance": distance, "reach": distance, "night": False})

    near, far = sight(NEAR + 4.0), sight(FAR)
    assert near.perceived and near.profile_source == "normal_humanoid_senses", near
    assert not far.perceived, far


@pytest.mark.parametrize("arm,diet", [("treatment", DIET), ("control", [])], ids=["meat_in_its_diet", "no_diet"])
def test_it_eats_by_its_declared_diet(install, arm, diet):
    install(arm, diet=diet)
    thorn = _hungry(_body(THORN_ID, ARCHETYPE, 10.0), HUNGRY)
    assert _look(_world(thorn)).meat == PIECES and thorn.biological.hunger == HUNGRY

    trace = _run(_world(thorn)).trace

    ate = any(s.meat < PIECES and s.hunger < HUNGRY for s in trace)
    if diet:
        assert ate, f"no meal in {TICKS} ticks: {trace[-1]}"
    else:
        assert not ate and all(s.meat == PIECES for s in trace), f"it ate with nothing in its diet: {trace[-1]}"


@pytest.mark.parametrize("arm,alignment,distance", [
    ("treatment", ALIGNMENT, NEAR),
    ("control_alignment", "neutral", NEAR),
    ("control_out_of_sight", ALIGNMENT, FAR),
], ids=["hostile_and_near", "neutral_alignment", "hostile_out_of_sight"])
def test_it_fights_by_its_declared_alignment(install, arm, alignment, distance):
    install(arm, alignment=alignment)
    thorn, other = _body(THORN_ID, ARCHETYPE, 10.0), _body(OTHER_ID, OTHER, 10.0 + distance)
    assert thorn.combat.alive and other.combat.alive and other.combat.last_attacker_id is None and thorn.combat.fight_record is None
    state = _world(thorn, other)
    assert judge_power(thorn, other, state).can_overcome, "it must judge it can beat the worker, or it never starts the fight"

    trace = _run(state).trace

    struck = any(s.other_hit_by == THORN_ID and s.fighting for s in trace)
    if arm == "treatment":
        assert struck, f"it never struck in {TICKS} ticks: {trace[-1]}"
    else:
        assert not any(s.other_hit_by == THORN_ID for s in trace), f"it attacked: {trace[-1]}"

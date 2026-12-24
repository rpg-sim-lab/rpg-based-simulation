"""The content is the only source of an item's price and weight (TCK-20261223-THE-ITEM-CODE-HOLDS-NO-SECOND-TABLE-OF-VALUES)."""
from __future__ import annotations

import dataclasses
import subprocess
import sys
from pathlib import Path

import pytest

from src.core.items import ItemRegistry
from src.core.modes import RuntimeContentMode
from src.core.registries import seed_phase1_content

REPO = Path(__file__).resolve().parents[3]

# A process that builds a state by hand, with observability off, and never compiles a world. No conftest is involved.
HAND_BUILT_RUN = """
import os
os.environ["SIM_OBS_MODE"] = "OFF"
from src.engine.kernel import Kernel
from src.core.items import ItemRegistry
from src.systems.economy_systems.market import MarketSystem
before = (len(ItemRegistry._items), MarketSystem.get_item_base_value("iron_ore"), ItemRegistry.get("iron_ore").weight)
from src.config.profiles import HardwareClass, RuntimeProfile
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState
from src.platform.rng import DeterministicRNG
profile = RuntimeProfile(name="hand-built", hardware_class=HardwareClass.CLASS_B, max_ram_mb=2048, max_cpu_percent=100.0, max_worker_count=0,
                         max_queue_depth=2000, max_replay_buffer_kb=0, max_observability_budget_percent=0.0, max_tick_budget_ms=500.0)
body = V2EntityBuilder(1).kind("human").properties({"species_id": "human"}).location(5.0, 5.0).inventory(gold=5).build()
kernel = Kernel(profile=profile, state=AuthoritativeState(tick=0, seed=42, entities={1: body}), rng=DeterministicRNG(42),
                flags={"no_frame_pacing": True, "audit_mode": True})
kernel.tick_once()
after = (len(ItemRegistry._items), MarketSystem.get_item_base_value("iron_ore"), ItemRegistry.get("iron_ore").weight)
print("RESULT", kernel.state.tick, before == after, before)
"""


def _child(code: str) -> str:
    done = subprocess.run([sys.executable, "-B", "-c", code], cwd=REPO, capture_output=True, text=True, timeout=300)
    assert "RESULT" in done.stdout, done.stderr[-2000:]
    return done.stdout.split("RESULT", 1)[1].strip()


def test_the_item_module_alone_knows_no_item() -> None:
    assert _child("from src.core.items import ItemRegistry\nprint('RESULT', len(ItemRegistry._items))") == "0"


def test_an_empty_bootstrap_leaves_an_empty_table_and_brings_nothing_back() -> None:
    assert ItemRegistry.get("iron_ore") is not None
    ItemRegistry.bootstrap({})
    assert ItemRegistry._items == {}


def test_a_hand_built_run_has_the_content_values_before_its_state_is_built() -> None:
    """The kernel import loads the content. Before, 19 items of the class body stood there until the kernel was constructed (iron ore 1 gold)."""
    content = ItemRegistry.get("iron_ore")
    assert content is not None
    assert _child(HAND_BUILT_RUN) == f"1 True ({len(ItemRegistry._items)}, {float(content.value)}, {content.weight})"


@pytest.mark.parametrize("item_id, name, number", [
    ("rusted_sword", "atk_bonus", 3), ("wooden_staff", "atk_bonus", 5), ("basic_bow", "atk_bonus", 4), ("iron_sword", "atk_bonus", 10),
    ("hunter_blade", "atk_bonus", 14), ("apprentice_staff", "atk_bonus", 7), ("leather_armor", "def_bonus", 5), ("small_potion", "heal_amount", 50),
])
def test_the_eight_numbers_the_item_code_still_sets_are_unchanged(item_id: str, name: str, number: int) -> None:
    """Fallback and content both go through this code, so comparing them cannot see a changed number; this pin can."""
    item = ItemRegistry.get(item_id)
    assert item is not None and item.properties[name] == number


def test_the_fallback_items_equal_the_content_in_every_field() -> None:
    """Without a content folder a process gets the 20 fallback rows: the content's values, and fewer items."""
    content = {item_id: dataclasses.asdict(item) for item_id, item in ItemRegistry._items.items()}
    seed_phase1_content(None, mode=RuntimeContentMode.LEGACY_FALLBACK)
    fallback = {item_id: dataclasses.asdict(item) for item_id, item in ItemRegistry._items.items()}
    assert len(fallback) == 20
    assert fallback == {item_id: content[item_id] for item_id in fallback}
    assert {"steel_sword", "stone", "ancient_core"} <= content.keys() - fallback.keys()

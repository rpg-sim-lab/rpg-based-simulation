"""TCK-20261007-COMPILED-ENTITIES-GET-DEFAULT-NEED-AND-DRIVE-PROFILES-WITH-VISIBLE-PROVENANCE, slice 1: a placed body with an archetype carries that row's two profile ids."""
from __future__ import annotations

import pytest

from src.engine.behavior_consumers import get_pressure_resolver
from tests.helpers.scenario import compile_world

pytestmark = [pytest.mark.domain("strategic_cognition"), pytest.mark.level("unit")]

WORLD, SEED = "frontier_living_world", 42


def _placed_with_archetype():
    return [e for e in compile_world(WORLD, SEED).entities.values() if e.identity.properties.get("archetype_id")]


def test_every_placed_body_with_an_archetype_carries_both_ids():
    bodies = _placed_with_archetype()
    assert bodies, "the world places bodies with an archetype"
    missing = {e.identity.properties["archetype_id"] for e in bodies
               if not (e.identity.properties.get("need_profile_id") and e.identity.properties.get("drive_profile_id"))}
    assert not missing


def test_a_placed_body_with_an_archetype_reads_a_caution_above_zero():
    zero = {e.identity.properties["archetype_id"] for e in _placed_with_archetype() if not get_pressure_resolver().caution_safety(e) > 0.0}
    assert not zero

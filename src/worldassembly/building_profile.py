"""Small building helpers of the world-assembly resolvers: the compile-context profile of a catalog entry and the region a module's building is placed in."""
from __future__ import annotations

from typing import Any

from src.worldassembly.models import ResolvedBuildingProfile


def building_profile(bld_def: Any, durability: dict) -> ResolvedBuildingProfile:
    """The compile-context profile of one building catalog entry (the engine durability defaults stand in for a type the catalog lacks)."""
    return ResolvedBuildingProfile(
        hp=bld_def.hp if bld_def else durability["hp"],
        max_hp=bld_def.max_hp if bld_def else durability["max_hp"],
        service_profile_id=bld_def.service_profile_id if bld_def else None,
        starting_gold=bld_def.starting_gold if bld_def else 0,
        starting_stock=dict(bld_def.starting_stock) if bld_def else {},
        shelf_slots=bld_def.shelf_slots if bld_def else None,
        shelf_weight=bld_def.shelf_weight if bld_def else None,
        maintenance_shifts=bld_def.maintenance_shifts if bld_def else 1,
        hires_for_pay=bld_def.hires_for_pay if bld_def else False,
        beds=bld_def.beds if bld_def else 0,
        hosts_guild=bld_def.hosts_guild if bld_def else False,
    )


def building_spawn_region(default_region: str, spec: Any, prefix: str) -> str:
    """The region a module's building is placed in: the module's own region, else where its own first population spawns (item 8 stage 8b: hero_adventurers has no region of its own)."""
    return default_region or next((f"{prefix}{p.spawn_region}" for p in spec.population_recipes if p.spawn_region), "")

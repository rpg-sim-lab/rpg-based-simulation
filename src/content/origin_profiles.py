"""Typed errors and load-time checks of the reproduction and risen profile families (births origin and risen origin).

Imports only content-pipeline modules (TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND).
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from src.content.schema import (
    BIRTH_CHECK_INTERVAL_TICKS,
    ReproductionProfileDefinition,
    RisenProfileDefinition,
    SpeciesDefinition,
)
from src.content.sense_resolution import species_sense_profile

if TYPE_CHECKING:
    from src.content.repository import CatalogRepository


class RisenProfileError(ValueError):
    """A species declares a risen profile it cannot have: it does not exist, names an undeclared source species or archetype, sits on a kind that eats or breeds, or has a body of another species."""


class ReproductionProfileError(ValueError):
    """A species declares a reproduction profile it cannot have: the profile does not exist, or the kind's need profile has no hunger, so "well fed" is undefined."""


def check_reproduction_profiles(repo: "CatalogRepository") -> None:
    """Births are only for kinds that eat (owner B2): refuse, typed, a profile that is missing or sits on a species whose need profile declares no hunger, and a newborn_archetype that is missing, unknown or another species'."""
    for profile_id, profile in repo.reproduction_profiles.items():
        _check_gestation_and_litter(profile_id, profile)
    for species_id, species in repo.species.items():
        profile_id = species.reproduction_profile
        if profile_id is None:
            if species.newborn_archetype is not None:
                raise ReproductionProfileError(f"species {species_id!r} declares newborn_archetype {species.newborn_archetype!r} but no reproduction_profile")
            continue
        if profile_id not in repo.reproduction_profiles:
            raise ReproductionProfileError(f"species {species_id!r} names reproduction profile {profile_id!r}, which is not declared")
        need_profile = repo.need_profiles.get(species.need_profile)
        if need_profile is not None and need_profile.needs.get("hunger") == "none":
            raise ReproductionProfileError(f"species {species_id!r} declares reproduction profile {profile_id!r} but its need profile {species.need_profile!r} has hunger 'none': a kind that does not eat has no births")
        _check_newborn_archetype(repo, species_id, species)


def check_risen_profiles(repo: "CatalogRepository") -> None:
    """Risen is for kinds that do not eat or breed: refuse, typed, a profile that is missing, names an undeclared source species or archetype, sits on a kind that has hunger or a reproduction profile, or whose archetype belongs to another species."""
    for species_id, species in repo.species.items():
        if species.risen_profile is None:
            continue
        profile = repo.risen_profiles.get(species.risen_profile)
        if profile is None:
            raise RisenProfileError(f"species {species_id!r} names risen profile {species.risen_profile!r}, which is not declared")
        _check_risen_kind(repo, species_id, species)
        _check_risen_profile(repo, species.risen_profile, profile, species_id)


def _check_risen_kind(repo: "CatalogRepository", species_id: str, species: SpeciesDefinition) -> None:
    if species.reproduction_profile is not None:
        raise RisenProfileError(f"species {species_id!r} declares both a risen profile and a reproduction profile: one origin per species in M1")
    need_profile = repo.need_profiles.get(species.need_profile)
    if need_profile is not None and need_profile.needs.get("hunger") != "none":
        raise RisenProfileError(f"species {species_id!r} declares risen profile {species.risen_profile!r} but its need profile {species.need_profile!r} has hunger: risen is for kinds that do not eat")


def _check_risen_profile(repo: "CatalogRepository", profile_id: str, profile: RisenProfileDefinition, species_id: str) -> None:
    for source in profile.source_species:
        if source not in repo.species:
            raise RisenProfileError(f"risen profile {profile_id!r} names source species {source!r}, which is not declared")
    archetype = repo.entity_archetypes.get(profile.risen_archetype)
    if archetype is None:
        raise RisenProfileError(f"risen profile {profile_id!r} names risen_archetype {profile.risen_archetype!r}, which is not declared")
    if archetype.species != species_id:
        raise RisenProfileError(f"risen profile {profile_id!r} names risen_archetype {profile.risen_archetype!r}, which belongs to species {archetype.species!r}, not {species_id!r}")


def _check_gestation_and_litter(profile_id: str, profile: "ReproductionProfileDefinition") -> None:
    """A gestation that is not a positive multiple of the births check interval would give a birth tick no check visits; a litter table must be non-empty with sizes >= 1 and weights > 0."""
    if profile.gestation_ticks <= 0 or profile.gestation_ticks % BIRTH_CHECK_INTERVAL_TICKS != 0:
        raise ReproductionProfileError(
            f"reproduction profile {profile_id!r} declares gestation_ticks {profile.gestation_ticks}, which is not a positive multiple of {BIRTH_CHECK_INTERVAL_TICKS}")
    if (profile.mate_gate == "bond") != (profile.min_mutual_sentiment is not None):
        raise ReproductionProfileError(f"reproduction profile {profile_id!r}: mate_gate {profile.mate_gate!r} and min_mutual_sentiment {profile.min_mutual_sentiment!r} disagree (bond needs it, none has none)")
    if not profile.litter_weights:
        raise ReproductionProfileError(f"reproduction profile {profile_id!r} declares an empty litter_weights table")
    for size, weight in profile.litter_weights.items():
        if size < 1 or not weight > 0:
            raise ReproductionProfileError(f"reproduction profile {profile_id!r} litter_weights entry {size}: {weight} needs a size >= 1 and a weight > 0")


def _check_newborn_archetype(repo: "CatalogRepository", species_id: str, species: SpeciesDefinition) -> None:
    archetype_id = species.newborn_archetype
    if archetype_id is None:
        raise ReproductionProfileError(f"species {species_id!r} declares a reproduction profile but no newborn_archetype")
    archetype = repo.entity_archetypes.get(archetype_id)
    if archetype is None:
        raise ReproductionProfileError(f"species {species_id!r} names newborn_archetype {archetype_id!r}, which is not declared")
    if archetype.species != species_id:
        raise ReproductionProfileError(f"species {species_id!r} names newborn_archetype {archetype_id!r}, which belongs to species {archetype.species!r}")
    species_sense_profile(repo, species_id)  # PERC-02: a species that bears newborns resolves a usable sense profile at load (SenseProfileError), before tick 0 in every process

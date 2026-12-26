"""The declared life stages of each species (``life_stages`` in ``data/content/living/species.yaml``), read from the warmed catalog and bound once per catalog object.

A species without the block has no stages. World compile, the catalog spawner, birth and rising refuse a living kind with no species row (``require_species_row``);
the generator does not (tests pin it spawning camp labels with no row)."""
from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

from src.content.common_knowledge_seed import warmed_catalog
from src.core.calendar import TICKS_PER_DAY
from src.core.life_span import LifeOrigin, LifeStages, LifeStagesError, LifeStart, start_of_life
from src.core.species import NON_LIVING_KIND_ALLOWLIST

SPECIES_FILE = "data/content/living/species.yaml"

_BOUND: Optional[Tuple[object, Dict[str, LifeStages]]] = None


def _declared(catalog: Optional[Any] = None) -> Tuple[Any, Dict[str, LifeStages]]:
    global _BOUND
    cat = warmed_catalog() if catalog is None else catalog
    if _BOUND is None or _BOUND[0] is not cat:
        _BOUND = (cat, {
            species_id: LifeStages(
                adult_ticks=species.life_stages.adult * TICKS_PER_DAY,
                old_ticks=species.life_stages.old * TICKS_PER_DAY,
                death_ticks=species.life_stages.death * TICKS_PER_DAY,
            )
            for species_id, species in cat.species.items() if species.life_stages is not None
        })
    return _BOUND


def life_stages(kind: str, catalog: Optional[Any] = None) -> Optional[LifeStages]:
    """The declared life stages of ``kind``, or None when it declares none (or is no species in content)."""
    return _declared(catalog)[1].get(kind)


def declared_life_stages(catalog: Optional[Any] = None) -> Dict[str, LifeStages]:
    """Every species that declares life stages."""
    return dict(_declared(catalog)[1])


def require_species_row(kind: str, where: str, catalog: Optional[Any] = None) -> None:
    """Refuse a kind that is neither a species in content nor on the non-living allowlist."""
    cat = _declared(catalog)[0]
    if kind not in cat.species and kind not in NON_LIVING_KIND_ALLOWLIST:
        raise LifeStagesError(f"{where}: {kind!r} is not a species in {SPECIES_FILE}; a living body needs one")


def start_of(kind: str, origin: LifeOrigin, where: str, catalog: Optional[Any] = None) -> LifeStart:
    """The start of life of a body of ``kind`` being created at ``where``, refusing a living kind with no species row."""
    require_species_row(kind, where, catalog)
    return start_of_life(life_stages(kind, catalog), origin)

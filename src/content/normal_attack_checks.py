"""What the load of the content asks of the normal attacks: every weapon has a type, every type one basic blow, and a body's special attack is a declared special row."""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from src.content.repository import CatalogRepository

ATTACKS_FILE = "entities/normal_attacks.yaml"
BARE_TYPE = "none"


class NormalAttackError(ValueError):
    """A weapon, a normal attack or an archetype's special attack breaks the rule of the normal attack; the message names the file and the row."""


def check_normal_attacks(repo: "CatalogRepository", row_errors: Optional[str]) -> None:
    """Refuse the catalog on the first broken row. ``row_errors`` is the schema's refusal of a row of the attacks file (a strength, pace or reach of 0).

    A catalog that declares neither a weapon type nor a normal attack (a small test catalog) is not asked."""
    if row_errors:
        raise NormalAttackError(f"{ATTACKS_FILE}: {row_errors}")
    if not repo.weapon_types and not repo.normal_attacks:
        return
    _check_types_named(repo)
    _check_one_basic_row_a_type(repo)
    _check_special_attacks(repo)


def refuse_reaching_population_without_archetype(population_id: str, role: str, archetype_id: Optional[str], reach: int) -> None:
    """A body without an archetype has the basic blows only, so its reach is 1 without a weapon: a population whose role gives more would lose it unseen."""
    if not archetype_id and reach > 1:
        raise NormalAttackError(f"population {population_id!r} has no archetype_id, but its role {role!r} gives reach {reach}; name an archetype with that special attack")


def _check_types_named(repo: "CatalogRepository") -> None:
    if BARE_TYPE not in repo.weapon_types:
        raise NormalAttackError(f"entities/weapon_types.yaml: no row {BARE_TYPE!r} for a body with nothing in its hand")
    for item_id, item in repo.items.items():
        if "weapon" in item.categories and item.weapon_type is None:
            raise NormalAttackError(f"world/items.yaml: weapon {item_id!r} has no weapon_type")
        if item.weapon_type is not None and item.weapon_type not in repo.weapon_types:
            raise NormalAttackError(f"world/items.yaml: item {item_id!r} names unknown weapon type {item.weapon_type!r}")
    for attack_id, attack in repo.normal_attacks.items():
        for type_id in attack.weapon_types:
            if type_id not in repo.weapon_types:
                raise NormalAttackError(f"{ATTACKS_FILE}: row {attack_id!r} names unknown weapon type {type_id!r}")


def _check_one_basic_row_a_type(repo: "CatalogRepository") -> None:
    for type_id in repo.weapon_types:
        basic = sorted(a.id for a in repo.normal_attacks.values() if not a.special and type_id in a.weapon_types)
        if len(basic) != 1:
            raise NormalAttackError(f"{ATTACKS_FILE}: weapon type {type_id!r} needs exactly one basic row, not {basic}")


def _check_special_attacks(repo: "CatalogRepository") -> None:
    for archetype_id, archetype in repo.entity_archetypes.items():
        if archetype.special_attack is None:
            continue
        attack = repo.normal_attacks.get(archetype.special_attack)
        if attack is None or not attack.special:
            raise NormalAttackError(
                f"entities/entity_archetypes.yaml: archetype {archetype_id!r} names {archetype.special_attack!r}, which is no special row of {ATTACKS_FILE}")

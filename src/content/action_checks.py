"""What the loaded catalog must hold so that the action rows can be used. Run by ``CatalogRepository.load_all`` before the content fingerprint."""
from __future__ import annotations

from typing import TYPE_CHECKING

from src.content.action_schema import (
    ACTION_ROWS_FILE,
    FROM_TARGET,
    ROWS_THE_CODE_NAMES,
    ActionContentError,
    ActionRowDefinition,
)
from src.content.settings_schema import PROGRESSION_SETTINGS_ID
from src.core.update_models.combat import SMALLEST_KEPT_STAMINA_DELTA

if TYPE_CHECKING:
    from src.content.repository import CatalogRepository


def check_action_rows(repo: CatalogRepository) -> None:
    """The action rows that data and code name can be used. Skipped for a catalog with no action rows."""
    if not repo.action_rows:
        return
    _check_harvest_actions(repo)
    _check_rows_the_code_names(repo)
    _check_stamina_prices(repo)
    _check_item_actions(repo)
    _check_collapse_due(repo)


def _check_collapse_due(repo: CatalogRepository) -> None:
    """A row that is not begun when a collapse is due states its own length: the question is asked of a number of ticks."""
    for action_id, row in sorted(repo.action_rows.items()):
        if "collapse_due" in row.not_begun and not isinstance(row.ticks, int):
            raise ActionContentError(f"{ACTION_ROWS_FILE}: row {action_id!r}: not_begun collapse_due needs ticks to be a number")


def _check_item_actions(repo: CatalogRepository) -> None:
    """An item that names the action using it names a row that exists, and a weapon or armour names the row it is put on by (sort ``wear``)."""
    for item_id, item in sorted(repo.items.items()):
        if item.used_by_action is not None and item.used_by_action not in repo.action_rows:
            raise ActionContentError(f"data/content/world/items.yaml: row {item_id!r}: used_by_action {item.used_by_action!r} is no row of {ACTION_ROWS_FILE}")
        for needed, sort, what in ((_is_food(item.categories), "consume", "food"), (not {"weapon", "armor"}.isdisjoint(item.categories), "wear", "a weapon or armour")):
            row = repo.action_rows.get(item.used_by_action or "")
            if needed and (row is None or row.sort != sort):
                raise ActionContentError(f"data/content/world/items.yaml: row {item_id!r}: {what} needs used_by_action with a row of sort {sort!r}")


def _is_food(categories: list) -> bool:
    return {"consumable", "food"}.issubset(categories)


def _check_harvest_actions(repo: CatalogRepository) -> None:
    """A resource row, and the shared default, name a gathering row that exists; an unknown name stops the load."""
    named = [(f"resource {res_id!r}", res.harvest_action) for res_id, res in repo.resources.items() if res.harvest_action is not None]
    named += [(f"record {key!r}", record.default_harvest_action) for key, record in repo.action_settings.items()]
    for where, action_id in named:
        row = repo.action_rows.get(action_id)
        if row is None or row.sort != "take":
            raise ActionContentError(f"{ACTION_ROWS_FILE}: {where} names {action_id!r}, which is no row of sort 'take'")


def _check_rows_the_code_names(repo: CatalogRepository) -> None:
    """Every row the code names exists, has the sort the code expects and states its own length."""
    for action_id, sort in ROWS_THE_CODE_NAMES.items():
        row = repo.action_rows.get(action_id)
        if row is None or row.sort != sort:
            raise ActionContentError(f"{ACTION_ROWS_FILE}: row {action_id!r} is named by the code and must be a row of sort {sort!r}")
        if row.ticks == FROM_TARGET:
            raise ActionContentError(f"{ACTION_ROWS_FILE}: row {action_id!r}: ticks must be a number, the code has no length to give it")


def _check_stamina_prices(repo: CatalogRepository) -> None:
    """A priced row is one the compactor keeps and one the smallest full pool pays over its longest length; else no body could ever run it."""
    levelling = repo.progression_settings.get(PROGRESSION_SETTINGS_ID)
    for action_id, row in sorted(repo.action_rows.items()):
        price = row.stamina_per_tick
        if price == 0:
            continue
        where = f"{ACTION_ROWS_FILE}: row {action_id!r}: stamina_per_tick {price}"
        if price < SMALLEST_KEPT_STAMINA_DELTA:
            raise ActionContentError(f"{where} is below {SMALLEST_KEPT_STAMINA_DELTA}, the change the update compactor drops")
        ticks = _longest_ticks(repo, action_id, row)
        if levelling is not None and price * ticks > levelling.largest_stamina_base:
            raise ActionContentError(f"{where} x {ticks} ticks is more than the smallest full pool, {levelling.largest_stamina_base}")


def _longest_ticks(repo: CatalogRepository, action_id: str, row: ActionRowDefinition) -> int:
    """The longest length of a row: its own number, or the most ticks of a resource gathered on it (0: a strike, or nothing names the row)."""
    if row.ticks != FROM_TARGET:
        return row.ticks if isinstance(row.ticks, int) else 0
    default = next((record.default_harvest_action for record in repo.action_settings.values()), None)
    return max((res.required_ticks for res in repo.resources.values() if (res.harvest_action or default) == action_id), default=0)

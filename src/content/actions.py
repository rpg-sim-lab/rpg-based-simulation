"""The reader of the action rows (``data/content/actions/``).

Read from the WARMED catalog, so there is no file read at tick time; the rows are part of the catalog fingerprint. A missing row or shared record raises ``ActionContentError``
naming the file."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional

from src.content.action_schema import (
    ACTION_ROWS_FILE,
    ACTION_SETTINGS_FILE,
    FROM_BAR,
    FROM_TARGET,
    MEND_SETTINGS_FILE,
    NEW_PLAN,
    ActionContentError,
    ActionRowDefinition,
    ActionSettingsDefinition,
    MendSettingsDefinition,
)
from src.content.common_knowledge_seed import warmed_catalog
from src.core.action_record import ActionRecord, ActionRequest
from src.core.busy import action_length, share_of
from src.core.registries import ResourceRegistry

if TYPE_CHECKING:
    from src.core.state import AttributeComponent

ACTION_SETTINGS_ID = "action_settings"
MEND_SETTINGS_ID = "mend_settings"


def known_action(action_id: str, catalog: Optional[Any] = None) -> Optional[ActionRowDefinition]:
    """The row ``action_id`` of ``catalog`` (default: the warmed catalog), or None when the data has no such action."""
    cat = warmed_catalog() if catalog is None else catalog
    row = getattr(cat, "action_rows", {}).get(action_id)
    return row if isinstance(row, ActionRowDefinition) else None


def action_row(action_id: str, catalog: Optional[Any] = None) -> ActionRowDefinition:
    """The row ``action_id``; an unknown name is an error."""
    row = known_action(action_id, catalog)
    if row is None:
        raise ActionContentError(f"{ACTION_ROWS_FILE}: no action {action_id!r}")
    return row


def outlives_a_new_plan(action_id: str) -> bool:
    """True when an ordinary new plan leaves a running action of this row going: its ``stopped_by`` does not name ``new_plan``. A strike is left to the blow part."""
    row = action_row(action_id)
    return row.sort != "strike" and NEW_PLAN not in row.stopped_by


def sort_releases(sort: str, catalog: Optional[Any] = None) -> bool:
    """True when every row of ``sort`` lets a danger report pull the body off it: what a request not yet started, which has no row, is asked."""
    cat = warmed_catalog() if catalog is None else catalog
    return all(row.report_releases for row in getattr(cat, "action_rows", {}).values() if row.sort == sort)


def request_of(record: ActionRecord) -> ActionRequest:
    """The request the running action answers: its row's sort, at its target, ``what`` of it."""
    return ActionRequest(action_row(record.action).sort, record.target, record.what)


def action_settings(catalog: Optional[Any] = None) -> ActionSettingsDefinition:
    """The shared record."""
    cat = warmed_catalog() if catalog is None else catalog
    record = getattr(cat, "action_settings", {}).get(ACTION_SETTINGS_ID)
    if not isinstance(record, ActionSettingsDefinition):
        raise ActionContentError(f"{ACTION_SETTINGS_FILE}: no record with id {ACTION_SETTINGS_ID!r}")
    return record


def mend_settings(catalog: Optional[Any] = None) -> MendSettingsDefinition:
    """The values of mending."""
    cat = warmed_catalog() if catalog is None else catalog
    record = getattr(cat, "mend_settings", {}).get(MEND_SETTINGS_ID)
    if not isinstance(record, MendSettingsDefinition):
        raise ActionContentError(f"{MEND_SETTINGS_FILE}: no record with id {MEND_SETTINGS_ID!r}")
    return record


def items_used_by(action_id: str, catalog: Optional[Any] = None) -> tuple[str, ...]:
    """The items whose own row says the action ``action_id`` uses one of them up, by id."""
    cat = warmed_catalog() if catalog is None else catalog
    return tuple(sorted(item_id for item_id, item in getattr(cat, "items", {}).items() if item.used_by_action == action_id))


def wear_row_of(item_id: str, catalog: Optional[Any] = None) -> str:
    """The row the weapon or armour ``item_id`` is put on by: the one its item row names. An item with none (one added to a registry by hand) is an error."""
    cat = warmed_catalog() if catalog is None else catalog
    item = getattr(cat, "items", {}).get(item_id)
    action_id: Optional[str] = None if item is None else item.used_by_action
    if action_id is None or action_row(action_id, cat).sort != "wear":
        raise ActionContentError(f"data/content/world/items.yaml: row {item_id!r} names no row of sort 'wear' (used_by_action)")
    return action_id


def swing_length(action_id: str, blow_ticks: int, own_share: Optional[float] = None, catalog: Optional[Any] = None) -> int:
    """How many ticks a ``from_bar`` strike lasts for a body with ``blow_ticks`` between two blows. ``own_share`` is a skill's ``swing_share``; None takes the row's."""
    row = action_row(action_id, catalog)
    if row.ticks != FROM_BAR or row.share is None:
        raise ActionContentError(f"{ACTION_ROWS_FILE}: row {action_id!r} does not take its length from the bar")
    return share_of(blow_ticks, row.share if own_share is None else own_share)


def action_ticks(action_id: str, attributes: "AttributeComponent", target_ticks: Optional[int] = None, catalog: Optional[Any] = None) -> int:
    """How many ticks this body needs for the action, fixed at its start. ``target_ticks`` is the worked thing's own number, read by a ``from_target`` row."""
    row = action_row(action_id, catalog)
    if row.ticks == FROM_BAR:
        raise ActionContentError(f"{ACTION_ROWS_FILE}: row {action_id!r} takes its length from the bar (swing_length)")
    if row.ticks == FROM_TARGET:
        if target_ticks is None:
            raise ActionContentError(f"{ACTION_ROWS_FILE}: row {action_id!r} takes its length from the target, and none was given")
        base = target_ticks
    else:
        base = int(row.ticks)
    shared = action_settings(catalog)
    if row.quicker_with is None:
        return action_length(base, counted_from=shared.counted_from)
    per_point = shared.per_point if row.per_point is None else row.per_point
    most = shared.most if row.most is None else row.most
    return action_length(base, int(getattr(attributes, row.quicker_with)), per_point, most, counted_from=shared.counted_from)


def gather_ticks(node_kind: str, required_ticks: int, attributes: "AttributeComponent") -> int:
    """How long gathering a node of ``node_kind`` that asks ``required_ticks`` takes this body."""
    return action_ticks(harvest_action_for(node_kind), attributes, required_ticks)


def known_gather_ticks(node_kind: str, attributes: "AttributeComponent") -> Optional[int]:
    """The same for a body that only remembers the node: by what its content row says every node of the kind asks; None for a kind with no row."""
    definition = getattr(warmed_catalog(), "resources", {}).get(node_kind)
    return None if definition is None else gather_ticks(node_kind, definition.required_ticks, attributes)


def harvest_action_for(node_kind: str, catalog: Optional[Any] = None) -> str:
    """The row that gathering a node of ``node_kind`` runs on: the one its resource row names (the runtime registry, else the catalog), else the shared default."""
    named = ResourceRegistry.get(node_kind).harvest_action if ResourceRegistry.contains(node_kind) else None
    if named is None:  # a registry entry may carry no name while the content row does
        cat = warmed_catalog() if catalog is None else catalog
        definition = getattr(cat, "resources", {}).get(node_kind)
        named = None if definition is None else definition.harvest_action
    return named or action_settings(catalog).default_harvest_action

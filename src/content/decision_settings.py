"""The numbers of the scored brain's comparison: the one-record catalog family ``data/content/strategy/decision_settings.yaml`` (``DecisionSettingsDefinition``).

Read from the WARMED catalog, so there is no file read at tick time; the result is bound once per catalog object. A catalog with no such record, or one whose numbers break a design check,
raises ``DecisionSettingsError`` naming the file: there is no silent default. Read by the decisions in ``src.engine`` and by the start-up check in ``src.engine.behavior_consumers``."""
from __future__ import annotations

from dataclasses import fields
from types import MappingProxyType
from typing import Any, Optional, Tuple

from src.content.common_knowledge_seed import warmed_catalog
from src.core.decision_bids import BidRules, broken_checks

DECISION_SETTINGS_FILE = "data/content/strategy/decision_settings.yaml"
DECISION_SETTINGS_ID = "decision_settings"


class DecisionSettingsError(ValueError):
    """The catalog has no valid decision settings record; the message names the file."""


_BOUND: Optional[Tuple[object, BidRules]] = None


def decision_settings(catalog: Optional[Any] = None) -> BidRules:
    """The comparison's rules from ``catalog`` (default: the warmed catalog), checked."""
    global _BOUND
    cat = warmed_catalog() if catalog is None else catalog
    if _BOUND is None or _BOUND[0] is not cat:
        record = getattr(cat, "decision_settings", {}).get(DECISION_SETTINGS_ID)
        if record is None:
            raise DecisionSettingsError(f"{DECISION_SETTINGS_FILE}: no record with id {DECISION_SETTINGS_ID!r}; the catalog did not load it or it failed its schema")
        values = {f.name: getattr(record, f.name) for f in fields(BidRules)}
        values["engage_motive_life_stage_factor"] = MappingProxyType(dict(record.engage_motive_life_stage_factor))
        rules = BidRules(**values)
        broken = broken_checks(rules)
        if broken:
            raise DecisionSettingsError(f"{DECISION_SETTINGS_FILE}: the numbers break {', '.join(broken)}")
        _BOUND = (cat, rules)
    return _BOUND[1]

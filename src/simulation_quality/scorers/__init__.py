import ast
import importlib
import inspect

from src.simulation_quality.pillars import DEFAULT_MIN_EVENTS, PillarEntry, PillarId, validate_pillar_table
from src.simulation_quality.scorers.base import PillarScorer
from src.simulation_quality.scorers.table import TableScorer
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Optional

if TYPE_CHECKING:
    from src.simulation_quality.weights import ScoringWeights

__all__ = ["PillarScorer", "build_all_scorers", "scorer_rule_keys"]


def scorer_rule_keys(scorer_class: type) -> tuple:
    """The constant rule keys a scorer class reads as ``self.weights["key"]`` (read from its module's syntax tree), and how many reads use a non-constant key.

    A syntax-tree read, not a text search: used to refuse a scorer whose key has no weight row at build time, and to tell an unread row."""
    keys: set = set()
    dynamic = 0
    for node in ast.walk(ast.parse(inspect.getsource(importlib.import_module(scorer_class.__module__)))):
        if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Attribute) and node.value.attr == "weights":
            if isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str):
                keys.add(node.slice.value)
            else:
                dynamic += 1
    return frozenset(keys), dynamic


def _check_rule_keys(scorers: list, weights: "ScoringWeights") -> None:
    """Fail at build, not in the first on_envelope that reads it, when a scorer reads a rule key its pillar has no row for."""
    if not weights.rows:
        return  # a legacy-format weights object (synthetic tests) has no row table to check against
    for scorer in scorers:
        keys, _ = scorer_rule_keys(type(scorer))
        have = weights.pillar_rules.get(scorer.PILLAR_ID.value, {})
        missing = sorted(keys - set(have))
        if missing:
            raise KeyError(f"{type(scorer).__name__} reads rule keys with no weight row in pillar {scorer.PILLAR_ID.value}: {missing}")


# The order scorers have always been built in (class-name order). It fixes the order of persisted score records for an event several pillars score,
# so it is a literal, not the order of pillars.yaml. A pillar added later is appended after these, in pillars.yaml order.
BUILD_ORDER = ("AGENCY", "COGNITION", "COMBAT", "ECONOMY", "FACTION", "INFORMATION", "NARRATIVE", "PROGRESSION", "SOCIAL", "WORLD")


def build_all_scorers(weights: "ScoringWeights", pillar_table: Optional[Sequence[Any]] = None) -> list:
    """One scorer per pillar: a hand-written class, or the generic TableScorer for a pillar the table marks ``table``.

    The table is the weights object's own (read from pillars.yaml in the same load as the weights); ``pillar_table`` replaces it for a test and gets the same validation.
    With no table at all (a legacy-format weights object) every pillar is hand-written."""
    from src.simulation_quality.scorers.agency import AgencyScorer
    from src.simulation_quality.scorers.cognition import CognitionScorer
    from src.simulation_quality.scorers.combat import CombatScorer
    from src.simulation_quality.scorers.economy import EconomyScorer
    from src.simulation_quality.scorers.faction import FactionScorer
    from src.simulation_quality.scorers.information import InformationScorer
    from src.simulation_quality.scorers.narrative import NarrativeScorer
    from src.simulation_quality.scorers.progression import ProgressionScorer
    from src.simulation_quality.scorers.social import SocialScorer
    from src.simulation_quality.scorers.world_dynamics import WorldDynamicsScorer

    hand_classes: dict = {
        "AGENCY": AgencyScorer, "COGNITION": CognitionScorer, "COMBAT": CombatScorer, "ECONOMY": EconomyScorer, "FACTION": FactionScorer,
        "INFORMATION": InformationScorer, "NARRATIVE": NarrativeScorer, "PROGRESSION": ProgressionScorer, "SOCIAL": SocialScorer,
        "WORLD": WorldDynamicsScorer,
    }
    if pillar_table is not None:
        entries = validate_pillar_table(pillar_table, "pillar_table argument")
    elif weights.pillar_table:
        entries = weights.pillar_table
    else:
        entries = tuple(PillarEntry(id=pid, name=pid, description=pid, phase_anchors=[], d01_tier="n/a", min_events=DEFAULT_MIN_EVENTS, scorer="hand") for pid in BUILD_ORDER)
    kind = {e.id: e.scorer for e in entries}
    order = [pid for pid in BUILD_ORDER if pid in kind] + [e.id for e in entries if e.id not in BUILD_ORDER]
    scorers: list = []
    for pid in order:
        if kind[pid] == "table":
            scorers.append(TableScorer(weights, PillarId(pid)))
        elif pid in hand_classes:
            scorers.append(hand_classes[pid](weights))
        else:
            raise KeyError(f"pillars.yaml: pillar {pid} says 'hand' but has no hand-written scorer class registered")
    conditional = sorted(f"{row.pillar}.{row.rule}" for row in weights.rows if row.when is not None and kind.get(row.pillar) != "table")
    if conditional:
        raise ValueError(f"'when' is read only by the table scorer; hand-scored rows carry it: {conditional}")
    _check_rule_keys(scorers, weights)
    return scorers

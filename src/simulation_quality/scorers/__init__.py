from src.simulation_quality.scorers.base import PillarScorer
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.simulation_quality.weights import ScoringWeights

__all__ = ["PillarScorer", "build_all_scorers", "scorer_rule_keys"]


def scorer_rule_keys(scorer_class: type) -> tuple:
    """The constant rule keys a scorer class reads as ``self.weights["key"]`` (read from its module's syntax tree), and how many reads use a non-constant key.

    A syntax-tree read, not a text search: used to refuse a scorer whose key has no weight row at build time, and to tell an unread row."""
    import ast
    import importlib
    import inspect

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


def build_all_scorers(weights: "ScoringWeights") -> list:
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

    scorers = [
        AgencyScorer(weights), CognitionScorer(weights), CombatScorer(weights),
        EconomyScorer(weights), FactionScorer(weights), InformationScorer(weights),
        NarrativeScorer(weights), ProgressionScorer(weights), SocialScorer(weights),
        WorldDynamicsScorer(weights),
    ]
    _check_rule_keys(scorers, weights)
    return scorers

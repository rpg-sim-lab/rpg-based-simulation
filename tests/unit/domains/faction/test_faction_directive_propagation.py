"""Faction directives do not reach adventure route scoring: the caller never had any to pass, and the branch that read them is deleted (item 6 stage R3c).

Their live effect on camps is tested in tests/unit/world/test_camp_lifecycle.py.
"""
import inspect

from src.domains.adventure.scoring import AdventureRouteScorer
from src.domains.adventure.service import AdventureDecisionService


def test_adventure_scoring_takes_no_faction_directive():
    assert "faction_directives" not in inspect.signature(AdventureRouteScorer.score).parameters
    assert "faction_directives" not in inspect.signature(AdventureDecisionService.decide).parameters

"""
src/domains/adventure/ranking.py
───────────────────────────────────────────────────────────────────────────────
The one place that says which scored adventure route option wins.

``AdventureDecisionService.decide()`` and the decision trace writer
(``src/observability/cognition/decision_trace_writer.py``) both call ``rank_candidates``, so the option the trace names the winner
is by construction the option ``decide()`` selects (TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP). Pure: no imports, no state,
no clock, no random numbers; it only reads the ``blockers``, ``score``, ``confidence`` and ``expected_benefit`` of each option.
"""
from __future__ import annotations

from typing import Any, List, Sequence, Tuple


def rank_candidates(scored_candidates: Sequence[Any]) -> Tuple[List[Any], List[Any]]:
    """Split scored options into (valid, blocked). ``valid`` is sorted best first: highest score, then highest confidence, then highest
    expected benefit; the sort is stable, so equal options keep their input order. ``blocked`` keeps its input order. The winner is
    ``valid[0]`` when ``valid`` is not empty; with every option blocked there is no winner."""
    valid = [c for c in scored_candidates if not c.blockers]
    blocked = [c for c in scored_candidates if c.blockers]
    valid.sort(key=lambda x: (x.score, x.confidence, x.expected_benefit), reverse=True)
    return valid, blocked

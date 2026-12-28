"""How far the creatures of one kind grew apart in one run (the ``growth`` key of the run's ``activity`` block). No ``src`` import.

A group is the bodies of one kind, work and level, with the level at ``pair_level_from`` or more, and every pair of two bodies in a group counts
once. A pair is apart when the full health of the two differs by ``apart_percent`` of the smaller one, or more. Returned: the three limits and
``kinds``: kind -> ``[pairs apart, pairs, bodies at grown_level or more, bodies, highest level]``; a kind without pairs has zeros for them.
"""
from __future__ import annotations

from itertools import combinations
from typing import Any, Dict, Iterable, List, Optional, Tuple

Body = Tuple[str, Optional[str], int, float]  # kind, work, level, full health


def growth_of(bodies: Iterable[Body], pair_level_from: int, apart_percent: float, grown_level: int) -> Dict[str, Any]:
    """The block the module docstring describes; ``Any``: a serialization boundary (summary.json)."""
    groups: Dict[Tuple[str, Optional[str], int], List[float]] = {}
    kinds: Dict[str, List[int]] = {}
    for kind, work, level, health in bodies:
        counts = kinds.setdefault(kind, [0, 0, 0, 0, 0])
        counts[2] += level >= grown_level
        counts[3] += 1
        counts[4] = max(counts[4], level)
        if level >= pair_level_from:
            groups.setdefault((kind, work, level), []).append(health)
    for (kind, _, _), healths in groups.items():
        for a, b in combinations(healths, 2):
            kinds[kind][0] += 100 * abs(a - b) >= apart_percent * min(a, b)
            kinds[kind][1] += 1
    return {"pair_level_from": pair_level_from, "apart_percent": apart_percent, "grown_level": grown_level,
            "kinds": {kind: kinds[kind] for kind in sorted(kinds)}}

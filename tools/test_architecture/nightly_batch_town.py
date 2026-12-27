"""How poor townspeople were and how often inns were walled in during one run, summed from its review record. No ``src`` import.

``TownSum`` is fed once per living tick (tick 1 on) with every living body as ``(species, fields)``. Ticks are grouped into spans of
``span_ticks``: ticks 1 to ``span_ticks`` are span 0. Summary: ``{"span_ticks": n, "bed_price": p, "spans": [[poor, townspeople, held,
inn_ticks], ...]}``, one row per full span. ``poor`` and ``townspeople`` are read at the span's last tick: a townsperson is a living human who
is not of the outside culture, and is poor with less gold than a bed costs. ``inn_ticks`` adds 1 per tick and inn; ``held`` adds 1 per tick
and inn when each of the four tiles beside the inn (not the diagonal ones) holds a living body that is not lodged. ``inns`` are the positions of
the buildings of kind ``inn`` at the start, so one built later is not counted.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Mapping, Sequence, Tuple

from tools.test_architecture import cause_tally

SIDES = ((1, 0), (-1, 0), (0, 1), (0, -1))


class TownSum:
    """The running sum over one record."""

    def __init__(self, inns: Sequence[Sequence[int]], bed_price: int, span_ticks: int) -> None:
        self.inns = [(x, y) for x, y in inns]
        self.bed_price = bed_price
        self.span_ticks = span_ticks
        self.spans: List[List[int]] = []
        self.held = 0  # of the span that is running
        self.inn_ticks = 0

    def tick(self, tick: int, living: Iterable[Tuple[str, Mapping[str, Any]]]) -> None:
        """Add one living tick."""
        bodies = list(living)
        taken = {(fields["position"][0], fields["position"][1]) for _, fields in bodies if fields.get("lodged_in") is None}
        self.held += sum(1 for x, y in self.inns if all((x + dx, y + dy) in taken for dx, dy in SIDES))
        self.inn_ticks += len(self.inns)
        if tick % self.span_ticks:
            return
        town = [fields for species, fields in bodies
                if species == "human" and fields.get("faction_id") != cause_tally.OUTSIDE_CULTURE]
        poor = sum(1 for fields in town if fields["gold"] < self.bed_price)
        self.spans.append([poor, len(town), self.held, self.inn_ticks])
        self.held = self.inn_ticks = 0

    def summary(self) -> Dict[str, Any]:
        """The block the module docstring describes."""
        return {"span_ticks": self.span_ticks, "bed_price": self.bed_price, "spans": [list(row) for row in self.spans]}

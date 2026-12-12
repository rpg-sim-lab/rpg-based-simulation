"""The generic table-driven scorer (TCK-20261211-SIMQ-EVENT-WEIGHTS-ARE-ONE-DATA-ROW-PER-EVENT-WITH-CATEGORY-DEFAULTS, PR1b).

A pillar whose ``pillars.yaml`` entry says ``scorer: table`` has no hand-written class: an event scores as the sum of the weight rows of its pillar
(``scoring_weights.yaml``) that list the event type and whose ``when`` condition (if any) its payload meets, with the rule names of those rows as tags. Stateful rules (time gates, once-per-run penalties, streaks)
need code: a pillar that has them gets a hand-written scorer instead.
"""
from __future__ import annotations

from typing import Optional

from src.observability.events import ObservabilityEventEnvelope
from src.simulation_quality.pillars import PillarId
from src.simulation_quality.score_record import ScoreRecord, ScoringContext
from src.simulation_quality.scorers.base import PillarScorer
from src.simulation_quality.weights import ScoringWeights, WeightRow


class TableScorer(PillarScorer):
    """Scores a pillar's events straight from its weight rows."""

    def __init__(self, weights: ScoringWeights, pillar_id: PillarId) -> None:
        self.PILLAR_ID = pillar_id
        by_event: dict[str, list[WeightRow]] = {}
        conditional = []
        for row in weights.rows:
            if row.pillar != pillar_id.value or row.unread:
                continue  # a row no scorer reads scores nothing
            if not row.events:
                conditional.append(row.rule)  # a gate or state rule fires from scorer state, not from one event type
            for event in row.events:
                by_event.setdefault(event, []).append(row)
        if conditional:
            raise ValueError(f"pillar {pillar_id.value} is set to 'table' but has rows that fire from scorer state ({sorted(conditional)}): it needs a hand scorer")
        if not by_event:
            raise ValueError(f"pillar {pillar_id.value} is set to 'table' but has no scoring rows: it would score nothing")
        super().__init__(weights)  # after the row checks: a pillar with no rows at all is a clear error here, not a lookup failure
        self._rows_by_event = by_event
        self.EVENT_TYPES = tuple(by_event)

    def score(self, envelope: ObservabilityEventEnvelope, context: ScoringContext) -> Optional[ScoreRecord]:
        """The sum of the pillar's rows that match this event as one record, or None when none does (it then counts toward neither score nor the no-data floor)."""
        payload = envelope.payload or {}
        rows = [row for row in self._rows_by_event.get(envelope.event_type, ()) if row.when is None or row.when.matches(payload)]
        if not rows:
            return None
        return ScoreRecord(
            tick=envelope.tick,
            event_id=envelope.event_id,
            pillar=self.PILLAR_ID,
            delta=sum(row.weight for row in rows),
            reason=f"{envelope.event_type}: " + " + ".join(row.rule for row in rows),
            event_type=envelope.event_type,
            entity_id=envelope.entity_id,
            region_id=payload.get("region_id"),
            tags=tuple(row.rule for row in rows),
        )

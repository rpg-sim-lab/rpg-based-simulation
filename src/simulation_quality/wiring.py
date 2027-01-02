"""Puts SimQ on a run as one of its observers: the factory a kernel is given, and the way back from a kernel's observers to the hub."""
from __future__ import annotations

import logging
import os
from typing import Any, Optional, Sequence

from src.engine.run_observer import RunObserver, RunObserverContext
from src.simulation_quality.feed import BrokerQualityFeed, build_feed_from_env
from src.simulation_quality.persistence import QualityPersistence
from src.simulation_quality.quality_hub import QualityHub
from src.simulation_quality.scorers import build_all_scorers
from src.simulation_quality.weights import ScoringWeights

logger = logging.getLogger(__name__)


class SimQRunObserver:
    """In-process quality scoring of one run: envelopes go to the hub, ``close`` writes the report and closes the score file."""

    __slots__ = ("hub",)

    def __init__(self, hub: QualityHub) -> None:
        self.hub = hub

    def on_envelope(self, envelope: Any) -> None:
        """Score one envelope; safe after ``close``, where the persistence answers a late write with a warning."""
        self.hub.on_envelope(envelope)

    def close(self) -> None:
        """Write the quality report, then close the score file."""
        report = self.hub.get_quality_report()
        persistence = getattr(self.hub, "_persistence", None)
        if persistence is not None:
            persistence.write_report(report)
            persistence.shutdown()


def build_simq_observer(context: RunObserverContext) -> Optional[SimQRunObserver]:
    """The run observer factory of SimQ: None when scoring is off or when the feed is the broker (an external worker scores then).

    An unknown ``QUALITY_FEED_MODE`` raises. A hub construction failure is logged and gives None, so quality scoring is disabled for that run without failing it."""
    feed = build_feed_from_env()
    if feed is None or isinstance(feed, BrokerQualityFeed):
        return None
    try:
        weights = ScoringWeights.load(
            "config/simulation_quality/scoring_weights.yaml",
            "config/simulation_quality/grade_thresholds.yaml",
            "config/simulation_quality/detection_params.yaml",
            os.environ.get("QUALITY_PROFILE", "default"),
        )
        hub = QualityHub(
            scorers=build_all_scorers(weights),
            weights=weights,
            persistence=QualityPersistence(context.run_dir or f"data/runs/{context.run_id}"),
            run_id=context.run_id,
        )
        return SimQRunObserver(hub)
    except Exception:  # noqa: BLE001 - SimQ is advisory: any construction failure disables scoring for the run, never the run itself
        logger.warning("SimQ hub construction failed (non-fatal) — quality scoring disabled for this run")
        return None


def quality_hub_of(observers: Sequence[RunObserver]) -> Optional[QualityHub]:
    """The hub of the SimQ observer among ``observers``, None when there is none."""
    for observer in observers:
        if isinstance(observer, SimQRunObserver):
            return observer.hub
    return None

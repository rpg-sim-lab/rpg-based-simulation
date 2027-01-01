"""What a normal run is observed by: the one place that says it. Every kernel of a scoring run is built with ``run_observers=STANDARD_RUN_OBSERVERS``."""
from __future__ import annotations

from src.simulation_quality.wiring import build_simq_observer

STANDARD_RUN_OBSERVERS = (build_simq_observer,)

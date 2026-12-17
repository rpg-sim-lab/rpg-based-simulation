"""
src/ai/goals/told_area.py
───────────────────────────────────────────────────────────────────────────────
M1 item 4 S3 (KNOW-05): where a subject blocked on a material goes on what it has been told. A pure read of the state and of the typed
``AreaSearch`` records that ``src.engine.lead_search`` keeps; it writes nothing and draws no RNG.
"""
from __future__ import annotations

from typing import Any, Optional, Tuple

from src.engine.lead_search import selected_lead

Position = Tuple[float, float]


def material_destination(state: Any, entity: Any, material: str) -> Optional[Position]:
    """The destination of the lead selected for ``material``, or None."""
    picked = selected_lead(state, entity, material)
    return None if picked is None else picked[1]

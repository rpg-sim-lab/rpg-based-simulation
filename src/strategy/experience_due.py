"""When a navigation experience is due for another try (the #996 rework; design section 5): PURE rules over the subject's OWN state, no write and no world read.

A record is DUE when any one rule holds, checked in this order (the review reason is the first that holds): the tick has reached its ``next_review_tick`` (DUE_TICK), the subject has moved more than
``approach_change_radius`` from where it gave up (APPROACH_CHANGED; never for a CLOSED place), or it is at or past the starving or exhausted line and the place serves that need (NEED_SEVERE). The delay each cause and evidence earns
(`next_review_tick_of`) comes from the data values, never from the cycle number: nothing doubles. A place given up on ``access_giveup_limit`` times (`closed_after_failures`) waits the long window ``closed_place_ticks``
instead, whatever the cause and evidence. Every rule reads only the subject's own tick, position, needs and records, so the information boundary holds."""
from __future__ import annotations

from typing import Any, Optional

from src.content.blocker_settings import access_giveup_limit
from src.content.navigation_experience_settings import NavigationExperienceSettings
from src.content.wayround_settings import WayroundSettings
from src.core.navigation_experience import (
    NavCause,
    NavigationExperience,
    NeedService,
    ReviewReason,
    RingEvidence,
)
from src.core.need_lines import SLEEP_LINE, STARVING_LINE


def closed_after_failures(cause: NavCause, giveups: int) -> bool:
    """True when a record of this ``cause`` with this count of real give-ups closes its place for the long window: the count has reached ``access_giveup_limit``. An OCCUPIED filing is a wait and never closes."""
    return cause != NavCause.OCCUPIED and giveups >= access_giveup_limit()


def next_review_tick_of(cause: NavCause, evidence: tuple, observed_tick: int, settings: NavigationExperienceSettings, giveups: int = 0) -> Optional[int]:
    """The tick a record filed at ``observed_tick`` is due by time, or None when only a trigger can make it due. A closed place (``giveups`` at the limit) waits the long window, also when it is a wall. Otherwise:
    an OCCUPIED record (other bodies at the place) waits the short occupied delay; an oscillation waits the oscillation delay; a ring block with BODIES among its evidence waits the
    (shorter) bodies delay; a ring block of STATIC evidence only is trigger-only (terrain does not change on its own); any other ring block (OTHER, or no evidence) takes the oscillation delay."""
    if cause == NavCause.OCCUPIED:
        return observed_tick + settings.occupied_review_delay  # waiting, not failure: the short wait, never growing (owner #715 7130979190)
    if closed_after_failures(cause, giveups):
        return observed_tick + settings.closed_place_ticks
    if cause == NavCause.RING_BLOCKED:
        if RingEvidence.BODIES in evidence:
            return observed_tick + settings.bodies_review_delay
        if tuple(evidence) == (RingEvidence.STATIC,):
            return None
    return observed_tick + settings.oscillation_review_delay


def waiting_since(stored: Optional[NavigationExperience], record: Any, project_id: str, tick: int, settings: WayroundSettings) -> int:
    """The tick a give-up record filed at ``tick`` is dated from. ``stored`` is the remembered record of the same place and purpose. A wait goes on (the stored tick is kept) while both are OCCUPIED, in the same
    project, and this filing comes no later than one pursuit's quiet gap (``settings.quiet_ticks``) after the stored record was due: a slow body needs longer than the review delay for the steps of one give-up.
    Anything else is a new observation, dated ``tick``."""
    if (stored is not None and record.cause == NavCause.OCCUPIED and stored.cause == NavCause.OCCUPIED and stored.project_id == project_id
            and stored.next_review_tick is not None and tick <= stored.next_review_tick + settings.quiet_ticks):
        return stored.observed_tick
    return tick


def due_reason(record: NavigationExperience, entity: Any, tick: int, settings: NavigationExperienceSettings) -> Optional[ReviewReason]:
    """The first rule that makes ``record`` due for ``entity`` at ``tick``, or None. A REVIEWED record is never due again (it no longer refuses)."""
    if record.next_review_tick is not None and tick >= record.next_review_tick:
        return ReviewReason.DUE_TICK
    x, y = entity.navigation.position
    moved = max(abs(int(x) - record.from_position[0]), abs(int(y) - record.from_position[1]))
    if moved > settings.approach_change_radius and not closed_after_failures(record.cause, record.project_giveups):
        return ReviewReason.APPROACH_CHANGED
    if (NeedService.EAT in record.need_services and entity.biological.hunger >= STARVING_LINE) or (NeedService.REST in record.need_services and entity.biological.sleep_debt >= SLEEP_LINE):
        return ReviewReason.NEED_SEVERE
    return None

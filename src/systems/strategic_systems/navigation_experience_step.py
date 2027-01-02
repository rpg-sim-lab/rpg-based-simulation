"""The navigation experience consume step (the #996 rework; design section 6): the ONE writer of a subject's navigation experiences, run once per strategic pass for the subject.

In order: REVIEW every ACTIVE record whose due rule holds (`experience_due.due_reason`); FILE each pending give-up record as an upsert of its (anchor, purpose) record, a fresh cycle every time with every
field derived afresh from THAT give-up's evidence and the data values (nothing from the old record's timing survives); EVICT at the cap. It returns one typed `NavigationExperienceUpdate`; it writes nothing itself. A give-up
whose stored purpose is None files nothing and is counted. No kind, role, faction or name is read: the inputs are the subject's own position, needs, projects and records, and the needs the give-up record carries (read by the producer, at the give-up, through the building-kind service table), with EAT added for remembered food at the place (`_needs_served`)."""
from __future__ import annotations

from typing import Any, Dict, FrozenSet, List, Optional, Tuple

from src.content.navigation_experience_settings import NavigationExperienceSettings
from src.content.wayround_settings import wayround_settings
from src.core.cognition import (
    CLASS_CARCASS,
    CLASS_NODE,
    KnownPlace,
    known_places_of,
)
from src.core.giveup_records import near_anchor
from src.core.navigation_experience import (
    ExperienceReview,
    NavCause,
    NavExperienceStatus,
    NavigationExperience,
    NavigationExperienceCounts,
    NavigationExperienceMemory,
    NavigationExperienceUpdate,
    NeedService,
    apply_experience_update,
    experience_id_of,
)
from src.strategy.experience_due import due_reason, next_review_tick_of, waiting_since


def _oldest_reviewed(pool: List[NavigationExperience]) -> List[NavigationExperience]:
    """The REVIEWED records, the oldest reviewed tick first (ties by id): a record that no longer refuses anything."""
    return sorted((r for r in pool if r.status == NavExperienceStatus.REVIEWED), key=lambda r: (r.reviewed_tick if r.reviewed_tick is not None else -1, r.experience_id))


def _last_filed(record: NavigationExperience, settings: NavigationExperienceSettings) -> int:
    """The tick the record was last filed. An OCCUPIED record's ``observed_tick`` is since when the subject waits, so its last filing is read back from its due tick."""
    if record.cause == NavCause.OCCUPIED and record.next_review_tick is not None:
        return record.next_review_tick - settings.occupied_review_delay
    return record.observed_tick


def _oldest_due(pool: List[NavigationExperience], entity: Any, tick: int, settings: NavigationExperienceSettings) -> List[NavigationExperience]:
    """The ACTIVE records that are due now, the oldest filed first (ties by id): their refusal is already over."""
    return sorted((r for r in pool if r.status == NavExperienceStatus.ACTIVE and due_reason(r, entity, tick, settings) is not None), key=lambda r: (_last_filed(r, settings), r.experience_id))


def _oldest_active(pool: List[NavigationExperience], settings: NavigationExperienceSettings) -> List[NavigationExperience]:
    """The ACTIVE records, the oldest filed first (ties by id): the last resort, since evicting one ends a live refusal."""
    return sorted((r for r in pool if r.status == NavExperienceStatus.ACTIVE), key=lambda r: (_last_filed(r, settings), r.experience_id))


def _evictions(entity: Any, memory: NavigationExperienceMemory, kept_ids: set, tick: int, settings: NavigationExperienceSettings) -> Tuple[str, ...]:
    """The ids to evict so the memory holds at most ``settings.navigation_experience_cap`` records, never one filed this pass: the REVIEWED record with the oldest reviewed tick (ties by id), else an ACTIVE record
    that is due now (oldest filed first), else the oldest filed ACTIVE record, which is counted because it ends a live refusal."""
    records = {r.experience_id: r for r in memory.records}
    out: List[str] = []
    while len(records) > settings.navigation_experience_cap:
        pool = [r for r in records.values() if r.experience_id not in kept_ids]
        if not pool:
            break
        reviewed, due = _oldest_reviewed(pool), _oldest_due(pool, entity, tick, settings)
        victim = (reviewed or due or _oldest_active(pool, settings))[0]
        if not (reviewed or due):
            NavigationExperienceCounts.note_live_eviction()
        out.append(victim.experience_id)
        del records[victim.experience_id]
    return tuple(out)


def _giveups(prev: Optional[NavigationExperience], cause: NavCause, tick: int, settings: NavigationExperienceSettings) -> int:
    """The give-ups of this place for this purpose, across projects: one more for a real failure (OSCILLATION, RING_BLOCKED), and UNCHANGED for an OCCUPIED filing, which is waiting and never counts toward
    `access_giveup_limit` (ruling 476631fe, owner #715 7130979190). The count starts again when the last filing there is ``closed_place_ticks`` old or more: an old trouble is forgotten, and a closed place whose window was served begins anew."""
    if prev is None or tick - _last_filed(prev, settings) >= settings.closed_place_ticks:
        return 0 if cause == NavCause.OCCUPIED else 1
    return prev.project_giveups if cause == NavCause.OCCUPIED else prev.project_giveups + 1


def _needs_served(entity: Any, anchor: Tuple[int, int], carried: FrozenSet[NeedService]) -> FrozenSet[NeedService]:
    """The needs the place at ``anchor`` serves: what the give-up record carries (buildings), and EAT when the subject remembers food showing there (a plant, a carcass), read from its own known places only."""
    def food_here(p: KnownPlace) -> bool:
        return p.seen_state.food_visible and near_anchor((int(p.position[0]), int(p.position[1])), anchor)

    food = any(known_places_of(entity, place_class, food_here) for place_class in (CLASS_NODE, CLASS_CARCASS))
    return carried | {NeedService.EAT} if food else carried


def navigation_experience_update(entity: Any, tick: int, project_id: str, settings: NavigationExperienceSettings) -> NavigationExperienceUpdate:
    """The experience update of one strategic pass for ``entity``: reviews, the upserts its pending give-up records file, and the evictions the cap needs. ``project_id`` is the project current at this pass ("" when none)."""
    memory = entity.cognition.memory.navigation
    stored: Dict[str, NavigationExperience] = {r.experience_id: r for r in memory.records}
    reviews = tuple(
        ExperienceReview(r.experience_id, r.cycle, tick, reason)
        for r in memory.records
        if r.status == NavExperienceStatus.ACTIVE and (reason := due_reason(r, entity, tick, settings)) is not None
    )
    here = (int(entity.navigation.position[0]), int(entity.navigation.position[1]))
    filed: Dict[str, NavigationExperience] = {}
    for rec in entity.navigation.giveup_records:
        if rec.purpose is None:
            NavigationExperienceCounts.note_no_purpose()
            continue
        eid = experience_id_of(rec.anchor, rec.purpose)
        prev = filed.get(eid) or stored.get(eid)
        anchor = (int(rec.anchor[0]), int(rec.anchor[1]))
        giveups = _giveups(prev, rec.cause, tick, settings)
        filed[eid] = NavigationExperience(
            experience_id=eid, anchor=anchor, purpose=rec.purpose, cause=rec.cause, ring_evidence=tuple(rec.ring_evidence),
            from_position=rec.from_position if rec.from_position is not None else here, target_tile=rec.target_tile if rec.target_tile is not None else anchor,
            need_services=_needs_served(entity, anchor, rec.need_services), project_id=project_id, observed_tick=waiting_since(prev, rec, project_id, tick, wayround_settings()), cycle=(prev.cycle + 1) if prev is not None else 1,
            next_review_tick=next_review_tick_of(rec.cause, tuple(rec.ring_evidence), tick, settings, giveups), status=NavExperienceStatus.ACTIVE, reviewed_tick=None, review_reason=None,
            project_giveups=giveups)
    upserts = tuple(filed[k] for k in sorted(filed))
    after = apply_experience_update(memory, NavigationExperienceUpdate(reviews=reviews, upserts=upserts))
    evictions = _evictions(entity, after, set(filed), tick, settings)
    return NavigationExperienceUpdate(reviews=reviews, upserts=upserts, evictions=evictions)

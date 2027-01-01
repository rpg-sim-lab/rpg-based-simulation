"""The blocker lifecycle of the strategic pass: infer, resolve, merge on re-inference (divergence 2.214) and remove after a quiet spell; `StrategicIntelligenceSystem` delegates here."""
from __future__ import annotations

from dataclasses import replace
from typing import Any, Dict, Optional, Tuple

from src.ai.goals.crowd_route import crowded_out_update
from src.content.blocker_settings import access_giveup_limit, service_refusal_settings
from src.content.navigation_experience_settings import navigation_experience_settings
from src.core.busy import gathering
from src.core.giveup_records import HeldTargetAtAnchorCounts, near_anchor
from src.core.navigation_experience import NavCause, NavigationExperienceUpdate
from src.core.service_refusals import consecutive_refusals, service_blocker_id
from src.core.state import AuthoritativeState, EntityState
from src.core.strategic import (
    CONGESTION_BLOCKER_ID,
    BlockerKind,
    BlockerRemoval,
    BlockerState,
    ProjectEnd,
    ProjectState,
    ProjectStatus,
    end_record,
    merge_inferred_blocker,
    quiet_blockers,
)
from src.core.updates import (
    EntityUpdate,
    NavigationUpdate,
    StrategicUpdate,
)
from src.systems.strategic_systems.navigation_experience_step import (
    navigation_experience_update,
)


def reinferred_blockers_update(entity: EntityState, staged: StrategicUpdate, inferred: StrategicUpdate, tick: int) -> StrategicUpdate:
    """``staged`` with this pass's blocker inference folded in (divergence 2.214): a re-inferred blocker MERGES into the stored one (keeps its suppression and failure count, refreshes what is
    observed; `merge_inferred_blocker`), never replaces it; then the quiet-spell removals (`quiet_spell_update`) are merged on top."""
    additions = list(staged.blockers_add_or_update)
    for b in inferred.blockers_add_or_update:
        if b.id not in [x.id for x in additions]:
            additions.append(merge_inferred_blocker(entity.strategic.blockers.get(b.id), b, tick))
    staged = replace(staged, blockers_add_or_update=additions)
    quiet = quiet_spell_update(entity, staged, tick)
    return staged if quiet is None else staged.merge(quiet)


def quiet_spell_update(entity: EntityState, staged: StrategicUpdate, tick: int) -> Optional[StrategicUpdate]:
    """Divergence 2.214: a congestion blocker with `BLOCKER_QUIET_SPELL_TICKS` of observable quiet (`quiet_blockers`: no live resolve_blocker project names it, and the spell counts from its
    last sighting, the end of its suppression and the end of the last project that named it) is removed (``blockers_remove``, reason QUIET_SPELL on ``blockers_removed_for``). No project ends
    with it: none naming it is live. A congestion blocker with no last-seen tick (an old checkpoint) is stamped ``tick`` on first sight. A blocker inferred this pass (in
    ``staged.blockers_add_or_update``) is not removed. Reads only; None when nothing is to be written."""
    staged_ids = {b.id for b in staged.blockers_add_or_update}
    stored = entity.strategic.blockers
    gone = [i for i in quiet_blockers(stored, entity.strategic.projects, tick) if i not in staged_ids and i not in staged.blockers_remove]
    stamps = [replace(b, last_seen_tick=tick) for b in stored.values() if b.id == CONGESTION_BLOCKER_ID and b.last_seen_tick is None and b.id not in staged_ids]
    if not gone and not stamps:
        return None
    return StrategicUpdate(blockers_add_or_update=stamps, blockers_remove=gone, blockers_removed_for={i: BlockerRemoval.QUIET_SPELL for i in gone})


def infer_blockers(
    entity: EntityState,
    last_task: str,
    last_payload: Dict[str, Any],
    navigation_failure: Optional[str] = None,
    current_project: Optional[ProjectState] = None
) -> StrategicUpdate:
    """
    Infer blockers based on recent failures.
    Logic ID: STRAT-191 (Blockers have kind)
    Logic ID: STRAT-192 (Blockers have subject/reference)
    Logic ID: STRAT-193 (Blockers have severity)
    Logic ID: STRAT-194 (Blockers have origin/spawned-from reference where useful)
    VERIFIED v2: strategic_blocker_inference
    """
    blockers = []

    # 1. Navigation Failure (ACCESS blocker)
    if navigation_failure in ("PATH_NOT_FOUND", "STUCK", "OSCILLATING"):
        target_pos = last_payload.get("target_position")
        if target_pos:
            subject = f"{target_pos}"
            kind = "access"
            blockers.append(BlockerState(
                id=f"blocker_access_{int(target_pos[0])}_{int(target_pos[1])}",
                kind=kind,
                subject=subject,
                severity=0.8
            ))

    # Phase 4: Congestion Blocker
    if entity.navigation.wait_count >= 5 or entity.navigation.oscillation_count >= 3:
         blockers.append(BlockerState(
             id=CONGESTION_BLOCKER_ID,
             kind="access",
             subject="congestion",
             severity=0.5
         ))

    # 2. A harvest that found the bag full
    if gathering(entity) or (last_task == "ENTITY_ACT" and last_payload.get("action") == "INTERACT" and last_payload.get("target_id")):
        if current_project and current_project.kind == "harvesting":
            # Check for capacity failure in latest intent results
            if any(r.reason == "INSUFFICIENT_CAPACITY" or r.reason == "INVENTORY_FULL" for r in entity.identity.latest_intent_results):
                blockers.append(BlockerState(
                    id="blocker_inventory_full",
                    kind="inventory",
                    subject="capacity",
                    severity=1.0
                ))

    # 3. Transaction Failures (Generic)
    for result in entity.identity.latest_intent_results:
        if not result.accepted and result.reason in ("INSUFFICIENT_CAPACITY", "INVENTORY_FULL"):
            blockers.append(BlockerState(
                id="blocker_inventory_full",
                kind="inventory",
                subject="capacity",
                severity=1.0
            ))

    if not blockers:
        return StrategicUpdate()

    # Deduplicate by ID
    unique_blockers = {}
    for b in blockers:
        unique_blockers[b.id] = b

    return StrategicUpdate(blockers_add_or_update=list(unique_blockers.values()))


def service_refusal_blockers(entity: EntityState, inferred: StrategicUpdate, tick: int) -> StrategicUpdate:
    """K2 fix B (STRAT-191-194): ``inferred`` plus the blocker for every building service refused the SAME way (action, building) `limit` times in a row for a counted typed reason (the settings are data). A streak whose
    newest refusal is older than the window has lapsed (the subject stopped being refused), so it is not re-inferred and the blocker expires by the quiet spell. ``inferred`` itself when none is filed."""
    if not entity.navigation.service_refusals:
        return inferred
    settings = service_refusal_settings()
    filed = []
    for action, building in sorted({(r.action, r.building) for r in entity.navigation.service_refusals}):
        newest = max(r.tick for r in entity.navigation.service_refusals if (r.action, r.building) == (action, building))
        if tick - newest <= settings.window and consecutive_refusals(entity.navigation.service_refusals, action, building, settings.window, settings.reasons) >= settings.limit:
            filed.append(BlockerState(id=service_blocker_id(action, building), kind=BlockerKind.ACCESS, subject=str(building), severity=settings.severity))
    if not filed:
        return inferred
    return replace(inferred, blockers_add_or_update=[*inferred.blockers_add_or_update, *filed])


def generate_crafting_blockers(
    entity: EntityState,
    recipe_mats: Dict[str, int],
    gold_cost: int
) -> StrategicUpdate:
    """
    Produce a StrategicUpdate containing blockers for missing requirements.
    """
    blockers = []
    inv = entity.inventory

    for mat_id, needed in recipe_mats.items():
        have = sum((s.quantity if hasattr(s, "quantity") else 1) for s in inv.items if (s.item_id if hasattr(s, "item_id") else s) == mat_id)
        if have < needed:
            blockers.append(BlockerState(
                id=f"blocker_mat_{mat_id}",
                kind="material",
                subject=mat_id,
                severity=min(1.0, (needed - have) / needed),
                target_quantity=needed
            ))

    if inv.gold < gold_cost:
        blockers.append(BlockerState(
            id="blocker_gold",
            kind="material",
            subject="gold",
            severity=min(1.0, (gold_cost - inv.gold) / gold_cost),
            target_quantity=gold_cost
        ))

    return StrategicUpdate(blockers_add_or_update=blockers)


def giveup_project_end_update(entity: EntityState, staged: StrategicUpdate, experience: NavigationExperienceUpdate, tick: int, limit: int) -> Optional[StrategicUpdate]:
    """The project end of the give-up consume step (design section 8; divergence 2.220): when an experience the pass files has ``project_giveups`` at ``limit`` (``access_giveup_limit``), the number of give-ups of one
    place for one purpose within the project CURRENT at this pass, that project ends, typed `DESTINATION_GIVEN_UP`, with its current project and objective cleared in the same update. Nothing ends when the subject has no
    current project, or when its project already ended. Files NO ACCESS blocker: the memory of the place is the experience. Reads only; None when nothing ends."""
    project_id = staged.current_project_id_set if staged.current_project_id_set is not None else entity.strategic.current_project_id
    if not project_id or not any(r.cause != NavCause.OCCUPIED and r.project_giveups >= limit for r in experience.upserts):
        return None
    project = next((p for p in reversed(staged.projects_add_or_update) if p.id == project_id), None) or entity.strategic.projects.get(project_id)
    if project is None or project.ended_by is not None:
        return None
    return StrategicUpdate(
        projects_add_or_update=[end_record(project, ProjectStatus.ABANDONED, ProjectEnd.DESTINATION_GIVEN_UP, tick)],
        current_project_id_set="",
        current_objective_id_set="",
    )


def consume_giveup_records(entity: EntityState, staged: StrategicUpdate, ent_upd: Optional[EntityUpdate], tick: int,
                           state: Optional[AuthoritativeState] = None) -> Tuple[StrategicUpdate, EntityUpdate]:
    """The give-up consume step of one strategic pass (F2, divergence 2.220): ``staged`` with the typed project end of `giveup_project_end_update` folded in, and ``ent_upd`` carrying the
    typed clear of the records, so none outlives a pass (also when no project is current). A subject holding no record is returned unchanged; the limit is read from the catalog only then.
    The #996 rework: the same step also computes the subject's navigation experience update (`navigation_experience_update`: reviews of due records, an upsert per pending give-up, evictions at the cap) and
    stages it on ``ent_upd``; it runs whenever the subject holds a pending record or an experience, so a due record is reviewed on any pass that serves the subject. It files NO ACCESS blocker: ``staged`` gets only
    the typed project end (`giveup_project_end_update`) or, when that ends nothing, `crowded_out_update`, which reads ``state`` (None: a caller with no world, which can know of no other place)."""
    cur = ent_upd if ent_upd is not None else EntityUpdate(entity_id=entity.id)
    nx = NavigationExperienceUpdate()
    if entity.navigation.giveup_records or entity.cognition.memory.navigation.records:
        project_id = (staged.current_project_id_set if staged.current_project_id_set is not None else entity.strategic.current_project_id) or ""
        nx = navigation_experience_update(entity, tick, project_id, navigation_experience_settings())
        if not nx.is_noop():
            cur = replace(cur, navigation_experience=cur.navigation_experience.merge(nx) if cur.navigation_experience is not None else nx)
    if not entity.navigation.giveup_records:
        return staged, cur
    held = entity.navigation.target
    if held is not None and any(near_anchor(held, r.anchor) for r in entity.navigation.giveup_records):
        HeldTargetAtAnchorCounts.note()  # v2.1c: report only, never cleared here: only a writer that skips `destination_suppressed` can hold a target at the anchor
    filed = giveup_project_end_update(entity, staged, nx, tick, access_giveup_limit())
    if filed is None and state is not None:
        filed = crowded_out_update(entity, staged, state, tick)
    clear = NavigationUpdate(giveup_records_clear=True)
    return (staged if filed is None else staged.merge(filed)), replace(cur, navigation=(cur.navigation or NavigationUpdate()).merge(clear))


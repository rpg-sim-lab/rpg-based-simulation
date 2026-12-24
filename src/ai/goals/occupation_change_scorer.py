from __future__ import annotations
from typing import Callable, Dict, Optional, Tuple

from src.ai.goals.base import GoalScorer, GoalScore
from src.core.state import EntityState, AuthoritativeState, RegionState
from src.ai.job_eligibility import may_take_open_job
from src.content.occupation_roles import JobCandidate, job_filled_by, open_job_candidates
from src.core.strategic import GoalKind, ProjectKind, ObjectiveKind
from src.world.occupation_config import MIN_OCCUPATION_SLOTS


def _holders_by_job(state: AuthoritativeState, region: RegionState, jobs: Tuple[JobCandidate, ...], region_of: Callable) -> Dict[str, int]:
    """The living bodies of this region counted by the open job their occupation fills.

    One pass over all entities, however many jobs are checked (same per-entity-per-tick cost class as RegionStabilizationGoalScorer).
    """
    counts = {job.role_id: 0 for job in jobs}
    for other in state.entities.values():
        if not other.combat.alive:
            continue
        filled = job_filled_by(other.identity)
        if filled not in counts:
            continue
        other_region = region_of(other.navigation.position, state)
        if other_region is not None and other_region.id == region.id:
            counts[filled] += 1
    return counts


class OccupationChangeGoalScorer(GoalScorer):
    """
    GoalScorer for a body whose occupation may take up work, taking an open, skill-matched job
    (the roles the catalog declares open_job), registered under GoalKind.OCCUPATION_CHANGE as one candidate among
    many in tier 5 of StrategicIntelligenceSystem.evaluate_strategic_intent()
    (src/systems/strategic_systems/intelligence.py). Structured to mirror
    RegionStabilizationGoalScorer exactly -- see plan.md TCK-20260824-OCCUPATION-CHANGE-TRIGGER,
    Design Decisions 1-3.
    """

    def score(self, entity: EntityState, state: AuthoritativeState) -> GoalScore:
        if not may_take_open_job(entity.identity):
            return GoalScore(kind=GoalKind.OCCUPATION_CHANGE, utility=0.0, target_id=None)

        from src.engine.legality import LegalityServiceV2

        region = LegalityServiceV2.get_region_for_position(entity.navigation.position, state)
        if region is None:
            return GoalScore(kind=GoalKind.OCCUPATION_CHANGE, utility=0.0, target_id=None)

        jobs = open_job_candidates()
        counts = _holders_by_job(state, region, jobs, LegalityServiceV2.get_region_for_position)

        xmin, ymin, xmax, ymax = region.bounds
        area = (xmax - xmin) * (ymax - ymin)

        dest_role: Optional[int] = None
        for job in jobs:
            target_count = max(MIN_OCCUPATION_SLOTS, int((area / 10000.0) * job.density))
            skill_ok = getattr(entity.attributes, job.aptitude_attribute) >= 5
            if counts[job.role_id] < target_count and skill_ok:
                dest_role = job.legacy_role
                break

        if dest_role is None:
            return GoalScore(kind=GoalKind.OCCUPATION_CHANGE, utility=0.0, target_id=None)

        from src.systems.strategic_systems.intelligence import (
            _ADVENTURE_ROUTE_SCORE_MAX,
            _GOAL_UTILITY_SCORE_MAX,
        )

        # Design Decision: unlike RegionStabilizationGoalScorer's urgency-proportional score, this
        # trigger is a binary match/no-match condition, not a graduated signal -- a flat
        # near-ceiling constant honestly represents "conditions met, fire now" without inventing
        # a fake continuous metric.
        raw_score = _ADVENTURE_ROUTE_SCORE_MAX * 0.9
        utility = (raw_score / _ADVENTURE_ROUTE_SCORE_MAX) * _GOAL_UTILITY_SCORE_MAX

        target_pos: Tuple[float, float] = (
            (region.bounds[0] + region.bounds[2]) / 2.0,
            (region.bounds[1] + region.bounds[3]) / 2.0,
        )

        return GoalScore(
            kind=GoalKind.OCCUPATION_CHANGE,
            utility=utility,
            target_id=region.id,
            target_pos=target_pos,
            metadata={
                "region_id": region.id,
                "dest_role": int(dest_role),
                "raw_score": raw_score,
                "proj_kind": ProjectKind.CAREER_CHANGE,
                "obj_kind": ObjectiveKind.CHANGE_OCCUPATION,
            },
        )

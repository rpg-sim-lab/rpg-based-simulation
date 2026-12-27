"""The canonical dicts of an entity's strategic and social strata, for the replay digest.

Kept beside ``state.py`` (which re-exports both names) so the world-state module stays under its length ceiling.
"""
from __future__ import annotations

from dataclasses import asdict
from typing import TYPE_CHECKING, Any, Dict

if TYPE_CHECKING:
    from src.core.models.social import SocialComponent
    from src.core.strategic import StrategicComponent


def _contract_dict(contract: Any) -> Dict[str, Any]:
    """One contract, with ``task`` and the task's ``place`` omitted while None, so a contract without them hashes as before."""
    data = {**asdict(contract), "kind": str(contract.kind), "status": str(contract.status)}
    if contract.task is None:
        del data["task"]
    elif contract.task.place is None:
        del data["task"]["place"]
    return data


def _strategic_when_held(strategic: "StrategicComponent") -> Dict[str, Any]:
    """The strategic records omitted while empty, so a state that never held one hashes as before."""
    held: Dict[str, Any] = {}
    if strategic.ask_again_at:
        held["ask_again_at"] = dict(sorted(strategic.ask_again_at.items()))
    if strategic.agreed_tasks:
        held["agreed_tasks"] = {k: asdict(v) for k, v in sorted(strategic.agreed_tasks.items())}
    return held


def strategic_canonical_dict(strategic: "StrategicComponent") -> Dict[str, Any]:
    """The canonical dict of an entity's strategic stratum (moved verbatim out of `EntityState.to_canonical_dict`, TCK-20261124-THE-PER-TICK-REPLAY-DIGEST-WALKS-THE-WHOLE-STATE-EVERY-TICK; the same value, so the digest is unchanged)."""
    canonical: Dict[str, Any] = {
        "current_project_id": strategic.current_project_id,
        "current_objective_id": strategic.current_objective_id,
        "home_region_id": strategic.home_region_id,
        "primary_overload_source": strategic.primary_overload_source,
        "last_overload_tick": strategic.last_overload_tick,
        # "profile" is intentionally excluded: CognitionProfile is derived from
        # entity attributes (WIS/INT/level/archetype), which are already covered
        # above -- a divergence there cannot be independent of already-detected state.
        "projects": {k: {
            "kind": v.kind,
             "status": str(v.status),
            "active_objective_id": v.active_objective_id,
            "objectives": v.canonical_objectives(),
            **v.canonical_extra(),
        } for k, v in sorted(strategic.projects.items())},
        "directives": {k: asdict(v) for k, v in sorted(strategic.directives.items())},
        "blockers": {k: v.canonical_dict() for k, v in sorted(strategic.blockers.items())},
        "leads": {k: v.canonical_dict() for k, v in sorted(strategic.leads.items())},
        "concerns": {k: asdict(v) for k, v in sorted(strategic.concerns.items())},
        "candidate_zones": {k: asdict(v) for k, v in sorted(strategic.candidate_zones.items())},
        "hypotheses": {k: asdict(v) for k, v in sorted(strategic.hypotheses.items())},
        "source_trust": {str(k): asdict(v) for k, v in sorted(strategic.source_trust.items())},
        "contracts": {k: _contract_dict(v) for k, v in sorted(strategic.contracts.items())},
        "turning_points": [{**asdict(tp), "kind": str(tp.kind)} for tp in strategic.turning_points],
        "committed_intentions": [asdict(ci) for ci in strategic.committed_intentions],
        "boredom": dict(sorted(strategic.boredom.items())),
        "beliefs": {k: asdict(v) for k, v in sorted(strategic.beliefs.items())},
        "marriages": {k: asdict(v) for k, v in sorted(strategic.marriages.items())},
        **_strategic_when_held(strategic),
    }
    return canonical


def social_canonical_dict(social: "SocialComponent") -> Dict[str, Any]:
    """The canonical dict of an entity's social stratum (moved verbatim out of `EntityState.to_canonical_dict`, TCK-20261124-THE-PER-TICK-REPLAY-DIGEST-WALKS-THE-WHOLE-STATE-EVERY-TICK; the same value, so the digest is unchanged)."""
    return {
        "trust_history": {str(k): v for k, v in sorted(social.trust_history.items())},
        "familiarity_history": {str(k): v for k, v in sorted(social.familiarity_history.items())},
        "debt_history": {str(k): v for k, v in sorted(social.debt_history.items())},
        "fear_history": {str(k): v for k, v in sorted(social.fear_history.items())},
        "grudge_history": {str(k): v for k, v in sorted(social.grudge_history.items())},
        "combat_loss_counts": {str(k): v for k, v in sorted(social.combat_loss_counts.items())},
        "salience_history": {str(k): v for k, v in sorted(social.salience_history.items())},
        "bonds": {str(k): asdict(v) for k, v in sorted(social.bonds.items())},
        "nemesis_ids": sorted(social.nemesis_ids),
        "place_attachment": dict(sorted(social.place_attachment.items())),
        "regional_reputation": dict(sorted(social.regional_reputation.items())),
        "betrayal_count": social.betrayal_count,
        "betrayal_records": [asdict(b) for b in social.betrayal_records],
        "public_reputation": social.public_reputation,
        "heroism_score": social.heroism_score,
        "notoriety_score": social.notoriety_score,
        "last_offer_tick": social.last_offer_tick,
        "rejection_count": {str(k): v for k, v in sorted(social.rejection_count.items())},
    }

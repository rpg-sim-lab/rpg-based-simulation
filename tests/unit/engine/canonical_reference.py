"""The reference for the per-tick digest memo (TCK-20261124-THE-PER-TICK-REPLAY-DIGEST-WALKS-THE-WHOLE-STATE-EVERY-TICK).

`reference_entity_canonical_dict` is `EntityState.to_canonical_dict` AS IT WAS ON origin/main cef537d29, with the strategic and social blocks written inline, copied verbatim; the only
changes are the removed read and write of the entity's own `_canonical_cache` (a reference must never answer from a memo) and the keys of the records as they are now. `reference_canonical_data` is `CanonicalStateHasher.to_canonical_data`
with that entity builder. Nothing here uses `CanonicalFragmentMemo`, `strategic_canonical_dict` or `social_canonical_dict`.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict
from typing import Any, Dict

from src.core.state import AuthoritativeState, EntityState
from src.engine.checkpoint import CanonicalStateHasher


def reference_entity_canonical_dict(self: EntityState) -> Dict[str, Any]:
    res = {
        "id": self.id,
        "kind": self.kind,
        "position": self.navigation.position,
        "readiness": self.combat.readiness,
        "active": self.lifecycle.active,
        "action": None if self.action is None else self.action.to_canonical_dict(),
        "identity": self.identity.to_canonical_dict(),
        "attributes": self.attributes.to_canonical_dict(),
        "aptitude": self.aptitude.to_canonical_dict(),
        "inventory": self.inventory.to_canonical_dict(),
        "equipment": {str(k): v for k, v in sorted(self.equipment.slots.items())},
        "strategic": {
            "current_project_id": self.strategic.current_project_id,
            "current_objective_id": self.strategic.current_objective_id,
            "home_region_id": self.strategic.home_region_id,
            "primary_overload_source": self.strategic.primary_overload_source,
            "last_overload_tick": self.strategic.last_overload_tick,
            # "profile" is intentionally excluded: CognitionProfile is derived from
            # entity attributes (WIS/INT/level/archetype), which are already covered
            # above -- a divergence there cannot be independent of already-detected state.
            "projects": {k: {
                "kind": v.kind,
                 "status": str(v.status),
                "active_objective_id": v.active_objective_id,
                "objectives": v.canonical_objectives(),
                **v.canonical_extra(),
            } for k, v in sorted(self.strategic.projects.items())},
            "directives": {k: asdict(v) for k, v in sorted(self.strategic.directives.items())},
            "blockers": {k: v.canonical_dict() for k, v in sorted(self.strategic.blockers.items())},
            "leads": {k: asdict(v) for k, v in sorted(self.strategic.leads.items())},
            "concerns": {k: asdict(v) for k, v in sorted(self.strategic.concerns.items())},
            "source_trust": {str(k): asdict(v) for k, v in sorted(self.strategic.source_trust.items())},
            "contracts": {k: {**asdict(v), "kind": str(v.kind), "status": str(v.status),
                              **({} if v.task is None or v.task.place is not None else {"task": {"kind": v.task.kind, "target": v.task.target}})}
                          for k, v in sorted(self.strategic.contracts.items())},
            "turning_points": [{**asdict(tp), "kind": str(tp.kind)} for tp in self.strategic.turning_points],
            "committed_intentions": [asdict(ci) for ci in self.strategic.committed_intentions],
            "boredom": dict(sorted(self.strategic.boredom.items())),
            "beliefs": {k: asdict(v) for k, v in sorted(self.strategic.beliefs.items())},
            "marriages": {k: asdict(v) for k, v in sorted(self.strategic.marriages.items())},
            **({} if not self.strategic.ask_again_at else {"ask_again_at": dict(sorted(self.strategic.ask_again_at.items()))}),
            **({} if not self.strategic.agreed_tasks else {"agreed_tasks": {k: asdict(v) for k, v in sorted(self.strategic.agreed_tasks.items())}}),
        },
        "social": {
            "cards": {str(k): asdict(v) for k, v in sorted(self.social.cards.items())},
            "regional_reputation": dict(sorted(self.social.regional_reputation.items())),
            "betrayal_count": self.social.betrayal_count,
            "public_reputation": self.social.public_reputation,
            "heroism_score": self.social.heroism_score,
            "notoriety_score": self.social.notoriety_score,
            "last_offer_tick": self.social.last_offer_tick,
        },
        "combat": self.combat.to_canonical_dict(),
        "biological": self.biological.to_canonical_dict(),
        "lifecycle": self.lifecycle.to_canonical_dict(),
        "navigation": self.navigation.to_canonical_dict(),
        "task": {
            "work_kind": self.task.work_kind,
            "payload": dict(sorted(self.task.payload.items())),
            # 2.270: the approach memory, present only when there is one (a task with none digests as before the field existed)
            **({} if self.task.approach is None else {"approach": {
                "quarry_id": self.task.approach.quarry_id, "distance": self.task.approach.distance,
                "quarry_position": list(self.task.approach.quarry_position), "own_position": list(self.task.approach.own_position),
                "nearest": self.task.approach.nearest, "no_gain": self.task.approach.no_gain}}),
            # the held intent, present only when there is one, written out here so the reference does not share the code it checks
            **({} if self.task.held_intent is None else {"held_intent": {
                "action": self.task.held_intent.action.value,
                "subject": None if self.task.held_intent.subject is None else {
                    "kind": self.task.held_intent.subject.kind.value, "ids": list(self.task.held_intent.subject.ids)},
                "since_tick": self.task.held_intent.since_tick}}),
        },
        "group_id": self.identity.group_id,
        "properties": dict(sorted(self.identity.properties.items())),
        "self_model": self.self_model.to_canonical_dict(),
        "cognition": self.cognition.to_canonical_dict(),
    }
    # what the body is doing (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING), present only while set, written out here as the other parts are
    if self.action is not None:
        res["action"] = {"action": self.action.action, "target": {"sort": self.action.target.sort.value, "number": self.action.target.number},
                         "what": self.action.what, "since_tick": self.action.since_tick, "until_tick": self.action.until_tick}
    return res



def reference_canonical_data(state: AuthoritativeState) -> Dict[str, Any]:
    data = CanonicalStateHasher.to_canonical_data(state)
    data["entities"] = {str(eid): reference_entity_canonical_dict(state.entities[eid]) for eid in sorted(state.entities.keys())}
    return data


def reference_json(state: AuthoritativeState, pretty: bool = False) -> str:
    data = reference_canonical_data(state)
    return json.dumps(data, sort_keys=True, indent=2) if pretty else json.dumps(data, sort_keys=True, separators=(",", ":"))


def reference_digest(state: AuthoritativeState) -> str:
    return hashlib.sha256(reference_json(state).encode("utf-8")).hexdigest()

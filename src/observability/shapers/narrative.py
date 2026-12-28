"""Narrative (quest) event shaper."""
from __future__ import annotations

import time
from typing import List

from src.core.quests import QuestState
from src.core.state import AuthoritativeState
from src.core.updates import StateUpdate
from src.observability.config import ObservabilityMode
from src.observability.events import QuestEvent, SimulationEvent
from src.observability.shapers.current_view import current_projects as _current_projects


class NarrativeShaper:
    """NARRATIVE domain shaper — quest_event (TCK-20260807-QUEST-EVENT-PUSH-MIGRATION).

    `event_extractor.py`'s Phase 2 push-migration epic left `quest_event` (entity-project quest
    lifecycle, `SOC-241`, scored by `NarrativeScorer`) unmigrated based on a raw-JSONL inspection
    that concluded it "already come[s] from `quest_system`, a separate live-emission source" —
    that conclusion was wrong (confirmed by reading `event_extractor.py:787-823` directly: it
    constructs `QuestEvent` right there, in the ordinary post-tick diffing loop, gated by neither
    push flag). The mechanism the epic's inspection likely actually saw is
    `QuestOpportunityRewardSystem`'s `WorldEvent(category=QUEST_COMPLETED)`
    (`src/engine/pipeline_phases/quest_opportunity_rewards.py`) -- a genuinely different, already-
    live mechanism for a different registry (`state.quest_registry`'s `QuestOpportunity`
    entries), not the entity-project `QuestState` lifecycle this shaper covers.

    Reconstructs each entity's current `projects` dict via `_current_projects()` (same
    prior-full-state + this-tick-delta pattern as `_current_leads()`) and diffs `QuestState`
    instances' `quest_status` field against the prior snapshot -- byte-identical logic to
    `event_extractor.py`'s own block, just reading `update` instead of post-apply
    `current_state`. No per-run state needed (unlike `StrategyShaper`/`FactionShaper`): this is a
    same-tick prior-vs-current diff with no "once per run" gating semantics.
    """

    def shape(
        self,
        prior_state: AuthoritativeState,
        update: StateUpdate,
        tick: int,
        mode: ObservabilityMode = ObservabilityMode.LIGHT,
    ) -> List[SimulationEvent]:
        # No volumization rule applies to quest_event (same confirmation as EconomyShaper/
        # FactionShaper/StrategyShaper — not one of event_extractor.py's 3 mode-gated types).
        # `mode` accepted for EventShaper protocol conformance only.
        events: List[SimulationEvent] = []
        now = time.time()
        entity_updates = getattr(update, "entity_updates", None) or {}

        for eid, e_upd in entity_updates.items():
            prior_ent = prior_state.entities.get(eid)
            if prior_ent is None:
                continue

            strategic_upd = getattr(e_upd, "strategic", None)
            if strategic_upd is None:
                continue

            prior_projects = getattr(getattr(prior_ent, "strategic", None), "projects", None) or {}
            current_projects = _current_projects(prior_ent, strategic_upd)

            for qid, qstate in current_projects.items():
                if not isinstance(qstate, QuestState):
                    continue
                prior_qstate = prior_projects.get(qid)

                # Same field/payload contract as event_extractor.py's own block
                # (TCK-20260807-QUEST-EVENT-TYPE-FILTER-BUG): quest_status (QuestStatus), not the
                # generic ProjectState.status; explicit payload={"status": ...} since QuestEvent
                # .status is a top-level Pydantic field never copied into .payload by
                # ObservabilityEventEnvelope.from_simulation_event().
                if prior_qstate is None or not isinstance(prior_qstate, QuestState):
                    events.append(QuestEvent(
                        tick=tick, timestamp=now, entity_id=eid,
                        quest_id=qid, status="started",
                        payload={"status": "started"},
                    ))
                elif prior_qstate.quest_status != qstate.quest_status:
                    status_str = qstate.quest_status.name.lower()
                    events.append(QuestEvent(
                        tick=tick, timestamp=now, entity_id=eid,
                        quest_id=qid, status=status_str,
                        payload={"status": status_str},
                    ))

        return events

"""An entity's current leads and projects, rebuilt from ``prior_state`` plus this tick's update."""
from __future__ import annotations

from typing import Any


def current_leads(prior_ent: Any, strategic_upd: Any) -> dict:
    """Reconstructs an entity's current full `leads` dict from `prior_state`'s full snapshot
    (`prior_ent.strategic.leads`) plus this tick's `StrategicUpdate` delta
    (`leads_add_or_update`/`leads_remove`) -- `AuthoritativeState` is a full snapshot each tick,
    not an incremental structure, so prior-full-state + this-tick-delta == current-full-state for
    any field the delta actually captures. This is what lets `belief_stale` (which needs to
    re-check EVERY current lead, not just ones that changed this tick) stay push-ready without
    reading post-apply `current_state` at all — see StrategyShaper's docstring."""
    leads = dict(getattr(getattr(prior_ent, "strategic", None), "leads", None) or {})
    if strategic_upd is None:
        return leads
    for lead in (getattr(strategic_upd, "leads_add_or_update", None) or []):
        leads[lead.id] = lead
    for lid in (getattr(strategic_upd, "leads_remove", None) or ()):
        leads.pop(lid, None)
    return leads


def current_projects(prior_ent: Any, strategic_upd: Any) -> dict:
    """Reconstructs an entity's current full `projects` dict from `prior_state`'s full snapshot
    (`prior_ent.strategic.projects`) plus this tick's `StrategicUpdate` delta
    (`projects_add_or_update`/`projects_remove`) -- same reconstruction pattern as
    `_current_leads()`, used by `NarrativeShaper` to detect QuestState status transitions without
    reading post-apply `current_state` (TCK-20260807-QUEST-EVENT-PUSH-MIGRATION)."""
    projects = dict(getattr(getattr(prior_ent, "strategic", None), "projects", None) or {})
    if strategic_upd is None:
        return projects
    for project in (getattr(strategic_upd, "projects_add_or_update", None) or []):
        projects[project.id] = project
    for pid in (getattr(strategic_upd, "projects_remove", None) or ()):
        projects.pop(pid, None)
    return projects

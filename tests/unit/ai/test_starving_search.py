"""A starving body that knows no food widens its search as hunger rises and may search at night with reduced sight (TCK-20261211-A-STARVING-BODY-THAT-KNOWS-NO-FOOD-WIDENS-ITS-SEARCH-AND-MAY-SEARCH-AT-NIGHT; owner decisions 2026-12-11). The values are data
(planner defaults, not measured), so the tests read them from the settings and build their cases around them."""
from __future__ import annotations

from dataclasses import replace

import pytest

import src.core.registries  # noqa: F401
from src.ai.goals.base import NeedAccess, OpeningStepKind
from src.ai.goals.opening_steps import TOO_DARK, opening_steps
from src.ai.goals.scorers import EatScorer
from src.content.perception_settings import perception_settings
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, RegionState
from src.core.strategic import GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus, SEARCH_TARGET_ID
from src.core.updates import StateUpdate
from src.engine import known_places as kp
from src.engine import search_cells as sc
from src.engine.known_places import PROBE_NIGHT, PROBE_OK, PROBE_TOO_DARK, KnownPlacesPhase, place_due, search_probe
from src.world.perception.gate import PerceptionSettingsError, validate_perception_settings
from tests.helpers.clock import DAY_WORLD_TIME

S = perception_settings()
NIGHT_WORLD_TIME = 0
LINE = S.search_night_hunger_line


@pytest.fixture(scope="module", autouse=True)
def _consumers():
    from src.content.repository import CatalogRepository
    from src.engine.behavior_consumers import configure_behavior_consumers, reset_behavior_consumers

    repo = CatalogRepository("data/content")
    repo.load_all()
    configure_behavior_consumers(repo)
    yield
    reset_behavior_consumers()


class _DimGate:
    """By day every class is perceived; at night only at ``night_reach`` tiles or closer (a body with weak night sight)."""
    unprofiled_counts: dict = {}

    def __init__(self, night_reach):
        self.night_reach = night_reach

    def can_perceive(self, subject, signals, ctx):
        seen = not ctx.get("night", False) or ctx["distance"] <= self.night_reach
        return type("R", (), {"perceived": seen, "confidence": 1.0, "signals_used": ["visibility"]})()


def _wolf(hunger, pos=(52.0, 52.0), home=None, leash=0.0, sleep_debt=0.0):
    nav = {"home_position": home, "leash_radius": leash} if home is not None else {}
    e = V2EntityBuilder(1).kind("wolf").location(*pos).navigation(**nav).build()
    return replace(e, biological=replace(e.biological, hunger=hunger, sleep_debt=sleep_debt))


def _chain(n=8):
    """A row of regions 40 tiles wide with no gap between them: ring k of the first is regions 0..k."""
    return {f"r{i}": RegionState(id=f"r{i}", name=f"r{i}", bounds=(40 * i, 0, 40 * i + 39, 39), kind="WILDERNESS") for i in range(n)}


def _state(body, tick=500, world_time=DAY_WORLD_TIME, regions=None):
    regions = regions or {"r": RegionState(id="r", name="r", bounds=(0, 0, 100, 100), kind="WILDERNESS")}
    return AuthoritativeState(tick=tick, seed=1, world_time=world_time, entities={body.id: body}, regions=regions, town_center=(25, 25))


def _search(body, state):
    return next(s for s in opening_steps(body, state) if s.kind is OpeningStepKind.SEARCH)


# --- widening ---

def test_extra_rings_grow_with_hunger_from_the_onset_and_stop_at_the_cap():
    onset, step, cap = S.search_widen_hunger_onset, S.search_widen_hunger_step, S.search_widen_rings_cap
    assert sc.extra_rings(onset - 0.1, S) == 0
    assert sc.extra_rings(onset, S) == min(cap, 1)
    assert sc.extra_rings(onset + step, S) == min(cap, 2)
    assert sc.extra_rings(1000.0, S) == cap


def test_an_unhomed_body_gets_one_more_tier_per_extra_ring():
    calm, starving = _wolf(0.0, pos=(20.0, 20.0)), _wolf(100.0, pos=(20.0, 20.0))
    chain = _chain()
    assert len(sc.area_tiers(_state(calm, regions=chain), calm, S)) == S.search_region_rings_max + 1
    wide = sc.area_tiers(_state(starving, regions=chain), starving, S)
    assert len(wide) == S.search_region_rings_max + sc.extra_rings(100.0, S) + 1
    assert wide[-1][1]((40 * (len(wide) - 1) + 5, 5))   # the farthest tier holds the farthest ring's region


def test_a_homed_body_widens_past_one_ring_as_it_starves_and_not_at_all_below_the_pressing_line():
    calm, starving = _wolf(0.0, pos=(20.0, 20.0), home=(20.0, 20.0), leash=10.0), _wolf(100.0, pos=(20.0, 20.0), home=(20.0, 20.0), leash=10.0)
    chain = _chain()
    assert len(sc.area_tiers(_state(calm, regions=chain), calm, S)) == 1
    total = S.search_region_rings_max + sc.extra_rings(100.0, S)
    assert len(sc.area_tiers(_state(starving, regions=chain), starving, S)) == 1 + len(range(max(S.search_region_rings_max, 1), total + 1))   # the leash box, then one tier per ring


def test_a_starving_body_whose_first_rings_are_swept_walks_into_a_farther_ring_and_does_not_re_sweep():
    chain = _chain()
    calm, starving = _wolf(0.0, pos=(20.0, 20.0)), _wolf(100.0, pos=(20.0, 20.0))
    near = set().union(*(cells for cells, _ in sc.area_tiers(_state(calm, regions=chain), calm, S)))
    swept = {cell: 499 for cell in near}
    for body in (calm, starving):
        marked = replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, spatial=replace(body.cognition.memory.spatial, swept_cells=swept))))
        found = sc.next_search_target(_state(marked, regions=chain), marked, S)
        if body is calm:
            assert found == (None, True)   # searched out: the hold this ticket removes
        else:
            target, searched_out = found
            assert not searched_out and sc.cell_of(target, S.search_cell_tiles) not in near


# --- the night choice ---

def test_below_the_night_line_a_dark_probe_stays_too_dark(monkeypatch):
    monkeypatch.setattr(kp, "get_perception_gate", lambda: _DimGate(S.search_night_reach_tiles))
    body = _wolf(LINE - 0.1)
    assert search_probe(_state(body, world_time=NIGHT_WORLD_TIME), body, S) == PROBE_TOO_DARK


def test_at_the_night_line_the_probe_passes_at_the_reduced_reach_only(monkeypatch):
    body = _wolf(LINE)
    night = _state(body, world_time=NIGHT_WORLD_TIME)
    monkeypatch.setattr(kp, "get_perception_gate", lambda: _DimGate(S.search_night_reach_tiles))
    assert search_probe(night, body, S) == PROBE_NIGHT
    assert search_probe(_state(body), body, S) == PROBE_OK   # by day nothing changes
    monkeypatch.setattr(kp, "get_perception_gate", lambda: _DimGate(S.search_night_reach_tiles - 1))
    assert search_probe(night, body, S) == PROBE_TOO_DARK   # no sense reaches even that


def test_the_search_step_opens_at_night_for_a_starving_body_and_its_pull_is_scaled(monkeypatch):
    monkeypatch.setattr(kp, "get_perception_gate", lambda: _DimGate(S.search_night_reach_tiles))
    body = _wolf(100.0)
    night, day = _state(body, world_time=NIGHT_WORLD_TIME), _state(body)
    step = _search(body, night)
    assert step.available and step.night is True
    assert _search(body, day).night is False
    lit, dark = EatScorer().score(body, day), EatScorer().score(body, night)
    assert dark.kind is GoalKind.HUNGER and dark.need_access is NeedAccess.NO_KNOWN_WAY
    assert dark.utility == pytest.approx(lit.utility * S.search_night_utility_factor)


def test_a_dim_sighted_body_below_the_line_holds_with_too_dark(monkeypatch):
    monkeypatch.setattr(kp, "get_perception_gate", lambda: _DimGate(S.search_night_reach_tiles))
    body = _wolf(LINE - 5.0)
    step = _search(body, _state(body, world_time=NIGHT_WORLD_TIME))
    assert not step.available and step.reason == TOO_DARK


def _hunting(body):
    obj = ObjectiveState(id="hunger_search", kind=ObjectiveKind.REACH_LOCATION, target=SEARCH_TARGET_ID, target_position=(50.0, 40.0), status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="proj_1", kind=GoalKind.HUNGER, status=ProjectStatus.ACTIVE, score=90.0, objectives=[obj], active_objective_id=obj.id)
    return replace(body, strategic=replace(body.strategic, projects={project.id: project}, current_project_id=project.id))


def test_a_night_mark_lives_only_the_night_life_and_a_miss_under_it_is_night_not_unexplained(monkeypatch):
    monkeypatch.setattr(kp, "get_perception_gate", lambda: _DimGate(S.search_night_reach_tiles))
    tick = next(t for t in range(3000, 3020) if place_due(1, t, S.place_perception_every_ticks))
    body = _hunting(_wolf(100.0))
    night = _state(body, tick=tick, world_time=NIGHT_WORLD_TIME)
    marked = KnownPlacesPhase.apply(night, StateUpdate()).entity_updates[1].cognition_bundle_set.memory.spatial
    cell = sc.cell_of((52.0, 52.0), S.search_cell_tiles)
    written = marked.swept_cells[cell]
    assert written == tick - (S.search_cell_forget_ticks - S.search_night_mark_forget_ticks)
    assert sc.is_swept(marked, cell, tick + S.search_night_mark_forget_ticks - 1, S.search_cell_forget_ticks)
    assert not sc.is_swept(marked, cell, tick + S.search_night_mark_forget_ticks, S.search_cell_forget_ticks)
    held = replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, spatial=marked)))
    assert kp.is_night_mark(held, cell, tick + S.place_perception_every_ticks, S) is True
    fresh = replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, spatial=replace(marked, swept_cells={cell: tick}))))
    assert kp.is_night_mark(fresh, cell, tick + S.place_perception_every_ticks, S) is False


@pytest.mark.parametrize("bad", [dict(search_night_mark_forget_ticks=S.search_cell_forget_ticks - 2 * S.place_perception_every_ticks), dict(search_night_reach_tiles=S.search_cell_tiles + S.search_mark_tiles + 1)])
def test_the_load_check_refuses_night_values_that_break_a_mark(bad):
    validate_perception_settings(S)
    with pytest.raises(PerceptionSettingsError):
        validate_perception_settings(replace(S, **bad))

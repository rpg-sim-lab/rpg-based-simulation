"""A starving body that knows no food widens its search as hunger rises and may search at night with reduced sight (TCK-20261211-A-STARVING-BODY-THAT-KNOWS-NO-FOOD-WIDENS-ITS-SEARCH-AND-MAY-SEARCH-AT-NIGHT; owner decisions 2026-12-11). The values are data
(planner defaults, not measured), so the tests read them from the settings and build their cases around them."""
from __future__ import annotations

from dataclasses import replace

import pytest

import src.core.registries  # noqa: F401
from src.ai.goals.base import NeedAccess, OpeningStepKind
from src.ai.goals.opening_steps import TOO_DARK, opening_steps
from src.ai.goals.scorers import EatScorer, SleepScorer
from src.content.perception_settings import perception_settings
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, RegionState, ResourceNodeState
from src.core.strategic import GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus, SEARCH_TARGET_ID
from src.core.updates import StateUpdate
from src.engine import known_places as kp
from src.engine import search_cells as sc
from src.engine.known_places import PROBE_NIGHT, PROBE_OK, PROBE_TOO_DARK, KnownPlacesPhase, place_due, search_probe
from src.engine.behavior_consumers import get_perception_gate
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
    assert dark.utility == pytest.approx(100.0 + S.search_night_utility_factor * (lit.utility - 100.0))   # raw + factor x (pull - raw)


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


@pytest.mark.parametrize("bad", [dict(starving_night_vision_steps=S.night_vision_steps + 1), dict(search_night_mark_forget_ticks=S.search_cell_forget_ticks - 2 * S.place_perception_every_ticks), dict(search_night_reach_tiles=S.search_cell_tiles + S.search_mark_tiles + 1)])
def test_the_load_check_refuses_night_values_that_break_a_mark(bad):
    validate_perception_settings(S)
    with pytest.raises(PerceptionSettingsError):
        validate_perception_settings(replace(S, **bad))


@pytest.mark.parametrize("sleep_debt, sleep_wins", [(20.0, False), (90.0, True)])
def test_a_rested_starving_body_searches_over_the_ordinary_goals_and_a_sleepless_one_sleeps(monkeypatch, sleep_debt, sleep_wins):
    """The ordering the night factor is for (rpg-designer 2026-12-12). The ordinary-goal ceilings are those `need_pull` documents: region_stabilization 100, resolve_blocker 103.8, town_return 134.8."""
    monkeypatch.setattr(kp, "get_perception_gate", lambda: _DimGate(S.search_night_reach_tiles))
    body = _wolf(LINE, sleep_debt=sleep_debt)
    night = _state(body, world_time=NIGHT_WORLD_TIME)
    search, sleep = EatScorer().score(body, night), SleepScorer().score(body, night)
    assert search.utility > max(100.0, 103.8, 134.8)
    assert (sleep.utility > search.utility) is sleep_wins


def test_a_night_miss_reads_night_and_a_day_miss_stays_unexplained(monkeypatch):
    monkeypatch.setattr(kp, "get_perception_gate", lambda: _DimGate(S.search_night_reach_tiles))
    node = ResourceNodeState(id=9, kind="berry_thicket", position=(55.0, 55.0), yields_item="wild_berries", remaining_charges=4, max_charges=8, required_ticks=8)
    kind = V2EntityBuilder(1).kind("small_plant_eater").location(52.0, 52.0).build()
    cell = sc.cell_of((55.0, 55.0), S.search_cell_tiles)
    night_tick = 3000 - (S.search_cell_forget_ticks - S.search_night_mark_forget_ticks)
    for written, reason in ((night_tick, "night"), (2995, "unexplained")):
        body = replace(kind, cognition=replace(kind.cognition, memory=replace(kind.cognition.memory, spatial=replace(kind.cognition.memory.spatial, swept_cells={cell: written}))))
        state = replace(_state(body, tick=3000), resource_nodes={9: node})
        assert kp.missed_in_swept_cell(state, body, S, cell) == (("node:9", reason),)


def test_a_full_mark_map_keeps_the_mark_written_now_even_when_it_is_the_oldest():
    spatial = _wolf(100.0).cognition.memory.spatial
    spatial = replace(spatial, swept_cells={(i, 0): 2900 + i for i in range(S.search_cells_max)})
    out = sc.with_marks(spatial, {(3, 3): 900}, 3000, S)
    assert out.swept_cells[(3, 3)] == 900 and len(out.swept_cells) == S.search_cells_max


def test_a_hunger_ring_with_no_region_in_reach_takes_the_nearest_remaining_one():
    """The crowded_frontier stronghold: the nearest region is farther than search_ring_gap_tiles, so widening must still reach it (rpg-planner 2026-12-12)."""
    far = S.search_ring_gap_tiles + 30
    regions = {"home": RegionState(id="home", name="home", bounds=(0, 0, 39, 39), kind="WILDERNESS"),
               "near": RegionState(id="near", name="near", bounds=(40 + far, 0, 79 + far, 39), kind="WILDERNESS"),
               "farther": RegionState(id="farther", name="farther", bounds=(200 + far, 0, 239 + far, 39), kind="WILDERNESS")}
    calm, starving = _wolf(0.0, pos=(20.0, 20.0)), _wolf(100.0, pos=(20.0, 20.0))

    def reached(body, tile):
        return any(allowed(tile) for _, allowed in sc.area_tiers(_state(body, regions=regions), body, S))

    assert not reached(calm, (45 + far, 5))   # below the onset nothing changes
    assert reached(starving, (45 + far, 5)) and reached(starving, (205 + far, 5))
    tiers = sc.area_tiers(_state(starving, regions=regions), starving, S)
    first = next(i for i, (_, allowed) in enumerate(tiers) if allowed((45 + far, 5)))
    assert first < next(i for i, (_, allowed) in enumerate(tiers) if allowed((205 + far, 5)))   # near before far


# --- a starving body strains its eyes (the real gate) ---

@pytest.mark.parametrize("hunger, probe", [(LINE, PROBE_NIGHT), (LINE - 1.0, PROBE_TOO_DARK)])
def test_an_orc_at_the_line_can_search_in_the_dark_and_one_below_cannot(hunger, probe):
    orc = V2EntityBuilder(1).kind("orc").location(52.0, 52.0).build()
    orc = replace(orc, biological=replace(orc.biological, hunger=hunger))
    assert search_probe(_state(orc, world_time=NIGHT_WORLD_TIME), orc, S) == probe


# The wolf reads a building: it gives off no scent, so vision alone decides the confidence (a food node's scent would hide any change to the wolf's sight).
@pytest.mark.parametrize("kind, place_class", [("orc", kp.CLASS_NODE), ("wolf", kp.CLASS_BUILDING)])
def test_the_strain_changes_only_a_body_without_night_vision(kind, place_class):
    signals = kp._signals(S, place_class, True)
    ctx = {"distance": S.search_night_reach_tiles, "reach": S.search_night_reach_tiles, "night": True}
    seen = {}
    for hunger in (LINE - 1.0, LINE):
        body = V2EntityBuilder(1).kind(kind).location(52.0, 52.0).build()
        body = replace(body, biological=replace(body.biological, hunger=hunger))
        seen[hunger] = get_perception_gate().can_perceive(body, signals, ctx)
    if kind == "orc":
        assert not seen[LINE - 1.0].perceived and seen[LINE].perceived
    else:
        assert seen[LINE - 1.0].confidence == seen[LINE].confidence

"""M1 item 4 S3 (KNOW-05; TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES): a VAGUE or APPROXIMATE lead carries no exact coordinate (F3 = 0) through every writer and every
demotion; a guild visit names only a vein's region; a subject told a region walks to it, looks for a bounded time, marks it searched and takes the lead up again only later; a vein is a
destination only once the subject knows it (F2); and the starvation record's true column changes nothing."""
import ast
from dataclasses import replace
from pathlib import Path

import pytest

import src.core.registries  # noqa: F401  (seeds the item registry from content)
import src.engine.kernel as kernel_module
from src.ai.goals.told_area import material_destination
from src.ai.goals.ways import WayKind, true_ways_in_reach, ways_in_reach
from src.content.perception_settings import perception_settings
from src.core.cognition import (
    AreaSearch,
    KnownPlace,
    PlaceRefusal,
    PlaceSign,
    RefusalPurpose,
    SearchIntentKind,
    area_search_key,
)
from src.core.state import ResourceNodeState
from src.core.strategic import BlockerState, LeadCertainty, LeadState
from src.domains.information.lead_location import (
    has_coordinates,
    resolve_location_lead_region_id,
    without_coordinates,
)
from src.domains.information.normalizer import InformationResponseNormalizer
from src.domains.information.schema import InformationQuery
from src.engine.checkpoint_schema import dump_with_schema
from src.engine.known_places import with_known_places
from src.engine.lead_search import (
    SEARCH_POLICIES,
    _carried_over,
    destination_for,
    is_inside,
    region_walk_target,
    with_area_searches,
)
from src.engine.scenario_checkpoint import ScenarioCheckpointer
from src.engine.search_cells import cell_of
from src.platform.rng import DeterministicRNG
from src.scenarios.schema import SimulationScenarioDefinition
from src.strategy.leads import LeadService
from src.systems.strategic_systems.belief import BeliefCycleSystem
from src.systems.strategic_systems.detour import DetourSuggestionSystem
from src.town.guild import GuildAction
from tests.named_run_dirs import remove_restored_run_dirs  # noqa: F401
from tests.unit.engine.checkpoint_helpers import write_checkpoint
from tests.unit.engine.test_known_places_writer import _body, _region, _state

pytestmark = pytest.mark.usefixtures("remove_restored_run_dirs")
SETTINGS = perception_settings()
ORE = "iron_ore"
TOWN = _region("town", "TOWN", bounds=(0, 0, 20, 20))
HILLS = _region("hills", "WILDERNESS", bounds=(40, 0, 60, 20))
MARSH = _region("marsh", "WILDERNESS", bounds=(80, 0, 100, 20))
MATERIAL = SearchIntentKind.MATERIAL
KEY = area_search_key(MATERIAL, ORE, "hills")


def _node(nid, x, y):
    return ResourceNodeState(id=nid, kind="iron_vein", position=(float(x), float(y)), yields_item=ORE, remaining_charges=5, max_charges=5, required_ticks=2)


def _told(lid="l1", region="hills", certainty=LeadCertainty.VAGUE):
    return LeadState(id=lid, kind="location", subject=ORE, certainty=certainty, area_region_id=region)


def _miner(x, y, *leads):
    body = _body(1, "hero", x, y)
    blocker = BlockerState(id="b1", kind="material", subject=ORE, severity=1.0)
    return replace(body, strategic=replace(body.strategic, leads={l.id: l for l in leads}, blockers={"b1": blocker}))


def _world(body, nodes=(), tick=100):
    return _state([body], nodes=list(nodes), regions=[TOWN, HILLS], tick=tick)


def _step(body, state, tick):
    """One memory-writer step at ``tick``: the body with its area searches brought up to date."""
    spatial = body.cognition.memory.spatial
    new = with_area_searches(replace(state, tick=tick), body, spatial, body.cognition, SETTINGS)
    return replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, spatial=new)))


def _knows(body, node):
    place = KnownPlace(f"node:{node.id}", node.kind, node.position, 100, PlaceSign(open=True))
    return with_known_places(body, [place], SETTINGS.known_places_per_kind)


# --- F3: the one rule, at every writer and every demotion ------------------------------------------------------------------------

@pytest.mark.parametrize("detail", ["48.0,12.0", "(48, 12)", "rumours of iron near (48.0, 12.0)"])
@pytest.mark.parametrize("certainty", [LeadCertainty.VAGUE, LeadCertainty.APPROXIMATE])
def test_a_vague_or_approximate_lead_keeps_no_coordinate_and_names_the_region(detail, certainty):
    state = _world(_miner(10, 10))
    lead = without_coordinates(LeadState(id="l", kind="location", subject=ORE, detail=detail, certainty=certainty), state)
    assert lead.detail == "" and lead.area_region_id == "hills" and resolve_location_lead_region_id(lead, state) == "hills"


def test_a_precise_lead_and_a_named_place_are_left_as_they_are():
    precise = LeadState(id="l", kind="location", subject=ORE, detail="48,12", certainty=LeadCertainty.PRECISE)
    named = LeadState(id="l", kind="location", subject=ORE, detail="north_ruin", certainty=LeadCertainty.APPROXIMATE)
    assert without_coordinates(precise, _world(_miner(1, 1))) is precise and without_coordinates(named) is named


def test_every_writer_of_a_vague_or_approximate_lead_drops_the_coordinate():
    body = _miner(10, 10)
    state = _world(body)
    rumour = BeliefCycleSystem.process_rumor(body, ORE, "48,12", 7, 100)
    created = LeadService.create_lead(body, "location", ORE, "48,12", 100)
    partial = InformationResponseNormalizer.normalize_for_state(state, InformationQuery(subject=ORE, kind="material_source"), "s", {"answer_kind": "PARTIAL_LEAD", "details": {"clue_location": "48,12"}})
    for lead in [rumour.leads_add_or_update[0], created, partial.leads[0]]:
        assert lead.certainty != LeadCertainty.PRECISE and not has_coordinates(lead.detail)
    assert not has_coordinates(rumour.beliefs_add_or_update[0].claim)
    assert partial.leads[0].area_region_id == "hills"


def test_both_demotions_of_a_precise_or_stale_lead_drop_the_coordinate():
    precise = LeadState(id="p", kind="location", subject=ORE, detail="48,12", certainty=LeadCertainty.PRECISE)
    stale = LeadState(id="s", kind="location", subject=ORE, detail="48,12", certainty=LeadCertainty.APPROXIMATE, discovered_tick=0)
    body = _miner(10, 10, precise, stale)
    state = _world(body, tick=1000)
    contradicted = BeliefCycleSystem.apply_contradiction(body, "p", "no_hostiles_found", state).leads_add_or_update[0]
    decayed = {l.id: l for l in BeliefCycleSystem.decay_stale_leads(body, state.tick, state=state).leads_add_or_update}["s"]
    for lead in (contradicted, decayed):
        assert lead.certainty in (LeadCertainty.VAGUE, LeadCertainty.APPROXIMATE) and lead.detail == "" and lead.area_region_id == "hills"


def test_every_place_that_builds_or_demotes_a_lead_goes_through_the_rule_or_is_listed():
    """Static F3: a new ``LeadState(`` or ``certainty=`` replace in ``src`` must pass through ``without_coordinates`` or be listed here with why it cannot hold a vague coordinate."""
    listed = {
        "src/town/guild.py": "no detail at all",
        "src/engine/pipeline_phases/paid_information.py": "no detail at all",
        "src/engine/pipeline_phases/lead_contradiction.py": "to EXHAUSTED only",
        "src/systems/strategic_systems/detour.py": "to EXHAUSTED only",
        "src/world/providers/information.py": "a region name, not a coordinate",
        "src/domains/information/normalizer.py": "every lead leaves through without_coordinates",
        "src/certification/scenarios.py": "a PRECISE fixture lead",
        "src/perf/scenarios.py": "no detail at all",
    }
    offenders = []
    for path in sorted(Path("src").rglob("*.py")):
        tree = ast.parse(path.read_text())
        for function in [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]:
            calls = [n for n in ast.walk(function) if isinstance(n, ast.Call)]
            names = [getattr(c.func, "id", getattr(c.func, "attr", "")) for c in calls]
            builds = any(name == "LeadState" for name in names)
            demotes = any(name == "replace" and c.args and isinstance(c.args[0], ast.Name) and c.args[0].id == "lead" and any(k.arg == "certainty" for k in c.keywords) for name, c in zip(names, calls))
            if (builds or demotes) and "without_coordinates" not in names and path.as_posix() not in listed:
                offenders.append(f"{path.as_posix()}::{function.name}")
    # process_observation builds PRECISE leads, which may hold a coordinate; the rule itself is the one place that rewrites detail.
    assert offenders == ["src/systems/strategic_systems/belief.py::process_observation"]


def test_a_lead_without_an_area_hashes_as_before():
    assert "area_region_id" not in LeadState(id="l", kind="location", subject=ORE).canonical_dict()
    assert _told().canonical_dict()["area_region_id"] == "hills"


# --- the guild ------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("vein, region_id", [((5, 5), "town"), ((50, 10), "hills")], ids=["inside_the_guild_region", "outside_it"])
def test_a_guild_visit_lead_names_the_vein_region_and_no_coordinate(vein, region_id):
    body = _body(1, "hero", 10, 10)
    update = GuildAction.visit(body, _world(body, nodes=[_node(1, *vein)]))
    [lead] = update.entity_updates[1].strategic.leads_add_or_update
    assert lead.id == "iron_lead_1" and lead.certainty == LeadCertainty.VAGUE
    assert lead.detail == "" and lead.area_region_id == region_id


def test_a_guild_tells_of_no_vein_that_stands_in_no_region():
    body = _body(1, "hero", 10, 10)
    update = GuildAction.visit(body, _world(body, nodes=[_node(3, 200, 200)]))
    assert update is None or update.entity_updates[1].strategic.leads_add_or_update == []


# --- walk, look, mark -------------------------------------------------------------------------------------------------------------

def _headed(body, state, target="search", region="hills"):
    """``body`` with its navigation target set: where the search of ``region`` sends it, or ``target`` as given."""
    goal = destination_for(state, body, region, SETTINGS) if target == "search" else target
    return replace(body, navigation=replace(body.navigation, target=goal))


def _record(body, key=KEY):
    return body.cognition.memory.spatial.area_searches[key]


def _steps(body, state, ticks):
    for tick in ticks:
        body = _step(body, state, tick)
    return body


def test_outside_the_region_the_subject_walks_to_the_open_tile_nearest_its_centre_and_the_walk_is_not_counted():
    body = _miner(10, 10, _told())
    state = _world(body)
    assert material_destination(state, body, ORE) == (50.0, 10.0)
    walled = replace(state, terrain={(50, 10): "WALL"})
    target = region_walk_target(walled, "hills")
    assert target != (50.0, 10.0) and abs(target[0] - 50.0) + abs(target[1] - 10.0) == 1.0
    body = _step(_headed(body, state), state, 100)
    assert _record(body) == AreaSearch(MATERIAL, ORE, "hills", taken_tick=100, sought_tick=100)


def test_a_way_round_that_leaves_the_region_keeps_the_cell_it_was_going_to_once_the_look_has_begun():
    """The path to a cell may go round a wall through a tile outside the region; sent back to the centre there, the body went in and out until it gave up."""
    body = _miner(41, 5, _told())
    state = _world(body)
    cell = destination_for(state, body, "hills", SETTINGS)
    looking = _step(_headed(body, state), state, 100)
    assert _record(looking).looking() and cell != region_walk_target(state, "hills")

    def one_tile_out(subject):
        return replace(subject, navigation=replace(subject.navigation, position=(39.0, 5.0)))

    assert not is_inside(state, (39.0, 5.0), "hills")
    assert destination_for(state, one_tile_out(looking), "hills", SETTINGS) == cell
    assert destination_for(state, one_tile_out(body), "hills", SETTINGS) == region_walk_target(state, "hills"), "before the look begins it walks to the centre"
    assert _record(_step(one_tile_out(looking), state, 101)).counted_ticks == 1, "a tick outside still counts nothing"


def test_a_wanted_region_the_subject_never_enters_never_advances():
    body = _miner(10, 10, _told(), _told("l2", region="marsh"))
    state = _state([body], regions=[TOWN, HILLS, MARSH], tick=100)
    body = _steps(_headed(body, state), state, range(100, 1101))
    for record in body.cognition.memory.spatial.area_searches.values():
        assert record.counted_ticks == 0 and record.started_tick is None and not record.searched(1100)


@pytest.mark.parametrize("target", [None, (5.0, 5.0)], ids=["idle", "headed_elsewhere_to_eat_rest_or_flee"])
def test_a_subject_inside_the_region_but_not_on_the_search_advances_nothing(target):
    body = _miner(45, 5, _told())
    state = _world(body)
    assert 2 * SETTINGS.lead_search_ticks <= SETTINGS.lead_search_give_up_ticks, (
        "needs 2 * lead_search_ticks <= lead_search_give_up_ticks: the region must not be given up while the test steps")
    body = _steps(_headed(body, state, target), state, range(100, 100 + 2 * SETTINGS.lead_search_ticks))
    assert _record(body) == AreaSearch(MATERIAL, ORE, "hills", taken_tick=100, sought_tick=100)


def test_counted_ticks_inside_and_on_the_search_start_it_then_mark_it_searched_and_the_lead_is_later_taken_up_again():
    body = _miner(45, 5, _told(), _told("l2"))
    state = _world(body)
    first = material_destination(state, body, ORE)
    assert 40 <= first[0] <= 60 and 0 <= first[1] <= 20
    swept = replace(body.cognition.memory.spatial, swept_cells={cell_of(first, SETTINGS.search_cell_tiles): 100})
    moved = replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, spatial=swept)))
    second = material_destination(state, moved, ORE)
    assert second != first and 40 <= second[0] <= 60 and 0 <= second[1] <= 20, "a swept cell is not looked at again"

    body = _step(_headed(body, state), state, 100)
    assert (_record(body).started_tick, _record(body).counted_ticks) == (100, 1)
    ended = 100 + SETTINGS.lead_search_ticks - 1
    body = _steps(body, state, range(101, ended))
    assert _record(body).expires_tick is None
    body = _step(body, state, ended)
    until = ended + SETTINGS.lead_search_recheck_ticks
    assert _record(body).expires_tick == until and _record(body).gave_up_tick is None and _record(body).searched(ended)
    assert body.cognition.memory.spatial.to_canonical_dict()["area_searches"][0]["expires_tick"] == until
    assert material_destination(replace(state, tick=until - 1), body, ORE) is None, "the mark covers every lead of this material and region"
    assert material_destination(replace(state, tick=until), body, ORE) is not None
    idle = _headed(body, state, None)
    assert _record(_step(idle, state, until)) == AreaSearch(MATERIAL, ORE, "hills", taken_tick=until, sought_tick=until)
    free = replace(body, strategic=replace(body.strategic, blockers={}))
    assert _step(free, state, until).cognition.memory.spatial.area_searches == {}, "an expired mark is removed"


def test_a_selected_region_that_is_never_reached_is_given_up_unsearched_and_the_next_one_is_selected():
    body = _miner(10, 10, _told(), _told("l2", region="marsh"))
    state = _state([body], regions=[TOWN, HILLS, MARSH], tick=100)
    marsh = area_search_key(MATERIAL, ORE, "marsh")
    due = 100 + SETTINGS.lead_search_give_up_ticks
    body = _steps(_headed(body, state), state, range(100, due))
    assert _record(body).expires_tick is None and _record(body, marsh).sought_tick is None, "an unselected record is not timed"
    body = _step(body, state, due)
    record = _record(body)
    assert record.gave_up_tick == due and not record.searched(due) and record.closed(due)
    assert material_destination(replace(state, tick=due), body, ORE) == region_walk_target(state, "marsh")
    assert _record(_step(body, state, due + 1), marsh).sought_tick == due + 1


def test_the_selected_region_is_not_taken_back_by_a_reopening_one_and_gets_searched():
    body = _miner(10, 10, _told(), _told("l2", region="marsh"))
    state = _state([body], regions=[TOWN, HILLS, MARSH], tick=100)
    marsh = area_search_key(MATERIAL, ORE, "marsh")
    gave_up = 100 + SETTINGS.lead_search_give_up_ticks
    reopened = gave_up + SETTINGS.lead_search_recheck_ticks
    body = _steps(_headed(body, state), state, range(100, gave_up + 2))
    assert _record(body, marsh).sought_tick == gave_up + 1
    inside = _headed(replace(body, navigation=replace(body.navigation, position=(90.0, 10.0))), state, region="marsh")
    half = SETTINGS.lead_search_ticks // 2
    assert SETTINGS.lead_search_ticks % 2 == 0, "needs an even lead_search_ticks: the search is counted in two halves"
    assert SETTINGS.lead_search_recheck_ticks + half < SETTINGS.lead_search_give_up_ticks, (
        "needs lead_search_recheck_ticks + lead_search_ticks/2 < lead_search_give_up_ticks: marsh must still be sought when its count completes")
    body = _steps(inside, state, range(gave_up + 2, gave_up + 2 + half))
    body = _steps(_headed(body, state, None), state, range(gave_up + 2 + half, reopened + 2))
    assert _record(body).expires_tick is None and _record(body).sought_tick is None, "the first region is open again and not selected"
    later = replace(state, tick=reopened + 2)
    outside = replace(body, navigation=replace(body.navigation, position=(10.0, 10.0)))
    assert is_inside(state, material_destination(later, outside, ORE), "marsh"), "a reopening region never takes the selection back"
    end = reopened + 2 + half
    body = _steps(_headed(body, later, region="marsh"), state, range(reopened + 2, end))
    assert _record(body, marsh).searched(end) and _record(body, marsh).gave_up_tick is None and _record(body, marsh).sought_tick == gave_up + 1
    assert _record(_step(body, state, end)).sought_tick == end, "then the first eligible in lead order"


def test_a_region_selected_again_gets_a_fresh_give_up_budget():
    body = _miner(10, 10, _told())
    state = _world(body)
    body = _step(_headed(body, state), state, 100)
    other = replace(body, strategic=replace(body.strategic, blockers={"b2": BlockerState(id="b2", kind="material", subject="wood", severity=1.0), **body.strategic.blockers}))
    other = _step(other, state, 200)
    assert _record(other).sought_tick is None
    assert _record(_step(replace(other, strategic=body.strategic), state, 5000)).sought_tick == 5000


def test_a_vein_is_a_destination_only_once_the_subject_knows_it_and_that_ends_the_look():
    node = _node(1, 55, 15)
    body = _miner(45, 5, _told())
    state = _world(body, nodes=[node])
    assert material_destination(state, body, ORE) != (55.0, 15.0), "a vein that stands there but is not known is not chosen"
    body = _step(body, state, 100)
    found = _knows(body, node)
    assert material_destination(state, found, ORE) == (55.0, 15.0)
    assert _step(found, state, 101).cognition.memory.spatial.area_searches == {}


def test_the_material_policy_says_a_search_is_found_and_the_lifecycle_takes_that_as_an_argument():
    node = _node(1, 55, 15)
    body = _miner(45, 5, _told())
    state = _world(body, nodes=[node])
    body = _step(body, state, 100)
    record, found = _record(body), SEARCH_POLICIES[MATERIAL].found
    assert _carried_over(state, body, record, True, found) == record
    assert _carried_over(state, _knows(body, node), record, True, found) is None
    assert _carried_over(state, body, record, True, lambda *_: True) is None


def test_a_second_search_intent_kind_waits_for_its_own_sight_check_and_the_brains_choice():
    """The owner's tripwire on the neutral AreaSearch design (#1093 7800077363)."""
    assert set(SearchIntentKind) == {SearchIntentKind.MATERIAL}, (
        "TCK-20261217-AREA-SEARCH-SECOND-KIND-NEEDS-POLICY-SIGHT-AND-BRAIN-CHOICE: before a second SearchIntentKind lands, "
        "(a) the 'looked at' sight check moves into the per-kind SearchPolicy, and "
        "(b) the brain chooses the search and holds it across kinds (today enum order decides)."
    )


def test_the_area_search_dict_carries_its_intent_kind():
    """The executed check behind the state-digest pin on ``intent_kind``. That two records differing only in kind give different dicts cannot be
    built with a one-member enum, so that half is not checked."""
    record = AreaSearch(intent_kind=SearchIntentKind.MATERIAL, subject=ORE, region_id="hills", taken_tick=1)
    assert record.to_canonical_dict()["intent_kind"] == SearchIntentKind.MATERIAL.value


def test_a_lead_that_names_no_place_does_not_hide_a_region_lead():
    nowhere = LeadState(id="a0", kind="location", subject=ORE)
    body = _miner(10, 10, nowhere, _told())
    assert material_destination(_world(body), body, ORE) == (50.0, 10.0)


def test_a_record_of_a_look_ends_when_the_blocker_is_gone_and_an_exhausted_lead_moves_nobody():
    body = _step(_miner(45, 5, _told()), _world(_miner(45, 5, _told())), 100)
    free = replace(body, strategic=replace(body.strategic, blockers={}))
    assert _step(free, _world(free), 101).cognition.memory.spatial.area_searches == {}
    spent = _miner(10, 10, _told(certainty=LeadCertainty.EXHAUSTED))
    assert material_destination(_world(spent), spent, ORE) is None


def test_a_lead_past_the_staleness_line_is_still_followed_and_a_contradicted_one_is_not():
    aged = _miner(10, 10, _told())
    later = _world(aged, tick=1000)
    assert BeliefCycleSystem.decay_stale_leads(aged, later.tick, state=later).leads_add_or_update == []
    assert material_destination(later, aged, ORE) == (50.0, 10.0)
    contradicted = BeliefCycleSystem.apply_contradiction(aged, "l1", "no_vein_there", later).leads_add_or_update[0]
    assert contradicted.certainty == LeadCertainty.EXHAUSTED
    spent = _miner(10, 10, contradicted)
    assert material_destination(_world(spent), spent, ORE) is None


def test_a_coordinate_lead_still_gives_its_tile():
    body = _miner(10, 10, LeadState(id="p", kind="location", subject=ORE, detail="48,12", certainty=LeadCertainty.PRECISE))
    assert material_destination(_world(body), body, ORE) == (48.0, 12.0)


def test_a_detour_is_never_suggested_to_a_coarse_lead_that_names_no_place():
    for certainty in (LeadCertainty.VAGUE, LeadCertainty.APPROXIMATE):
        nowhere = _miner(10, 10, LeadState(id="n", kind="location", subject=ORE, certainty=certainty))
        assert DetourSuggestionSystem.suggest_detours(nowhere, current_tick=100) == []
    precise = _miner(10, 10, LeadState(id="p", kind="location", subject=ORE, certainty=LeadCertainty.PRECISE))
    assert [s.target for s in DetourSuggestionSystem.suggest_detours(precise, current_tick=100)] == [ORE]  # other certainties keep the name


def test_a_vague_lead_with_an_area_is_walked_to_the_region_and_is_no_detour():
    body = _miner(10, 10, _told())
    state = _world(body)
    assert DetourSuggestionSystem.suggest_detours(body, current_tick=100) == []
    assert material_destination(state, body, ORE) == (50.0, 10.0)


# --- the true column is read-only -------------------------------------------------------------------------------------------------

def test_the_true_column_holds_no_subject_memory_changes_no_state_and_draws_no_rng(monkeypatch):
    def _drew(*_a: object, **_k: object) -> None:
        raise AssertionError("the true column drew from the RNG")

    body = _miner(45, 5)
    node = ResourceNodeState(id=1, kind="berry_bush", position=(46.0, 5.0), yields_item="wild_berries", remaining_charges=5, max_charges=5, required_ticks=2)
    state = _world(body, nodes=[node])
    refused = with_known_places(body, [KnownPlace("node:1", "berry_bush", node.position, 1, PlaceSign(open=False), refusals=(PlaceRefusal(RefusalPurpose.TRADE_OR_WORK, 99),))], 8)
    before = (refused.cognition.memory.spatial.to_canonical_dict(), state.entities[1])
    for name in [n for n in vars(DeterministicRNG) if not n.startswith("_")]:
        monkeypatch.setattr(DeterministicRNG, name, _drew)
    assert WayKind.FORAGE in true_ways_in_reach(refused, state), "a stale, refused memory does not hide what truly stands there"
    assert WayKind.FORAGE not in ways_in_reach(refused, state), "what the subject believes is shut"
    assert (refused.cognition.memory.spatial.to_canonical_dict(), state.entities[1]) == before and state.entities[1] is body


# --- checkpoint ----------------------------------------------------------------------------------------------------------------------

def test_a_region_lead_and_its_search_record_survive_a_checkpoint(tmp_path, monkeypatch):
    searched = AreaSearch(MATERIAL, ORE, "hills", taken_tick=5, started_tick=6, expires_tick=706, counted_ticks=200, sought_tick=5)
    body = _body(1, "human", 45, 5)
    spatial = replace(body.cognition.memory.spatial, area_searches={KEY: searched})
    body = replace(body, strategic=replace(body.strategic, leads={"l1": _told()}), cognition=replace(body.cognition, memory=replace(body.cognition.memory, spatial=spatial)))
    state = _world(body)
    payload, schema = dump_with_schema(state)
    path = write_checkpoint(tmp_path / "region.bin", payload, "s", {k: list(v) for k, v in schema.items()})
    seen = {}

    class RecordingKernel:
        def __init__(self, profile: object, state: object, rng: object, *a: object, **k: object) -> None:
            seen["state"] = state
            self._run_id = "no_run_folder_fake_kernel"  # the autouse restore wrapper reads it

    monkeypatch.setattr(kernel_module, "Kernel", RecordingKernel)
    ScenarioCheckpointer.restore(path, SimulationScenarioDefinition(id="s", world_composition="frontier_living_world", perspective="hero_guild_perspective"))
    back = seen["state"].entities[1]
    assert back.cognition.memory.spatial.area_searches == {KEY: searched} and back.cognition.memory.spatial.area_searches[KEY].expires_tick == 706
    assert back.strategic.leads["l1"] == _told()


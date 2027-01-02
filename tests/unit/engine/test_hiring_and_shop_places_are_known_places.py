"""M1 item 4 S2b-i (TCK-20261210-SUBJECTS-FIND-WORK-SHOPS-AND-TOWN-FROM-THEIR-KNOWN-PLACES; owner #1045 7580116693 Q1(a), Q2): a subject finds a place that hires or buys only from its OWN known places, by the sign at the door;
the purse and the pay are read on ARRIVAL, a refusal is remembered with its tick (``KnownPlace.refusals``) and not tried again until ``place_recheck_ticks`` have passed; SEEK_WORK no longer walks to the true town centre
(it is closed for good and the outward SEARCH step looks for a place, with a typed purpose)."""
from dataclasses import replace

import pytest

import src.core.registries  # noqa: F401  (seeds the item registry from content)
from src.ai.goals.base import NeedAccess, OpeningStepKind
from src.ai.goals.opening_steps import (
    SEARCH_PURPOSE_EARN,
    SEARCH_PURPOSE_FOOD,
    SEARCHED_OUT,
    SEEK_WORK_CLOSED,
    opening_steps,
    work_in_reach,
)
from src.ai.goals.scorers import EatScorer
from src.content.perception_settings import perception_settings
from src.core.builder import V2EntityBuilder
from src.core.cognition import KnownPlace, PlaceSign, RefusalPurpose
from src.core.state import (
    AuthoritativeState,
    BuildingState,
    InventoryComponent,
    ItemStack,
    RegionState,
)
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
from src.engine import known_places as kp
from src.engine.known_places import (
    arrival_refusals,
    known_sale_place,
    known_work_place,
    remember_all,
    with_known_places,
    with_refusals,
)
from src.engine.need_pull import HUNGER_LINE
from src.engine.service_prices import EAT_PRICE_GOLD
from tests.unit.engine.test_known_places_writer import _body, _building, _state

WINDOW = perception_settings().place_recheck_ticks


@pytest.fixture(scope="module", autouse=True)
def _consumers():
    from src.content.repository import CatalogRepository
    from src.engine.behavior_consumers import (
        configure_behavior_consumers,
        reset_behavior_consumers,
    )

    repo = CatalogRepository("data/content")
    repo.load_all()
    configure_behavior_consumers(repo)
    yield
    reset_behavior_consumers()


def walking_to(entity, building_id):
    """``entity`` with a current HUNGER project whose active objective targets ``building_id`` (the earn errand the door verdict belongs to; S2b-i review fix 2)."""
    objective = ObjectiveState(id="hunger_1", kind=ObjectiveKind.REACH_LOCATION, target=str(building_id), status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="proj_hunger_1", kind=GoalKind.HUNGER, status=ProjectStatus.ACTIVE, score=100.0, objectives=[objective], active_objective_id=objective.id)
    return replace(entity, strategic=replace(entity.strategic, projects={project.id: project}, current_project_id=project.id))


# TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE: the door answers one service at a time and the body's own matter (nothing to sell, not hungry) writes nothing, so a
# body that is to be judged for work is hungry and one that is to be judged for a sale carries goods.
def _hungry(entity):
    return replace(entity, biological=replace(entity.biological, hunger=60.0))


def _carrying(entity):
    return replace(entity, inventory=replace(entity.inventory, items=[ItemStack("wood", 3)]))


def _sign(**kw):
    return PlaceSign(**{"open": True, **kw})


def _place(i, x, y, kind="inn", refused=None, **sign):
    place = KnownPlace(f"building:{i}", kind, (float(x), float(y)), 1, _sign(**sign))
    return place.with_refusal(RefusalPurpose.TRADE_OR_WORK, refused)


def _human(*places, x=5.0, y=5.0, hunger=0.75 * HUNGER_LINE):
    e = V2EntityBuilder(1).kind("human").location(x, y).build()
    e = replace(e, biological=replace(e.biological, hunger=hunger))
    return with_known_places(e, list(places), 8) if places else e


# --- the finders read the sign of a KNOWN place, nothing else ---------------------------------------------------------------------

def test_a_subject_picks_the_nearest_known_place_that_offers_a_shift_not_a_nearer_one_it_never_saw():
    far = _place(7, 30, 30, work_offered=True)
    near_unknown = _building(8, "inn", 6, 5, hires_for_pay=True)
    body = _human(far)
    state = _state([body], [near_unknown], tick=500)
    assert known_work_place(state, body).place_id == "building:7"
    assert known_work_place(state, _human()) is None   # it knows nothing, though a hiring inn stands beside it


def test_a_place_that_does_not_show_work_or_buying_is_not_one():
    body = _human(_place(7, 6, 5, work_offered=False), _place(8, 7, 5, kind="inn", serves=("EAT",)))
    state = _state([body], tick=500)
    assert known_work_place(state, body) is None and known_sale_place(state, body) is None
    shop = _human(_place(9, 7, 5, kind="shop", serves=("SELL",)))
    assert known_sale_place(_state([shop], tick=500), shop).place_id == "building:9"


def test_the_finders_never_read_the_purse_the_pay_or_the_faction_at_decision_time(monkeypatch):
    import src.engine.shop_sale as shop_sale
    import src.engine.work_shift as work_shift

    def boom(*a, **k):
        raise AssertionError("a purse or pay was read at decision time")
    monkeypatch.setattr(work_shift, "_can_pay_shift", boom)
    monkeypatch.setattr(shop_sale, "plan_sale", boom)
    body = _human(_place(7, 6, 5, work_offered=True), _place(9, 7, 5, kind="shop", serves=("SELL",)))
    state = _state([body], [_building(7, "inn", 6, 5, hires_for_pay=True), _building(9, "shop", 7, 5)], tick=500)
    assert known_work_place(state, body) is not None and known_sale_place(state, body) is not None
    assert work_in_reach(body, state) is not None


# --- the recheck window -----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("age,chosen", [(WINDOW - 1, False), (WINDOW, True), (WINDOW + 1, True), (0, False)])
def test_a_place_that_refused_is_not_chosen_again_until_the_recheck_window_has_passed(age, chosen):
    refused_at = 500
    body = _human(_place(7, 6, 5, work_offered=True, refused=None))
    body = with_known_places(body, [_place(7, 6, 5, work_offered=True, refused=refused_at)], 8)
    state = _state([body], tick=refused_at + age)
    assert (known_work_place(state, body) is not None) is chosen


def test_a_refusal_survives_a_re_sight_and_only_an_arrival_clears_it():
    refused = _place(7, 6, 5, work_offered=True, refused=500)
    spatial = _human(refused).cognition.memory.spatial
    resight = remember_all(spatial, [_place(7, 6, 5, work_offered=True)], 8)   # perception rewrites the place with no refusal
    assert resight.known_places["building:7"].refusal_tick(RefusalPurpose.TRADE_OR_WORK) == 500
    assert with_refusals(resight, {("building:7", RefusalPurpose.TRADE_OR_WORK): None}).known_places["building:7"].refusal_tick(RefusalPurpose.TRADE_OR_WORK) is None
    assert with_refusals(resight, {("building:9", RefusalPurpose.TRADE_OR_WORK): 600}) is resight   # a verdict for a place it does not know changes nothing


# --- the door: purse and pay are read on ARRIVAL -----------------------------------------------------------------------------------

def test_arriving_at_a_shop_with_nothing_to_sell_or_an_employer_that_cannot_pay_is_a_refusal_with_the_tick():
    body = _hungry(_body(1, "human", 5, 5))
    poor_employer = _building(7, "inn", 6, 5, hires_for_pay=True)
    shop = _building(9, "shop", 4, 5)
    state = _state([walking_to(body, 7)], [poor_employer, shop], tick=700)
    assert arrival_refusals(state, walking_to(body, 7)) == {("building:7", RefusalPurpose.WORK): 700}   # the door of the errand's building only
    seller = walking_to(_carrying(body), 9)
    assert arrival_refusals(_state([seller], [poor_employer, shop], tick=700), seller) == {("building:9", RefusalPurpose.SELL): 700}   # a shop with an empty purse buys nothing


def test_an_employer_with_a_purse_that_covers_the_wage_is_not_a_refusal_and_clears_an_old_one():
    rich = replace(_building(7, "inn", 6, 5, hires_for_pay=True), inventory=replace(_building(7, "inn", 6, 5).inventory, gold=100))
    body = _hungry(_body(1, "human", 5, 5))
    body = walking_to(body, 7)
    state = _state([body], [rich], tick=900)
    assert arrival_refusals(state, body) == {("building:7", RefusalPurpose.WORK): None}


def test_a_building_that_is_neither_an_employer_nor_a_shop_gets_no_verdict():
    body = _body(1, "human", 5, 5)
    body = walking_to(body, 7)
    state = _state([body], [_building(7, "inn", 6, 5)], tick=700)
    assert arrival_refusals(state, body) == {}


def test_the_refusal_joins_the_canonical_dict_only_when_present():
    assert "refusals" not in _place(7, 6, 5).to_canonical_dict()
    assert _place(7, 6, 5, refused=500).to_canonical_dict()["refusals"] == [{"purpose": "trade_or_work", "tick": 500}]


# --- SEEK_WORK is closed for good; SEARCH is the outward search, with its purpose ----------------------------------------------------

def _scene(entity, buildings=()):
    regions = {"r": RegionState(id="r", name="r", bounds=(0, 0, 100, 100), kind="WILDERNESS")}
    return AuthoritativeState(tick=500, seed=1, world_time=1000, entities={entity.id: entity}, regions=regions, buildings={b.id: b for b in buildings}, town_center=(20.0, 20.0))


def _step(entity, state, kind):
    return next(s for s in opening_steps(entity, state) if s.kind is kind)


def test_seek_work_is_closed_with_its_reason_and_does_not_point_at_the_true_town_centre():
    body = _human(x=52.0, y=52.0)
    step = _step(body, _scene(body), OpeningStepKind.SEEK_WORK)
    assert not step.available and step.reason == SEEK_WORK_CLOSED and step.target_pos is None


def test_a_hungry_body_that_keeps_coin_and_knows_no_place_searches_for_work_and_a_creature_searches_for_food():
    body = _human(x=52.0, y=52.0)
    search = _step(body, _scene(body), OpeningStepKind.SEARCH)
    assert search.available and search.purpose == SEARCH_PURPOSE_EARN and search.target_pos != (20.0, 20.0)
    wolf = V2EntityBuilder(2).kind("wolf").location(52.0, 52.0).build()
    wolf = replace(wolf, biological=replace(wolf.biological, hunger=0.75 * HUNGER_LINE))
    wolf_search = _step(wolf, _scene(wolf), OpeningStepKind.SEARCH)
    assert wolf_search.available and wolf_search.purpose == SEARCH_PURPOSE_FOOD


def _paying(body):
    """``body`` holding the price of a meal."""
    return replace(body, inventory=replace(body.inventory, gold=EAT_PRICE_GOLD))


def _known_hall_scene(**kw):
    """A body that knows one workplace (a smithy that hires and can pay) and no inn."""
    body = _human(_place(7, 56, 52, work_offered=True), x=52.0, y=52.0, **kw)
    hall = BuildingState(id=7, kind="blacksmith", position=(56.0, 52.0), functional=True, hires_for_pay=True, inventory=InventoryComponent(gold=100))
    return body, hall


@pytest.mark.parametrize("threatened", [False, True])
def test_a_body_that_can_pay_and_knows_only_a_workplace_searches_for_food_and_no_threat_there_holds_it(monkeypatch, threatened):
    from src.engine import work_shift
    monkeypatch.setattr(work_shift, "held_work_is_threatened", lambda e, s: threatened)
    body, hall = _known_hall_scene()
    body = _paying(body)
    search = _step(body, _scene(body, [hall]), OpeningStepKind.SEARCH)
    assert search.available and search.purpose == SEARCH_PURPOSE_FOOD, search.reason


def test_a_body_that_can_pay_and_has_nothing_searchable_in_its_diet_still_searches_for_a_building(monkeypatch):
    monkeypatch.setattr(kp, "searchable_classes", lambda subject, settings: ())
    body = _paying(_human(x=52.0, y=52.0))
    search = _step(body, _scene(body), OpeningStepKind.SEARCH)
    assert search.available and search.purpose == SEARCH_PURPOSE_FOOD, search.reason


def test_a_body_that_can_pay_and_has_searched_its_whole_area_has_no_way_found_and_no_shift():
    body, hall = _known_hall_scene()
    body = _paying(body)
    every = {(cx, cy): 490 for cx in range(13) for cy in range(13)}
    body = replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, spatial=replace(body.cognition.memory.spatial, swept_cells=every))))
    state = _scene(body, [hall])
    search = _step(body, state, OpeningStepKind.SEARCH)
    assert not search.available and search.reason == SEARCHED_OUT
    score = EatScorer().score(body, state)
    assert score.need_access is NeedAccess.NO_WAY_FOUND and score.no_open_step and score.target_id is None


def test_a_body_that_searched_and_then_perceives_an_employer_stops_searching_and_goes_to_it():
    body = _human(x=52.0, y=52.0)
    inn = BuildingState(id=7, kind="inn", position=(56.0, 52.0), functional=True, hires_for_pay=True)
    state = _scene(body, [inn])
    assert _step(body, state, OpeningStepKind.SEARCH).available                         # knows nothing: it searches
    knowing = _human(_place(7, 56, 52, work_offered=True, serves=("EAT", "REST")), x=52.0, y=52.0)
    state = _scene(knowing, [inn])
    earn = _step(knowing, state, OpeningStepKind.EARN_THEN_BUY)
    assert earn.available and earn.target_id == "7" and earn.target_pos == (56.0, 52.0)
    assert not _step(knowing, state, OpeningStepKind.SEARCH).available                  # an earlier step is open


def test_an_earn_search_never_changes_the_probe_of_a_body_with_a_searchable_diet():
    """S2b-i (rpg-planner rule: a hungry body's food search is never weaker because it also looks for work): the extra classes count only for a body whose diet leaves nothing searchable, so a body with a searchable diet class has the SAME probe, day and night, with or without them."""
    from dataclasses import replace as _replace
    settings = perception_settings()
    for kind in ("human", "wolf"):
        body = V2EntityBuilder(3).kind(kind).location(52.0, 52.0).build()
        for world_time in (0, 1000):
            state = _replace(_scene(body), world_time=world_time)
            food_only = kp.search_probe(state, body, settings)
            if food_only != kp.PROBE_NONE_SEARCHABLE:
                assert kp.search_probe(state, body, settings, (kp.CLASS_BUILDING,)) == food_only


def test_a_body_with_nothing_to_spare_does_not_walk_to_a_known_shop():
    """A subject knows its own goods: with nothing spare there is no sale step, whatever shop it knows (only the shop's purse and stock are read at the door)."""
    shop = _place(9, 7, 5, kind="shop", serves=("SELL",))
    empty = _human(shop)
    assert known_sale_place(_state([empty], tick=500), empty) is not None   # the finder reads the sign
    assert not [s for s in opening_steps(empty, _state([empty], tick=500)) if s.kind is OpeningStepKind.EARN_THEN_BUY and s.available]


def test_the_checkpoint_refusal_row_reaches_a_known_place_of_every_class():
    """The ``refusals`` checkpoint row reads the known places through ``known_places_of``, one pass per place class, so no class is dropped from the checkpoint (a building, a node, a carcass and a prey sighting here)."""
    from src.core.cognition import (
        CLASS_BUILDING,
        CLASS_CARCASS,
        CLASS_NODE,
        CLASS_SIGHTING,
        PLACE_ID_PREFIX,
        PREY_SIGHTING_ID,
    )
    from src.engine.checkpoint_fields import FIELD_RULES
    row = next(r for r in FIELD_RULES if r.name == "refusals")
    places = [_place(7, 6, 5, work_offered=True), KnownPlace("node:3", "berry_thicket", (1.0, 1.0), 1, _sign()), KnownPlace("carcass:9", "wolf", (2.0, 2.0), 1, _sign()),
              KnownPlace(PREY_SIGHTING_ID, PREY_SIGHTING_ID, (3.0, 3.0), 1, _sign())]
    body = _human(*places)
    reached = {label.split(" ", 2)[2] for label, _owner in row.records(_state([body], tick=500))}
    assert reached == {"building:7", "node:3", "carcass:9", PREY_SIGHTING_ID}
    assert {CLASS_BUILDING, CLASS_NODE, CLASS_CARCASS, CLASS_SIGHTING} == set(PLACE_ID_PREFIX),"a new place class must be reached by the checkpoint row too"


def test_a_body_with_no_goods_at_a_hiring_shop_that_can_pay_is_not_refused_and_one_that_cannot_pay_is():
    """The door judges a hiring shop on BOTH ways (found by test_hunger_arrival_at_a_shop[100-True]): with nothing to sell it is refused only when it also cannot pay a wage."""
    from src.core.state import InventoryComponent
    body = _hungry(_body(1, "human", 5, 5))
    pays = _building(9, "shop", 4, 5, hires_for_pay=True, inventory=InventoryComponent(gold=100))
    body = walking_to(body, 9)
    assert arrival_refusals(_state([body], [pays], tick=700), body) == {("building:9", RefusalPurpose.WORK): None}
    broke = _building(9, "shop", 4, 5, hires_for_pay=True, inventory=InventoryComponent(gold=0))
    assert arrival_refusals(_state([body], [broke], tick=700), body) == {("building:9", RefusalPurpose.WORK): 700}
    buys_only = _building(9, "shop", 4, 5, hires_for_pay=False, inventory=InventoryComponent(gold=100))
    assert arrival_refusals(_state([body], [buys_only], tick=700), body) == {}   # empty hands are the body's own matter: nothing is written against the shop
    nothing_to_offer = _building(9, "shop", 4, 5, hires_for_pay=False, inventory=InventoryComponent(gold=0))
    assert arrival_refusals(_state([body], [nothing_to_offer], tick=700), body) == {}   # the same, whatever its purse holds


def test_a_known_workplace_blocks_search_only_when_the_earn_step_would_open_without_the_threat(monkeypatch):
    """rpg-planner rule (S2b-i): the SEARCH blocker counts a known way to earn only if the earn step would open apart from the threat (the same can-finish test). A wounded, broke, starving body with a known hall and no known food gets SEARCH,
    with or without a threat; a body that CAN finish the shift and is blocked only by the threat keeps the old block."""
    from src.engine import work_shift
    hall = BuildingState(id=7, kind="blacksmith", position=(56.0, 52.0), functional=True, hires_for_pay=True)
    hall = replace(hall, inventory=replace(hall.inventory, gold=100))
    def body(hp):
        e = _human(_place(7, 56, 52, work_offered=True), x=52.0, y=52.0, hunger=99.0)
        return replace(e, combat=replace(e.combat, hp=hp, max_hp=100))
    wounded, healthy = body(2), body(100)
    assert not work_shift.shift_survivable(wounded, _scene(wounded, [hall]), (56.0, 52.0)) and work_shift.shift_survivable(healthy, _scene(healthy, [hall]), (56.0, 52.0))
    for threatened in (False, True):
        monkeypatch.setattr(work_shift, "held_work_is_threatened", lambda e, s, t=threatened: t)
        step = _step(wounded, _scene(wounded, [hall]), OpeningStepKind.SEARCH)
        assert step.available and step.purpose == SEARCH_PURPOSE_EARN, (threatened, step.reason)   # cannot finish the shift: nothing blocks the search, threat or not
    monkeypatch.setattr(work_shift, "held_work_is_threatened", lambda e, s: True)
    blocked = _step(healthy, _scene(healthy, [hall]), OpeningStepKind.SEARCH)
    assert not blocked.available and "threat" in blocked.reason   # it CAN finish: only the threat blocks it (the S2a rule, unchanged)


def test_a_refusal_at_the_same_door_is_not_rewritten_every_tick_inside_the_recheck_window():
    """Found by the 200-tick extractor read: standing at a refusing door must not rewrite (and so dirty) the record each tick. Inside the window the first refusal tick stays; past it the refusal is renewed; a clearing verdict is always written."""
    spatial = _human(_place(7, 6, 5, work_offered=True, refused=500)).cognition.memory.spatial
    spatial = remember_all(spatial, [_place(7, 6, 5, work_offered=True, refused=500)], 8)
    again = with_refusals(spatial, {("building:7", RefusalPurpose.TRADE_OR_WORK): 501})
    assert again is spatial and again.known_places["building:7"].refusal_tick(RefusalPurpose.TRADE_OR_WORK) == 500
    assert with_refusals(spatial, {("building:7", RefusalPurpose.TRADE_OR_WORK): 500 + WINDOW - 1}) is spatial
    renewed = with_refusals(spatial, {("building:7", RefusalPurpose.TRADE_OR_WORK): 500 + WINDOW})
    assert renewed.known_places["building:7"].refusal_tick(RefusalPurpose.TRADE_OR_WORK) == 500 + WINDOW
    cleared = with_refusals(spatial, {("building:7", RefusalPurpose.TRADE_OR_WORK): None})
    assert cleared.known_places["building:7"].refusal_tick(RefusalPurpose.TRADE_OR_WORK) is None


# --- the review fixes (rpg-planner triage of the fresh-eyes review, 12-11): door verdicts judge the building, on the errand, at arrival; the leash filters before the nearest ---------

def test_a_body_passing_a_shop_or_an_employer_gets_no_verdict_and_a_body_that_keeps_no_coin_never_does():
    from src.core.state import InventoryComponent
    shop = _building(9, "shop", 4, 5, hires_for_pay=True, inventory=InventoryComponent(gold=0))
    body = _body(1, "human", 5, 5)
    assert arrival_refusals(_state([body], [shop], tick=700), body) == {}    # no errand: standing beside a refusing door writes nothing
    errand_elsewhere = walking_to(body, 77)
    assert arrival_refusals(_state([errand_elsewhere], [shop], tick=700), errand_elsewhere) == {}   # its errand is another building
    wolf = walking_to(_body(2, "wolf", 5, 5), 9)
    assert arrival_refusals(_state([wolf], [shop], tick=700), wolf) == {}    # a creature that keeps no coin earns nothing at a door


def test_a_shop_is_judged_on_the_building_not_on_the_goods_the_body_holds_right_now():
    """Test B: after a full sale (nothing spare) the shop that buys is NOT refused, so it is still found once the body has spare goods again inside the window."""
    from src.core.state import InventoryComponent
    shop = _building(9, "shop", 4, 5, inventory=InventoryComponent(gold=100))
    seller = walking_to(_body(1, "human", 5, 5), 9)
    assert not seller.inventory.items                                    # it sold everything
    state = _state([seller], [shop], tick=700)
    verdicts = arrival_refusals(state, seller)
    assert verdicts == {}   # nothing to sell is the body's own matter: no verdict
    known = with_known_places(seller, [_place(9, 4, 5, kind="shop", serves=("SELL",))], 8)
    known = replace(known, cognition=replace(known.cognition, memory=replace(known.cognition.memory, spatial=with_refusals(known.cognition.memory.spatial, verdicts))))
    assert known.cognition.memory.spatial.known_places["building:9"].refusal_tick(RefusalPurpose.SELL) is None
    assert known_sale_place(_state([known], [shop], tick=701), known).place_id == "building:9"


@pytest.mark.parametrize("x,y", [(5.0, 5.0), (5.5, 5.5), (5.4, 5.4), (5.5, 5.0), (4.5, 4.5), (6.0, 7.0), (5.0, 7.0), (7.0, 6.0), (6.2, 5.0), (5.0, 5.9), (6.9, 5.1), (4.0, 6.0)])
def test_arrived_and_judged_are_one_predicate_with_fractional_and_diagonal_positions(x, y):
    """Test A: the door is judged exactly when ``has_arrived`` says the body has arrived at the building its errand targets (Manhattan <= 1 on the floats, the rule ``building_arrival`` dispatches on)."""
    from src.core.arrival import has_arrived
    from src.core.state import InventoryComponent
    shop = _building(9, "shop", 6, 6, inventory=InventoryComponent(gold=100))
    body = walking_to(_carrying(_body(1, "human", x, y)), 9)
    judged = bool(arrival_refusals(_state([body], [shop], tick=700), body))
    assert judged is has_arrived((x, y), tuple(shop.position))


def _leashed(ent, home, radius):
    return replace(ent, navigation=replace(ent.navigation, home_position=home, leash_radius=radius))


def test_the_leash_filters_the_candidates_before_the_nearest_is_chosen():
    """Test C: a nearer place outside the leash never hides a farther one inside it, and widening the leash can only bring a nearer place into reach."""
    near_out = _place(7, 12, 5, work_offered=True)   # 7 tiles from the body at (5, 5), OUTSIDE a leash of 8 centred at (35, 5)
    far_in = _place(8, 30, 5, work_offered=True)     # 25 tiles away, inside that leash
    tight = _leashed(_human(near_out, far_in, x=5.0, y=5.0), (35.0, 5.0), 8)
    picked = work_in_reach(tight, _state([tight], tick=500))
    assert picked is not None and picked.place_id == "building:8"
    wide = _leashed(tight, (5.0, 5.0), 60)
    widened = work_in_reach(wide, _state([wide], tick=500))
    assert widened is not None and widened.place_id == "building:7"      # the nearer place is chosen once it is in reach

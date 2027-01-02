"""
src/ai/goals/opening_steps.py
───────────────────────────────────────────────────────────────────────────────
TCK-20261007-A-NEED-WITH-NO-OPEN-WAY-PULLS-TOWARD-THE-STEP-THAT-OPENS-ONE-SURV-07-AMENDMENT

Decision 27 (SURV-07 amendment): when none of a hungry subject's ways is open to it now, the pull goes to the step that opens
one: foraging or harvesting where its kind can, earning where it has paid work and then buying, or asking where a social path
exists. Only steps the subject can actually take count. Each provider returns an `OpeningStep` that says whether it is open and,
when it is not, why, so the funnel and the inspector never read meaning from a missing value.

FORAGE is real: the nearest food node (a resource node whose yield is food) with charges left, reachable by the ordinary harvest
path, when the subject has room to carry what it gathers. EARN_THEN_BUY and ASK report unavailable until their content exists
(the shop and blacksmith town paths, and a social path), each with the reason.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, List, Optional, Tuple

from src.ai.goals.base import OpeningStepKind
from src.ai.goals.present_threat import (
    closed_to_chase,
    engagement_end_is_asked,
    fight_running,
    remembers_a_give_up,
)
from src.content.actions import action_ticks, gather_ticks
from src.content.perception_settings import perception_settings
from src.content.pursuit_settings import pursuit_settings
from src.core.cognition import PREY_SIGHTING_ID, KnownPlace, RefusalPurpose, known_place
from src.core.items import food_hunger_recovery
from src.core.navigation_experience import NavExperienceStatus
from src.core.navigation_purpose import CHASE_WALK_MODES, OBJECTIVE_WALK_MODES
from src.core.state import (
    AuthoritativeState,
    EntityState,
)
from src.core.strategic import SEARCH_TARGET_ID, GoalKind, ProjectEnd, same_kind
from src.engine import work_shift
from src.engine.appraisal import carries_food
from src.engine.decision.strike_candidates import chosen_target
from src.engine.ground_walk import harmless_first_target, searched_game
from src.engine.huntable_prey import (
    hungry_enough_to_hunt,
    huntable_prey,
    no_longer_prey,
)
from src.engine.known_places import (
    CLASS_BUILDING,
    CLASS_CARCASS,
    CLASS_NODE,
    PROBE_NIGHT,
    PROBE_NONE_SEARCHABLE,
    PROBE_TOO_DARK,
    is_settlement,
    known_place_of,
    known_places_of,
    known_sale_place,
    known_work_place,
    refused_for,
    search_probe,
)
from src.engine.rpg_depth import LeashService
from src.engine.search_cells import (
    area_tiers,
    cell_of,
    is_swept,
    look_open,
)
from src.engine.serves import keeps_coin
from src.engine.service_admission import admits
from src.engine.shop_sale import spare_quantity
from src.engine.starvation import STARVING_LINE
from src.engine.tactical_destinations import containing_region
from src.engine.walking_clock import travel_ticks
from src.engine.work_shift import (
    meal_position_after,
    shift_takeable,
    shift_ticks,
)
from src.strategy.destination_suppression import given_up

if TYPE_CHECKING:
    from src.engine.policy import GovernorPolicy


@dataclass(frozen=True)
class OpeningStep:
    """One way a need with no open way can be opened: its kind, whether it is open now, why not, and where it points."""
    kind: OpeningStepKind
    available: bool
    reason: str = ""
    target_id: Optional[str] = None
    target_entity_id: Optional[int] = None
    target_pos: Optional[Tuple[float, float]] = None
    ticks_at_target: float = 0.0  # ticks the subject spends at the target before it can meet the need (a shift of work)
    onward_pos: Optional[Tuple[float, float]] = None  # where it goes next to meet the need (the meal after the shift), if the step is not the last leg
    purpose: str = ""  # SEARCH only (S2b-i, rpg-planner condition 1): WHY it opened, "food" or "earn" (a body that keeps coin looks for a place to hire or buy), so the trace and a reviewer can tell them apart
    night: bool = False  # SEARCH only: it opened in the dark at the night line, at a reduced reach (the hunger scorer scales its pull)
    stay_ticks: Optional[int] = None  # how long the step's act keeps the body at the target, for the price of land; None = the hunger goal's data row


def closed_to_hunger(entity: EntityState, state: AuthoritativeState, position: Tuple[float, float]) -> bool:
    """True when the body has given up on ``position`` for its hunger (`given_up`): every food step passes such a place over for the next one."""
    return given_up(entity, position, state.tick, GoalKind.HUNGER, OBJECTIVE_WALK_MODES)


def hunger_ranked_body(entity: EntityState, state: AuthoritativeState) -> EntityState:
    """The body as hunger ranks its places. A severe need may try a given-up place again, but only after every place the body did not give up on: while one of those is open (an inn, a
    thicket, a carcass, prey, a sale or a shift), this returns a read copy of the starving body in which every hunger give-up it remembers still refuses, the reviewed ones too, so each choice
    passes those places over. With no other open, and for every body short of the starving line or with no such record, it returns the body itself. Pure: the copy is read and dropped."""
    navigation = entity.cognition.memory.navigation
    if entity.biological.hunger < STARVING_LINE or not any(r.purpose.project_kind == GoalKind.HUNGER.value for r in navigation.records):
        return entity
    here = (int(entity.navigation.position[0]), int(entity.navigation.position[1]))
    held = tuple(replace(r, status=NavExperienceStatus.ACTIVE, next_review_tick=None, need_services=frozenset(), from_position=here)  # no due rule can hold
                 if r.purpose.project_kind == GoalKind.HUNGER.value else r for r in navigation.records)
    body = replace(entity, cognition=replace(entity.cognition, memory=replace(entity.cognition.memory, navigation=replace(navigation, records=held))),
                   navigation=replace(entity.navigation, target_gated=False))  # nor is a place held open by a walk to it already accepted
    inn = admits(body, "EAT") and work_shift.inn_in_reach(state, body, lambda p: not closed_to_hunger(body, state, _xy(p))) is not None
    other = inn or any(step(body, state).available for step in (_forage_step, _scavenge_step, _hunt_step, _earn_then_buy_step))
    return body if other else entity


def _has_room_for(entity: EntityState, item_id: str) -> bool:
    inventory = entity.inventory
    return len(inventory.items) < inventory.max_slots or any(s.item_id == item_id for s in inventory.items)


def _forage_step(entity: EntityState, state: AuthoritativeState) -> OpeningStep:
    """The nearest food node THE SUBJECT KNOWS (M1 item 4 S2a: ``known_place_of``, never the true map): it shows food as last seen, its yield recovers hunger, it lies inside the subject's range (a range-bound
    subject forages inside its range only) and its yield is in its diet (decision 44: a meat-only body does not forage berries; the diet test is the reader's usability filter). A body that knows none
    has no forage step: it finds food by walking and perceiving, never by a walk to a place it has not seen."""
    known = known_place_of(state, entity, CLASS_NODE, accept=lambda p: LeashService.way_in_range(entity, p.position) and not closed_to_hunger(entity, state, p.position) and food_hunger_recovery(state.resource_nodes[int(p.place_id.split(":", 1)[1])].yields_item) > 0.0)
    best = state.resource_nodes[int(known.place_id.split(":", 1)[1])] if known is not None else None
    if best is None:
        return OpeningStep(OpeningStepKind.FORAGE, False, "no food node with charges left")
    if not _has_room_for(entity, best.yields_item):
        return OpeningStep(OpeningStepKind.FORAGE, False, "no room to carry what it would gather")
    return OpeningStep(OpeningStepKind.FORAGE, True, target_id=str(best.id), target_pos=best.position, stay_ticks=gather_ticks(best.kind, best.required_ticks, entity.attributes))


# Fiction reason: a scavenger smells carrion from far off. A hunt has no radius of its own: noticing the prey is its reach (``huntable_prey``).
SCAVENGE_RADIUS = 20.0
TOO_DARK = "too dark: the body cannot see far enough to search"  # the typed close reason of SEARCH when the perception probe fails now (NeedAccess.TOO_DARK); it reopens when the probe passes
NO_SEARCHABLE_FOOD = "no searchable food: no class of its diet is perceived at the search distance by day"  # the typed close reason of SEARCH for a body with no searchable class (NeedAccess.NO_SEARCHABLE_FOOD)
SEARCH_PURPOSE_FOOD = "food"
SEARCH_PURPOSE_EARN = "earn"
SEEK_WORK_CLOSED = "closed for good (M1 item 4 S2b-i): a subject finds a hiring or buying place from its known places (earn_then_buy); one that knows none runs the SEARCH step"  # the one reason SEEK_WORK carries
SEARCHED_OUT = "searched out: every cell of its area is swept"  # the typed close reason of SEARCH when the cell rule has nothing left (NeedAccess.NO_WAY_FOUND)
CAN_ALREADY_PAY = "it can already pay for a meal: it lacks a place that sells one, not coin"  # the typed close reason of EARN_THEN_BUY for a body the inn would serve
CARRIES_FOOD_NO_EARN = "it carries food it can eat: it needs no coin for its next meal"  # the typed close reason of EARN_THEN_BUY for a body with its meal in its bag


def _within(entity: EntityState, position: Tuple[float, float], radius: float) -> Optional[float]:
    """The Manhattan distance to ``position`` when it is within ``radius`` and inside the entity's leash, else None.

    A territorial animal scavenges within its own range: past its leash radius the tactical pass returns it home every tick
    (LEASH_RETURN) before any objective is pursued, so a target out there could never be reached."""
    if not LeashService.way_in_range(entity, position):
        return None
    nav = entity.navigation
    distance = abs(position[0] - nav.position[0]) + abs(position[1] - nav.position[1])
    return distance if distance <= radius else None


def _scavenge_step(entity: EntityState, state: AuthoritativeState) -> OpeningStep:
    """Decision 44: a carcass within reach that THE SUBJECT KNOWS (M1 item 4 S2a: ``known_place_of``, never the live corpses) and whose body kind leaves food its diet can eat, never of its own species (the reader's
    usability filter, from the key ``carcass:<kind>``). SCAVENGE_RADIUS is the outer bound only."""
    known = known_place_of(state, entity, CLASS_CARCASS, accept=lambda p: _within(entity, p.position, SCAVENGE_RADIUS) is not None and not closed_to_hunger(entity, state, p.position))
    if known is None:
        return OpeningStep(OpeningStepKind.SCAVENGE, False, "no carcass within reach holding food its diet can eat")
    return OpeningStep(OpeningStepKind.SCAVENGE, True, target_id=known.place_id.split(":", 1)[1], target_pos=known.position, stay_ticks=action_ticks("loot", entity.attributes))


def _open_prey(entity: EntityState, state: AuthoritativeState) -> Tuple[EntityState, ...]:
    """The prey the subject would hunt (``huntable_prey``, nearest first) that stands where it has not given up on reaching it."""
    return tuple(other for other in huntable_prey(entity, state) if not closed_to_chase(entity, state, other, GoalKind.HUNGER))


def hunt_end(entity: EntityState, state: AuthoritativeState, quarry: EntityState, policy: Optional[GovernorPolicy] = None) -> Optional[ProjectEnd]:
    """Why a running hunt for ``quarry`` ends although the quarry is still alive, or None while it holds. A running fight always holds it, and so does other open prey (the hunt is re-pointed to it).
    The hunt ends when its quarry is closed to the chase, or is no longer prey for this body (``no_longer_prey``); the second takes a wide look and is asked only on the ticks of
    ``engagement_end_is_asked``."""
    weighed = engagement_end_is_asked(entity, state.tick, policy)
    if not (weighed or remembers_a_give_up(entity)) or fight_running(entity, state, quarry):
        return None
    body = hunger_ranked_body(entity, state)
    if remembers_a_give_up(entity) and closed_to_chase(body, state, quarry, GoalKind.HUNGER):
        why = ProjectEnd.QUARRY_UNREACHABLE
    elif weighed and no_longer_prey(entity, quarry, state):
        why = ProjectEnd.QUARRY_NOT_PREY
    else:
        return None
    return None if _open_prey(body, state) else why


def _chosen_prey(entity: EntityState, state: AuthoritativeState) -> Optional[EntityState]:
    """The prey the hunt goes after: the nearest that is open (``_open_prey``), but a hunt that runs keeps its quarry while that is still open, unless another takes less than the switch share of
    the way there (``pursuit_settings``), so two prey at about the same distance are not swapped back and forth. A body that has hurt its quarry stays with it, and one in a running fight
    with it does whatever it gave up on."""
    seen = huntable_prey(entity, state)
    project = entity.strategic.projects.get(entity.strategic.current_project_id or "")
    running = chosen_target(entity) if project is not None and same_kind(project, GoalKind.HUNGER) else None
    quarry = next((other for other in seen if other.id == running), None)
    if quarry is not None and fight_running(entity, state, quarry):
        return quarry
    prey = tuple(other for other in seen if not closed_to_chase(entity, state, other, GoalKind.HUNGER))
    if quarry is None or all(other.id != quarry.id for other in prey):
        return next(iter(prey), None)
    record = quarry.combat.fight_record
    if record is not None and record.hurt_by(entity.id):
        return quarry
    limit = pursuit_settings().hunt_switch_travel_share * travel_ticks(entity, quarry.navigation.position)
    return prey[0] if travel_ticks(entity, prey[0].navigation.position) < limit else quarry


def _hunt_step(entity: EntityState, state: AuthoritativeState) -> OpeningStep:
    """Decision 44: the prey the subject perceives (``huntable_prey``: as far as its senses carry), the nearest unless a hunt already runs (``_chosen_prey``). Nothing is stored: the objective ends with its target, and the
    relation is read again at every decision, so a subject that is fed or no longer perceives the target stops hunting."""
    best = _chosen_prey(entity, state)
    if best is None:
        return OpeningStep(OpeningStepKind.HUNT, False, "no creature it perceives that it can eat and believes it can overcome")
    return OpeningStep(OpeningStepKind.HUNT, True, target_id=str(best.id), target_pos=best.navigation.position, target_entity_id=best.id)


def _xy(place: KnownPlace) -> Tuple[float, float]:
    """A known place's position as the two-float tuple the leash and shift tests take."""
    return (float(place.position[0]), float(place.position[1]))


def _can_already_pay(entity: EntityState) -> bool:
    """True when the inn would serve this body a meal now (the one admission rule): earning is then no way to food. Read by the sale half, the shift half, the SEARCH blocker and the search's purpose, so they cannot disagree."""
    return admits(entity, "EAT")


def shop_sale_in_reach(entity: EntityState, state: AuthoritativeState) -> Optional[KnownPlace]:
    """The nearest shop the subject KNOWS (its sign says it buys), not refused within the recheck window, inside its range, or None (M1 item 4 S2b-i, KNOW-05). Read from its own known places by the sign only: whether the shop's
    purse covers a unit of what this subject can spare is read at the door (``arrival_refusals``). One test for the pull and for the H6 record. None for a body that can already pay for a meal or carries one."""
    if _can_already_pay(entity) or carries_food(entity):
        return None
    if not any(spare_quantity(entity, item) > 0 for item in entity.inventory.items):
        return None   # the subject knows its OWN goods: with nothing to spare it does not walk to a shop (only the shop's purse and stock are read at the door)
    return known_sale_place(state, entity, lambda p: LeashService.way_in_range(entity, _xy(p)) and not closed_to_hunger(entity, state, _xy(p)))   # filtered BEFORE the nearest is chosen


def work_in_reach(entity: EntityState, state: AuthoritativeState) -> Optional[KnownPlace]:
    """The nearest building the subject KNOWS offers a shift (its sign), not refused within the recheck window, inside its range, that the subject can finish a shift at before the starvation line (``work_shift.shift_takeable``:
    the subject's own state and no present threat), or None (S2b-i). The purse and whether the faction serves it are read at the door (``arrival_refusals``, then ``work_shift.shift_startable`` at arrival). One test for the pull,
    the V3 record and the arrival action. None for a body that can already pay for a meal or carries one."""
    if _can_already_pay(entity) or carries_food(entity):
        return None
    return known_work_place(state, entity, lambda p: LeashService.way_in_range(entity, _xy(p)) and not closed_to_hunger(entity, state, _xy(p))
                            and shift_takeable(entity, state, _xy(p)))   # every test filters the candidates BEFORE the nearest is chosen


def _earn_then_buy_step(entity: EntityState, state: AuthoritativeState) -> OpeningStep:
    """SELL (EXCH-02): open when the subject can spare goods a functional shop would buy (its purse covers at least one unit); its target is
    the nearest such shop. The sale happens on arrival (the SELL action), the coin comes out of the shop's own purse, and with the price of a
    meal the subject's hunger goal then points at the inn. Paid work (a wage) is not a step yet. Closed, as ``CAN_ALREADY_PAY``, for a body that can already pay for a meal,
    and as ``CARRIES_FOOD_NO_EARN`` for one that carries food it can eat."""
    if _can_already_pay(entity):
        return OpeningStep(OpeningStepKind.EARN_THEN_BUY, False, CAN_ALREADY_PAY)
    if carries_food(entity):
        return OpeningStep(OpeningStepKind.EARN_THEN_BUY, False, CARRIES_FOOD_NO_EARN)
    shop = shop_sale_in_reach(entity, state)
    if shop is not None:
        return OpeningStep(OpeningStepKind.EARN_THEN_BUY, True, target_id=shop.place_id.split(":", 1)[1], target_pos=(shop.position[0], shop.position[1]), stay_ticks=0)  # a sale on arrival
    inn = work_in_reach(entity, state)
    if inn is None:
        return OpeningStep(OpeningStepKind.EARN_THEN_BUY, False, "it knows no shop that buys and no place that offers a shift it can finish before the starvation line (a place that refused it is not tried again until the recheck window ends)")
    meal = meal_position_after(state, inn.position, entity)  # the meal the wage is for: the shift is followed by the walk to it
    return OpeningStep(OpeningStepKind.EARN_THEN_BUY, True, target_id=inn.place_id.split(":", 1)[1], target_pos=(inn.position[0], inn.position[1]),
                       ticks_at_target=float(shift_ticks(entity)), onward_pos=meal, stay_ticks=shift_ticks(entity))


def _ask_step(entity: EntityState, state: AuthoritativeState) -> OpeningStep:
    return OpeningStep(OpeningStepKind.ASK, False, "no social path to ask along exists in code")


def _seek_work_step(entity: EntityState, state: AuthoritativeState, earlier: List[OpeningStep]) -> OpeningStep:
    """SEEK_WORK (decision 73, SURV-06), CLOSED for good since M1 item 4 S2b-i (owner #1045 7580116693 Q1(a), rpg-planner's ruling): it used to send a coin-keeping body with every earlier step closed to the TRUE town centre, where paid work or
    a buyer might be. A subject finds a hiring or buying place only from its own known places now (``EARN_THEN_BUY`` points at the known one), and one that knows none looks for one with the outward SEARCH step that follows (known settlements
    first, near cells before far, then it gives up and carries on until it perceives a place). The step stays in the list, and the kind and ``SEEK_WORK_TARGET_ID`` stay, because other readers use them; it is a candidate for the cognition
    dead-path verdict pass (a D-row)."""
    return OpeningStep(OpeningStepKind.SEEK_WORK, False, SEEK_WORK_CLOSED)


_FOOD_SERVICES = (RefusalPurpose.SELL, RefusalPurpose.WORK, RefusalPurpose.MEAL)  # the services a hungry body's place is asked for


def _can_help_now(state: AuthoritativeState, entity: EntityState, place: KnownPlace) -> bool:
    """True when a look at the known place can help the body. Never when it refused the body a sale, a shift or a meal inside the recheck time, and never for a body that keeps no coin: no building feeds it. A body that
    can already pay for a meal and knows no place that serves one takes a look at a town through any place it knows there, whatever its sign shows (the meal may be beside it). Another is helped by a sale of goods it
    can spare or a shift it could finish; a sign that shows no service stays."""
    tick, settings = int(state.tick), perception_settings()
    if any(refused_for(place, purpose, tick, settings) for purpose in _FOOD_SERVICES):
        return False
    if not keeps_coin(entity):
        return False
    sign = place.seen_state
    if not sign.serves or _can_already_pay(entity):
        return True
    if "SELL" in sign.serves and any(spare_quantity(entity, item) > 0 for item in entity.inventory.items):
        return True
    return sign.work_offered and shift_takeable(entity, state, _xy(place))


def _nearest_known_settlement_place(state: AuthoritativeState, entity: EntityState, here: Tuple[float, float]) -> Optional[Tuple[float, float]]:
    """The position of the nearest known building (ties by place id) that could help the body (``_can_help_now``), stands in a settlement-type region, is more than one tile away and, for a homed body, inside its range (``LeashService.way_in_range``), or None."""
    settings = perception_settings()
    best, best_key = None, None
    tiers = area_tiers(state, entity, settings)
    for place in known_places_of(entity, CLASS_BUILDING):
        region = containing_region(state, place.position)
        if region is None or not is_settlement(region, settings) or not LeashService.way_in_range(entity, place.position):
            continue   # a homed body keeps to its range (D57; designer ruling Q2): a place outside it is no rule-0 target
        if not _can_help_now(state, entity, place) or closed_to_hunger(entity, state, _xy(place)):
            continue   # it refused the body, nothing it shows can help now, or the body gave up on the way there: walking back would end the same way
        if not look_open(state, entity, settings, place.position, tiers):
            continue   # look near before far (designer 7ed44ebc): the place is in a farther tier whose nearer cells are not all swept, or in no tier
        dist = abs(place.position[0] - here[0]) + abs(place.position[1] - here[1])
        if dist < 1.0 or is_swept(entity.cognition.memory.spatial, cell_of(place.position, settings.search_cell_tiles), int(state.tick), settings.search_cell_forget_ticks):
            continue   # rule 0 is a look step: closed while the cell of that place is swept (FA)
        key = (dist, place.place_id)
        if best_key is None or key < best_key:
            best, best_key = (float(place.position[0]), float(place.position[1])), key
    return best


def _known_survivable_work(entity: EntityState, state: AuthoritativeState) -> Optional[KnownPlace]:
    """The nearest known workplace inside the subject's range whose shift it could finish apart from any present threat (the leash and the survivable test filter BEFORE the nearest is chosen), or None. None for a body that can already pay for a meal or carries one."""
    if _can_already_pay(entity) or carries_food(entity):
        return None
    return known_work_place(state, entity, lambda p: LeashService.way_in_range(entity, _xy(p)) and not closed_to_hunger(entity, state, _xy(p))
                            and work_shift.shift_survivable(entity, state, _xy(p)))


def _search_blocker(entity: EntityState, state: AuthoritativeState) -> Optional[str]:
    """Why SEARCH stays closed although no earlier step is open, or None. Joint designer ruling (S2a): SEARCH opens only when there is truly NO known way. Closed when lodged, while the body carries food,
    while an earn or hire step is blocked ONLY by a present threat (a known way blocked for now: the threat handling outranks it and the step reopens after), and while a need project that serves the need
    (a work or shift project) is current."""
    if entity.navigation.lodged_in is not None:
        return "it is lodged"
    if carries_food(entity):
        return "it carries food"
    if _known_survivable_work(entity, state) is not None and work_shift.held_work_is_threatened(entity, state):
        return "a way to earn is known and only a present threat blocks it"
    strat = entity.strategic
    current = strat.projects.get(strat.current_project_id) if strat.current_project_id else None
    if current is not None and str(getattr(current.kind, "value", current.kind)) == "hunger" and getattr(current.status, "value", current.status) in ("active", "ACTIVE"):
        active = next((o for o in current.objectives if o.id == current.active_objective_id), None)
        on_closed = active is not None and active.target_position is not None and closed_to_hunger(entity, state, active.target_position)
        if active is not None and getattr(active, "target", None) not in (None, SEARCH_TARGET_ID) and not on_closed:
            return "a need project that serves the need is current"
    return None


def _search_purpose(entity: EntityState, earlier: List[OpeningStep]) -> str:
    """WHY the SEARCH step opened (S2b-i): the earn steps are closed and the body keeps coin, so it also looks for a place to hire or buy ("earn"); else, and for a body that can already pay for a meal, for food only ("food")."""
    earn_closed = all(not step.available for step in earlier if step.kind is OpeningStepKind.EARN_THEN_BUY)
    return SEARCH_PURPOSE_EARN if (keeps_coin(entity) and earn_closed and not _can_already_pay(entity)) else SEARCH_PURPOSE_FOOD


def food_search_probe(entity: EntityState, state: AuthoritativeState) -> str:
    """``search_probe`` as the food search asks it: a body that keeps coin looks for a building either way, a place to hire or buy, or an inn; a meat eater looks for living game too. Read by the SEARCH step and by the end of a search under way, so they cannot disagree."""
    return search_probe(state, entity, perception_settings(), (CLASS_BUILDING,) if keeps_coin(entity) else (), living_prey=True)


def _remembered_game(entity: EntityState, state: AuthoritativeState) -> Optional[Tuple[float, float]]:
    """Where the body last saw game, while it is hungry enough to hunt, that is inside its range, not given up on, and it has not searched that cell since (a mark older than the sighting does not count), or None."""
    place = known_place(entity, PREY_SIGHTING_ID)
    if place is None or not hungry_enough_to_hunt(entity) or not LeashService.way_in_range(entity, place.position):
        return None
    if closed_to_hunger(entity, state, _xy(place)) or given_up(entity, _xy(place), state.tick, GoalKind.HUNGER, CHASE_WALK_MODES):   # where it last saw game may be where it could not reach it
        return None
    searched = entity.cognition.memory.spatial.swept_cells.get(cell_of(place.position, perception_settings().search_cell_tiles))
    if searched is not None and searched > place.last_seen_tick:
        return None
    return (float(place.position[0]), float(place.position[1]))


def _search_step(entity: EntityState, state: AuthoritativeState, earlier: List[OpeningStep]) -> OpeningStep:
    """SEARCH (M1 item 4 S2a, rpg-designer Q5): the very LAST step. A subject that knows no way to meet its need, with every earlier step closed, walks a deterministic leg, never holds: homed and OUTSIDE its range, it heads
    home; otherwise it walks to the nearest UNSWEPT world-anchored cell of its area (``src.engine.search_cells``: side ``search_cell_tiles``, marks written by the known-places phase, forgotten after
    ``search_cell_forget_ticks``). No random number, no new durable state here (the marks are ``SpatialMemory.swept_cells``). Closed when an earlier step is open, when lodged, when it has no region to search in,
    with the typed reason ``TOO_DARK`` while the perception probe fails (searching needs sight), and, with the typed reason ``SEARCHED_OUT``, when every cell of its area is swept (the goal then says ``NO_WAY_FOUND``). Rule 0 (a known settlement place) is a look step and skips a place whose cell is swept.
    Kind-neutral: no kind list."""
    if any(step.available for step in earlier):
        return OpeningStep(OpeningStepKind.SEARCH, False, "an earlier step is open")
    blocked = _search_blocker(entity, state)
    if blocked is not None:
        return OpeningStep(OpeningStepKind.SEARCH, False, blocked)
    purpose = _search_purpose(entity, earlier)
    probe = food_search_probe(entity, state)
    if probe == PROBE_TOO_DARK:
        return OpeningStep(OpeningStepKind.SEARCH, False, TOO_DARK)   # searching needs sight: a search under way ends, other goals take the time, and SEARCH reopens when the probe passes
    if probe == PROBE_NONE_SEARCHABLE:
        return OpeningStep(OpeningStepKind.SEARCH, False, NO_SEARCHABLE_FOOD)   # nothing in its diet can be searched for: the body holds (a named observer row for a body with no kind or sense profile)
    px, py = float(entity.navigation.position[0]), float(entity.navigation.position[1])
    night = probe == PROBE_NIGHT   # starving in the dark: it searches at a reduced reach, and the brain weighs that against rest
    # Game it saw and lost comes before any other ground: it goes there first, then outward by the cells.
    game = _remembered_game(entity, state)
    found = harmless_first_target(state, entity, perception_settings(), lambda t: not closed_to_hunger(entity, state, t))   # ground that does not harm the body comes first
    if game is not None and searched_game(state, entity, game, found):
        return OpeningStep(OpeningStepKind.SEARCH, True, target_id=SEARCH_TARGET_ID, target_pos=game, purpose=purpose, night=night)
    # RULE 0: a body that KNOWS a place in a settlement region (the places S1's settlement_region_types declares) but no food building there walks first to the nearest such known place, where food ways are found.
    settlement = _nearest_known_settlement_place(state, entity, (px, py))
    if settlement is not None:
        return OpeningStep(OpeningStepKind.SEARCH, True, target_id=SEARCH_TARGET_ID, target_pos=settlement, purpose=purpose, night=night)
    home, leash = entity.navigation.home_position, float(entity.navigation.leash_radius or 0.0)
    if home is not None and leash > 0 and not LeashService.way_in_range(entity, (px, py)):
        return OpeningStep(OpeningStepKind.SEARCH, True, target_id=SEARCH_TARGET_ID, target_pos=(float(home[0]), float(home[1])), purpose=purpose, night=night)
    if found is None:
        return OpeningStep(OpeningStepKind.SEARCH, False, "no region to search in")
    target, searched_out = found
    if searched_out:
        return OpeningStep(OpeningStepKind.SEARCH, False, SEARCHED_OUT)
    return OpeningStep(OpeningStepKind.SEARCH, True, target_id=SEARCH_TARGET_ID, target_pos=target, purpose=purpose, night=night)


def opening_steps(entity: EntityState, state: AuthoritativeState) -> List[OpeningStep]:
    """Every opening step, in the order they are tried (forage, scavenge, hunt, then earn-then-buy, then ask, then seek-work, then search), each open or with its reason."""
    entity = hunger_ranked_body(entity, state)
    steps = [_forage_step(entity, state), _scavenge_step(entity, state), _hunt_step(entity, state), _earn_then_buy_step(entity, state), _ask_step(entity, state)]
    steps = steps + [_seek_work_step(entity, state, steps)]
    return steps + [_search_step(entity, state, steps)]


def first_open_step(entity: EntityState, state: AuthoritativeState) -> Optional[OpeningStep]:
    """The first opening step that is open now, in the order they are tried, or None."""
    return next((step for step in opening_steps(entity, state) if step.available), None)


def open_food_step_kinds(entity: EntityState, state: AuthoritativeState) -> frozenset:
    """The kinds of the food-finding steps (forage, scavenge, hunt) that are open now: what the starvation record reads, from the same tests the pull runs."""
    return frozenset(step.kind for step in (_forage_step(entity, state), _scavenge_step(entity, state), _hunt_step(entity, state)) if step.available)

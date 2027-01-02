from __future__ import annotations

import contextlib
from typing import Optional, Tuple

from src.ai.goals.base import GoalScore, GoalScorer, NeedAccess, OpeningStepKind
from src.ai.goals.opening_steps import (
    NO_SEARCHABLE_FOOD,
    SEARCHED_OUT,
    TOO_DARK,
    opening_steps,
)
from src.ai.goals.present_threat import (
    fight_is_out_of_reach,
    acting_threat_to,
    most_wanted_worth_engaging,
    present_threat_to,
    still_worth_engaging,
)
from src.ai.goals.told_area import material_destination
from src.ai.goals.ways import inn_in_reach, known_bed
from src.content.actions import gather_ticks, known_gather_ticks
from src.content.body_states import recovered_health_share, wounded_health_share
from src.content.decision_settings import decision_settings
from src.content.guild_affinity import guild_settings
from src.content.perception_settings import perception_settings
from src.content.recover_settings import (
    health_share,
    is_recovered,
    recover_settings,
    recovery_starts,
    stamina_share,
)
from src.content_semantics.faction import are_entities_hostile
from src.content_semantics.relation import RelationContext
from src.core.active_goal_choice_trace import TIER5_WINNER_UTILITY_FLOOR
from src.core.cognition import KnownPlace
from src.core.combat_constants import ENTITY_TARGET_PERCEPTION_RADIUS
from src.core.danger_report_objective import report_target_id
from src.core.lodging_rules import active_recover_project
from src.core.navigation_purpose import OBJECTIVE_WALK_MODES
from src.core.state import AuthoritativeState, EntityState
from src.core.strategic import (
    REST_HERE_TARGET_ID,
    REST_SPOT_TARGET_ID,
    SUSPENSION_TTL_TICKS,
    BlockerState,
    GoalKind,
    ObjectiveKind,
    ProjectState,
    ProjectStatus,
    has_project_capacity,
    same_kind_record,
)
from src.engine.appraisal import can_gather_item
from src.engine.biological_needs import need_rates
from src.engine.danger_reports import reported_dangers
from src.engine.decision.danger_reading import DangerReading, read_danger
from src.engine.decision.decide import flee_bid
from src.engine.decision.motive import engage_motive_against, fight_wish
from src.engine.hostility import has_reason_to_fight_wild, is_engaged, is_wild_creature
from src.engine.known_places import (
    CLASS_NODE,
    known_place,
    known_place_of,
)
from src.engine.need_pull import (
    hunger_pull,
    sleep_pull,
    step_travel_ticks,
)
from src.engine.rest_tile import rest_tile_for
from src.engine.serves import held_against, keeps_coin, serves
from src.engine.service_admission import admits
from src.engine.sleep_debt import SLEEP_DEBT, is_asleep
from src.engine.starvation import STARVING_LINE
from src.engine.walking_clock import own_pace, travel_ticks
from src.strategy.destination_suppression import given_up


def _held_harvest_score(entity: EntityState, state: AuthoritativeState) -> Optional[GoalScore]:
    """The score of the harvest project the subject already holds (a continuation: still worth it by its OWN record of the node), or None when there is no such project or the node is no longer worth it."""
    curr_proj_id = entity.strategic.current_project_id
    if curr_proj_id:
        proj = entity.strategic.projects.get(curr_proj_id)
        if proj and proj.status == ProjectStatus.ACTIVE and proj.kind == "harvesting" and proj.active_objective_id:
            tail = proj.active_objective_id.split("_")[-1]
            if not tail.isdigit():   # an objective id that carries no node id is no harvest continuation (no exception swallowed)
                return None
            nid = int(tail)
            # M1 item 4 S2a (designer: scorers.py:35 continuation): "still worth it" is the subject's own record of the node, never the world's live charges and cooldown. The node's id and position are kept
            # (nodes do not move); `seen_state.open` (harvestable when last seen; the writer refreshes it on perception and on arrival) is the test. A node the subject no longer knows ends the continuation.
            known_node = known_place(entity, f"node:{nid}")
            if known_node is not None and known_node.seen_state.open and not given_up(entity, known_node.position, state.tick, GoalKind.HARVESTING, OBJECTIVE_WALK_MODES):
                px, py = entity.navigation.position
                dist = max(1.0, abs(known_node.position[0] - px) + abs(known_node.position[1] - py))
                return GoalScore(kind=GoalKind.HARVESTING, utility=50.0 / dist, target_id=str(nid), target_pos=known_node.position, stay_ticks=known_gather_ticks(known_node.place_kind, entity.attributes))
    return None


class HarvestScorer(GoalScorer):
    def score(self, entity: EntityState, state: AuthoritativeState) -> GoalScore:
        # Optimized v2: Early exit if entity is at capacity
        if len(entity.inventory.items) >= entity.inventory.max_slots:
            return GoalScore(kind=GoalKind.HARVESTING, utility=0.0)

        held = _held_harvest_score(entity, state)
        if held is not None:
            return held

        # M1 item 4 S2a: the harvest target is CHOSEN among the nodes THIS subject knows (never the whole-map scan): nearest by its own position, the one gate what the body may gather.
        known = known_place_of(state, entity, CLASS_NODE, food_only=False, accept=lambda p: (
            (node := state.resource_nodes.get(int(p.place_id.split(":", 1)[1]))) is None or can_gather_item(entity, node.yields_item))
            and not given_up(entity, p.position, state.tick, GoalKind.HARVESTING, OBJECTIVE_WALK_MODES))
        best_node = state.resource_nodes.get(int(known.place_id.split(":", 1)[1])) if known is not None else None
        if best_node:
            dist = max(1.0, abs(best_node.position[0] - entity.navigation.position[0]) + abs(best_node.position[1] - entity.navigation.position[1]))
            best_score = 50.0 / dist
            return GoalScore(kind=GoalKind.HARVESTING, utility=best_score, target_id=str(best_node.id), target_pos=best_node.position, stay_ticks=gather_ticks(best_node.kind, best_node.required_ticks, entity.attributes))
        
        return GoalScore(kind=GoalKind.HARVESTING, utility=0.0)

def _travel_tiles(entity: EntityState, target_pos: Tuple[float, float]) -> float:
    """Manhattan walk, in tiles, from the entity to `target_pos` (positions are whole tiles, MOV-07)."""
    return abs(entity.navigation.position[0] - target_pos[0]) + abs(entity.navigation.position[1] - target_pos[1])


def _travel_ticks(entity: EntityState, target_pos: Tuple[float, float]) -> float:
    """The ticks the body's own legs take for that walk (the estimate leaves out the ground)."""
    return travel_ticks(entity, target_pos)


def _escalated_unless_threatened(entity: EntityState, state: AuthoritativeState, raw: float, escalated: float) -> float:
    """SURV-07: the escalated utility, or the raw one while a hostile ACTS on the subject (only a present threat outranks a pressing need, and a threat
    is acting by an act, not a state: memo row 88, `acting_threat_to`)."""
    if escalated > raw and acting_threat_to(entity, state):
        return raw
    return escalated


def _hunger_escalated_unless_threatened(entity: EntityState, state: AuthoritativeState, raw: float, escalated: float) -> float:
    """SURV-07 (row 83): once hunger is past its consequence line it is taking the subject's health, and starvation is itself a present threat to life, so the
    escalated pull is NOT dropped while another threat holds: goal selection weighs it against the appraised threat (flight against food) and neither
    wins by default. Below the line the threat gate stands as before. No timer: the desperation line is the rule's own edge."""
    if entity.biological.hunger >= STARVING_LINE:
        return escalated
    return _escalated_unless_threatened(entity, state, raw, escalated)


def _has_sleep_project(entity: EntityState) -> bool:
    strat = entity.strategic
    project = strat.projects.get(strat.current_project_id) if strat.current_project_id else None
    return project is not None and project.kind == GoalKind.FATIGUE and project.status == ProjectStatus.ACTIVE


def _rest_target_id(entity: EntityState, spot: Tuple[float, float]) -> str:
    """``rest_here`` when the tile is the one the body stands on, else ``rest_spot`` (a walk to it)."""
    return REST_HERE_TARGET_ID if _travel_tiles(entity, spot) == 0 else REST_SPOT_TARGET_ID


class SleepScorer(GoalScorer):
    def score(self, entity: EntityState, state: AuthoritativeState) -> GoalScore:
        bio = entity.biological
        # Early exit: a sleep starts from the start line, new or taken up again; one already chosen is proposed until the body is rested
        chosen = is_asleep(entity) or _has_sleep_project(entity)
        if bio.sleep_debt < (SLEEP_DEBT.wake_line if chosen else SLEEP_DEBT.start_line):
            return GoalScore(kind=GoalKind.FATIGUE, utility=bio.sleep_debt)

        utility = bio.sleep_debt

        bed = known_bed(entity, state, GoalKind.FATIGUE)   # with none the body rests on a tile where its rest is not refused (`rest_tile_for`)
        # SURV-07: the pull grows with the sleep debt the subject will have on arrival at the inn (no inn: no walk).
        rate = need_rates(entity)[1]
        if bed:
            pulled = _escalated_unless_threatened(entity, state, utility, sleep_pull(utility, bio.sleep_debt, rate, _travel_ticks(entity, bed.position)))
            return GoalScore(kind=GoalKind.FATIGUE, utility=pulled, escalation=pulled - utility, target_id=bed.place_id.split(":", 1)[1], target_pos=bed.position)

        spot = rest_tile_for(state, entity, GoalKind.FATIGUE)
        if spot is None:  # never a goal that the act will refuse
            return GoalScore(kind=GoalKind.FATIGUE, utility=0.0)
        pulled = _escalated_unless_threatened(entity, state, utility, sleep_pull(utility, bio.sleep_debt, rate, _travel_ticks(entity, spot)))
        return GoalScore(kind=GoalKind.FATIGUE, utility=pulled, escalation=pulled - utility, target_id=_rest_target_id(entity, spot), target_pos=spot)


def _hunger_without_open_way(entity: EntityState, state: AuthoritativeState, utility: float, access: NeedAccess) -> GoalScore:
    """Decision 27: no way is open now (`access` says why), so the pull goes to the step that opens one (forage); with no step the
    subject can take it stays hungry and the goal says `no_open_step` (SURV-06's poverty outcome), keeping the raw hunger value and no target."""
    steps = opening_steps(entity, state)
    step = next((x for x in steps if x.available), None)
    if step is None or step.target_pos is None:
        if steps and steps[-1].kind is OpeningStepKind.SEARCH and steps[-1].reason == SEARCHED_OUT:
            access = NeedAccess.NO_WAY_FOUND   # the cell rule searched its whole area: a world fact, information (owner #1045 7509610684)
        elif steps and steps[-1].kind is OpeningStepKind.SEARCH and steps[-1].reason == TOO_DARK:
            access = NeedAccess.TOO_DARK   # the body cannot see far enough now: it holds; the typed info count (owner #1045 7539283229)
        elif steps and steps[-1].kind is OpeningStepKind.SEARCH and steps[-1].reason == NO_SEARCHABLE_FOOD:
            access = NeedAccess.NO_SEARCHABLE_FOOD   # nothing in its diet is searchable: it holds; the typed info count (owner #1045 7539420806)
        return GoalScore(kind=GoalKind.HUNGER, utility=utility, need_access=access, no_open_step=True)
    # Standing Needs Escalate over the whole step: the walk to it, what is spent at it (a shift) and the walk on to the meal it is for (one sum, need_pull).
    travel = step_travel_ticks(entity.navigation.position, step.target_pos, own_pace(entity), step.ticks_at_target, step.onward_pos)
    pull = hunger_pull(utility, entity.biological.hunger, need_rates(entity)[0], travel)
    scored = _hunger_escalated_unless_threatened(entity, state, utility, pull)
    if step.night:   # worth less than a day search: a body with a high sleep debt rests only in its rest hours and near the collapse line, else it searches on
        scored = utility + perception_settings().search_night_utility_factor * (scored - utility)   # only the escalation part is scaled
    return GoalScore(
        kind=GoalKind.HUNGER, utility=scored, escalation=scored - utility, target_id=step.target_id,
        target_pos=step.target_pos, target_entity_id=step.target_entity_id, need_access=NeedAccess.NO_KNOWN_WAY if step.kind is OpeningStepKind.SEARCH else access, opening_step=step.kind,
        stay_ticks=0 if step.kind is OpeningStepKind.SEARCH else step.stay_ticks)


class EatScorer(GoalScorer):
    def score(self, entity: EntityState, state: AuthoritativeState) -> GoalScore:
        bio = entity.biological
        # Early exit: if hunger is low, don't bother searching
        if bio.hunger < decision_settings().hunger_need_floor:
            return GoalScore(kind=GoalKind.HUNGER, utility=bio.hunger)

        utility = bio.hunger

        best_bldg = inn_in_reach(entity, state)  # a range-bound subject's ways are inside its range (owner decision D57)
        # Decision 27: with no inn within reach there is nothing for the pull to point at, so it goes to the step that opens a way
        # (forage); with no step the goal keeps the hunger value and says `no_open_step`. (Free meals stay on: an inn within reach is a
        # way to eat whether or not the subject can pay, for every kind, a recorded flaw until the animals' own ways exist: owner decision 44.)
        if best_bldg is None or not admits(entity, "EAT"):  # the one admission rule: diet (decision 44) and the payment law
            return _hunger_without_open_way(entity, state, utility, NeedAccess.NO_WAY_WITHIN_REACH)
        # SURV-07: the pull grows with the hunger the subject will have on arrival at the inn.
        rate = need_rates(entity)[0]
        pulled = _hunger_escalated_unless_threatened(entity, state, utility, hunger_pull(utility, bio.hunger, rate, _travel_ticks(entity, best_bldg.position)))
        return GoalScore(kind=GoalKind.HUNGER, utility=pulled, escalation=pulled - utility, target_id=str(best_bldg.id), target_pos=best_bldg.position, need_access=NeedAccess.WAY_WITHIN_REACH)


class SocialScorer(GoalScorer):
    def score(self, entity: EntityState, state: AuthoritativeState) -> GoalScore:
        # Placeholder for social interaction utility
        return GoalScore(kind=GoalKind.SOCIAL, utility=10.0)

def _uses_town(entity: EntityState, state: AuthoritativeState, town: Tuple[float, float]) -> bool:
    """True when the town at `town` has services for this body: it keeps coin and the town is not held against it. Where its home lies says nothing."""
    return keeps_coin(entity) and not held_against(state, entity, town)


class TownScorer(GoalScorer):
    """Scores the need to return to town for services."""
    def score(self, entity: EntityState, state: AuthoritativeState) -> GoalScore:
        bio = entity.biological
        inv = entity.inventory
        
        # 1. Biological Needs
        utility = bio.hunger / 2.0   # a town centre gives no sleep: sleep debt has one goal, the bed

        # 2. Inventory Fullness
        inv_ratio = len(inv.items) / inv.max_slots if inv.max_slots > 0 else 1.0
        utility += inv_ratio * 40.0
        
        # 3. Low HP
        hp_ratio = entity.combat.hp / entity.combat.max_hp if entity.combat.max_hp > 0 else 1.0
        if hp_ratio < 0.5:
            utility += (1.0 - hp_ratio) * 60.0
            
        if state.town_center is None:
            return GoalScore(kind=GoalKind.TOWN_RETURN, utility=0.0)
        if not _uses_town(entity, state, state.town_center) or given_up(entity, state.town_center, state.tick, GoalKind.TOWN_RETURN, OBJECTIVE_WALK_MODES):
            return GoalScore(kind=GoalKind.TOWN_RETURN, utility=0.0)
        # Target is town center
        return GoalScore(kind=GoalKind.TOWN_RETURN, utility=utility, target_id="town_center", target_pos=state.town_center)


class CombatEngageScorer(GoalScorer):
    danger_reader = staticmethod(read_danger)

    def score(self, entity: EntityState, state: AuthoritativeState, reading: Optional[DangerReading] = None) -> GoalScore:
        from src.engine.perceived_neighbours import perceived_neighbours

        # The objective this scorer creates ends when its target leaves this same radius
        # (entity_target_outcome), so both read one named constant.
        neighbors = perceived_neighbours(entity, state, ENTITY_TARGET_PERCEPTION_RADIUS)
        hostiles = _bodies_it_may_fight(entity, state, neighbors)
        
        worth = most_wanted_worth_engaging(entity, hostiles, state, reading)
        return _seen_or_reported(entity, state, _seen_engage(entity, state, worth), neighbors, reading)


def _bodies_it_may_fight(entity: EntityState, state: AuthoritativeState, neighbors: list) -> list:
    """The living perceived bodies the engage goal weighs: those the subject has a reason to fight and has not given up on reaching. Noticing danger stays wide on purpose."""
    return [n for n in neighbors if n.combat.alive and _has_reason_to_fight(entity, n, state) and not fight_is_out_of_reach(entity, state, n)]


def _has_reason_to_fight(entity: EntityState, other: EntityState, state: AuthoritativeState) -> bool:
    """With a wild creature on either side the reason is what a body did, or that it hunts the subject, never a faction verdict (divergence 2.341). Between peoples it is catalog hostility, with the pair's real
    distance and engagement, not the raw 4-value Faction enum: a contextual enemy is one in a fight or within 5 tiles, so nobody walks over to start a fight with it (divergence 2.293)."""
    if is_wild_creature(entity) or is_wild_creature(other):
        return has_reason_to_fight_wild(entity, other, state=state)
    ex, ey = entity.navigation.position
    distance = abs(other.navigation.position[0] - ex) + abs(other.navigation.position[1] - ey)
    return are_entities_hostile(entity, other, RelationContext(distance=distance, combat_engaged=is_engaged(entity, other, state.tick)))


def _seen_engage(entity: EntityState, state: AuthoritativeState, target: Optional[EntityState]) -> GoalScore:
    """The candidate on the body the subject sees and picked, or a zero score. Its score is the motive a chosen fight bids, so one data row moves both."""
    if target is None:
        return GoalScore(kind=GoalKind.COMBAT_ENGAGE, utility=0.0)
    return GoalScore(
        kind=GoalKind.COMBAT_ENGAGE,
        utility=engage_motive_against(entity, target, state),
        target_id=str(target.id),
        target_pos=target.navigation.position,
        target_entity_id=target.id,
        metadata={"obj_kind": ObjectiveKind.DEFEAT_ENEMY},
        to_a_fight=True,
    )


def _seen_or_reported(
    entity: EntityState, state: AuthoritativeState, seen: GoalScore, neighbors: list, reading: Optional[DangerReading]
) -> GoalScore:
    """The higher of the seen candidate and the best reported one; a tie goes to the seen target. A reported score is the fight wish times a factor in [0, 1]: the report's factor already reads
    the hearer's life stage, so the engage motive's factor is left out. For an adult it never exceeds the seen score; for a child or an elder it may.
    A reported source that is now in view must be worth engaging, like a seen one."""
    base = fight_wish(entity)
    in_view = {n.id: n for n in neighbors}
    answers = [a for a in reported_dangers(entity, state)
               if a.report.source_id not in in_view or still_worth_engaging(entity, in_view[a.report.source_id], state, reading)]
    if not answers:
        return seen
    best = max(answers, key=lambda a: (a.factor, a.report.last_tick, -a.report.affected_id))
    if base * best.factor <= seen.utility:
        return seen
    return GoalScore(
        kind=GoalKind.COMBAT_ENGAGE,
        utility=base * best.factor,
        target_id=report_target_id(best.report),
        target_pos=best.report.place,
        metadata={"obj_kind": ObjectiveKind.REACH_LOCATION},
        to_a_fight=True,
    )


class CombatRetreatScorer(GoalScorer):
    danger_reader = staticmethod(read_danger)

    def score(self, entity: EntityState, state: AuthoritativeState, reading: Optional[DangerReading] = None) -> GoalScore:
        bid = flee_bid(entity, state, read_danger(entity, state) if reading is None else reading)  # the brain's own winning flight bid: the goal layer compares and adds nothing
        if bid <= 0 or state.town_center is None:  # no town to retreat to; the tactical flight keeps its own destination (divergence 2.66)
            return GoalScore(kind=GoalKind.COMBAT_RETREAT, utility=0.0)
        return GoalScore(kind=GoalKind.COMBAT_RETREAT, utility=bid, target_id="town_center", target_pos=state.town_center)


def _recovering_project(entity: EntityState, tick: int) -> Optional[ProjectState]:
    """The recover project the body is still on: the current ACTIVE one, else one interrupted by another goal (SUSPENDED, neither ended nor expired), which keeps its end line; a winning
    recover goal resumes that record (``live_record_route``). None when the body is not recovering."""
    strat = entity.strategic
    current = active_recover_project(strat.projects, strat.current_project_id)
    if current is not None:
        return current
    record = same_kind_record(strat.projects, GoalKind.RECOVER, strat.current_project_id)
    if record is None or record.status != ProjectStatus.SUSPENDED or record.ended_by is not None:
        return None
    return record if record.suspended_since is None or tick - record.suspended_since < SUSPENSION_TTL_TICKS else None


def _recover_bid(entity: EntityState, chosen: bool) -> float:
    """The deficit bid; once recovering it does not fall under its start line until the end line: below the health end line the bid of a body exactly at the health start line, else the winner floor."""
    health = health_share(entity)
    settings = recover_settings()
    bid = (1.0 - health) * settings.health_weight + (1.0 - stamina_share(entity)) * settings.stamina_weight
    if not chosen:
        return bid
    floor = (1.0 - wounded_health_share()) * settings.health_weight if health < recovered_health_share() else TIER5_WINNER_UTILITY_FLOOR
    return max(bid, floor)


def _recover_bed(entity: EntityState, state: AuthoritativeState, project: Optional[ProjectState]) -> Optional[KnownPlace]:
    """The known bed, when health is the cause (below the start line) or the recover project the body is on already goes to it or lodges in it. Stamina alone never leads to a bed, and an
    interrupted project goes back to its bed only while health is below the end line."""
    bed = known_bed(entity, state, GoalKind.RECOVER)
    if bed is None or health_share(entity) < wounded_health_share():
        return bed
    bed_id = bed.place_id.split(":", 1)[1]
    if project is None or (project.status == ProjectStatus.SUSPENDED and health_share(entity) >= recovered_health_share()):
        return None
    goes_there = any(o.id == project.active_objective_id and o.target == bed_id for o in project.objectives)
    return bed if goes_there or str(entity.navigation.lodged_in) == bed_id else None


class RecoverScorer(GoalScorer):
    def score(self, entity: EntityState, state: AuthoritativeState) -> GoalScore:
        project = _recovering_project(entity, state.tick)
        if is_recovered(entity) if project is not None else not recovery_starts(entity):
            return GoalScore(kind=GoalKind.RECOVER, utility=0.0)

        utility = _recover_bid(entity, project is not None)
        bed = _recover_bed(entity, state, project)
        if bed:
            return GoalScore(kind=GoalKind.RECOVER, utility=utility, target_id=bed.place_id.split(":", 1)[1], target_pos=bed.position)
        if present_threat_to(entity, state):  # nobody lies down to rest beside a threat: with no usable bed there is nothing to recover by
            return GoalScore(kind=GoalKind.RECOVER, utility=0.0)

        spot = rest_tile_for(state, entity, GoalKind.RECOVER)
        if spot is None:
            return GoalScore(kind=GoalKind.RECOVER, utility=0.0)
        return GoalScore(kind=GoalKind.RECOVER, utility=utility, target_id=_rest_target_id(entity, spot), target_pos=spot)


def _blocker_place(state: AuthoritativeState, entity: EntityState, blocker: BlockerState) -> Optional[Tuple[float, float]]:
    """The place the blocker itself names (an access blocker's coordinates, a material's known source), else None."""
    if blocker.kind == "access":
        import ast
        with contextlib.suppress(ValueError, SyntaxError, TypeError):
            coords = ast.literal_eval(blocker.subject)
            if isinstance(coords, tuple) and len(coords) == 2:
                return (float(coords[0]), float(coords[1]))
    if blocker.kind == "material":
        return material_destination(state, entity, blocker.subject)
    return None


class ResolveBlockerScorer(GoalScorer):
    def score(self, entity: EntityState, state: AuthoritativeState) -> GoalScore:
        # Blockers a timed-out resolve_blocker project already failed to resolve stay
        # suppressed for a while (BlockerState.suppression_until_tick) rather than
        # immediately re-winning at the same flat utility every tick -- without this, a
        # resolve_blocker project that can never actually complete (e.g. an "access"
        # blocker with no parseable coordinates) starves every other goal indefinitely.
        active_blockers = [
            b for b in entity.strategic.blockers.values()
            if not b.resolved and b.suppression_until_tick <= state.tick
        ]
        if not active_blockers:
            return GoalScore(kind=GoalKind.RESOLVE_BLOCKER, utility=0.0)
            
        for blocker in active_blockers:
            # Only a place the blocker itself names: a blocker with none is no errand (TOWN_RETURN draws a full bag).
            target_pos = _blocker_place(state, entity, blocker)
            if target_pos is not None:
                return GoalScore(
                    kind=GoalKind.RESOLVE_BLOCKER,
                    utility=80.0,
                    target_id=str(blocker.id),
                    target_pos=target_pos
                )
        return GoalScore(kind=GoalKind.RESOLVE_BLOCKER, utility=0.0)


class GuildNeedScorer(GoalScorer):
    """Scores the need to visit the guild for quests/intel (TCK-20260807-QUEST-GUILDACTION-
    DEAD-WIRING). Gated behind ENABLE_GUILD_QUEST_GENERATION, read from `state.feature_flags`
    with an "OFF" fallback. The registry default is ON and the kernel copies the defaults into
    the run's flags when it starts, so a kernel run has the visit ON unless its profile or state
    sets the flag OFF; a state scored without a kernel reads OFF.

    Targets `town_hall` (not the `guild_hall` the hero_adventurers module declares since item 8
    stage 8b: that hall is where a person JOINS, through GuildJoinScorer; this quest visit is
    unchanged and `town_hall` is present in every world) via
    `SpatialQueryService.nearest_building()`, the SAME pattern `EatScorer`/`SleepScorer` already
    use successfully — `target_id=str(building.id)` is a real int-castable building ID,
    correctly resolved by TacticalDecisionSystem._resolve_target_position() without any change
    to that shared function (unlike TownScorer's own broken "town_center" string convention,
    left untouched — a separate, disclosed, deferred bug).

    Only a hall that serves the body counts (src/engine/serves.py): a body that keeps no coin, or one the hall's holder is hostile to,
    is not drawn to it, and a nearer hostile hall is passed over for a serving one.

    Utility signal mirrors GuildAction.visit()'s own existing precondition: spare project
    capacity. Tier 4 (Economic) per docs/mechanics/04_strategic_cognition.md's own goal hierarchy. The
    utility is the best quest bid the hall has for this body (src/town/quest_offer.py), or
    `quest_bid_base` for a visit for vein leads alone. The join's `join_utility` is above that base
    (checked when a catalog is installed), so a body that has its coin joins before it takes work and a
    poor one works first. A visit already running is finished first, and a pending committed GUILD
    intention also goes first. If a body held a suspended join to the same hall while a visit ran, the
    join would be resumed at once."""
    def score(self, entity: EntityState, state: AuthoritativeState) -> GoalScore:
        flags = getattr(state, "feature_flags", None) or {}
        if flags.get("ENABLE_GUILD_QUEST_GENERATION", "OFF") != "ON":
            return GoalScore(kind=GoalKind.GUILD, utility=0.0)

        strat = entity.strategic
        record = same_kind_record(strat.projects, GoalKind.GUILD, strat.current_project_id)
        # its own live record, current or suspended, already holds its slot
        if record is None and not has_project_capacity(strat.projects, strat.profile.max_active_projects):
            return GoalScore(kind=GoalKind.GUILD, utility=0.0)

        from src.engine.spatial_query import SpatialQueryService
        best_bldg = SpatialQueryService.nearest_building(state, entity.navigation.position, "town_hall",
                                                        accept=lambda hall: hall.functional and serves(state, entity, hall)
                                                        and not given_up(entity, hall.position, state.tick, GoalKind.GUILD, OBJECTIVE_WALK_MODES))
        from src.town.guild import GuildAction
        from src.town.quest_offer import quest_offer_bid
        offer = quest_offer_bid(state, entity, best_bldg.id) if best_bldg else 0.0
        if not best_bldg or not (offer or GuildAction.has_leads_for(entity, state)):
            return GoalScore(kind=GoalKind.GUILD, utility=0.0)

        utility = offer or guild_settings().quest_bid_base  # no quest here: the visit is for vein leads
        return GoalScore(kind=GoalKind.GUILD, utility=utility, target_id=str(best_bldg.id), target_pos=best_bldg.position)


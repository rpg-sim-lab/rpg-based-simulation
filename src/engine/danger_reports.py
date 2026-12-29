"""The town's answer to an attack (step A): an attack is something bodies can see or hear, they remember it as a typed report, and their own scoring decides.

This module is the one place that reads or writes ``MemoryModel.dangers``, apart from the record's own method the wake-up read calls. ``DangerReportPhase`` is the one writer (the sim tick is its clock). Every other function is a pure read used
by the goal scorer, target order, the strategic pass, the work queue and the scheduler. Nothing here forces an action and nothing reads a kind, role or name.

A landed hit either way between the holder and the source a report names renews that report's ``last_tick``.

A report ends for one of four named causes, each counted in ``StateUpdate.metric_counters`` as ``danger_report_end_<cause>``: ``source_dead_seen``, ``place_reached_empty``,
``forgotten`` and ``evicted``."""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Dict, List, Optional, Sequence, Tuple

from src.content.danger_settings import DangerSettings, danger_settings
from src.content_semantics.faction import (
    are_entities_allied,
    are_entities_hostile,
    get_faction_semantics_service,
)
from src.content_semantics.relation import RelationContext
from src.core.arrival import has_arrived
from src.core.calendar import is_night
from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.core.cognition_write import read_through_cognition
from src.core.combat_constants import WITNESSED_COMBAT_RADIUS
from src.core.danger_report_objective import is_report_objective, report_target_id
from src.core.lodging_rules import is_lodged
from src.core.movement_modes import MovementMode
from src.core.species import species_of
from src.core.strategic import ObjectiveKind
from src.core.updates import EntityUpdate, TaskUpdate
from src.domains.combat_engagement.real_combat import real_combat_pairs
from src.engine.behavior_consumers import (
    get_catalog,
    get_kind_properties,
    get_perception_gate,
)
from src.engine.body_verdicts import is_wild_creature, perceives, source_identity
from src.engine.candidate_selector import MovementCandidateSelector
from src.engine.perceived_neighbours import perceived_hostiles
from src.engine.power_judgement import judge_power
from src.engine.side_defence import attacked_my_side, on_own_side
from src.engine.sleep_debt import is_asleep
from src.engine.tile_distance import manhattan_tile_distance

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState
    from src.core.strategic import ObjectiveState, ProjectState
    from src.core.update_models.combat import CombatUpdate
    from src.core.updates import StateUpdate

# Held actions a new report may pull a body off: a shift and a harvest run no brain of their own. A swing, a meal or a sleep is left to end by its own rules.
_RELEASABLE_ACTIONS = frozenset({"WORK", "INTERACT"})


@dataclass(frozen=True, slots=True)
class _Attack:
    """One body that took a damaging hit this tick, and who hit it."""
    victim: "EntityState"
    attacker_ids: Tuple[int, ...]


@dataclass(frozen=True, slots=True)
class ReportedDanger:
    """A held report and the factor (in (0, 1]) it puts on the holder's ordinary engage score."""
    report: DangerReport
    factor: float


def hearer_admits(hearer: "EntityState", distance: float) -> bool:
    """The one admission rule for hearing a cry: awake, not lodged, within the outer bound, and the perception gate hears it at ``distance`` (only hearing can admit: the cry is the
    only signal offered and no ``reach`` is given). Nothing is added to the crying body's own signals, so no other perception changes. No occlusion: a cry carries through walls."""
    settings = danger_settings()
    if is_asleep(hearer) or is_lodged(hearer) or distance > settings.alarm_hear_radius_tiles:
        return False
    return bool(get_perception_gate().can_perceive(hearer, {"noise": settings.cry_noise_level}, {"distance": float(distance)}).perceived)


# ------------------------------------------------------------------------------------------------------------------------------ the writer
class DangerReportPhase:
    """Writes each body's danger reports, staged as a typed cognition write. It runs after the tick's combat so it sees this tick's hits."""

    @staticmethod
    def apply(state: "AuthoritativeState", update: "StateUpdate") -> "StateUpdate":
        """Close the reports that have ended and record the attacks each body saw or heard. A tick with no hit and no held report returns ``update`` itself."""
        attacks = _attacks(state, update)
        new_updates = dict(update.entity_updates)
        ends: Dict[str, int] = {}
        changed = False
        for entity_id in sorted(state.entities):
            holder = state.entities[entity_id]
            if not (holder.lifecycle.active and holder.combat.alive) or not (attacks or holder.cognition.memory.dangers):
                continue
            prior = new_updates.get(entity_id)
            base = read_through_cognition(holder.cognition, prior)
            reports = _reports_after(state, holder, base.memory.dangers, attacks, ends)
            if reports != base.memory.dangers:
                cognition = replace(base, memory=replace(base.memory, dangers=reports))
                new_updates[entity_id] = replace(prior or EntityUpdate(entity_id=entity_id), cognition_bundle_set=cognition)
                changed = True
        if not changed and not ends:  # a new report can itself be the one evicted: nothing changes, but the eviction still counts
            return update
        counters = dict(update.metric_counters)
        for cause, count in ends.items():
            counters[f"danger_report_end_{cause}"] = counters.get(f"danger_report_end_{cause}", 0) + count
        return replace(update, entity_updates=new_updates, metric_counters=counters)


def _attacks(state: "AuthoritativeState", update: "StateUpdate") -> List[_Attack]:
    """This tick's damaging hits between two bodies, one per victim, in victim id order."""
    attacks: List[_Attack] = []
    for victim_id, attacker_id in sorted(real_combat_pairs(update)):
        combat = update.entity_updates[victim_id].combat
        victim = state.entities.get(victim_id)
        if victim is None or combat is None or combat.hit_tick_set is None:
            continue
        attacks.append(_Attack(victim, _attackers(victim_id, combat, attacker_id)))
    return attacks


def _attackers(victim_id: int, combat: "CombatUpdate", attacker_id: int) -> Tuple[int, ...]:
    """Everyone who struck the victim this tick, once each: the last hit's attackers first (a witness who could name one of them still names the same one), then those of the
    tick's earlier hits in the order they landed. A merged update keeps only the last hit's set, and every blow in ``fight_blows``."""
    last_hit = combat.hit_attackers_set or (attacker_id,)
    return tuple(dict.fromkeys((*last_hit, *(blow.attacker_id for blow in combat.fight_blows if blow.defender_id == victim_id))))


def _reports_after(state: "AuthoritativeState", holder: "EntityState", held: Tuple[DangerReport, ...], attacks: Sequence[_Attack], ends: Dict[str, int]) -> Tuple[DangerReport, ...]:
    settings = danger_settings()
    reports: List[DangerReport] = []
    for report in held:
        if report.source_id is not None and _hit_between(holder.id, report.source_id, attacks):
            report = replace(report, last_tick=state.tick)  # before the end check, so a hit on the tick it would be forgotten keeps it
        cause = _end_cause(state, holder, report, settings)
        if cause is None:
            reports.append(report)
        else:
            ends[cause] = ends.get(cause, 0) + 1
    for attack in attacks:
        incoming = _learnt(state, holder, attack)
        if incoming is not None:
            _merge(reports, incoming, settings, ends, holder)
    return tuple(reports)


def _hit_between(holder_id: int, source_id: int, attacks: Sequence[_Attack]) -> bool:
    """True when this tick either of the two took a damaging hit from the other. A sleeping holder is not excluded: it felt the hit."""
    return any((a.victim.id == source_id and holder_id in a.attacker_ids) or (a.victim.id == holder_id and source_id in a.attacker_ids) for a in attacks)


def _current_step(holder: "EntityState") -> Optional[Tuple["ProjectState", "ObjectiveState"]]:
    """The holder's current project and the step it is on, or None."""
    project = holder.strategic.projects.get(holder.strategic.current_project_id or "")
    if project is None:
        return None
    objective = next((o for o in project.objectives if o.id == project.active_objective_id), None)
    return None if objective is None else (project, objective)


def _answering_step(holder: "EntityState") -> Optional["ObjectiveState"]:
    """The report step the holder's current project is on, or None when it answers no report now."""
    step = _current_step(holder)
    return step[1] if step is not None and is_report_objective(*step) else None


def _acted_on(reports: Sequence[DangerReport], holder: "EntityState") -> Optional[DangerReport]:
    """The one report ``holder`` acts on: the one it walks to answer, else the newest that names the body it is fighting. One at most, so another can always be dropped."""
    current = _current_step(holder)
    step = None if current is None else current[1]
    answered = [] if step is None else [r for r in reports if report_target_id(r) == step.target]
    fought = _fought_body(holder, step)
    named = [] if fought is None else [r for r in reports if r.source_id == fought]
    return max(answered or named, key=_age_key, default=None)


def _fought_body(holder: "EntityState", step: Optional["ObjectiveState"]) -> Optional[int]:
    """The body ``holder`` is fighting: the target of its step to defeat, else of a task that is a blow or a chase, because a fight often runs without a project. A task that guards,
    watches or flees a body names it too, and is no fight with it."""
    if step is not None and step.kind == ObjectiveKind.DEFEAT_ENEMY and step.target_entity_id is not None:
        return step.target_entity_id
    task = holder.task
    strikes = task.work_kind == "ENTITY_ACT" and task.payload.get("action") in ("ATTACK", "SKILL")
    chases = task.work_kind == "ENTITY_MOVE" and holder.navigation.movement_mode in (MovementMode.PURSUE, MovementMode.INTERCEPT)
    return task.payload.get("target_id") if strikes or chases else None


def _age_key(report: DangerReport) -> Tuple[int, int, int, int]:
    """Oldest news first; the ids make the order total."""
    return report.last_tick, report.first_tick, report.affected_id, -1 if report.source_id is None else report.source_id


def _end_cause(state: "AuthoritativeState", holder: "EntityState", report: DangerReport, settings: DangerSettings) -> Optional[str]:
    """Why ``report`` ends now, or None. A sleeping holder perceives nothing, so only forgetting ends its reports."""
    if state.tick - report.last_tick > settings.danger_report_forget_ticks:
        return "forgotten"
    if is_asleep(holder):
        return None
    source = state.entities.get(report.source_id) if report.source_id is not None else None
    if source is not None and not source.combat.alive and perceives(holder, source, night=is_night(state.world_time), tick=state.tick, include_dead=True):
        return "source_dead_seen"
    if has_arrived(holder.navigation.position, report.place) and not _hostile_source_in_view(state, holder, report):
        return "place_reached_empty"
    return None


def _hostile_source_in_view(state: "AuthoritativeState", holder: "EntityState", report: DangerReport) -> bool:
    """True when the shared perceived-hostile list holds the report's source, or any hostile at all while the source is unknown; or when the holder perceives the source and may
    fight it for its own side (a wild creature its faction is at peace with is on no hostile list)."""
    if any(report.source_id in (None, hostile.id) for hostile in perceived_hostiles(holder, state)):
        return True
    source = state.entities.get(report.source_id) if report.source_id is not None else None
    return source is not None and attacked_my_side(holder, source, state.entities) and perceives(holder, source, night=is_night(state.world_time), tick=state.tick)


def _learnt(state: "AuthoritativeState", holder: "EntityState", attack: _Attack) -> Optional[DangerReport]:
    """The report ``holder`` makes of ``attack``: SEEN with the source when it perceives an attacker from within the witness radius, else HEARD with no source when the victim cried
    and the holder heard it. Never the victim's own, nor an attacker's."""
    victim = attack.victim
    if holder.id == victim.id or holder.id in attack.attacker_ids or is_asleep(holder) or is_lodged(holder):
        return None
    place = victim.navigation.position
    source_id = _seen_source(state, holder, attack)
    if source_id is None:
        _, body = get_kind_properties(species_of(victim))
        if (body is not None and not body.cries_out) or not hearer_admits(holder, manhattan_tile_distance(holder.navigation.position, place)):
            return None
    sense = DangerSense.HEARD if source_id is None else DangerSense.SEEN
    return DangerReport(kind=DangerKind.ATTACK, affected_id=victim.id, place=place, first_tick=state.tick, last_tick=state.tick, sense=sense, source_id=source_id)


def _seen_source(state: "AuthoritativeState", holder: "EntityState", attack: _Attack) -> Optional[int]:
    for attacker_id in attack.attacker_ids:
        source = state.entities.get(attacker_id)
        if source is None or not (_witnesses(holder, source) or _witnesses(holder, attack.victim)):
            continue
        if perceives(holder, source, night=is_night(state.world_time), tick=state.tick, include_dead=True):
            return attacker_id
    return None


def _witnesses(holder: "EntityState", body: "EntityState") -> bool:
    dx = holder.navigation.position[0] - body.navigation.position[0]
    dy = holder.navigation.position[1] - body.navigation.position[1]
    return dx * dx + dy * dy <= WITNESSED_COMBAT_RADIUS * WITNESSED_COMBAT_RADIUS


def _same_incident(held: DangerReport, incoming: DangerReport, radius: int) -> bool:
    return (held.kind, held.affected_id) == (incoming.kind, incoming.affected_id) and manhattan_tile_distance(held.place, incoming.place) <= radius


def _match(reports: Sequence[DangerReport], incoming: DangerReport, radius: int) -> Optional[int]:
    """The index of the held report ``incoming`` belongs to. A named source matches its own report, else the sourceless one it now explains (upgraded, never duplicated);
    a sourceless one matches any report about the same victim placed within ``radius``."""
    if incoming.source_id is None:
        return next((i for i, held in enumerate(reports) if _same_incident(held, incoming, radius)), None)
    for wanted in (incoming.source_id, None):
        for i, held in enumerate(reports):
            if (held.kind, held.affected_id, held.source_id) == (incoming.kind, incoming.affected_id, wanted):
                return i
    return None


def _merge(reports: List[DangerReport], incoming: DangerReport, settings: DangerSettings, ends: Dict[str, int], holder: "EntityState") -> None:
    """Fold ``incoming`` into ``reports`` (in place), evicting the oldest ``last_tick`` over the bound, never the report ``holder`` acts on."""
    index = _match(reports, incoming, settings.report_merge_radius_tiles)
    if index is None:
        reports.append(incoming)
    else:
        held = reports[index]
        sense = DangerSense.SEEN if DangerSense.SEEN in (held.sense, incoming.sense) else DangerSense.HEARD
        source_id = held.source_id if incoming.source_id is None else incoming.source_id
        reports[index] = replace(held, place=incoming.place, last_tick=incoming.last_tick, sense=sense, source_id=source_id)
    while len(reports) > settings.danger_reports_max:
        kept = _acted_on(reports, holder)
        reports.remove(min((r for r in reports if r is not kept), key=_age_key))
        ends["evicted"] = ends.get("evicted", 0) + 1


# ------------------------------------------------------------------------------------------------------------------------------ scoring reads
def _defend_weight(entity: "EntityState") -> float:
    archetype_id = entity.identity.properties.get("archetype_id")
    archetype = get_catalog().get_entity_archetype(archetype_id) if archetype_id else None
    return 0.0 if archetype is None else float(archetype.defend_weight)


def answer_weight(entity: "EntityState") -> float:
    """How strongly the body stands for its side: its archetype's ``defend_weight`` times its life stage's answer factor, 0 for a body with no archetype.
    The one strength behind a report's factor and the motive against a body whose only offence is that it attacked the subject's side."""
    return _defend_weight(entity) * danger_settings().life_stage_answer_factor[entity.identity.life_stage]


def _relation(holder: "EntityState", other: Optional["EntityState"], at: Tuple[float, float], settings: DangerSettings) -> Tuple[float, bool, bool]:
    """(factor, is an ally, is hostile) for how ``holder`` stands to ``other``, a report's victim or its known attacker, standing ``at``, from the two factions and the relationship catalog.

    Anyone but the holder's own faction earns a factor only through a catalog row with hostility "none" and some trust: a body gone from the world, or a faction with no row, gets 0."""
    if other is None:
        return 0.0, False, False
    if are_entities_allied(holder, other):
        return settings.same_faction_factor, True, False
    distance = manhattan_tile_distance(holder.navigation.position, at)
    if are_entities_hostile(holder, other, RelationContext(distance=distance, combat_engaged=True)):
        return settings.hostile_factor, False, True
    row = get_faction_semantics_service().relationship(source_identity(holder)[0], source_identity(other)[0])
    if row is None or row.axes.get("hostility") != "none" or row.axes.get("trust") in (None, "none"):
        return 0.0, False, False
    if row.axes.get("trust") == "high":
        return settings.trusted_factor, True, False
    return settings.other_factor, False, False


def _victim_relation(state: "AuthoritativeState", holder: "EntityState", report: DangerReport, settings: DangerSettings) -> Tuple[float, bool, bool]:
    victim = state.entities.get(report.affected_id)
    if victim is None or not on_own_side(holder, victim):
        return 0.0, False, False
    return _relation(holder, victim, report.place, settings)


def _against_attacker(state: "AuthoritativeState", holder: "EntityState", report: DangerReport, settings: DangerSettings) -> bool:
    """True when the report names no attacker, one the holder is hostile to, or, when either is a wild creature, one that attacked the holder's own side. It can only remove an answer.
    The attacker is placed where the report says."""
    if report.source_id is None:
        return True
    attacker = state.entities.get(report.source_id)
    if attacker is not None and (is_wild_creature(holder) or is_wild_creature(attacker)):
        return attacked_my_side(holder, attacker, state.entities)
    return _relation(holder, attacker, report.place, settings)[2]


def _closeness(holder: "EntityState", report: DangerReport, settings: DangerSettings) -> float:
    share = min(1.0, manhattan_tile_distance(holder.navigation.position, report.place) / settings.alarm_hear_radius_tiles)
    return 1.0 - (1.0 - settings.defend_far_factor) * share


def _can_win(state: "AuthoritativeState", holder: "EntityState", report: DangerReport, settings: DangerSettings) -> float:
    """1.0 for an unknown source; else the one power judgement. For an unperceived source the holder has fought, that judgement reads the source's true base band, not its hp or company."""
    source = state.entities.get(report.source_id) if report.source_id is not None else None
    if source is None or judge_power(holder, source, state).can_overcome:
        return 1.0
    return settings.cannot_win_factor


def reported_dangers(entity: "EntityState", state: "AuthoritativeState") -> Tuple[ReportedDanger, ...]:
    """The held reports the subject would answer at all, with the factor of each (weight x life-stage factor x closeness x relation to the victim x can-win, every one in [0, 1]).

    A report whose known attacker the subject may not fight gets no answer (``_against_attacker``)."""
    reports = entity.cognition.memory.dangers
    weight = answer_weight(entity) if reports else 0.0
    if weight <= 0.0:
        return ()
    settings = danger_settings()
    answers: List[ReportedDanger] = []
    for report in reports:
        if not _against_attacker(state, entity, report, settings):
            continue
        relation = _victim_relation(state, entity, report, settings)[0]
        factor = weight * _closeness(entity, report, settings) * relation
        if factor > 0.0:
            factor *= _can_win(state, entity, report, settings)
        if factor > 0.0:
            answers.append(ReportedDanger(report, factor))
    return tuple(answers)


def feared_places(entity: "EntityState") -> Tuple[Tuple[float, float], ...]:
    """The places of the reports the subject holds."""
    return tuple(report.place for report in entity.cognition.memory.dangers)


def reported_ally_attackers(entity: "EntityState", state: "AuthoritativeState") -> frozenset:
    """The known attackers of an ally the subject holds a report on (target order)."""
    named = [r for r in entity.cognition.memory.dangers if r.source_id is not None]
    if not named:
        return frozenset()
    settings = danger_settings()
    return frozenset(r.source_id for r in named if _victim_relation(state, entity, r, settings)[1])


# ------------------------------------------------------------------------------------------------------------------------------ the held task
def _held_task_ignores(entity: "EntityState", objective: "ObjectiveState") -> bool:
    """True when the subject holds a shift, a harvest or a walk (not a flight, not a pursuit) that does not take it to the report's place."""
    payload = entity.task.payload
    if not payload:
        return False
    if entity.task.work_kind == "ENTITY_ACT":
        return payload.get("action") in _RELEASABLE_ACTIONS
    return (entity.task.work_kind == "ENTITY_MOVE" and payload.get("target_id") is None
            and payload.get("reason") not in MovementCandidateSelector.FLIGHT_REASONS
            and payload.get("target_position") != objective.target_position)


def report_wants_brain(entity: "EntityState") -> bool:
    """True when the ordinary project switch has made a report the subject's current project but it still holds other work: a held task runs no brain, so it is woken to drop it.
    A body whose report did not win the switch keeps working."""
    if entity.task.work_kind not in ("ENTITY_ACT", "ENTITY_MOVE"):
        return False
    step = _answering_step(entity)
    return step is not None and _held_task_ignores(entity, step)


def release_held_task(entity: "EntityState", project: "ProjectState", objective: "ObjectiveState", update: Optional[EntityUpdate]) -> Optional[EntityUpdate]:
    """``update`` (the step toward ``objective``) with the other work dropped, so the body goes; a shift dropped this way pays no wage."""
    if update is None or not is_report_objective(project, objective) or not _held_task_ignores(entity, objective):
        return update
    step = update.task or TaskUpdate()
    return replace(update, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={},
                                           held_intent_set=step.held_intent_set, held_intent_clear=step.held_intent_clear))

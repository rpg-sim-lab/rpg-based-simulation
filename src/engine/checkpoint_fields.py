# Compliance IDs: INFRA-215
"""The one post-unpickle step of a scenario restore: a field a checkpoint predates (F3, divergence 2.155; later rows join this table).

A scenario checkpoint is a pickle of the whole ``AuthoritativeState``; its header carries a schema fingerprint (``checkpoint_schema``) that is checked before the unpickle and accepts only an append named by a row here (``record`` + ``field``). Unpickling a slotted, frozen record written before a field
existed skips ``__post_init__`` and leaves the slot UNSET, so the first read raises a raw ``AttributeError`` mid-tick. This step runs once, right after the unpickle, over a small table
``FIELD_RULES`` (the single restore step: later rows, from any lane, are added here; keep the names and the ``FieldRule`` shape): each row names the records that carry the field, the field, and a rule.

THE RULE: fill only a pure function of the loaded state that a ruling defines; else a typed refusal. A missing field is FILLED only when its value is a pure function of the loaded state that a ruling already defines (``fill``). Otherwise the row has no ``fill`` and the
restore REFUSES with ``CheckpointFieldMissingError``, naming the field and the records. A checkpoint that carries every field is not touched, so a current-shape restore is unchanged.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Iterable, List, Optional

from src.content_semantics.birth_talent import require_known_gift
from src.core.birth_gift import BirthGift
from src.core.cognition import (
    PLACE_ID_PREFIX,
    PlaceRefusal,
    RefusalPurpose,
    known_places_of,
)
from src.core.navigation_experience import NavigationExperienceMemory
from src.core.state import seeded_next_group_id
from src.engine.rpg_depth import SkillScalingService

_UNSET = object()


class CheckpointFieldMissingError(ValueError):
    """A checkpoint predates a field whose value cannot be derived from the loaded state: the restore is refused (never a raw ``AttributeError`` mid-tick)."""


class GroupCounterBehindStoreError(ValueError):
    """A restored checkpoint's group id counter is not above every non-squad group id in its store (dissolved records included), so the next formation could reuse a taken id.
    Raised at restore, after the fill; never in ``__post_init__`` or ``replace``. A ValueError, so the restore route answers 400."""


@dataclass(frozen=True)
class FieldRule:
    """``records(state)`` yields ``(label, owner)`` where ``owner`` is the record that carries ``field``; ``fill(state, owner)`` is the value to set, or ``None`` for no rule (refuse)."""
    name: str
    records: Callable[[Any], Iterable[Any]]
    field: str
    fill: Optional[Callable[[Any, Any], Any]] = None
    ruling: str = ""
    record: str = ""  # qualname of the class that carries ``field``: the schema check accepts an appended field only where a row names its class
    replaces: str = ""  # the field name ``field`` took the position of: the schema check accepts it, and the old value arrives in ``field`` for ``upgrade`` to convert
    upgrade: Optional[Callable[[Any], Any]] = None  # a loaded value of ``field`` in the current shape (the same object when it already is)


def _navigations(state: Any) -> Iterable[Any]:
    for e in (getattr(state, "entities", None) or {}).values():
        yield (f"entity {e.id}", e.navigation)


def _strategics(state: Any) -> Iterable[Any]:
    for e in (getattr(state, "entities", None) or {}).values():
        yield (f"entity {e.id}", e.strategic)


def _contracts(state: Any) -> Iterable[Any]:
    for e in (getattr(state, "entities", None) or {}).values():
        for contract in e.strategic.contracts.values():
            yield (f"entity {e.id} contract {contract.id}", contract)


def _contract_tasks(state: Any) -> Iterable[Any]:
    for label, contract in _contracts(state):
        if contract.task is not None:
            yield (f"{label} task", contract.task)


def _memory_models(state: Any) -> Iterable[Any]:
    for e in (getattr(state, "entities", None) or {}).values():
        yield (f"entity {e.id}", e.cognition.memory)


def _spatial_memories(state: Any) -> Iterable[Any]:
    for e in (getattr(state, "entities", None) or {}).values():
        yield (f"entity {e.id}", e.cognition.memory.spatial)


def _known_places(state: Any) -> Iterable[Any]:
    # the typed reader (the store is read only through it); one pass per place class
    for e in (getattr(state, "entities", None) or {}).values():
        for place_class in sorted(PLACE_ID_PREFIX):
            for place in known_places_of(e, place_class):
                yield (f"entity {e.id} {place.place_id}", place)


def _place_signs(state: Any) -> Iterable[Any]:
    for label, place in _known_places(state):
        yield (label, place.seen_state)


def _refusals_from_tick(value: Any) -> Any:
    """A saved ``refused_tick`` (an int or None) as ``refusals``; a ``refusals`` tuple is returned as it is."""
    if isinstance(value, tuple):
        return value
    return () if value is None else (PlaceRefusal(RefusalPurpose.TRADE_OR_WORK, value),)


def _leads(state: Any) -> Iterable[Any]:
    for e in (getattr(state, "entities", None) or {}).values():
        for lead_id, lead in e.strategic.leads.items():
            yield (f"entity {e.id} {lead_id}", lead)


def _lifecycles(state: Any) -> Iterable[Any]:
    for e in (getattr(state, "entities", None) or {}).values():
        yield (f"entity {e.id}", e.lifecycle)


def _pregnancies(state: Any) -> Iterable[Any]:
    # after the pregnancy fill: a state that predates the record itself has None here
    for label, lifecycle in _lifecycles(state):
        if lifecycle.pregnancy is not None:
            yield (label, lifecycle.pregnancy)


def _birth_gift_of(value: Any) -> Any:
    """A saved ``BirthGift`` as it is; anything else (the six-multiplier profile an older checkpoint holds, or None) is no gift."""
    return value if isinstance(value, BirthGift) else None


def _birth_gifts(state: Any) -> Iterable[Any]:
    # after the birth_gift and father_gift rows, which turn an older gift into the current record
    for label, lifecycle in _lifecycles(state):
        if lifecycle.birth_gift is not None:
            yield (label, lifecycle.birth_gift)
    for label, pregnancy in _pregnancies(state):
        if pregnancy.father_gift is not None:
            yield (f"{label} pregnancy, the father's gift", pregnancy.father_gift)


def _no_traits(state: Any, owner: Any) -> tuple:
    """No traits for a gift from before them; what holds ``owner`` drops its kept canonical form, which still names the rank alone."""
    for body in state.entities.values():
        pregnancy = body.lifecycle.pregnancy
        if body.lifecycle.birth_gift is owner or (pregnancy is not None and pregnancy.father_gift is owner):
            for record in (body.lifecycle, body):
                object.__setattr__(record, "_canonical_cache", None)
    return ()


def _identities(state: Any) -> Iterable[Any]:
    for e in (getattr(state, "entities", None) or {}).values():
        yield (f"entity {e.id}", e.identity)


def _combats(state: Any) -> Iterable[Any]:
    for e in (getattr(state, "entities", None) or {}).values():
        yield (f"entity {e.id}", e.combat)


def _wounds(state: Any) -> Iterable[Any]:
    for label, combat in _combats(state):
        for wound in combat.wounds:
            yield (f"{label} {wound.id}", wound)


def _scars(state: Any) -> Iterable[Any]:
    for label, combat in _combats(state):
        for scar in combat.scars:
            yield (f"{label} {scar.id}", scar)


def _knowledge_models(state: Any) -> Iterable[Any]:
    for e in (getattr(state, "entities", None) or {}).values():
        yield (f"entity {e.id} self_model", e.self_model.knowledge)
        yield (f"entity {e.id} cognition", e.cognition.subjective.knowledge)


def _fight_records(state: Any) -> Iterable[Any]:
    # after the fight_record fill: a state that predates the record itself has None here
    for e in (getattr(state, "entities", None) or {}).values():
        if e.combat.fight_record is not None:
            yield (f"entity {e.id}", e.combat.fight_record)


def _fight_opponents(state: Any) -> Iterable[Any]:
    for label, record in _fight_records(state):
        for opponent in record.opponents:
            yield (label, opponent)


def _projects(state: Any) -> Iterable[Any]:
    for e in (getattr(state, "entities", None) or {}).values():
        for project in ((getattr(getattr(e, "strategic", None), "projects", None)) or {}).values():
            yield (f"project {project.id} of entity {e.id}", project)


def _objectives(state: Any) -> Iterable[Any]:
    for label, project in _projects(state):
        for objective in project.objectives:
            yield (f"{label} {objective.id}", objective)


def _blockers(state: Any) -> Iterable[Any]:
    for e in (getattr(state, "entities", None) or {}).values():
        for blocker in ((getattr(getattr(e, "strategic", None), "blockers", None)) or {}).values():
            yield (f"blocker {blocker.id} of entity {e.id}", blocker)


def _buildings(state: Any) -> Iterable[Any]:
    for b in (getattr(state, "buildings", None) or {}).values():
        yield (f"building {b.id}", b)


def _bodies(state: Any) -> Iterable[Any]:
    for e in (getattr(state, "entities", None) or {}).values():
        yield (f"entity {e.id}", e)


def _tasks(state: Any) -> Iterable[Any]:
    for e in (getattr(state, "entities", None) or {}).values():
        yield (f"entity {e.id}", e.task)


def _approaches(state: Any) -> Iterable[Any]:
    for label, task in _tasks(state):
        memory = getattr(task, "approach", None)
        if memory is not None:
            yield (label, memory)


def _socials(state: Any) -> Iterable[Any]:
    for e in (getattr(state, "entities", None) or {}).values():
        yield (f"entity {e.id}", e.social)


def _state_itself(state: Any) -> Iterable[Any]:
    yield ("state", state)


def _groups(state: Any) -> Iterable[Any]:
    for gid, g in sorted((getattr(state, "groups", None) or {}).items(), key=lambda kv: str(kv[0])):
        yield (f"group {gid}", g)


def _seed_next_group_id(state: Any, owner: Any) -> int:
    return seeded_next_group_id(state.groups)


def _none_on_unbound_group(state: Any, owner: Any) -> None:
    """None is the only valid value on a group with no contract. A group with a contract_id (retained dissolved records included) has no knowable holder or end reason, so the
    checkpoint is refused, naming the group."""
    if owner.contract_id is not None:
        raise CheckpointFieldMissingError(
            f"Checkpoint predates the group-contract binding: group {owner.id} has contract_id {owner.contract_id!r} (a retained dissolved record counts) but no contract holder or "
            f"end reason, which cannot be derived from the state. Restore refused; re-create the checkpoint with a current build."
        )
    return None


_GROUP_RULING = "rpg-designer 2026-11-01, checkpoint restore (TCK-20261031-A-PAIR-RE-FORMS-AND-LEAVES-A-GROUP-EVERY-TWO-TICKS)"

def _own_reach(state: Any, owner: Any) -> int:
    """The own reach of the body that carries ``owner``. Its reach (``range``) and ``readiness_speed`` are worked out here too, once, by the function a change of gear uses
    (``SkillScalingService.get_effective_stats``), so that what it holds and what hurts it count as they do there. A body of no known archetype starts from reach 1."""
    body = next(e for e in state.entities.values() if e.combat is owner)
    identity = body.identity
    derived = SkillScalingService.get_effective_stats(
        body.attributes, body.equipment, wounds=owner.wounds, scars=owner.scars, learned_skills=identity.learned_skills,
        active_breakthroughs=identity.active_breakthroughs, class_id=identity.class_id, base_range=1, archetype_id=identity.properties.get("archetype_id"),
        shares=())  # only the reach and the quickness are read, and no share changes them
    object.__setattr__(owner, "range", derived["range"])
    object.__setattr__(owner, "readiness_speed", derived["readiness_speed"])
    for record in (owner, body):  # a saved canonical dict still holds the old numbers
        object.__setattr__(record, "_canonical_cache", None)
    return int(derived["base_range"])


FIELD_RULES: List[FieldRule] = [
    # 2.213 (COMB-356): a state that predates the way-round give-up had no way-round count open.
    FieldRule("wayround_count", _navigations, "wayround_count", fill=lambda state, owner: 0, ruling="2.213: a state that predates the way-round give-up had no count open", record="NavigationComponent"),
    FieldRule("wayround_best_distance", _navigations, "wayround_best_distance", fill=lambda state, owner: None, ruling="2.213: a state that predates the way-round give-up had no best distance", record="NavigationComponent"),
    FieldRule("wayround_anchor", _navigations, "wayround_anchor", fill=lambda state, owner: None, ruling="2.213 F1: a state that predates the pursuit-anchored count had no anchor", record="NavigationComponent"),
    FieldRule("wayround_last_tick", _navigations, "wayround_last_tick", fill=lambda state, owner: None, ruling="2.213 F1: a state that predates the pursuit-anchored count had no last-event tick", record="NavigationComponent"),
    FieldRule("giveup_records", _navigations, "giveup_records", fill=lambda state, owner: (), ruling="F2: a state that predates the give-up records held none", record="NavigationComponent"),
    FieldRule("service_refusals", _navigations, "service_refusals", fill=lambda state, owner: (), ruling="K2 fix B: a state that predates the typed service refusals held none", record="NavigationComponent"),
    FieldRule("home_fed_tick", _navigations, "home_fed_tick", fill=lambda state, owner: None, ruling="own land: a state that predates the fact never recorded a meal on a land; None counts from tick 0", record="NavigationComponent"),
    FieldRule("haste", _navigations, "haste", fill=lambda state, owner: 0.0, ruling="TCK-20261228-RUNNING-COSTS-BREATH: a state that predates running had no walk worth running for; 0 is exactly that", record="NavigationComponent"),
    FieldRule("target_purpose", _navigations, "target_purpose", fill=lambda state, owner: None, ruling="rpg-designer 2026-11-23, experience memory (#715 7091099713): a target that predates the purpose was chosen for none that is known; None is exactly that state", record="NavigationComponent"),
    FieldRule("target_gated", _navigations, "target_gated", fill=lambda state, owner: False, ruling="rpg-designer 2026-11-23, experience memory (#715 7091099713): a target that predates the latch flag was not recorded as gated; False is exactly that state", record="NavigationComponent"),
    FieldRule("arrived_this_attempt", _navigations, "arrived_this_attempt", fill=lambda state, owner: False, ruling="rpg-designer ruling 476631fe, owner #715 7130852946 and 7130979190: a state that predates the arrived-this-attempt flag did not record that the body had reached its target; False is exactly that state", record="NavigationComponent"),
    FieldRule("navigation", _memory_models, "navigation", fill=lambda state, owner: NavigationExperienceMemory(), ruling="rpg-designer 2026-11-23, experience memory (#715 7091099713): a state that predates the navigation experience memory held none; the empty memory is exactly that state", record="MemoryModel"),
    FieldRule("ask_again_at", _strategics, "ask_again_at", fill=lambda state, owner: {}, ruling="TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH (design-fit FIT): a state that predates the ask memory had asked nobody", record="StrategicComponent"),
    FieldRule("task", _contracts, "task", fill=lambda state, owner: None, ruling="TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH: a contract that predates the task field named none; None is exactly that state", record="ContractState"),
    # After the task row, which fills the slot this one reads.
    FieldRule("place", _contract_tasks, "place", fill=lambda state, owner: None, ruling="TCK-20261225-A-BODY-THAT-AGREES-TO-HELP-DOES-NOT-GO-TO-THE-ONE-WHO-ASKED: a task that predates the told place named none; None is exactly that state", record="ContractTask"),
    FieldRule("agreed_tasks", _strategics, "agreed_tasks", fill=lambda state, owner: {}, ruling="TCK-20261225-A-BODY-THAT-AGREES-TO-HELP-DOES-NOT-GO-TO-THE-ONE-WHO-ASKED: a state that predates the helper's entry had taken on no task", record="StrategicComponent"),
    # F3 (2.155): a pre-F3 state never lodged anyone, so the field is None. ``beds`` is content (per building spec) that a restore cannot reach: refuse.
    FieldRule("lodged_in", _navigations, "lodged_in", fill=lambda state, owner: None, ruling="2.155: a state that predates lodging lodged no one", record="NavigationComponent"),
    # PERC-02 (2.210): a state that predates the step clock never recorded a step, so the body reads still until it steps; None is exactly that state.
    FieldRule("last_moved_tick", _navigations, "last_moved_tick", fill=lambda state, owner: None, ruling="rpg-designer 2026-11-18, PERC-02: a state that predates the step clock recorded no step", record="NavigationComponent"),
    FieldRule("beds", _buildings, "beds", fill=None, ruling="2.155: beds are copied from content at compile; the checkpoint carries no compiled content", record="BuildingState"),
    # A pre-2.156 state kept no retreat clear window, so a project that predates it has none yet (it opens on the first clear observation); None is exactly that state.
    FieldRule("cleared_since", _projects, "cleared_since", fill=lambda state, owner: None, ruling="2.156: a state that predates the retreat clear window had no window", record="ProjectState"),
    # N10 (2.212): a state that predates the suspension clock stamped none; `expire_suspended` stamps a SUSPENDED record on first sight.
    FieldRule("ended_tick", _projects, "ended_tick", fill=lambda state, owner: None, ruling="rpg-designer 2026-11-18, churn: a project that ended before the field kept no end tick", record="ProjectState"),
    FieldRule("suspended_since", _projects, "suspended_since", fill=lambda state, owner: None, ruling="rpg-designer 2026-11-16, N10: a state that predates the suspension clock had none", record="ProjectState"),
    # A state that predates errands held none: None is exactly that state. After the project rows, which fill the records that hold the objectives.
    FieldRule("errand_act", _objectives, "errand_act", fill=lambda state, owner: None, ruling="TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF: a state that predates errands had no errand", record="ObjectiveState"),
    FieldRule("errand_search", _objectives, "errand_search", fill=lambda state, owner: None, ruling="TCK-20261226-A-CURIOUS-BODY-SEARCHES-THE-UNKNOWN: a state that predates the ground errand held no brief", record="ObjectiveState"),
    # 2.214: a state that predates the blocker lifecycle never timed a blocker out and never stamped when one was last inferred.
    FieldRule("failure_count", _blockers, "failure_count", fill=lambda state, owner: 0, ruling="rpg-designer 2026-11-17, blocker churn: a state that predates the blocker lifecycle had no timeouts", record="BlockerState"),
    FieldRule("last_project_end_tick", _blockers, "last_project_end_tick", fill=lambda state, owner: None, ruling="rpg-designer 2026-11-18, churn: a blocker that predates the field had no project end recorded", record="BlockerState"),
    FieldRule("last_seen_tick", _blockers, "last_seen_tick", fill=lambda state, owner: None, ruling="rpg-designer 2026-11-17, blocker churn: a state that predates the last-seen tick had none", record="BlockerState"),
    # The group rows (2.146). next_group_id stays the LAST AuthoritativeState field and the three group fields stay after _canonical_cache (an insert is refused by the schema check).
    FieldRule("next_group_id", _state_itself, "next_group_id", fill=_seed_next_group_id, ruling="rpg-designer 2026-10-31, group id allocation (addition 4)", record="AuthoritativeState"),
    FieldRule("group.contract_holder_id", _groups, "contract_holder_id", fill=_none_on_unbound_group, ruling=_GROUP_RULING, record="GroupRecord"),
    FieldRule("group.dissolution_reason", _groups, "dissolution_reason", fill=_none_on_unbound_group, ruling=_GROUP_RULING, record="GroupRecord"),
    FieldRule("group.dissolution_contract_status", _groups, "dissolution_contract_status", fill=_none_on_unbound_group, ruling=_GROUP_RULING, record="GroupRecord"),
    # M1 (kind means species): a state that predates the occupation label gave no body one, so None is exactly that state.
    FieldRule("occupation", _identities, "occupation", fill=lambda state, owner: None, ruling="rpg-designer 2026-11-16, kind-is-species ruling step 2: a state that predates the occupation label had none", record="IdentityComponent"),
    # M1 reproduction (rpg-designer-ubuntu Q-G1): a state that predates gestation carried no pregnancy, so None is exactly that state.
    FieldRule("pregnancy", _lifecycles, "pregnancy", fill=lambda state, owner: None, ruling="rpg-designer 2026-11-18, Q-G1: a state that predates gestation had no pregnancy", record="LifecycleComponent"),
    # Levelling step 2 (fight XP): a state that predates the fight record had no fight open, so None is exactly that state.
    FieldRule("fight_record", _combats, "fight_record", fill=lambda state, owner: None, ruling="rpg-planner ruling 1 on levelling step 2 (owner #1045 7367991071, Q1 A): a state that predates the fight record had no fight open", record="CombatComponent"),
    # Wounds that heal. The converter of an old wound (checkpoint_schema) sets healed_ticks itself; the rule makes the append known to the schema check.
    FieldRule("healed_ticks", _wounds, "healed_ticks", fill=lambda state, owner: 0, ruling="TCK-20270102-WOUNDS-HEAL-IN-KINDS: a wound that predates healing has healed nothing", record="WoundState"),
    # Before the base_range row, whose fill works out the stats and reads it.
    FieldRule("scar.max_hp_penalty", _scars, "max_hp_penalty", fill=lambda state, owner: 0.0, ruling="TCK-20270102-WOUNDS-HEAL-IN-KINDS: a scar that predates it took nothing from the largest health", record="ScarState"),
    # Own reach: that of the body's normal attack row for an empty hand; 1 for a body that names no known archetype (such a state recomputed every body from reach 1).
    # The reach and the readiness speed of such a body are worked out again with it (``_own_reach``); a state that carries base_range is not touched.
    FieldRule("base_range", _combats, "base_range", fill=_own_reach, ruling="TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK: reach has one source, the rows of normal attacks, read from the archetype id the body keeps", record="CombatComponent"),
    # M1 item 4 S1 (the known-places writer): a state that predates it remembered no place, so an empty mapping is exactly that state (a pure function of the loaded state).
    FieldRule("known_places", _spatial_memories, "known_places", fill=lambda state, owner: {}, ruling="rpg-planner ruling 4 on the M1 item 4 S1 plan: a state that predates the known-places writer remembered no place", record="SpatialMemory"),
    # M1 item 4 S2a (the SEARCH cell rule): a state that predates it had swept no cell, so an empty mapping is exactly that state.
    FieldRule("refusals", _known_places, "refusals", fill=lambda state, owner: (), replaces="refused_tick", upgrade=_refusals_from_tick, ruling="owner #1045 7580116693 (S2b refusal memory) and rpg-planner's design-fit reply on TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES: refused_tick becomes the trade-or-work entry of KnownPlace.refusals; a state with none, or that predates the memory, had no arrival refusal", record="KnownPlace"),
    FieldRule("holder", _place_signs, "holder", fill=lambda state, owner: None, ruling="TCK-20261226-GUILD-TARGETS-COME-FROM-KNOWN-HALLS (plan v2 PR B, rpg-planner's design-fit reply): a sign that predates the holder recorded none; None (not known) is exactly that state", record="PlaceSign"),
    FieldRule("told", _known_places, "told", fill=lambda state, owner: None, ruling="TCK-20261226-A-BODY-TELLS-ANOTHER-OF-A-PLACE-IT-KNOWS: a state that predates told places had seen every place it knew, or known it from the start", record="KnownPlace"),
    FieldRule("swept_cells", _spatial_memories, "swept_cells", fill=lambda state, owner: {}, ruling="owner #1045 7509610684 (S2a package v2: swept_cells, the durable field): a state that predates the cell rule had swept no cell", record="SpatialMemory"),
    # Item 8 stage 8b: a state that predates the guild record had no guild and no membership, so an empty mapping is exactly that state.
    FieldRule("guilds", _state_itself, "guilds", fill=lambda state, owner: {}, ruling="owner #1093 7740529631 (item 8 stage 8b): a state that predates the guild record held no guild", record="AuthoritativeState"),
    # 2.270: a state that predates the approach memory had remembered no quarry distance, so None is exactly that state.
    FieldRule("approach", _tasks, "approach", fill=lambda state, owner: None, ruling="rpg-planner ruling 2 on the held-pursuit plan (owner #1093 7705100833): a state that predates the approach memory held none", record="TaskComponent"),
    # 2.361: a memory from before the count starts its smallest distance at the remembered one, with nothing counted. After the "approach" rule, which gives an older task its None.
    FieldRule("nearest", _approaches, "nearest", fill=lambda state, owner: owner.distance, ruling="TCK-20261215-THE-PURSUIT-STALEMATE-COUNTER-COUNTS-DECISIONS-NOT-LOST-GROUND (rpg-planner plan 'a chase works', change 2): the remembered distance is the smallest one known", record="ApproachMemory"),
    FieldRule("no_gain", _approaches, "no_gain", fill=lambda state, owner: 0, ruling="TCK-20261215-THE-PURSUIT-STALEMATE-COUNTER-COUNTS-DECISIONS-NOT-LOST-GROUND (rpg-planner plan 'a chase works', change 2): nothing was counted before the count existed", record="ApproachMemory"),
    FieldRule("held_intent", _tasks, "held_intent", fill=lambda state, owner: None, ruling="TCK-20261224-THE-SCORED-BRAINS-NUMBERS-ARITHMETIC-AND-TWO-SAVED-RECORDS-LAND-WITH-NO-CALLER (scored brain design v3, owner #1093 8026826158): a state that predates the held intent held none", record="TaskComponent"),
    # M1 item 4 S3: a state that predates region leads named no area and had searched none, so None and an empty mapping are exactly that state.
    FieldRule("area_region_id", _leads, "area_region_id", fill=lambda state, owner: None, ruling="TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES; rpg-designer 2026-12-16 Q1=A (a vague lead names a region id) and rpg-planner's ruling on the S3 plan: a state that predates region leads named no area", record="LeadState"),
    FieldRule("area_searches", _spatial_memories, "area_searches", fill=lambda state, owner: {}, ruling="TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES; rpg-designer 2026-12-16 Q2=A and Qb (walk, then a bounded look) and rpg-planner's condition that the searched mark be typed memory: a state that predates it had searched no told region", record="SpatialMemory"),
    # Town defence step A: a state that predates the danger reports held none, so the empty tuple is exactly that state.
    FieldRule("dangers", _memory_models, "dangers", fill=lambda state, owner: (), ruling="TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT, rpg-planner approval of the step A plan 2026-12-22: a state that predates the danger reports held none", record="MemoryModel"),
    # M1 item 2 (learned danger): appended after the fight_record row, which must fill first. A state that predates them learned nothing.
    FieldRule("learned", _knowledge_models, "learned", fill=lambda state, owner: {}, ruling="M1 item 2 plan v2 (design-fit F4): a state that predates learned ratings held none", record="KnowledgeModelComponent"),
    FieldRule("species", _fight_opponents, "species", fill=lambda state, owner: None, ruling="M1 item 2 plan v2 (design-fit F4): an opponent that predates the species copy teaches nothing", record="FightOpponent"),
    FieldRule("hits_since_fleeing", _fight_opponents, "hits_since_fleeing", fill=lambda state, owner: 0, ruling="TCK-20261224-THE-SCORED-BRAINS-NUMBERS-ARITHMETIC-AND-TWO-SAVED-RECORDS-LAND-WITH-NO-CALLER: a state that predates the held flight had counted no hit since one", record="FightOpponent"),
    FieldRule("moves", _fight_records, "moves", fill=lambda state, owner: (), ruling="M1 item 2 plan v2 (design-fit F4): a fight that predates the moves had made none", record="FightRecord"),
    # No fill: the cards of an older checkpoint are built from its seven records while it is read (checkpoint_schema.CONVERTERS), so a file that brings neither form is refused.
    FieldRule("cards", _socials, "cards", ruling="TCK-20261228-ONE-CARD-PER-CREATURE-HOLDS-TRUST-GRUDGE-AND-DEFEATS: what a body holds about others cannot be derived from the rest of the state", record="SocialComponent"),
    FieldRule("action", _bodies, "action", fill=lambda state, owner: None, ruling="TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING: a state that predates the action record held none", record="EntityState"),
    # Birth talent: the six never-read multipliers give way to the rank, at the same position. After the pregnancy row, which fills the record the second one reads.
    FieldRule("birth_gift", _lifecycles, "birth_gift", fill=lambda state, owner: None, replaces="genetic_profile", upgrade=_birth_gift_of, ruling="TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND (plan v6, #1093 8138986648): a body from before birth talent has no gift, which reads as the lowest rank", record="LifecycleComponent"),
    FieldRule("father_gift", _pregnancies, "father_gift", fill=lambda state, owner: None, replaces="father_genetic_profile", upgrade=_birth_gift_of, ruling="TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND (plan v6, #1093 8138986648): a father's profile from before birth talent is no gift", record="PregnancyState"),
    # After both rows above, which leave a current gift or None in the two places.
    FieldRule("gift.traits", _birth_gifts, "traits", fill=_no_traits, ruling="TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR: a gift from before the traits holds none", record="BirthGift"),
]


def check_group_counter(state: Any) -> None:
    """The counter must be above every non-squad stored group id; the seed rule yields exactly the smallest such value. Runs once at restore, after the fill."""
    floor = seeded_next_group_id(state.groups)
    if state.next_group_id < floor:
        raise GroupCounterBehindStoreError(f"next_group_id {state.next_group_id} is not above the highest non-squad group id in the store (needs >= {floor})")


def check_birth_gifts(state: Any) -> None:
    """Every saved birth gift, a body's and a pregnant mother's copy of the father's, must name a rank and traits the settings have. Runs once at restore, after the fill."""
    for label, gift in _birth_gifts(state):
        require_known_gift(gift, f"{label}, restored from a checkpoint")


def _upgrade_present(rule: FieldRule, owners: Iterable[Any]) -> None:
    """``rule.upgrade`` applied to every record that carries the field. A saved canonical dict that still holds the ``replaces`` name is dropped, so it is rebuilt from the fields."""
    if rule.upgrade is None:
        return
    for _, owner in owners:
        value = getattr(owner, rule.field, _UNSET)
        if value is not _UNSET:
            object.__setattr__(owner, rule.field, rule.upgrade(value))
        if rule.replaces and rule.replaces in (getattr(owner, "_canonical_cache", None) or {}):
            object.__setattr__(owner, "_canonical_cache", None)


def fill_missing_fields(state: Any, rules: Optional[List[FieldRule]] = None) -> Any:
    """Fill (or refuse) every field in ``rules`` that the unpickled ``state`` lacks. Returns ``state`` (records are mutated in place: they are frozen, so the slot is set through
    ``object.__setattr__``, the same way the unpickle itself set the others)."""
    for rule in (FIELD_RULES if rules is None else rules):
        owners = list(rule.records(state))
        missing = [(label, owner) for label, owner in owners if getattr(owner, rule.field, _UNSET) is _UNSET]
        _upgrade_present(rule, owners)
        if not missing:
            continue
        if rule.fill is None:
            labels = ", ".join(label for label, _ in missing[:5]) + (f" (+{len(missing) - 5} more)" if len(missing) > 5 else "")
            raise CheckpointFieldMissingError(f"checkpoint predates field {rule.field!r} and no rule derives it ({rule.ruling}); missing on {len(missing)} record(s): {labels}")
        for _, owner in missing:
            object.__setattr__(owner, rule.field, rule.fill(state, owner))
    return state


# A new field of a slotted record must be the LAST field of its class and have a row here with ``record`` set: ``checkpoint_schema.check_schema`` refuses an insert, and an append without a row, before the unpickle.

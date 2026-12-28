"""
src/core/cognition.py
───────────────────────────────────────────────────────────────────────────────
Phase 11 — Cognition Model Hierarchy and Components.

All dataclasses are strictly frozen data schemas representing the structured 
nested hierarchy under EntityState.cognition. No services or business logic.
"""

from __future__ import annotations
from dataclasses import dataclass, field, replace
from enum import Enum
from typing import Any, Callable, Dict, Mapping, Optional, Protocol, Tuple, TYPE_CHECKING, runtime_checkable

from src.core.navigation_experience import NavigationExperienceMemory

from src.core.self_model import (
    KnowledgeModelComponent,
    KnowledgeFact,
    UnknownFact
)

if TYPE_CHECKING:
    from src.domains.combat_engagement.schema import OpponentModel

# ─────────────────────────────────────────────────────────────────────────────
# 1. Subjective Model Sub-components
# ─────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True, slots=True)
class PerceivedEntity:
    entity_id: int
    kind: str
    position: Tuple[float, float]
    salience: float
    confidence: float = 1.0


@dataclass(frozen=True, slots=True)
class PerceivedResource:
    node_id: int
    kind: str
    position: Tuple[float, float]
    salience: float
    confidence: float = 1.0


@dataclass(frozen=True, slots=True)
class PerceivedService:
    service_id: str
    position: Tuple[float, float]
    salience: float


@dataclass(frozen=True, slots=True)
class PerceivedThreat:
    threat_id: str
    position: Tuple[float, float]
    salience: float
    threat_level: float


@dataclass(frozen=True, slots=True)
class PerceivedOpportunity:
    opportunity_id: str
    kind: str
    salience: float


@dataclass(frozen=True, slots=True)
class IgnoredSignal:
    signal_id: str
    reason: str
    tick: int


@dataclass(frozen=True, slots=True)
class PerceptionModel:
    """Phase 12 Perception container."""
    attention_focus: Tuple[str, ...] = ()
    perceived_entities: Mapping[int, PerceivedEntity] = field(default_factory=dict)
    perceived_resources: Mapping[str, PerceivedResource] = field(default_factory=dict)
    perceived_services: Mapping[str, PerceivedService] = field(default_factory=dict)
    perceived_threats: Mapping[str, PerceivedThreat] = field(default_factory=dict)
    perceived_opportunities: Mapping[str, PerceivedOpportunity] = field(default_factory=dict)
    ignored_signals: Tuple[IgnoredSignal, ...] = ()
    last_updated_tick: int = 0

    def to_canonical_dict(self) -> Dict[str, Any]:
        return {
            "attention_focus": list(self.attention_focus),
            "perceived_entities": {str(k): {"salience": round(v.salience, 4)} for k, v in sorted(self.perceived_entities.items())},
            "perceived_resources": {k: {"salience": round(v.salience, 4)} for k, v in sorted(self.perceived_resources.items())},
            "perceived_services": {k: {"salience": round(v.salience, 4)} for k, v in sorted(self.perceived_services.items())},
            "perceived_threats": {k: {"salience": round(v.salience, 4)} for k, v in sorted(self.perceived_threats.items())},
            "perceived_opportunities": {k: {"salience": round(v.salience, 4)} for k, v in sorted(self.perceived_opportunities.items())},
            "ignored_signals_count": len(self.ignored_signals),
            "last_updated_tick": self.last_updated_tick
        }


@dataclass(frozen=True, slots=True)
class RecoveryState:
    """Phase 16 Recovery State Shell."""
    recent_near_death: bool = False
    confidence_loss: float = 0.0
    retry_readiness: float = 1.0
    recovery_until_tick: Optional[int] = None
    trauma_tags: Tuple[str, ...] = ()

    def to_canonical_dict(self) -> Dict[str, Any]:
        return {
            "recent_near_death": self.recent_near_death,
            "confidence_loss": round(self.confidence_loss, 4),
            "retry_readiness": round(self.retry_readiness, 4),
            "recovery_until_tick": self.recovery_until_tick,
            "trauma_tags": list(self.trauma_tags)
        }


@dataclass(frozen=True, slots=True)
class RiskModel:
    """Phase 13 Risk Beliefs Shell."""
    risks: Mapping[str, Any] = field(default_factory=dict)

    def to_canonical_dict(self) -> Dict[str, Any]:
        return {
            "risks": dict(sorted(self.risks.items()))
        }


@dataclass(frozen=True, slots=True)
class DeadlineEntry:
    target_id: str
    expiry_tick: int


@dataclass(frozen=True, slots=True)
class CooldownEntry:
    target_id: str
    ready_tick: int


@dataclass(frozen=True, slots=True)
class StalenessEntry:
    fact_id: str
    last_verified_tick: int


@dataclass(frozen=True, slots=True)
class DelayRiskEntry:
    risk_factor: float


@dataclass(frozen=True, slots=True)
class TemporalModel:
    """Phase 13 Temporal awareness container."""
    deadlines: Mapping[str, DeadlineEntry] = field(default_factory=dict)
    cooldowns: Mapping[str, CooldownEntry] = field(default_factory=dict)
    stale_facts: Mapping[str, StalenessEntry] = field(default_factory=dict)
    urgency: Mapping[str, float] = field(default_factory=dict)
    delay_risks: Mapping[str, DelayRiskEntry] = field(default_factory=dict)

    def to_canonical_dict(self) -> Dict[str, Any]:
        return {
            "deadlines": {
                k: {"target_id": v.target_id, "expiry_tick": v.expiry_tick}
                for k, v in sorted(self.deadlines.items())
            },
            "cooldowns": {
                k: {"target_id": v.target_id, "ready_tick": v.ready_tick}
                for k, v in sorted(self.cooldowns.items())
            },
            "stale_facts": {
                k: {"fact_id": v.fact_id, "last_verified_tick": v.last_verified_tick}
                for k, v in sorted(self.stale_facts.items())
            },
            "urgency": {k: round(v, 4) for k, v in sorted(self.urgency.items())}
        }


@dataclass(frozen=True, slots=True)
class EmotionalModel:
    """Phase 16 Emotional State Shell."""
    fear: float = 0.0
    confidence: float = 0.5
    frustration: float = 0.0
    curiosity: float = 0.0
    satisfaction: float = 0.0
    panic: float = 0.0
    boredom: float = 0.0

    def to_canonical_dict(self) -> Dict[str, Any]:
        return {
            "fear": round(self.fear, 4),
            "confidence": round(self.confidence, 4),
            "frustration": round(self.frustration, 4),
            "curiosity": round(self.curiosity, 4),
            "satisfaction": round(self.satisfaction, 4),
            "panic": round(self.panic, 4),
            "boredom": round(self.boredom, 4)
        }


@dataclass(frozen=True, slots=True)
class SubjectiveModel:
    """Subjective model grouping perception, self, knowledge, risk, time, and emotion."""
    perception: PerceptionModel = field(default_factory=PerceptionModel)
    knowledge: KnowledgeModelComponent = field(default_factory=KnowledgeModelComponent)
    risk: RiskModel = field(default_factory=RiskModel)
    time: TemporalModel = field(default_factory=TemporalModel)
    emotion: EmotionalModel = field(default_factory=EmotionalModel)

    def to_canonical_dict(self) -> Dict[str, Any]:
        return {
            "perception": self.perception.to_canonical_dict(),
            "knowledge": self.knowledge.to_canonical_dict(),
            "risk": self.risk.to_canonical_dict(),
            "time": self.time.to_canonical_dict(),
            "emotion": self.emotion.to_canonical_dict()
        }


# ─────────────────────────────────────────────────────────────────────────────
# 2. Memory Model Sub-components
# ─────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True, slots=True)
class ExperienceMemory:
    """Phase 13 Shell."""
    records: Tuple[Any, ...] = ()
    capacity: int = 50

    def to_canonical_dict(self) -> Dict[str, Any]:
        return {"capacity": self.capacity}


@dataclass(frozen=True, slots=True)
class CausalMemoryEntry:
    event_id: str
    event_kind: str
    interpreted_causes: Tuple[str, ...]
    confidence: float
    future_advice: Tuple[str, ...]
    tick: int
    region_id: Optional[str] = None


@dataclass(frozen=True, slots=True)
class CausalMemory:
    """Phase 13 Causal Memory Container."""
    entries: Tuple[CausalMemoryEntry, ...] = ()
    capacity: int = 30

    def to_canonical_dict(self) -> Dict[str, Any]:
        return {
            "entries_count": len(self.entries),
            "capacity": self.capacity
        }


@dataclass(frozen=True, slots=True)
class RegionVisitMemory:
    region_id: str
    visit_count: int
    familiarity: float
    is_dangerous: bool = False


@dataclass(frozen=True, slots=True)
class RouteMemory:
    route_id: str
    safety_score: float


@dataclass(frozen=True, slots=True)
class ResourceSiteMemory:
    site_id: str
    resource_kind: str
    position: Tuple[float, float]


@dataclass(frozen=True, slots=True)
class FailedSearchMemory:
    site_id: str
    tick: int


@dataclass(frozen=True, slots=True)
class PlaceSign:
    """What shows of a place from outside (M1 item 4 spec 2 and 6, the "sign at the door"): observable only. Nothing here is a purse, a pay, a price or a remaining yield; those are
    read on arrival (S2). ``serves`` is the sorted actions the place's kind serves (EAT, REST, SELL, REPAIR); ``open`` is whether the place is functional; ``work_offered`` whether it
    declares a shift; ``food_visible`` whether food shows. ``holder`` is the faction that controlled the building's tile when the body saw it; None means not known or held by nobody,
    which give the same answer today. It is written only by perception, arrival and start knowledge, never read from afar."""
    open: bool = True
    serves: Tuple[str, ...] = ()
    work_offered: bool = False
    food_visible: bool = False
    holder: Optional[str] = None

    def to_canonical_dict(self) -> Dict[str, Any]:
        """The sign as plain data: categorical fields, no counts. ``holder`` joins only when set, so a sign with none keeps the digest it had."""
        data: Dict[str, Any] = {"open": self.open, "serves": list(self.serves), "work_offered": self.work_offered, "food_visible": self.food_visible}
        if self.holder is not None:
            data["holder"] = self.holder
        return data


class RefusalPurpose(str, Enum):
    """What an arrival refused a place for. A later purpose is a new value here, not a new field."""
    TRADE_OR_WORK = "trade_or_work"
    BED = "bed"
    MEMBERSHIP = "membership"


@dataclass(frozen=True, slots=True)
class PlaceRefusal:
    """One remembered refusal: for what, and the tick an arrival learnt it."""
    purpose: RefusalPurpose
    tick: int

    def to_canonical_dict(self) -> Dict[str, Any]:
        """The refusal as plain data."""
        return {"purpose": self.purpose.value, "tick": int(self.tick)}


@dataclass(frozen=True, slots=True)
class Told:
    """Who a subject learnt a place from, and when."""
    source_id: int
    tick: int

    def to_canonical_dict(self) -> Dict[str, Any]:
        """The provenance as plain data."""
        return {"source_id": int(self.source_id), "tick": int(self.tick)}


@dataclass(frozen=True, slots=True)
class KnownPlace:
    """A place a subject remembers having perceived (M1 item 4 spec 2). ``place_id`` is ``"<class>:<id>"`` (class building, node or carcass); ``place_kind`` is the content kind
    (an inn, a herb patch) or ``carcass``, the unit the per-kind bound counts; ``position`` and ``seen_state`` are as last seen at ``last_seen_tick``."""
    place_id: str
    place_kind: str
    position: Tuple[float, float]
    last_seen_tick: int
    seen_state: PlaceSign = field(default_factory=PlaceSign)
    refusals: Tuple[PlaceRefusal, ...] = ()   # what ARRIVALS found this place unable to give the subject, read at the door: at most one entry per purpose, sorted by purpose; empty = none remembered
    told: Optional[Told] = None   # set while the subject only heard of the place: then ``last_seen_tick`` and ``seen_state`` are the teller's; its own sight writes a record without it

    def refusal_tick(self, purpose: RefusalPurpose) -> Optional[int]:
        """The tick of the remembered refusal for ``purpose``, or None."""
        return next((r.tick for r in self.refusals if r.purpose is purpose), None)

    def with_refusal(self, purpose: RefusalPurpose, tick: Optional[int]) -> "KnownPlace":
        """This record holding ``tick`` as its one refusal for ``purpose`` (None: holding none for it); other purposes are kept."""
        kept = [r for r in self.refusals if r.purpose is not purpose]
        if tick is not None:
            kept.append(PlaceRefusal(purpose, tick))
        return replace(self, refusals=tuple(sorted(kept, key=lambda r: r.purpose.value)))

    def to_canonical_dict(self) -> Dict[str, Any]:
        """The record as plain data, in a fixed key order. ``refusals`` joins only once a refusal is remembered, so a body with none keeps the digest it had (the ``known_places`` / ``swept_cells`` precedent)."""
        data: Dict[str, Any] = {"place_id": self.place_id, "place_kind": self.place_kind, "position": list(self.position), "last_seen_tick": self.last_seen_tick,
                                "seen_state": self.seen_state.to_canonical_dict()}
        if self.refusals:
            data["refusals"] = [r.to_canonical_dict() for r in self.refusals]
        if self.told is not None:
            data["told"] = self.told.to_canonical_dict()
        return data


class DangerKind(str, Enum):
    """What sort of danger a report is of. A later kind of danger is a new value here, not a new record."""
    ATTACK = "attack"


class DangerSense(str, Enum):
    """How the holder learnt of it: it saw the attacker, or it only heard the cry."""
    SEEN = "seen"
    HEARD = "heard"


@dataclass(frozen=True, slots=True)
class DangerReport:
    """A danger a subject learnt of (step A of the town's answer): what kind, who it was done to, where, when first and last, and by which sense.
    ``source_id`` is None while the attacker is not known. Written only by ``DangerReportPhase``; read only through ``src.engine.danger_reports``."""
    kind: DangerKind
    affected_id: int
    place: Tuple[float, float]
    first_tick: int
    last_tick: int
    sense: DangerSense
    source_id: Optional[int] = None

    def to_canonical_dict(self) -> Dict[str, Any]:
        """The record as plain data, for the state hash and inspection."""
        return {"kind": self.kind.value, "affected_id": int(self.affected_id), "place": list(self.place), "first_tick": int(self.first_tick),
                "last_tick": int(self.last_tick), "sense": self.sense.value, "source_id": self.source_id}


class SearchIntentKind(str, Enum):
    """What sort of thing an area search is for. It picks the policy in ``src.engine.lead_search``; the search lifecycle never reads it."""
    MATERIAL = "material"


def area_search_key(intent_kind: SearchIntentKind, subject: str, region_id: str) -> str:
    """The key of one area search: what sort of thing, which one, and where."""
    return f"{intent_kind.value}:{subject}@{region_id}"


@dataclass(frozen=True, slots=True)
class AreaSearch:
    """One region a vague lead named, for one subject (M1 item 4 S3). For FIXED things only (a vein, a food source, a building kind),
    never a moving subject. ``sought_tick`` is the tick the region last became the destination (None while it is not);
    ``counted_ticks`` counts the ticks the subject was inside it and headed where the search says; ``started_tick`` is the first of those.
    ``expires_tick`` is None until the record closes; a closed record with ``gave_up_tick`` set ran out of time and was NOT searched."""
    intent_kind: SearchIntentKind
    subject: str
    region_id: str
    taken_tick: int
    started_tick: Optional[int] = None
    expires_tick: Optional[int] = None
    counted_ticks: int = 0
    sought_tick: Optional[int] = None
    gave_up_tick: Optional[int] = None

    def looking(self) -> bool:
        """True from the first counted tick until the record closes."""
        return self.started_tick is not None and self.expires_tick is None

    def closed(self, tick: int) -> bool:
        """True while the record keeps the lead from being taken up again: searched, or given up."""
        return self.expires_tick is not None and tick < self.expires_tick

    def searched(self, tick: int) -> bool:
        """True while the searched mark stands. A record that was given up is never searched."""
        return self.gave_up_tick is None and self.closed(tick)

    def to_canonical_dict(self) -> Dict[str, Any]:
        """The record as plain data, for the state hash and inspection."""
        return {"intent_kind": self.intent_kind.value, "subject": self.subject, "region_id": self.region_id, "taken_tick": int(self.taken_tick),
                "started_tick": self.started_tick, "expires_tick": self.expires_tick, "counted_ticks": int(self.counted_ticks), "sought_tick": self.sought_tick, "gave_up_tick": self.gave_up_tick}


@dataclass(frozen=True, slots=True)
class SpatialMemory:
    """Phase 13 Spatial Memory Container."""
    visited_regions: Mapping[str, RegionVisitMemory] = field(default_factory=dict)
    safe_routes: Mapping[str, RouteMemory] = field(default_factory=dict)
    dangerous_routes: Mapping[str, RouteMemory] = field(default_factory=dict)
    known_resource_sites: Mapping[str, ResourceSiteMemory] = field(default_factory=dict)
    failed_search_locations: Mapping[str, FailedSearchMemory] = field(default_factory=dict)
    home_base: Optional[str] = None
    # M1 item 4 (S1): the typed places this subject has perceived, keyed by place_id, bounded per place_kind (``known_places_per_kind``). Written only by the known-places phase
    # (``src.engine.known_places``); no decision reads it in S1. LAST field: an appended field (the checkpoint schema check accepts only an append, and only where a row names this class).
    known_places: Mapping[str, KnownPlace] = field(default_factory=dict)
    # M1 item 4 S2a (the SEARCH cell rule, owner #1045 7509610684): the world-anchored search cells this subject has swept, cell (cx, cy) -> the tick last swept. Written only by the known-places phase;
    # read by the SEARCH and look steps (a mark older than ``search_cell_forget_ticks`` counts as unswept). Bounded by ``search_cells_max``. Appended LAST (an append the checkpoint schema check accepts only with a row).
    swept_cells: Mapping[Tuple[int, int], int] = field(default_factory=dict)
    # M1 item 4 S3: the regions this subject was told of and is searching, or has searched and will not try again yet, keyed ``area_search_key``.
    # Written only by the known-places phase (``src.engine.lead_search``). Bounded by the subject's own leads; a mark is removed when it expires. Appended LAST.
    area_searches: Mapping[str, AreaSearch] = field(default_factory=dict)

    def to_canonical_dict(self) -> Dict[str, Any]:
        """The memory as plain data. ``known_places`` joins only once the subject remembers a place (sorted by place_id), so a body with none keeps the digest it had before the field existed (the
        ``_grief_fields`` / ``next_group_id`` precedent in ``CanonicalStateHasher``, ``docs/engine/deterministic_execution.md``): no proof-digest scheme bump. It depends on the CURRENT map alone,
        never on its history (a map that empties again drops the key)."""
        data: Dict[str, Any] = {"visited_regions_count": len(self.visited_regions), "home_base": self.home_base}
        if self.known_places:
            data["known_places"] = [self.known_places[k].to_canonical_dict() for k in sorted(self.known_places)]
        if self.swept_cells:   # same precedent: a body with no marks keeps its old digest
            data["swept_cells"] = [{"cell": [int(c[0]), int(c[1])], "tick": int(self.swept_cells[c])} for c in sorted(self.swept_cells)]
        if self.area_searches:   # same precedent
            data["area_searches"] = [self.area_searches[k].to_canonical_dict() for k in sorted(self.area_searches)]
        return data


# The place classes and the two plain readers of a subject's own known places (M1 item 4 S2a). They live here, with the record they read, so a systems module may import them
# (``src.systems`` may not import ``src.engine``); ``src.engine.known_places`` re-exports them. The one-reader guard allows ``.known_places`` access in this file and in the writer only.
CLASS_BUILDING = "building"
CLASS_NODE = "resource_node"
CLASS_CARCASS = "carcass"
PLACE_ID_PREFIX = {CLASS_BUILDING: "building:", CLASS_NODE: "node:", CLASS_CARCASS: "carcass:"}


@runtime_checkable
class HasCognition(Protocol):
    """What the known-place readers ask of a subject: a ``cognition`` model (an ``EntityState`` has one)."""

    @property
    def cognition(self) -> CognitionModel: ...


def known_place(subject: HasCognition, place_id: str) -> Optional[KnownPlace]:
    """The place the subject remembers under ``place_id`` (``building:<id>``, ``node:<id>``, ``carcass:<kind>``), or None. A plain lookup in its own memory: no usability filter, no distance. Read-only, no RNG."""
    place: Optional[KnownPlace] = subject.cognition.memory.spatial.known_places.get(place_id)
    return place


def known_places_of(subject: HasCognition, place_class: str, accept: Optional[Callable[[KnownPlace], bool]] = None) -> Tuple[KnownPlace, ...]:
    """Every place of ``place_class`` the subject remembers that ``accept`` takes (all when None), ordered by ``(len(place_id), place_id)``: shorter ids first, so ``node:9`` comes before ``node:10``, which a plain
    string sort would not give. No usability filter. Read-only, no RNG."""
    prefix = PLACE_ID_PREFIX[place_class]
    places = [p for p in subject.cognition.memory.spatial.known_places.values() if p.place_id.startswith(prefix) and (accept is None or accept(p))]
    return tuple(sorted(places, key=lambda p: (len(p.place_id), p.place_id)))


@dataclass(frozen=True, slots=True)
class HabitMemory:
    """Phase 16 Shell."""
    patterns: Mapping[str, float] = field(default_factory=dict)

    def to_canonical_dict(self) -> Dict[str, Any]:
        return {"patterns": dict(sorted(self.patterns.items()))}


@dataclass(frozen=True, slots=True)
class CombatMemory:
    """
    Durable per-observer opponent power memory (TCK-20260914-COMBAT-ENGAGEMENT-PERCEIVED-POWER,
    docs/mechanics/04_strategic_cognition.md Sec 13.6). Was an untyped, unwritten "Phase 4 Combat
    memory Shell" placeholder (confirmed via full-repo grep to have zero real usages anywhere) --
    the correct, previously-reserved home for `OpponentModel`, which is neither Memory-domain state
    (src/domains/memory/) nor a KnowledgeFact. Bounded and evicted by salience (lowest-salience
    entry evicted when full), never oldest-first -- see `src/domains/combat_engagement/
    memory_store.py`, the only sanctioned write path into this field.
    """
    opponent_stats: Mapping[str, OpponentModel] = field(default_factory=dict)

    def to_canonical_dict(self) -> Dict[str, Any]:
        return {"opponents_tracked": len(self.opponent_stats)}


@dataclass(frozen=True, slots=True)
class SocialMemory:
    """Cooperation history Shell."""
    coop_outcomes: Tuple[Any, ...] = ()

    def to_canonical_dict(self) -> Dict[str, Any]:
        return {"coop_records_count": len(self.SocialMemory.coop_outcomes) if hasattr(self, "SocialMemory") else 0}


@dataclass(frozen=True, slots=True)
class MemoryModel:
    """Aggregates causal, spatial, combat, habit, and social memory structures."""
    experience: ExperienceMemory = field(default_factory=ExperienceMemory)
    causal: CausalMemory = field(default_factory=CausalMemory)
    spatial: SpatialMemory = field(default_factory=SpatialMemory)
    habit: HabitMemory = field(default_factory=HabitMemory)
    combat: CombatMemory = field(default_factory=CombatMemory)
    social: SocialMemory = field(default_factory=SocialMemory)
    navigation: NavigationExperienceMemory = field(default_factory=NavigationExperienceMemory)  # the #996 rework (design section 2.2): the subject's own failed approaches, scoped to the purpose they were made for; written only by its strategic consume step
    dangers: Tuple[DangerReport, ...] = ()  # the dangers the subject learnt of, bounded by data; written only by DangerReportPhase; LAST

    def has_danger_report_from(self, tick: int) -> bool:
        """True when a held danger report was first learnt of at ``tick``."""
        return any(report.first_tick == tick for report in self.dangers)

    def attack_victims_by(self, source_id: int) -> Tuple[int, ...]:
        """The victims of the held reports that name ``source_id`` as the attacker."""
        return tuple(report.affected_id for report in self.dangers if report.source_id == source_id)

    def to_canonical_dict(self) -> Dict[str, Any]:
        res: Dict[str, Any] = {
            "experience": self.experience.to_canonical_dict(),
            "causal": self.causal.to_canonical_dict(),
            "spatial": self.spatial.to_canonical_dict(),
            "habit": self.habit.to_canonical_dict(),
            "combat": self.combat.to_canonical_dict(),
            "social": self.social.to_canonical_dict()
        }
        if self.navigation.records:
            res["navigation"] = self.navigation.to_canonical_dict()  # present only while the subject holds a navigation experience, so the form of one that never gave up is unchanged
        if self.dangers:
            res["dangers"] = [report.to_canonical_dict() for report in self.dangers]  # present only while the subject holds a report
        return res


# ─────────────────────────────────────────────────────────────────────────────
# 3. Motivation Model Sub-components
# ─────────────────────────────────────────────────────────────────────────────
# TCK-20260908-DEAD-DOCTRINE-VALUES-CHAIN-RETIREMENT (2026-09-08): IdentityDoctrine and
# ValuePreferenceProfile (formerly defined here) were deleted -- confirmed dead in production
# (see TCK-20260907-ROUTE-BIAS-SCORING-INFRASTRUCTURE), superseded by AdventureRouteScorer.score()'s
# personality_bias mechanism. See docs/guidelines/intentional_divergences.md §2.53.

@dataclass(frozen=True, slots=True)
class RoleFitPreference:
    """Role/item class preferences."""
    weapon_tags: Mapping[str, float] = field(default_factory=dict)
    armor_tags: Mapping[str, float] = field(default_factory=dict)
    skill_tags: Mapping[str, float] = field(default_factory=dict)
    party_role_tags: Mapping[str, float] = field(default_factory=dict)
    quest_tags: Mapping[str, float] = field(default_factory=dict)

    def to_canonical_dict(self) -> Dict[str, Any]:
        return {
            "weapon_tags": {k: round(v, 4) for k, v in sorted(self.weapon_tags.items())},
            "armor_tags": {k: round(v, 4) for k, v in sorted(self.armor_tags.items())}
        }


@dataclass(frozen=True, slots=True)
class AmbitionProfile:
    """Future strategic objectives goals."""
    strategic_value_targets: Tuple[str, ...] = ()

    def to_canonical_dict(self) -> Dict[str, Any]:
        return {"strategic_value_targets": list(self.strategic_value_targets)}


@dataclass(frozen=True, slots=True)
class MoralPreferenceProfile:
    """Moral behaviors scales."""
    altruism: float = 0.5

    def to_canonical_dict(self) -> Dict[str, Any]:
        return {"altruism": round(self.altruism, 4)}


@dataclass(frozen=True, slots=True)
class NamedIntentionBundle:
    """A dying wish seeded onto an heir at the moment of a benefactor's death
    (idea 58, A Dying Wish -- TCK-20260904-LINEAGE-DEATH-DISPATCH). Deliberately
    NOT named "Intention" -- that name already belongs to CommittedIntention
    (src/core/strategic.py), a distinct self-generated multi-step-planning model.
    Honorable, ignorable, or rejectable: nothing in this codebase reads `status`
    to force an action, so seeding this bundle never auto-executes anything."""
    text: Optional[str] = None
    source_entity_id: Optional[int] = None
    created_tick: Optional[int] = None
    status: str = "PENDING"  # PENDING | HONORED | REJECTED

    def to_canonical_dict(self) -> Dict[str, Any]:
        return {
            "text": self.text,
            "source_entity_id": self.source_entity_id,
            "created_tick": self.created_tick,
            "status": self.status,
        }

    @classmethod
    def empty(cls) -> "NamedIntentionBundle":
        return cls()


@dataclass(frozen=True, slots=True)
class MotivationModel:
    """Identity values and traits that bias action selections.

    TCK-20260908-DEAD-DOCTRINE-VALUES-CHAIN-RETIREMENT (2026-09-08): `doctrine`/`values` fields
    (formerly IdentityDoctrine/ValuePreferenceProfile) removed -- confirmed dead, never read
    outside the now-deleted MotivationBiasService's own bias-multiplier method. See
    docs/guidelines/intentional_divergences.md §2.53.
    """
    role_fit: RoleFitPreference = field(default_factory=RoleFitPreference)
    ambition: AmbitionProfile = field(default_factory=AmbitionProfile)
    moral: MoralPreferenceProfile = field(default_factory=MoralPreferenceProfile)
    named_intention: NamedIntentionBundle = field(default_factory=NamedIntentionBundle)

    def to_canonical_dict(self) -> Dict[str, Any]:
        return {
            "role_fit": self.role_fit.to_canonical_dict(),
            "ambition": self.ambition.to_canonical_dict(),
            "moral": self.moral.to_canonical_dict(),
            "named_intention": self.named_intention.to_canonical_dict()
        }


# ─────────────────────────────────────────────────────────────────────────────
# 4. Commitment Model Sub-components
# ─────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True, slots=True)
class CommitmentEntry:
    """Quest or Contract obligation descriptor."""
    id: str
    kind: str
    target_id: Optional[str] = None
    strength: float = 1.0
    deadline_tick: Optional[int] = None
    created_tick: int = 0


@dataclass(frozen=True, slots=True)
class AbandonedCommitmentEntry:
    """Trace of broken obligations."""
    id: str
    tick_abandoned: int
    penalty: float = 0.0


@dataclass(frozen=True, slots=True)
class CommitmentModel:
    """Accepted active obligations and promises."""
    active_commitments: Mapping[str, CommitmentEntry] = field(default_factory=dict)
    quest_obligations: Mapping[str, CommitmentEntry] = field(default_factory=dict)
    contract_obligations: Mapping[str, CommitmentEntry] = field(default_factory=dict)
    party_obligations: Mapping[str, CommitmentEntry] = field(default_factory=dict)
    abandoned_commitments: Tuple[AbandonedCommitmentEntry, ...] = ()

    def to_canonical_dict(self) -> Dict[str, Any]:
        return {
            "active_commitments_count": len(self.active_commitments),
            "abandoned_commitments_count": len(self.abandoned_commitments)
        }


# ─────────────────────────────────────────────────────────────────────────────
# 5. Relationship Model Sub-components
# ─────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True, slots=True)
class TrustEntry:
    """Private trust rating towards another entity."""
    entity_id: int
    value: float = 0.5
    bond_strength: float = 0.0


@dataclass(frozen=True, slots=True)
class PublicReputationProfile:
    """Public visible labels."""
    labels: Mapping[str, float] = field(default_factory=dict)

    def to_canonical_dict(self) -> Dict[str, Any]:
        return {"labels": {k: round(v, 4) for k, v in sorted(self.labels.items())}}


@dataclass(frozen=True, slots=True)
class PartnerMemory:
    """History of dynamic party partnerships."""
    entity_id: int
    shared_quest_count: int = 0


@dataclass(frozen=True, slots=True)
class RelationshipModel:
    """Private social bonds, trust, public reputation, and betrayal logs."""
    private_trust: Mapping[int, TrustEntry] = field(default_factory=dict)
    public_reputation: PublicReputationProfile = field(default_factory=PublicReputationProfile)
    known_partners: Mapping[int, PartnerMemory] = field(default_factory=dict)
    betrayal_records: Tuple[Any, ...] = ()

    def to_canonical_dict(self) -> Dict[str, Any]:
        return {
            "private_trust_count": len(self.private_trust),
            "public_reputation": self.public_reputation.to_canonical_dict(),
            "betrayal_records_count": len(self.betrayal_records)
        }


# ─────────────────────────────────────────────────────────────────────────────
# 6. Role Model Sub-components (TCK-20260831-ROLE-MODEL-IMITATION)
# ─────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True, slots=True)
class RoleModelBundle:
    """Who this entity watches/admires as a role model, and how faithfully it can imitate them."""
    admired_entity_id: Optional[int] = None
    admired_since_tick: Optional[int] = None
    last_reconsidered_tick: Optional[int] = None
    imitation_fidelity: float = 0.5  # matches RoleModelImitationService.DEFAULT_FIDELITY

    def to_canonical_dict(self) -> Dict[str, Any]:
        return {
            "admired_entity_id": self.admired_entity_id,
            "admired_since_tick": self.admired_since_tick,
            "last_reconsidered_tick": self.last_reconsidered_tick,
            "imitation_fidelity": round(self.imitation_fidelity, 4),
        }

    @classmethod
    def empty(cls) -> "RoleModelBundle":
        return cls()


# ─────────────────────────────────────────────────────────────────────────────
# 7. Global CognitionModel Container
# ─────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True, slots=True)
class CognitionModel:
    """The central unified nested hierarchy for all derived entity cognition."""
    subjective: SubjectiveModel = field(default_factory=SubjectiveModel)
    memory: MemoryModel = field(default_factory=MemoryModel)
    motivation: MotivationModel = field(default_factory=MotivationModel)
    commitment: CommitmentModel = field(default_factory=CommitmentModel)
    relationships: RelationshipModel = field(default_factory=RelationshipModel)
    role_model: RoleModelBundle = field(default_factory=RoleModelBundle)

    def to_canonical_dict(self) -> Dict[str, Any]:
        return {
            "subjective": self.subjective.to_canonical_dict(),
            "memory": self.memory.to_canonical_dict(),
            "motivation": self.motivation.to_canonical_dict(),
            "commitment": self.commitment.to_canonical_dict(),
            "relationships": self.relationships.to_canonical_dict(),
            "role_model": self.role_model.to_canonical_dict()
        }

    @classmethod
    def empty(cls) -> "CognitionModel":
        return cls()

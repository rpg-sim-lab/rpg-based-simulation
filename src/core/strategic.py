# Compliance IDs: API-006, API-007, API-008, DATA-077, DATA-114, DATA-121, DATA-122, DATA-123, INFRA-006, INFRA-151, INFRA-152, SOC-003, SOC-006, SOC-017, SOC-023, SOC-025, SOC-029, SOC-030, SOC-037, STRAT-001, STRAT-002, STRAT-003, STRAT-004, STRAT-005, STRAT-006, STRAT-012, STRAT-013, STRAT-014, STRAT-018, STRAT-023, STRAT-024, STRAT-025, STRAT-026, STRAT-027, STRAT-030, STRAT-031, STRAT-033, STRAT-049, STRAT-050, STRAT-051, STRAT-052, STRAT-054, STRAT-056, STRAT-075, STRAT-094, STRAT-101, STRAT-106, STRAT-107, STRAT-109, STRAT-110, STRAT-111, STRAT-112, STRAT-113, STRAT-138, STRAT-141, STRAT-142, STRAT-143, STRAT-149, STRAT-150, STRAT-151, STRAT-152, STRAT-153, STRAT-154, STRAT-155, STRAT-156, STRAT-161, STRAT-163, STRAT-168, STRAT-176, STRAT-177, STRAT-178, STRAT-179, STRAT-180, STRAT-181, STRAT-182, STRAT-183, STRAT-184, STRAT-185, STRAT-186, STRAT-187, STRAT-188, STRAT-189, STRAT-190, STRAT-191, STRAT-192, STRAT-193, STRAT-194, STRAT-195, STRAT-197
# Compliance IDs: SOC-003, SOC-006, STRAT-001, STRAT-060, STRAT-061, STRAT-062, STRAT-063, STRAT-191, STRAT-192, STRAT-193, STRAT-194, STRAT-201, STRAT-202, STRAT-203, STRAT-214, SUB-022
# Compliance IDs: STRAT-060, STRAT-061, STRAT-062, STRAT-063, SUB-022
from __future__ import annotations
import dataclasses
from dataclasses import dataclass, field
from typing import Callable, Dict, Any, Iterable, Mapping, Optional, List, Literal, Protocol, Tuple, TYPE_CHECKING, TypeGuard
from src.core.service_refusals import SERVICE_BLOCKER_PREFIX  # K2 fix B: the id prefix of a blocker filed by the service refusal rule; removed by the same quiet spell as the congestion blocker
from enum import Enum
from src.core.calendar import TICKS_PER_DAY

if TYPE_CHECKING:
    from src.core.state import EntityState


class DirectivePriority(str, Enum):
    """Priority level for strategic directives."""
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    NORMAL = "NORMAL"
    LOW = "LOW"


class ProjectStatus(str, Enum):
    """Lifecycle status of a strategic project."""
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    COMPLETED = "COMPLETED"
    ABANDONED = "ABANDONED"


# The target id of a hunger project the SEEK_WORK opening step makes (decision 73, divergence 2.218): the town centre. The opening step (src/ai/goals/opening_steps.py) and the arrival end (src/engine/tactical_objective.py) read this one name.
SEEK_WORK_TARGET_ID = "town_center"
SEARCH_TARGET_ID = "search"  # the SEARCH opening step's objective target (S2a, designer Q5): a need project on it is pre-empted by any step that opens a known way


REST_HERE_TARGET_ID = "rest_here"  # the sleep and recover goals' target when no bed is a way: the body's own tile. The rest step reads a sleep's as "no walk"; either is re-pointed to a bed once one is open, and each to the other on the same project.
REST_SPOT_TARGET_ID = "rest_spot"  # the walk of those goals to the tile the body will rest on when its own is not allowed (`rest_tile`): `target_position` IS the destination, unlike rest_here
RESTING_TARGET_IDS = frozenset({REST_HERE_TARGET_ID, REST_SPOT_TARGET_ID})
LEAVE_SPOT_TARGET_ID = "leave_spot"  # the walk off land that harms the body (`rest_tile.harmless_tile_near`): `target_position` IS the destination, and no rest is meant by it
UNEXPLORED_TARGET_ID = "unexplored"  # the ground errand's objective target: no known place, its position is the current leg of the walk over unseen cells
OWN_LAND_TARGET_ID = "own_land"  # the own-land goal's objective target; its position is the current point of the rounds


class ProjectEnd(str, Enum):
    """Why a project was ended: a typed reason set once by `end_record` together with the terminal status, never cleared or rewritten (TCK-20261027-CAPACITY-GATE-FIRST-RECORD-OF-KIND-IS-DEAD-SO-LIVE-SIBLING-NEVER-RESUMED; widened by TCK-20261031-A-RETREAT-PROJECT-OUTLIVES-ITS-THREAT).

    Each value names the terminal status it pairs with:
      `SUPERSEDED_BY_TARGET` (ABANDONED): a candidate of the same kind at a different target replaced this live record (`supersede_record`).
      `THREAT_CLEARED` (COMPLETED): a COMBAT_RETREAT project whose threat is gone.
      `WAY_CLOSED` (ABANDONED): a fatigue or recover project whose subject reached the building and found no bed for it (F3, divergence 2.155), or a hunger project whose subject reached the SEEK_WORK target (the town centre) with nothing there to take (D73, divergence 2.218), or a guild_join project whose subject reached a hall that does not serve it (divergence 2.313), or a hunger project whose subject reached a building that cannot do what it came for now.
      `SUSPENSION_EXPIRED` (ABANDONED): a SUSPENDED project that stayed suspended for `SUSPENSION_TTL_TICKS` without resuming (N10, divergence 2.212); every project kind.
      `BLOCKER_TIMEOUT` (ABANDONED): a resolve_blocker project that ran for the 50-tick window without its blocker resolving (divergence 2.214).
      `BLOCKER_CLEARED` (COMPLETED): a resolve_blocker project whose blocker was removed after a quiet spell (divergence 2.214).
      `DESTINATION_GIVEN_UP` (ABANDONED): the subject gave up reaching this project's destination ACCESS_GIVEUP_LIMIT times (give-up-filed ACCESS blocker, F2, divergence 2.220); every project kind.
      `QUARRY_UNREACHABLE` (ABANDONED): a hunt or a chosen fight whose quarry stands where the body gave up trying to reach it, with no fight running (and, for a hunt, no other prey open).
      `QUARRY_NOT_PREY` (ABANDONED): a hunt whose quarry the hunter still perceives and no longer regards as prey (its company or strength), with no fight running and no other prey open.
      `DEATH` (ABANDONED): the subject died while the project was live (ACTIVE or SUSPENDED); the lifecycle death block ends every live record of the dead body in the same update (divergence 2.226). The record is kept.
      `GOAL_RETIRED` (ABANDONED): a live record of a kind in `RETIRED_PROJECT_KINDS`, loaded from an old save.
      `ARRIVED` (COMPLETED): an own-land walk reached its point, or an errand's act was done at its place. Only those two write it; other arrivals do not yet, so its absence does not mean "did not arrive". Not a failure and not a give-up.
      `PLACE_GONE` (ABANDONED): the place it was for is gone, no longer known, or no longer works (an errand's place left the body's known places; a shop is dead); for a walk over unseen cells, no cell is left or the body cannot see to search now.
      `REFUSED` (ABANDONED): the errand's act said no at its place, or a hunger project's subject was refused a service at the building it reached, or the body an asking project would pay does not accept.
      `TIME_SPENT` (ABANDONED): a walk over unseen cells used up its time without finding a place the body did not know, or an asking project used up its time without an answer.
      `ANSWERED` (COMPLETED): an asking project paid for and got its answer.
      `NOBODY_TO_ASK` (ABANDONED): the body of an asking project knows nobody who is alive, active and able to answer.
      `REJECTED_OUT` (ABANDONED): every intent the subject emitted was rejected for the backoff limit of consecutive ticks (STRAT-234); every project kind.
      `CROWDED_OUT` (ABANDONED): other bodies stood at the place a hunger or guild_join project walked to, and another known place was the shorter way (`wait_or_go.leaves_crowd`). Not a failure and not a give-up.
    A project ended for any other reason keeps `ended_by` None."""
    SUPERSEDED_BY_TARGET = "SUPERSEDED_BY_TARGET"
    THREAT_CLEARED = "THREAT_CLEARED"
    WAY_CLOSED = "WAY_CLOSED"
    SUSPENSION_EXPIRED = "SUSPENSION_EXPIRED"
    BLOCKER_TIMEOUT = "BLOCKER_TIMEOUT"
    BLOCKER_CLEARED = "BLOCKER_CLEARED"
    DESTINATION_GIVEN_UP = "DESTINATION_GIVEN_UP"
    QUARRY_UNREACHABLE = "QUARRY_UNREACHABLE"
    QUARRY_NOT_PREY = "QUARRY_NOT_PREY"
    DEATH = "DEATH"
    GOAL_RETIRED = "GOAL_RETIRED"
    ARRIVED = "ARRIVED"
    EXPIRED = "EXPIRED"  # ABANDONED: the record passed its own deadline
    PLACE_GONE = "PLACE_GONE"
    REFUSED = "REFUSED"
    REJECTED_OUT = "REJECTED_OUT"
    TIME_SPENT = "TIME_SPENT"
    CROWDED_OUT = "CROWDED_OUT"
    ANSWERED = "ANSWERED"
    NOBODY_TO_ASK = "NOBODY_TO_ASK"


class ErrandAct(str, Enum):
    """The one thing an errand does at its place. A new act is a new value here and its function in `strategy.errand.ERRAND_ACTS`."""
    LOOK = "look"
    EXPLORE = "explore"
    ASK = "ask"
    BUY = "buy"
    LESSON = "lesson"
    MEND = "mend"


#: An ``ask`` errand's ``target``: the body asked. Not ``target_entity_id``, which runs the combat and contract lifecycles.
BODY_TARGET_PREFIX = "body:"


def body_target(entity_id: int) -> str:
    """The errand target naming this body."""
    return f"{BODY_TARGET_PREFIX}{int(entity_id)}"


def body_target_id(target: str) -> int:
    """The body an errand target names."""
    return int(target.removeprefix(BODY_TARGET_PREFIX))


def lesson_transaction_id(student_id: int, tick: int) -> str:
    """The id of this student's one lesson of this day. An accepted transfer leaves it in ``processed_transaction_ids``, so it is the durable record of the day of the last lesson; any future pruning
    of that list must keep the current day's ids."""
    return f"lesson:{int(student_id)}:{int(tick) // TICKS_PER_DAY}"


class ObjectiveStatus(str, Enum):
    """Status of a project objective."""
    UNRESOLVED = "UNRESOLVED"
    ACTIVE = "ACTIVE"
    RESOLVED = "RESOLVED"
    FAILED = "FAILED"


class LeadCertainty(str, Enum):
    """How certain a lead is."""
    PRECISE = "PRECISE"      # Direct observation
    APPROXIMATE = "APPROXIMATE"  # Heard from trusted source
    VAGUE = "VAGUE"          # Rumor / indirect
    EXHAUSTED = "EXHAUSTED"  # Tested and failed


class LeadKind(str, Enum):
    """
    Formal classification of what a lead points to.

    All values are lowercase strings so existing code that compares
    lead.kind == "location" continues to work without modification
    (LeadKind inherits from str).

    Logic ID: E42E-001
    """
    LOCATION = "location"   # Geographical position or resource node
    OBJECT = "object"       # A specific item or artefact
    EVENT = "event"         # A world event (regional trauma, calamity)
    PERSON = "person"       # A specific entity (by entity_id in subject)
    CONCEPT = "concept"     # Domain knowledge (e.g. "alchemy_recipe")


class ContractStatus(str, Enum):
    """Lifecycle status of a social contract."""
    OFFERED = "OFFERED"
    ACCEPTED = "ACCEPTED"
    COUNTERED = "COUNTERED"
    ACTIVE = "ACTIVE"
    FULFILLED = "FULFILLED"
    COMPLETED = "FULFILLED" # Alias for project-like completion
    FAILED = "FAILED"
    BETRAYED = "BETRAYED"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"


class ContractKind(str, Enum):
    """Types of social contracts."""
    RECRUITMENT = "RECRUITMENT"
    LOAN = "LOAN"
    PROTECTION = "PROTECTION"
    MERCHANT = "MERCHANT"

    # Movement/social coordination:
    # One entity asks another to swap adjacent positions.
    POSITION_SWAP = "POSITION_SWAP"

    TEAM_UP = "TEAM_UP"
    PAID_INFORMATION = "PAID_INFORMATION"
    TEACH = "TEACH"
    MARRIAGE = "MARRIAGE"
    CLAN = "CLAN"


class DirectiveKind(str, Enum):
    """Types of strategic directives."""
    AVENGE = "avenge"
    EXPLORE = "explore"
    STABILIZE = "stabilize"
    ACQUIRE = "acquire"
    PROTECT = "protect"
    COMBAT = "combat"


class BlockerKind(str, Enum):
    """Types of strategic blockers."""
    MATERIAL = "material"
    CAPABILITY = "capability"
    ACCESS = "access"
    SOCIAL = "social"
    GROUP = "group"


class ObjectiveKind(str, Enum):
    """Types of project objectives."""
    REACH_LOCATION = "reach_location"
    ACQUIRE_ITEM = "acquire_item"
    DEFEAT_ENEMY = "defeat_enemy"
    INVESTIGATE = "investigate"
    REACH_SERVICE = "reach_service"
    ASK_INFORMATION = "ask_information"
    BUY_ITEM = "buy_item"
    REQUEST_CRAFT = "request_craft"
    REACH_RESOURCE = "reach_resource"
    HARVEST_RESOURCE = "harvest_resource"
    ACCEPT_QUEST = "accept_quest"
    REST = "rest"
    RETURN_TOWN = "return_town"
    CHANGE_OCCUPATION = "change_occupation"  # TCK-20260824-OCCUPATION-CHANGE-TRIGGER: none of the
    # 13 pre-existing values represent a role/occupation transition (verified against the full
    # list above this session).


class GoalKind(str, Enum):
    """Types of strategic goals/scorers."""
    HARVESTING = "harvesting"
    FATIGUE = "fatigue"
    HUNGER = "hunger"
    SOCIAL = "social"
    TOWN_RETURN = "town_return"
    COMBAT_ENGAGE = "combat_engage"
    COMBAT_RETREAT = "combat_retreat"
    OWN_LAND = "own_land"  # a territorial body's rounds of its own land
    AGREED_TASK = "agreed_task"  # the walk to the place of a task the body agreed to help with
    CURIOSITY = "curiosity"  # an errand to a known place out of curiosity
    QUEST = "quest_pursuit"  # pursuing a held quest; never equal to ProjectKind.QUEST
    GEAR = "better_gear"  # an errand that gets a better piece of gear; the ways are data (gear settings)
    STRENGTH = "strength"  # an errand that makes the body stronger; the ways are data (strength settings)
    LEAVE_LAND = "leave_land"  # the walk off land that takes health from the body; it stands in the last place of the competition
    RECOVER = "recover"
    RESOLVE_BLOCKER = "resolve_blocker"
    GUILD = "guild"
    GUILD_JOIN = "guild_join"  # item 8 JOIN: walking to the guild hall the occupation declares, to join it. No ProjectKind shares the value; it sorts right after "guild" in the tie-break.
    ADVENTURE_ROUTE = "z_adventure_route"  # deliberately sorts after all 10 existing GoalKind
    # values (Risk #5): starts with 'z', so it never wins an exact-utility tie against any other
    # GoalKind under intelligence.py:1369's `sort(key=lambda x: (-x.utility, x.kind))` — see
    # plan.md "Unresolved Questions Now Resolved" for the full worked rationale.
    SOCIAL_CONTRACT = "social_contract"  # deliberately NOT "z_"-prefixed (Design Decision #5):
    # sorts before "z_adventure_route" so an accepted social obligation wins an exact-utility tie
    # against routine adventuring; does not collide with any ProjectKind value or existing
    # GoalKind value (verified against strategic.py:121-152 directly).
    OCCUPATION_CHANGE = "occupation_change"  # TCK-20260824-OCCUPATION-CHANGE-TRIGGER: does not
    # collide with any existing GoalKind/ProjectKind/ObjectiveKind value (verified against
    # strategic.py:104-167 in full this session). Under intelligence.py:1495's
    # `sort(key=lambda x: (-x.utility, x.kind))` tie-break, "occupation_change" sorts
    # alphabetically after "combat_engage"/"combat_retreat"/"fatigue"/"guild"/"harvesting"/
    # "hunger" (loses ties to those six -- consistent with this codebase's existing pairwise, not
    # strict-tier, tie-break scheme: "harvesting" already precedes "hunger" today) and before
    # "recover"/"resolve_blocker"/"social"/"social_contract"/"town_return"/
    # "z_adventure_route" (wins ties against those six).


class ProjectKind(str, Enum):
    """Types of strategic projects."""
    CRAFTING = "crafting"
    QUEST = "quest"
    EXPLORATION = "exploration"
    COMBAT = "combat"
    SOCIAL = "social"
    RECOVERY = "recovery"
    PREPARATION = "preparation"
    TRAINING = "training"
    HARVESTING = "harvesting"
    INFORMATION = "information"
    INFORMATION_SEEKING = "information_seeking"
    TRAVEL = "travel"
    STABILIZE = "stabilize"  # load-only (RETIRED_PROJECT_KINDS): a checkpoint pickles the member by value, so removing it breaks the load
    CAREER_CHANGE = "career_change"  # TCK-20260824-OCCUPATION-CHANGE-TRIGGER: none of the 12
    # pre-existing values fit a discrete role/occupation transition (verified against the full
    # list above this session); does not collide with any existing GoalKind/ObjectiveKind value.


#: Project kinds no goal makes any more. A record of one exists only in an old save; the expiry pass ends it (`ProjectEnd.GOAL_RETIRED`).
RETIRED_PROJECT_KINDS = frozenset({ProjectKind.STABILIZE})


class ConcernKind(str, Enum):
    """Types of strategic concerns."""
    DANGER = "danger"
    HUNGER = "hunger"
    FATIGUE = "fatigue"
    SOCIAL_THREAT = "social_threat"
    OPPORTUNITY = "opportunity"


class TurningPointKind(str, Enum):
    """Types of significant life events."""
    BETRAYAL = "betrayal"
    NEAR_DEATH = "near_death"
    FIRST_KILL = "first_kill"
    GREAT_VICTORY = "great_victory"
    LOSS = "loss"


class RiskLevel(str, Enum):
    """Subjective risk assessment."""
    LOW = "LOW"
    NORMAL = "NORMAL"
    HIGH = "HIGH"
    EXTREME = "EXTREME"


@dataclass(frozen=True, slots=True)
class ContractTask:
    """What a helper was asked for: the asker's objective kind and its target ("" if none). Compared only through ``task_key``
    (``src.core.ask_memory``). A generic goal can give a node and a building the same bare id, so one ask may be missed while
    that agreement lives."""
    kind: str
    target: str
    place: Optional[tuple[float, float]] = None  # where the asker was told to be going; appended last, omitted from the canonical dict while None


@dataclass(frozen=True, slots=True)
class AgreedTask:
    """A helper's own entry for an agreement it accepted (``src.core.agreed_task``). Not a second agreement: it has no status,
    settles nothing and may be out of date."""
    agreement_id: str
    asker_id: int
    task: ContractTask
    accepted_tick: int
    until_tick: int


@dataclass(frozen=True, slots=True)
class ContractState:
    """
    A formal obligation between two or more parties.
    VERIFIED v2: ContractState
    """
    id: str
    kind: ContractKind
    source_id: int
    target_id: int
    terms: Dict[str, Any] = field(default_factory=dict)
    expiry_tick: int = -1
    status: ContractStatus = ContractStatus.OFFERED
    created_tick: int = 0
    negotiation_count: int = 0
    task: Optional[ContractTask] = None  # appended last; omitted from the canonical dict while None


def contract_is_due(contract: ContractState, tick: int) -> bool:
    """A contract with an expiry (`expiry_tick != -1`) is due on its expiry tick and after. `-1` means no expiry: never due."""
    return contract.expiry_tick != -1 and tick >= contract.expiry_tick


def contract_is_live(contract: ContractState, tick: int) -> bool:
    """The one test of whether a contract still holds: ACTIVE and not due. Shared by the contracts phase (expiry), group formation and the
    group binding check, so they cannot disagree about the expiry tick."""
    return contract.status == ContractStatus.ACTIVE and not contract_is_due(contract, tick)



class MarriageStatus(str, Enum):
    """Lifecycle status of a durable MarriageState record."""
    PROPOSED = "PROPOSED"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"


@dataclass(frozen=True, slots=True)
class MarriageState:
    """
    A durable propose/accept marriage record (idea 33). Written on ACCEPTED via a
    typed StrategicUpdate/EntityUpdate on both parties -- see
    docs/mechanics/04_strategic_cognition.md Sec 8. Bigamy prevention, household/family
    state, and aging/duration thresholds are deliberately out of scope (TCK-20260902-
    MARRIAGE-PROPOSAL-CONTRACT).
    """
    id: str
    proposer_entity_id: int
    target_entity_id: int
    status: MarriageStatus


@dataclass(frozen=True, slots=True)
class BlockerState:
    """Explicit reason for strategic stalling."""
    id: str
    kind: BlockerKind
    subject: str  # e.g. 'iron_ore', 'gold', 'ally'
    severity: float = 0.5
    resolved: bool = False
    target_quantity: int = 1
    # Mirrors LeadState.suppression_until_tick's existing pattern (below): set when a
    # resolve_blocker project timed out without resolving this blocker
    # (TCK-20260817-STANDARD-HUNGER-STARVED-BY-RESOLVE-BLOCKER-FLAT-UTILITY), so
    # ResolveBlockerScorer stops re-bidding a flat, un-decaying utility for the same
    # unresolved blocker every tick and other needs (e.g. biological pressure) get a real
    # chance to win the next scoring pass instead of an immediate re-abandon loop.
    suppression_until_tick: int = 0
    # Lifecycle (divergence 2.214), appended LAST; both omitted from the canonical dict while at their default (a state that holds blockers but never timed one out keeps its hash).
    # `failure_count`: resolve_blocker timeouts on this blocker; the suppression after a timeout is `blocker_timeout_suppression(failure_count)`. Kept by a re-inference.
    failure_count: int = 0
    # The tick this blocker was last inferred (observed); None until then. The quiet spell (`BLOCKER_QUIET_SPELL_TICKS`) counts from it. Refreshed by a re-inference.
    last_seen_tick: Optional[int] = None
    # The tick the latest resolve_blocker project naming this blocker ended (any typed end), written by the SAME update that ends it (`ended_blocker_stamps`), so the quiet spell still holds
    # when the capacity trim drops the ended record in its end tick. None until a project naming it ends. Appended LAST; omitted from the canonical dict while None.
    last_project_end_tick: Optional[int] = None

    def canonical_dict(self) -> Dict[str, Any]:
        """The canonical-dict entry of this blocker: every field, `failure_count`, `last_seen_tick` and `last_project_end_tick` omitted while at their default."""
        out = dataclasses.asdict(self)
        if self.failure_count == 0:
            del out["failure_count"]
        if self.last_seen_tick is None:
            del out["last_seen_tick"]
        if self.last_project_end_tick is None:
            del out["last_project_end_tick"]
        return out


class BlockerRemoval(str, Enum):
    """Why a blocker was removed from a subject's record; carried on the removal's observability event (`BLOCKER_REMOVED`), never stored in state."""
    QUIET_SPELL = "QUIET_SPELL"


#: Divergence 2.214 (BALANCE values, not law). A resolve_blocker timeout suppresses its blocker for 100 x 2^(failures - 1) ticks, capped at 800; a congestion blocker is removed once its
#: suppression is over and it has not been re-inferred for 200 ticks.
BLOCKER_BACKOFF_BASE_TICKS = 100
BLOCKER_BACKOFF_CAP_TICKS = 800
BLOCKER_QUIET_SPELL_TICKS = 200
CONGESTION_BLOCKER_ID = "blocker_congestion"


def blocker_timeout_suppression(failure_count: int) -> int:
    """Ticks a blocker stays suppressed after its ``failure_count``-th resolve_blocker timeout: 100, 200, 400, 800, 800, ..."""
    return min(BLOCKER_BACKOFF_BASE_TICKS << max(failure_count - 1, 0), BLOCKER_BACKOFF_CAP_TICKS)


def merge_inferred_blocker(stored: Optional[BlockerState], inferred: BlockerState, tick: int) -> BlockerState:
    """The blocker to write for a fresh inference at ``tick``: a new one is stamped ``last_seen_tick``; a stored one keeps its lifecycle (suppression, failure count) and refreshes only what is observed
    (last-seen tick, severity, resolved). Replacing it wholesale erased the suppression every pass (divergence 2.214)."""
    if stored is None:
        return dataclasses.replace(inferred, last_seen_tick=tick)
    return dataclasses.replace(stored, severity=inferred.severity, resolved=inferred.resolved, last_seen_tick=tick)


def quiet_blockers(blockers: Mapping[str, BlockerState], projects: Mapping[str, "ProjectState"], tick: int) -> List[str]:
    """The ids of the congestion and the service-refusal blockers to remove at ``tick``: `BLOCKER_QUIET_SPELL_TICKS` of observable quiet, i.e. tick >= max(last_seen_tick, suppression_until_tick, last_project_end_tick) + the spell,
    and never while a live (ACTIVE or SUSPENDED) resolve_blocker project names it. A congestion blocker with no last-seen tick (a checkpoint from before the field) is not removed here; the caller stamps
    it on first sight."""
    live = {p.objectives[0].target for p in projects.values()
            if p.kind == "resolve_blocker" and p.status in (ProjectStatus.ACTIVE, ProjectStatus.SUSPENDED) and p.objectives}
    return [b.id for b in blockers.values()
            if (b.id == CONGESTION_BLOCKER_ID or b.id.startswith(SERVICE_BLOCKER_PREFIX)) and b.id not in live and b.last_seen_tick is not None
            and tick >= max(b.last_seen_tick, b.suppression_until_tick, b.last_project_end_tick or 0) + BLOCKER_QUIET_SPELL_TICKS]


def ended_blocker_stamps(blockers: Mapping[str, BlockerState], ended: Iterable["ProjectState"]) -> List[BlockerState]:
    """The stored blockers re-written with ``last_project_end_tick`` for the resolve_blocker projects in ``ended`` (records just ended through `end_record`): the latest end of a project naming each blocker.
    The update that ends the project carries these, so the bound survives the project record being trimmed. A blocker no longer stored, or an end that is not newer, yields nothing."""
    latest: Dict[str, int] = {}
    for p in ended:
        target = p.objectives[0].target if p.objectives else None
        if p.kind == "resolve_blocker" and target is not None and target in blockers and p.ended_tick is not None:
            latest[target] = max(latest.get(target, 0), p.ended_tick)
    return [dataclasses.replace(blockers[i], last_project_end_tick=t) for i, t in sorted(latest.items()) if (blockers[i].last_project_end_tick or -1) < t]


@dataclass(frozen=True, slots=True)
class LeadState:
    """Uncertain clue or pointer to a strategic opportunity."""
    id: str
    kind: LeadKind  # VERIFIED v2: LeadKind enum (E42E-001)
    subject: str
    detail: str = ""
    discovered_tick: int = 0
    certainty: LeadCertainty = LeadCertainty.VAGUE # VERIFIED v2: LeadState.certainty
    source_entity_id: Optional[int] = None
    tested: bool = False
    test_outcome: Optional[str] = None  # 'SUCCESS', 'FAILURE', None
    failure_count: int = 0
    suppression_until_tick: int = 0
    # M1 item 4 S3 (KNOW-05): a VAGUE or APPROXIMATE lead carries no coordinate; the area it names is a region id.
    area_region_id: Optional[str] = None

    def canonical_dict(self) -> Dict[str, Any]:
        """The hashed form: ``area_region_id`` is omitted while None, so a lead without it hashes as before."""
        out = dataclasses.asdict(self)
        if out["area_region_id"] is None:
            del out["area_region_id"]
        return out


@dataclass(frozen=True, slots=True)
class DirectiveState:
    """Enduring strategic intention (e.g. 'AVENGE', 'EXPLORE', 'STABILIZE')."""
    id: str
    kind: DirectiveKind
    target: Optional[str] = None  # Target entity/region/item
    priority: DirectivePriority = DirectivePriority.NORMAL
    salience: float = 0.0  # Accumulated weight from repeated events
    created_tick: int = 0


@dataclass(frozen=True, slots=True)
class ErrandBrief:
    """What a walk over unseen cells, or an ask, was set out to learn, fixed when its objective is made and never rewritten."""
    classes: Tuple[str, ...]        # the known-place classes it looks for
    known_before: Tuple[str, ...]   # sorted ids of the places of those classes known when it set out
    until_tick: int                 # spent from this tick on (suspended ticks count)


@dataclass(frozen=True, slots=True)
class ObjectiveState:
    """Concrete goal within a project."""
    id: str
    kind: ObjectiveKind
    target: Optional[str] = None
    target_position: Optional[tuple[float, float]] = None
    status: ObjectiveStatus = ObjectiveStatus.UNRESOLVED
    blocker_ids: List[str] = field(default_factory=list)
    # Typed entity target (TCK-20261002-COMBAT-OBJECTIVE-TARGETS-ENTITY-VIA-FIXED-POINT-AND-NEVER-
    # TERMINATES). `target` overloads "resource node id | building id | town_center | entity id" into
    # one string; when the objective's subject is a *moving entity* this names it unambiguously, so
    # position is read live from state.entities and the objective can end when the entity dies, is gone
    # or leaves perception. None for every place-targeted objective, and then omitted from the
    # canonical dict (EntityState.to_canonical_dict) so unrelated state hashes do not move.
    target_entity_id: Optional[int] = None
    # The act of an errand (`ErrandAct` value): an objective with one set is an errand to the place (or, for an ask, the body) `target` names. None for every other objective, and then omitted from the
    # canonical dict.
    errand_act: Optional[str] = None
    # The brief of a ground errand or an ask. None for every other objective, and then omitted from the canonical dict. Appended LAST.
    errand_search: Optional[ErrandBrief] = None


def is_rest_here(objective: Optional[ObjectiveState]) -> TypeGuard[ObjectiveState]:
    """True for a sleep or recover step resting where the body stands (`REST_HERE_TARGET_ID`). Its `target_position` records where the body was, never a destination: resting in place never walks."""
    return objective is not None and objective.target == REST_HERE_TARGET_ID


def is_resting_step(objective: Optional[ObjectiveState]) -> TypeGuard[ObjectiveState]:
    """True for a sleep or recover step with no bed: resting where the body stands, or walking to the tile it will rest on (`RESTING_TARGET_IDS`)."""
    return objective is not None and objective.target in RESTING_TARGET_IDS


def gives_direction(objective: ObjectiveState) -> bool:
    """True when ``objective`` can still send its owner somewhere: a RESOLVED or FAILED objective gives no direction. UNRESOLVED still gives it (an adventure route's objective is written UNRESOLVED and walked)."""
    return objective.status not in (ObjectiveStatus.RESOLVED, ObjectiveStatus.FAILED)


@dataclass(frozen=True, slots=True)
class ProjectState:
    """A bounded strategic effort with objectives. ``kind`` is the class it was opened as: a route or contract ``ProjectKind``, or the ``GoalKind`` of the goal that pursues it (``same_kind``)."""
    id: str
    kind: ProjectKind | GoalKind | Literal["detour"]  # a detour is opened as neither: its scale and printed name depend on that
    status: ProjectStatus = ProjectStatus.ACTIVE
    score: float = 0.0  # Current evaluation score
    lock_until_tick: int = 0  # Prevents switching before this tick
    objectives: List[ObjectiveState] = field(default_factory=list)
    active_objective_id: Optional[str] = None
    created_tick: int = 0
    failure_count: int = 0
    # Typed end reason, set once with the terminal status by `end_record` and omitted from the canonical dict while None (an unrelated state hash does not move).
    ended_by: Optional[ProjectEnd] = None
    # COMBAT_RETREAT only: the tick `present_threat_to` last turned false for the CURRENT, ACTIVE project and has stayed false since (the start of its clear window); None while a
    # threat is present, before the first check, and on every other kind. Written only by `note_threat_state`; omitted from the canonical dict while None.
    cleared_since: Optional[int] = None
    # The tick this project became SUSPENDED (N10, divergence 2.212): the clock of `SUSPENSION_TTL_TICKS`. Set by every SUSPENDED writer, cleared by `resume_project`; None while the
    # project is not SUSPENDED (and on an old checkpoint's SUSPENDED record, which `expire_suspended` stamps on first sight). Appended LAST; omitted from the canonical dict while None.
    suspended_since: Optional[int] = None
    # The tick this project ended (divergence 2.214): set by `end_record` from the tick its caller passes; None while the project has not ended (and on a record that ended before the field). The blocker
    # quiet spell counts from the latest end of a resolve_blocker naming the blocker. Appended LAST; omitted from the canonical dict while None.
    ended_tick: Optional[int] = None

    def canonical_extra(self) -> Dict[str, Any]:
        """The canonical-dict entries of this project that are omitted while empty: `ended_by`, `cleared_since`, `suspended_since` and `ended_tick` (a project that never had a typed end, a clear window, a suspension or an end tick keeps the unrelated state hash where it was)."""
        extra: Dict[str, Any] = {"ended_by": self.ended_by.value} if self.ended_by is not None else {}
        if self.cleared_since is not None:
            extra["cleared_since"] = self.cleared_since
        if self.suspended_since is not None:
            extra["suspended_since"] = self.suspended_since
        if self.ended_tick is not None:
            extra["ended_tick"] = self.ended_tick
        return extra

    @property
    def runs_own_clock(self) -> bool:
        """True while a deadline of the record's own will end it, so the suspension clock leaves it alone."""
        return False

    @property
    def named_only(self) -> bool:
        """True for a record with an aim of its own: only a goal that names it takes it up or ends it."""
        return False

    def canonical_objectives(self) -> List[Dict[str, Any]]:
        """The objectives for the canonical dict: every field, `target_entity_id`, `errand_act` and `errand_search` omitted while None."""
        return [{f: val for f, val in dataclasses.asdict(o).items() if not (f in ("target_entity_id", "errand_act", "errand_search") and val is None)} for o in self.objectives]


# TCK-20261007-STRATEGIC-CAPACITY-GATE-COUNTS-TERMINAL-PROJECTS-SO-NO-NEW-PROJECT-KIND-CAN-START: ONE rule for which projects
# occupy `CognitionProfile.max_active_projects`. A COMPLETED or ABANDONED project is a record, not an effort in progress, so it
# never counts against the limit (it used to, and nothing removed it, so an entity that had ever held that many projects could
# never start a new kind). Every capacity check and trim reads this and nothing else.
LIVE_PROJECT_STATUSES = frozenset({ProjectStatus.ACTIVE, ProjectStatus.SUSPENDED})


def is_live_project(project: ProjectState) -> bool:
    """True for a project that still occupies strategic bandwidth: ACTIVE, or SUSPENDED (it can be resumed)."""
    return project.status in LIVE_PROJECT_STATUSES


def live_projects(projects: Mapping[str, ProjectState]) -> Dict[str, ProjectState]:
    """The projects that count against `max_active_projects`."""
    return {pid: p for pid, p in projects.items() if is_live_project(p)}


def same_kind(project: ProjectState, kind: Any) -> bool:
    """True when the project's kind is the goal's kind: the same enum class (a ProjectKind or not) AND the same value. GoalKind and ProjectKind are both str enums that share
    HARVESTING and SOCIAL and compare equal on them; that equality is an accident, and a GoalKind goal must never continue, resume or end an adventure-route or contract
    project. The class split is the one ``_score_scale_max`` already reads (a ProjectKind is on the 2.9 scale, anything else on the utility scale)."""
    return isinstance(project.kind, ProjectKind) == isinstance(kind, ProjectKind) and project.kind == kind


def same_kind_record(projects: Mapping[str, ProjectState], kind: Any, current_project_id: Optional[str] = None) -> Optional[ProjectState]:
    """The live record a goal of ``kind`` continues, resumes or supersedes; dict order plays no part (TCK-20261027-CAPACITY-GATE-FIRST-RECORD-OF-KIND-IS-DEAD-SO-LIVE-SIBLING-NEVER-RESUMED).

    Kind identity is ``same_kind`` (same enum class and value).
    1. the current project when it is of the kind (and live);
    2. else the newest live record of the kind by ``created_tick`` (a tie goes to the larger id), an ACTIVE one before a SUSPENDED one;
    3. else None: a COMPLETED or ABANDONED record is a record, not an effort in progress (2.77), and takes no part.
    A ``named_only`` record is never found by kind, current or not."""
    current = projects.get(current_project_id) if current_project_id else None
    if current is not None and same_kind(current, kind) and is_live_project(current) and not current.named_only:
        return current
    live = [p for p in projects.values() if same_kind(p, kind) and is_live_project(p) and not p.named_only]
    if not live:
        return None
    return max(live, key=lambda p: (p.status == ProjectStatus.ACTIVE, p.created_tick, p.id))


def project_target_matches(project: ProjectState, target_id: Any, target_entity_id: Optional[int], errand_act: Optional[str] = None) -> bool:
    """True when the project's typed target equals the candidate's: ``target_entity_id`` when either side has one, else ``target_id``; both None is a match, so a kind with no
    typed target stays kind-only. The project's target is its active objective's (the first objective when none is active). A second act on the same place is another target."""
    objective = next((o for o in project.objectives if o.id == project.active_objective_id), None) or (project.objectives[0] if project.objectives else None)
    record_target, record_entity = (objective.target, objective.target_entity_id) if objective is not None else (None, None)
    if (None if objective is None else objective.errand_act) != errand_act:
        return False
    if record_entity is not None or target_entity_id is not None:
        return record_entity == target_entity_id
    return (None if record_target is None else str(record_target)) == (None if target_id is None else str(target_id))


def end_record(project: ProjectState, status: ProjectStatus, ended_by: ProjectEnd, tick: Optional[int] = None) -> ProjectState:
    """The one writer of ``ended_by``: ``project`` with the terminal ``status``, its typed end and the ``tick`` it ended at (every caller passes it). A record that already has an end is never rewritten (ValueError: a caller bug, not a state)."""
    if project.ended_by is not None:
        raise ValueError(f"project {project.id} already ended by {project.ended_by.value}")
    return dataclasses.replace(project, status=status, ended_by=ended_by, ended_tick=tick, suspended_since=None)  # a terminal record has no suspension clock (N10)


def typed_completion(project: ProjectState, tick: int) -> ProjectState:
    """``project`` (already COMPLETED by an objective resolving) with its typed end: a resolve_blocker project ends `BLOCKER_CLEARED` (divergence 2.214), so it never completes untyped; any other kind is returned as it is."""
    if project.kind != "resolve_blocker":
        return project
    return end_record(project, ProjectStatus.COMPLETED, ProjectEnd.BLOCKER_CLEARED, tick)


def note_threat_state(project: ProjectState, present: bool, tick: int) -> ProjectState:
    """The one writer of ``cleared_since``: the retreat ``project`` as it stands after observing at ``tick`` whether a present threat holds. A present threat clears the window (None); the first clear observation
    opens it at ``tick``; later clear observations keep it. Only an ACTIVE COMBAT_RETREAT project is touched (a SUSPENDED window never advances; `restart_clear_window` clears it on resume)."""
    if project.kind != GoalKind.COMBAT_RETREAT or project.status != ProjectStatus.ACTIVE or project.ended_by is not None:
        return project
    want = None if present else (project.cleared_since if project.cleared_since is not None else tick)
    return project if want == project.cleared_since else dataclasses.replace(project, cleared_since=want)


def restart_clear_window(project: ProjectState) -> ProjectState:
    """The project with its clear window dropped (a suspended retreat was not observed, so "continuously clear" cannot be claimed across the suspension); the project itself when it has none."""
    return project if project.cleared_since is None else dataclasses.replace(project, cleared_since=None)


#: N10 (divergence 2.212, BALANCE value): a SUSPENDED project older than this many ticks ends. Liveness only needs it to be finite.
SUSPENSION_TTL_TICKS = 200


def suspend_record(project: ProjectState, tick: int) -> ProjectState:
    """The one writer of a SUSPENDED status: ``project`` SUSPENDED, its suspension clock opened at ``tick``."""
    return dataclasses.replace(project, status=ProjectStatus.SUSPENDED, suspended_since=tick)


def _brief_spent(project: ProjectState, tick: int) -> bool:
    """True when the project's active objective is an errand whose brief has reached its ``until_tick``: the comparison its act's own rule ends it by."""
    brief = next((o.errand_search for o in project.objectives if o.id == project.active_objective_id), None)
    return brief is not None and tick >= brief.until_tick


def expire_suspended(projects: Mapping[str, ProjectState], tick: int) -> List[ProjectState]:
    """The records the expiry pass writes for ``projects`` at ``tick``: every live record of a retired kind ends ABANDONED / `GOAL_RETIRED`; and, for the SUSPENDED ones (N10), one whose errand's time is over ends ABANDONED / `TIME_SPENT`, so it never takes the running goal's place only to end; a SUSPENDED record with no clock (an old checkpoint) is stamped ``tick``; one suspended for at least
    `SUSPENSION_TTL_TICKS` ends ABANDONED / `SUSPENSION_EXPIRED` through `end_record`. Any other record, and a younger SUSPENDED one, yields nothing. Reads only; the caller writes."""
    out: List[ProjectState] = []
    for project in projects.values():
        if project.kind in RETIRED_PROJECT_KINDS and is_live_project(project) and project.ended_by is None:
            out.append(end_record(project, ProjectStatus.ABANDONED, ProjectEnd.GOAL_RETIRED, tick))
            continue
        if project.status != ProjectStatus.SUSPENDED or project.runs_own_clock:
            continue
        if _brief_spent(project, tick):
            out.append(end_record(project, ProjectStatus.ABANDONED, ProjectEnd.TIME_SPENT, tick))
        elif project.suspended_since is None:
            out.append(dataclasses.replace(project, suspended_since=tick))
        elif tick - project.suspended_since >= SUSPENSION_TTL_TICKS:
            out.append(end_record(project, ProjectStatus.ABANDONED, ProjectEnd.SUSPENSION_EXPIRED, tick))
    return out


def asked_subject(project: ProjectState) -> Optional[str]:
    """What an asking project asks about: the target of its ASK_INFORMATION objective; None when it has none."""
    return next((o.target for o in project.objectives if o.kind == ObjectiveKind.ASK_INFORMATION and o.target), None)


def expire_asking(projects: Mapping[str, ProjectState], somebody_to_ask: bool, tick: int) -> List[ProjectState]:
    """The asking projects the expiry pass ends at ``tick``: every live one ends ABANDONED / `NOBODY_TO_ASK` when the body knows nobody it could ask, else ABANDONED / `TIME_SPENT` once it is
    `SUSPENSION_TTL_TICKS` old (from ``created_tick``). Reads only; the caller writes."""
    out: List[ProjectState] = []
    for project in projects.values():
        if project.kind != ProjectKind.INFORMATION_SEEKING or not is_live_project(project) or project.ended_by is not None:
            continue
        if not somebody_to_ask:
            out.append(end_record(project, ProjectStatus.ABANDONED, ProjectEnd.NOBODY_TO_ASK, tick))
        elif tick - project.created_tick >= SUSPENSION_TTL_TICKS:
            out.append(end_record(project, ProjectStatus.ABANDONED, ProjectEnd.TIME_SPENT, tick))
    return out


def end_live_on_death(projects: Mapping[str, ProjectState], staged: Iterable[ProjectState], removed: Iterable[str], tick: int) -> List[ProjectState]:
    """The records to write when the subject dies at ``tick`` (divergence 2.226): every LIVE project (ACTIVE or SUSPENDED) ends ABANDONED / `DEATH` through `end_record`. The projects are the stored ones overlaid
    with the ones ``staged`` this tick (a staged record wins by id) minus the ids ``removed`` this tick, so a record this tick's strategic update already ended, or removes, is not ended again. A COMPLETED or ABANDONED record is a
    record and yields nothing. Records are kept, never deleted. Reads only; the caller writes."""
    effective = dict(projects)
    for project in staged:
        effective[project.id] = project
    for project_id in removed:
        effective.pop(project_id, None)
    return [end_record(p, ProjectStatus.ABANDONED, ProjectEnd.DEATH, tick) for p in effective.values() if is_live_project(p) and p.ended_by is None]


def supersede_record(project: ProjectState, tick: Optional[int] = None) -> ProjectState:
    """The live ``project`` ended by a same-kind candidate at a different target (status ABANDONED, ``ended_by`` SUPERSEDED_BY_TARGET)."""
    return end_record(project, ProjectStatus.ABANDONED, ProjectEnd.SUPERSEDED_BY_TARGET, tick)


#: The project kinds of the standing needs (the values of GoalKind.HUNGER and GoalKind.FATIGUE).
NEED_PROJECT_KINDS = frozenset({"hunger", "fatigue"})
#: The project kinds of which one live project stands outside the capacity trims: the needs, and the walk off land that takes health from the body.
KINDS_OUTSIDE_THE_TRIM = NEED_PROJECT_KINDS | {GoalKind.LEAVE_LAND.value}


def live_projects_in_the_trim(projects: Mapping[str, ProjectState], current_project_id: Optional[str] = None) -> Dict[str, ProjectState]:
    """The live projects the capacity trims count and may remove: every live project except ONE hunger and ONE sleep project (SURV-07) and ONE walk off
    harmful land (``KINDS_OUTSIDE_THE_TRIM``).

    The exempt project of such a kind is the current project when it is of that kind, otherwise the newest live one by `created_tick` (ties: the
    greater id). It is keyed on the KIND and not on the need's level, so it does not re-enter the count when the need falls below its onset mid-meal
    and a suspended project is never evicted for it. Every other live need project counts and is trimmed like any project, so an entity switching
    between hunger and sleep holds at most the cap plus two, and one more while it walks off harmful land. Admission is `ai.goals.escalation.escalated_need_wins`."""
    live = live_projects(projects)
    exempt: set = set()
    for kind in KINDS_OUTSIDE_THE_TRIM:
        of_kind = [p for p in live.values() if getattr(p.kind, "value", p.kind) == kind]
        if not of_kind:
            continue
        current = [p for p in of_kind if p.id == current_project_id]
        pick = current[0] if current else max(of_kind, key=lambda p: (p.created_tick, p.id))
        exempt.add(pick.id)
    return {pid: p for pid, p in live.items() if pid not in exempt}


def has_project_capacity(projects: Mapping[str, ProjectState], max_active_projects: int) -> bool:
    """True when one more project can start: fewer live projects than the limit."""
    return sum(1 for p in projects.values() if is_live_project(p)) < max_active_projects


class LiveScore(Protocol):
    """What `with_live_current_score` reads from a goal's live score: the goal kind and its utility.

    Declared here, in core, so core does not import the AI layer for a type hint (`src.ai.goals.base.GoalScore` satisfies it)."""

    @property
    def kind(self) -> "GoalKind | str":
        """The goal kind this score is for."""
        ...

    @property
    def utility(self) -> float:
        """The goal's live utility."""
        ...

    @property
    def project_id(self) -> Optional[str]:
        """The record the goal names, or None for a goal that finds its record by kind."""
        ...


def scores_project(score: LiveScore, project: ProjectState) -> bool:
    """True when ``score`` is the live score of ``project``: a named score belongs to that record only, an unnamed one by kind and never to a ``named_only`` record."""
    if score.project_id is not None:
        return score.project_id == project.id
    return score.kind == project.kind and not project.named_only


def live_current_score(entity: EntityState, live_scores: Iterable[LiveScore]) -> Optional[Tuple[str, float]]:
    """
    The current project's id and its goal's live utility, when that utility differs from the stored score; else None.

    Only a project whose kind is a `GoalKind` stores a utility (the generic branch); a `ProjectKind` project (an adventure
    route, a contract) stores a raw score on another scale (`_score_scale_max`) and is left alone, as is a
    project whose goal has no live score this evaluation.

    A ``named_only`` project takes only the score that names it. When none does but this evaluation scored its kind (unnamed,
    or naming another record), it cannot be pursued now and its live score is 0.0; an unnamed utility is never copied to it.
    With no score of its kind at all it is left alone like any other.
    """
    strat = entity.strategic
    current = strat.projects.get(strat.current_project_id) if strat.current_project_id else None
    if current is None or not isinstance(current.kind, GoalKind):
        return None
    scores = list(live_scores)
    live = next((s.utility for s in scores if scores_project(s, current)), None)
    if live is None and current.named_only and any(s.kind == current.kind for s in scores):
        live = 0.0
    if live is None or live == current.score:
        return None
    return current.id, live


def with_project_scores(projects: Mapping[str, ProjectState], scores: Mapping[str, float], replace: Callable[..., ProjectState]) -> Mapping[str, ProjectState]:
    """`projects` with the score set on each named one that is still there and still live; an ended project stays as it ended."""
    if not scores:
        return projects
    res = dict(projects)
    for project_id, score in scores.items():
        project = res.get(project_id)
        if project is not None and is_live_project(project):
            res[project_id] = replace(project, score=score)
    return res


def with_live_current_score(entity: EntityState, live_scores: Iterable[LiveScore]) -> EntityState:
    """
    The entity with its CURRENT project's score replaced by that project's live utility, for the switch comparison.

    `evaluate_project_switch` compares a LIVE candidate utility against the current project's `score`. A score left as it was
    at an earlier pass makes a need that has grown since look weaker than it is (and the same kind's own live score can then
    replace the project with a duplicate), and a need that has been met look stronger. The stored score is refreshed by the
    same rule (`live_current_score`) after the pass; this view makes this pass's comparison see it.
    """
    refreshed = live_current_score(entity, live_scores)
    if refreshed is None:
        return entity
    project_id, score = refreshed
    strat = entity.strategic
    projects = {**strat.projects, project_id: dataclasses.replace(strat.projects[project_id], score=score)}
    return dataclasses.replace(entity, strategic=dataclasses.replace(strat, projects=projects))


@dataclass(frozen=True, slots=True)
class ConcernState:
    """An environmental or social pressure on the entity."""
    id: str
    kind: ConcernKind
    source: str = ""  # Region/entity/event that caused it
    urgency: float = 0.0
    created_tick: int = 0


@dataclass(frozen=True, slots=True)
class TurningPointState:
    """
    A significant life event that persistently biases future behavior.
    VERIFIED v2: LifeEvent
    """
    id: str
    kind: TurningPointKind
    subject_id: Optional[int] = None  # Related entity
    salience: float = 0.5  # How impactful (0.0 to 1.0)
    tick: int = 0


@dataclass(frozen=True, slots=True)
class SourceTrustEntry:
    """Trust score for a specific information source."""
    entity_id: int
    trust: float = 0.5  # 0.0 to 1.0
    interactions: int = 0


@dataclass(frozen=True, slots=True)
class CommittedIntention:
    """One step in a short, ordered, durable sequence of future intentions."""
    intention_id: str
    goal_kind: str
    target_hint: Optional[str]
    sequence_index: int
    status: str


@dataclass(frozen=True, slots=True)
class CognitionProfile:
    """
    Profile-specific capacity limits for strategic cognition.
    Derived from entity attributes (WIS, INT, level, archetype).
    """
    max_active_projects: int = 3
    max_leads: int = 8
    max_concerns: int = 5
    max_turning_points: int = 20
    interruption_resistance: float = 0.3  # 0.0 (easy switch) to 1.0 (never switch)
    resistance_multiplier: float = 30.0   # Scales resistance into project utility score
    detour_breadth: int = 3  # Max detour suggestions per tick
    max_committed_intentions: int = 3


@dataclass(frozen=True, slots=True)
class StrategicComponent:
    """
    Aggregate strategic stratum attached to an entity.
    VERIFIED v2: StrategicComponent
    """
    # Core state
    home_region_id: Optional[str] = None
    blockers: Dict[str, BlockerState] = field(default_factory=dict)
    leads: Dict[str, LeadState] = field(default_factory=dict)
    directives: Dict[str, DirectiveState] = field(default_factory=dict)
    projects: Dict[str, ProjectState] = field(default_factory=dict)
    concerns: Dict[str, ConcernState] = field(default_factory=dict)
    source_trust: Dict[int, SourceTrustEntry] = field(default_factory=dict)
    contracts: Dict[str, ContractState] = field(default_factory=dict)
    marriages: Dict[str, MarriageState] = field(default_factory=dict)
    turning_points: List[TurningPointState] = field(default_factory=list)
    beliefs: Dict[str, Any] = field(default_factory=dict)
    committed_intentions: Tuple[CommittedIntention, ...] = field(default_factory=tuple)

    # Active tracking
    current_project_id: Optional[str] = None
    current_objective_id: Optional[str] = None

    # Cognition profile (derived, not stored permanently)
    profile: CognitionProfile = field(default_factory=CognitionProfile)

    # Overload tracking
    primary_overload_source: Optional[str] = None
    last_overload_tick: int = 0

    # Boredom (PH5 M2)
    boredom: Dict[str, float] = field(default_factory=dict) # GoalKind -> score

    # Whom this body asked, and the tick from which it may ask again (src/core/ask_memory.py). Its FIELD_RULES row fills {}.
    ask_again_at: Dict[str, int] = field(default_factory=dict)

    # The tasks this body agreed to help with, by agreement id (src/core/agreed_task.py). LAST field: its FIELD_RULES row fills {}.
    agreed_tasks: Dict[str, AgreedTask] = field(default_factory=dict)

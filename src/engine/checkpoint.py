# Compliance IDs: INFRA-119, INFRA-120, INFRA-121, INFRA-122, INFRA-123, INFRA-124, INFRA-125, INFRA-126, INFRA-127, INFRA-128, INFRA-129, INFRA-130, INFRA-133
# Compliance IDs: INFRA-196, INFRA-197
from __future__ import annotations

import dataclasses
import hashlib
import json
from enum import Enum
from typing import TYPE_CHECKING, Any, Dict, Optional

from src.core.protocol_validator import ProtocolViolationError
from src.core.state import (
    GROUP_ID_BASE,
    AuthoritativeState,
    social_canonical_dict,
    strategic_canonical_dict,
)

if TYPE_CHECKING:
    from src.engine.policy import GovernorPolicy

# PERF-D5 point 2: the proof digest is named and versioned. A stored or emitted digest of a
# different scheme is never compared with this one.
# v2 (TCK-20261004-WORK-DEBT-RETIRE-STEP2-CODE): v1 plus the two keys `periodic_due_ticks` and `work_debt`, which were removed from the
# state; nothing else in the canonical JSON changed, so a v2 digest is not comparable with a v1 digest of the same state.
# v3 (TCK-20261024-PROOF-DIGEST-HASHES-THE-CARRIED-STATE-IT-OMITS): v2 plus the seven carried-state fields it omitted (`item_instances`, `recent_world_events`,
# `quest_registry`, `factions`, `clans`, `information_providers`, `CombatComponent.last_hit_tick`); nothing else changed, so a v3 digest is not comparable with a v2 one.
# v4 (TCK-20261109-A-FLIGHT-WEIGHS-THE-FREE-SWING-IT-WOULD-TAKE): v3 plus `CombatComponent.last_hit_damage`; nothing else changed, so a v4 digest is not comparable with a v3 one.
# v5 (TCK-20261103-A-GROUP-HIT-RECORDS-ONLY-ITS-FIRST-ATTACKER): v4 plus `CombatComponent.last_hit_attackers` and `last_hit_damages`; nothing else changed, so a v5 digest is not comparable with a v4 one.
# v6 (TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR): v5 without the dormant cognition and social fields; nothing else changed, so a v6 digest is not comparable with a v5 one.
# v7 (TCK-20261228-ONE-CARD-PER-CREATURE-HOLDS-TRUST-GRUDGE-AND-DEFEATS): v6 with the social stratum's seven per-creature keys replaced by `cards`; nothing else changed, so a v7 digest is not comparable with a v6 one.
# v8 (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING): v7 without the entity's `interaction` key and with `action` always present (null when idle); nothing else changed, so a v8 digest is not comparable with a v7 one.
# v9 (TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND): v8 with two keys renamed, `lifecycle.genetic_profile` to `birth_gift` and `pregnancy.father_genetic_profile` to `father_gift`; nothing else changed, so a v9 digest is not comparable with a v8 one.
# v10 (TCK-20261215-THE-PURSUIT-STALEMATE-COUNTER-COUNTS-DECISIONS-NOT-LOST-GROUND): v9 plus `nearest` and `no_gain` in `task.approach`, and no `stale_ticks` in the task payload of a pursuit; nothing else changed in the form, so a v10 digest is not comparable with a v9 one.
# v11 (TCK-20270102-A-QUESTION-NOBODY-CAN-ANSWER-FILLS-A-BODYS-PLACES): v10 without `seeking_project_id` in an open question (`self_model.knowledge.unknowns`); nothing else changed, so a v11 digest is not comparable with a v10 one.
# v12 (TCK-20261213-REST-PRESSURE-ONLY-FALLS-AND-HAS-NO-FLOOR): v11 without `rest_pressure` in a body's `biological`; nothing else changed in the form, so a v12 digest is not comparable with a v11 one.
# v13 (TCK-20270102-WOUNDS-HEAL-IN-KINDS): v12 with `healed_ticks` in place of `healed` and `scar_created` in a wound, and `max_hp_penalty` in a scar; nothing else changed, so a v13 digest is not comparable with a v12 one.
# v14 (TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR): v13 plus `traits` in a birth gift (`lifecycle.birth_gift`, `pregnancy.father_gift`); nothing else changed, so a v14 digest is not comparable with a v13 one.
PROOF_DIGEST_SCHEME = "flat-sha256-v14"

# With `replay_digest_every_tick` off, an audit_mode run hashes the state at tick 0 (`RUN_START`) and at every multiple of this many ticks; a live run hashes only at the end
# (PERF-D5 amendment 2026-11-29). Counted in tick numbers, never the wall clock. TCK-20261129-REPLAY-STATE-HASH-FOLLOWS-A-DECLARED-CADENCE.
REPLAY_DIGEST_CADENCE_TICKS = 100

# Under audit_mode with the per-tick switch on, the kernel audits the per-tick digest memo every this many ticks (the tick number, never the wall clock): one audit costs about one cold rebuild of the strategic and
# social strata of every entity (10 to 20 ms in the two real worlds), so 100 keeps it near 0.1 to 0.2 ms per tick. TCK-20261124-THE-PER-TICK-REPLAY-DIGEST-WALKS-THE-WHOLE-STATE-EVERY-TICK.
CANONICAL_MEMO_AUDIT_PERIOD = 100


class DigestStatus(str, Enum):
    """Whether a proof digest was computed, and if not, why. Replaces the bare string "SKIPPED"."""
    COMPUTED = "computed"
    NOT_COMPUTED_UNSANCTIONED_BOUNDARY = "not_computed_unsanctioned_boundary"
    NOT_COMPUTED_LIVE_POLICY = "not_computed_live_policy"  # the kernel's replay-richness skip
    NOT_COMPUTED_CADENCE = "not_computed_cadence"  # the declared cadence does not hash this tick


@dataclasses.dataclass(frozen=True, slots=True)
class ProofDigest:
    """A proof digest (or the report that none was computed) with its scheme, tick and status.

    `value` is None exactly when `status` is not COMPUTED. A value is never served stale.
    """
    scheme: str
    tick: int
    status: DigestStatus
    value: Optional[str] = None

    def __post_init__(self) -> None:
        if (self.value is None) == (self.status is DigestStatus.COMPUTED):
            raise ValueError("ProofDigest.value must be set if and only if status is COMPUTED")

    def require_value(self) -> str:
        """The digest value, for a caller at a boundary that is always sanctioned. Raises if it was not computed."""
        if self.value is None:
            raise ValueError(f"proof digest at tick {self.tick} was not computed ({self.status.value})")
        return self.value

    def replay_payload(self) -> Dict[str, Optional[str]]:
        """The payload of the replay events that carry a digest (`RUN_START`, `TICK_END`)."""
        return {"hash": self.value, "scheme": self.scheme, "digest_status": self.status.value}


class HashScheduleViolation(RuntimeError):
    """Raised when a FULL canonical hash is requested outside a sanctioned boundary.

    INFRA-197: Full canonical hashing must only occur at start-of-run (tick=0),
    end-of-run (shutdown), or when an explicit sanctioned reason is provided
    ("certification", "audit", "replay"). Any other FULL hash call is a violation.
    """


def _plain_set(value: Any) -> Any:
    """A set as a list sorted by each member's JSON form, so the order never depends on set iteration."""
    return sorted((_plain(v) for v in value), key=lambda x: json.dumps(x, sort_keys=True))


def _plain_fields(value: Any) -> Any:
    """A dataclass as a mapping of its public fields."""
    return {f.name: _plain(getattr(value, f.name)) for f in dataclasses.fields(value) if not f.name.startswith("_")}


def _plain(value: Any) -> Any:
    """A value as plain JSON data in a stable order: dataclasses by field, enums by value, mappings with string keys (the dump sorts them), sequences in their own
    order (an ordered window or history stays ordered), sets sorted. No `hash()`, no `id()`, no set iteration order."""
    if isinstance(value, Enum):
        return value.value
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return _plain_fields(value)
    if isinstance(value, dict):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, (set, frozenset)):
        return _plain_set(value)
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    return value


def _canonical_of(item: Any) -> Any:
    """An item's own canonical dict when it has one (factions, clans, information providers), else its plain form."""
    to_dict = getattr(item, "to_canonical_dict", None)
    return to_dict() if callable(to_dict) else _plain(item)


def _canonical_owed(state: AuthoritativeState) -> Dict[str, Any]:
    """The debts a treasury owes, as the canonical entry `{"owed": {...}}` (EXCH-02); empty when nothing is owed, so a world with no debt hashes as
    it did before debts existed."""
    return {"owed": {k: v.to_canonical_dict() for k, v in sorted(state.owed.items())}} if state.owed else {}


class CanonicalFragmentMemo:
    """The canonical dicts of the strategic and social strata, kept across ticks for the kernel's per-tick replay digest (TCK-20261124-THE-PER-TICK-REPLAY-DIGEST-WALKS-THE-WHOLE-STATE-EVERY-TICK).
    It is filled and audited only with `RuntimeProfile.replay_digest_every_tick` on; the cadence digests of a run with the switch off are taken without it.

    Why: every entity object is replaced every tick, so the entity's own memo never hits, but about 72 % of an entity's components are the same objects as last tick. Building a strategic
    stratum's dict (`dataclasses.asdict` over every record) is the dominant cold cost, and an unchanged component gives the same dict.

    Owner and lifecycle: ONE instance, held by one Kernel for its whole life and used only inside `Kernel._phase_persistence` (the thread that calls `tick_once`). It is never module-level, never
    pickled (a checkpoint is a pickle of the state, which does not reach the kernel), never replayed and never shown by a presenter; a restored or new kernel starts empty. An entry is
    `(component, canonical dict)` and holds a STRONG reference to the component, so the component's `id()` cannot be recycled while the entry lives; a hit requires `entry component is the component`.
    After every digest `prune` keeps only the components of the state just digested, so the size is at most 2 x the entity count.

    Limit (stated in docs/engine/deterministic_execution.md): a memoized component whose container is mutated IN PLACE keeps its old dict here, so that change stays invisible to the per-tick digest for the
    component's life. Components are rebuilt with `replace()`; under audit_mode the kernel runs `audit` every CANONICAL_MEMO_AUDIT_PERIOD ticks (`raise_if_stale`) and raises on a stale entry, so the write is
    detected within that many ticks, and not at all outside audit_mode. The final digest is taken without this memo and never reads a dict built by it: `EntityState.to_canonical_dict(memo)` does not store its
    result in the entity's own `_canonical_cache`.
    """

    __slots__ = ("_strategic", "_social", "hits", "misses")

    def __init__(self) -> None:
        self._strategic: Dict[int, Any] = {}
        self._social: Dict[int, Any] = {}
        self.hits = 0
        self.misses = 0

    def _get(self, table: Dict[int, Any], component: Any, build: Any) -> Dict[str, Any]:
        entry = table.get(id(component))
        if entry is not None and entry[0] is component:
            self.hits += 1
            cached: Dict[str, Any] = entry[1]
            return cached
        self.misses += 1
        built: Dict[str, Any] = build(component)
        table[id(component)] = (component, built)
        return built

    def strategic(self, component: Any) -> Dict[str, Any]:
        """The strategic stratum's canonical dict: the memoized one for this very component object, else a fresh build that is remembered."""
        return self._get(self._strategic, component, strategic_canonical_dict)

    def social(self, component: Any) -> Dict[str, Any]:
        """The social stratum's canonical dict: the memoized one for this very component object, else a fresh build that is remembered."""
        return self._get(self._social, component, social_canonical_dict)

    def prune(self, state: AuthoritativeState) -> None:
        """Keep only the entries whose component is held by an entity of `state`, so the memo never outgrows one state."""
        live_strategic = {id(e.strategic) for e in state.entities.values()}
        live_social = {id(e.social) for e in state.entities.values()}
        self._strategic = {k: v for k, v in self._strategic.items() if k in live_strategic}
        self._social = {k: v for k, v in self._social.items() if k in live_social}

    def raise_if_stale(self, tick: int, period: int) -> None:
        """The kernel's audit_mode check: on a tick that is a multiple of `period`, raise ProtocolViolationError when any entry differs from a recompute of its component. Read-only."""
        mismatches = self.audit() if tick % period == 0 else []
        if mismatches:
            raise ProtocolViolationError(
                f"Canonical digest memo is stale at tick {tick}: {len(mismatches)} memoized stratum dict(s) differ from a recompute "
                f"(a strategic or social component was mutated in place). First: {mismatches[0]}"
            )

    def __len__(self) -> int:
        return len(self._strategic) + len(self._social)

    def audit(self) -> list:
        """Recompute every entry from its component and compare the JSON: a description of each entry that differs (empty when every entry is current)."""
        mismatches = []
        for kind, table, build in (("strategic", self._strategic, strategic_canonical_dict), ("social", self._social, social_canonical_dict)):
            for component, cached in table.values():
                if json.dumps(build(component), sort_keys=True, default=str) != json.dumps(cached, sort_keys=True, default=str):
                    mismatches.append(f"CanonicalFragmentMemo {kind}: a memoized dict differs from a fresh recompute of its component")
        return mismatches


class CanonicalStateHasher:
    """
    Deterministic hasher for AuthoritativeState.
    """

    @staticmethod
    def get_hash(state: AuthoritativeState, memo: Optional[CanonicalFragmentMemo] = None) -> str:
        """
        Produce a SHA256 hash of the compact canonical JSON representation. `memo` (None: the plain path) is only the kernel's per-tick replay digest's.
        """
        compact_json = CanonicalStateHasher.to_canonical_json(state, pretty=False, memo=memo)
        return hashlib.sha256(compact_json.encode("utf-8")).hexdigest()

    @staticmethod
    def to_canonical_json(state: AuthoritativeState, pretty: bool = False, memo: Optional[CanonicalFragmentMemo] = None) -> str:
        """
        Convert AuthoritativeState into a canonical JSON representation.
        """
        data = CanonicalStateHasher.to_canonical_data(state, memo)
        
        if pretty:
            return json.dumps(data, sort_keys=True, indent=2)
        return json.dumps(data, sort_keys=True, separators=(",", ":"))

    @staticmethod
    def _grief_fields(state: AuthoritativeState) -> Dict[str, Any]:
        """`grief_drained_tick` joins the canonical data only once a grief drain has happened, so a state without one keeps its digest."""
        return {} if state.grief_drained_tick == -1 else {"grief_drained_tick": state.grief_drained_tick}

    @staticmethod
    def _scalar_fields(state: AuthoritativeState) -> Dict[str, Any]:
        """The scalar fields, plus the grief tick once a drain has happened."""
        data = {
            "tick": state.tick,
            "seed": state.seed,
            "world_time": state.world_time,
            "movement_count": state.movement_count,
            "maturity": state.maturity,
            "last_calamity_tick": state.last_calamity_tick,
            "town_center": state.town_center,
        }
        data.update(CanonicalStateHasher._grief_fields(state))
        # Joins only once a formation has advanced it past the seed, so a state that never allocated keeps its digest.
        if state.next_group_id != GROUP_ID_BASE:
            data["next_group_id"] = state.next_group_id
        return data

    @staticmethod
    def _entity_and_world_fields(state: AuthoritativeState, memo: Optional[CanonicalFragmentMemo] = None) -> Dict[str, Any]:
        """Entities (sorted by id) and the global collections, each sorted by key and rendered through its own canonical dict."""
        def canon(mapping: Dict[Any, Any]) -> Dict[str, Any]:
            return {str(k): v.to_canonical_dict() for k, v in sorted(mapping.items())}

        data: Dict[str, Any] = {"entities": {str(eid): (state.entities[eid].to_canonical_dict() if memo is None else state.entities[eid].to_canonical_dict(memo)) for eid in sorted(state.entities.keys())}}
        data["regions"] = {k: v.to_canonical_dict() for k, v in sorted(state.regions.items())}
        data["places"] = {k: v.to_canonical_dict() for k, v in sorted(state.places.items())}  # Idea 66
        data["local_scars"] = canon(state.local_scars)
        data["resource_nodes"] = canon(state.resource_nodes)
        data["buildings"] = canon(state.buildings)
        data["corpses"] = canon(state.corpses)
        data.update(_canonical_owed(state))
        data["ground_items"] = canon(state.ground_items)
        data["chests"] = canon(state.chests)
        data["groups"] = canon(state.groups)
        data["home_storage"] = canon(state.home_storage)
        data["camps"] = {k: v.to_canonical_dict() for k, v in sorted(state.camps.items())}
        data["global_resources"] = dict(sorted(state.global_resources.items()))
        data["blocked_tiles"] = sorted([str(t) for t in state.blocked_tiles])
        data["town_tiles"] = sorted([str(t) for t in state.town_tiles])
        data["building_tiles"] = {str(k): v for k, v in sorted(state.building_tiles.items(), key=lambda x: str(x[0]))}
        data["rng_checkpoint"] = state.rng_checkpoint  # RNG checkpoint
        return data

    @staticmethod
    def _bridge_fields(state: AuthoritativeState) -> Dict[str, Any]:
        """Dormant Mechanism Closure epic bridge fields (TCK-20260907-CAMPAIGN-BRIDGE-FIELDS-STATE-HASH-COVERAGE).

        Two states differing only in one of these six fields previously produced identical hashes, a real determinism-verification gap: a change
        here is not guaranteed to flip any entity's decision on the same tick, so a divergence could escape a certification/replay checkpoint.
        """
        return {
            "region_loyalty_pressure": dict(sorted(state.region_loyalty_pressure.items())),
            "region_culture_states": {k: v.to_dict() for k, v in sorted(state.region_culture_states.items())},
            "entity_legend_facts": {k: v.to_dict() for k, v in sorted(state.entity_legend_facts.items())},
            # List[InformationSourceProfile], not keyed: sort by (source_id, source_kind) for an order independent of insertion.
            "information_source_profiles": sorted(
                (dataclasses.asdict(p) for p in state.information_source_profiles),
                key=lambda d: (str(d.get("source_id")), str(d.get("source_kind"))),
            ),
            "entity_belief_institutions": {
                str(k): [inst.to_dict() for inst in sorted(v, key=lambda i: (i.origin_event_id, i.clan_id))]
                for k, v in sorted(state.entity_belief_institutions.items())
            },
            "event_fidelity": dict(sorted(state.event_fidelity.items())),
        }

    @staticmethod
    def _carried_fields(state: AuthoritativeState) -> Dict[str, Any]:
        """Carried state that `ApplyPath.apply_generation` forwards every tick (v3, TCK-20261024-PROOF-DIGEST-HASHES-THE-CARRIED-STATE-IT-OMITS).

        Keyed collections are sorted by key; `recent_world_events` is hashed as the ordered window it is.
        """
        carried = {
            "item_instances": {str(k): _plain(v) for k, v in sorted(state.item_instances.items())},
            "recent_world_events": [_plain(e) for e in state.recent_world_events],
            "quest_registry": {str(k): _plain(v) for k, v in sorted(state.quest_registry.items())},
            "factions": {str(k): _canonical_of(v) for k, v in sorted(state.factions.items())},
            "clans": {str(k): _canonical_of(v) for k, v in sorted(state.clans.items())},
            "information_providers": {str(k): _canonical_of(v) for k, v in sorted(state.information_providers.items())},
        }
        if state.guilds:  # item 8 stage 8b: hashed only when a guild exists (the pregnancy precedent), so a state without one keeps its v5 digest byte for byte
            carried["guilds"] = {str(k): _canonical_of(v) for k, v in sorted(state.guilds.items())}
        return carried

    @staticmethod
    def to_canonical_data(state: AuthoritativeState, memo: Optional[CanonicalFragmentMemo] = None) -> Dict[str, Any]:
        """
        Convert AuthoritativeState into a sortable dictionary structure. `memo` is None except in the kernel's per-tick replay digest; the data is equal either way.
        """
        data = CanonicalStateHasher._scalar_fields(state)
        data.update(CanonicalStateHasher._entity_and_world_fields(state, memo))
        data.update(CanonicalStateHasher._bridge_fields(state))
        data.update(CanonicalStateHasher._carried_fields(state))
        if memo is not None:
            memo.prune(state)
        return data


# Sanctioned reasons that permit a FULL canonical hash outside tick 0 / run-end.
_SANCTIONED_REASONS: frozenset = frozenset({"certification", "audit", "replay"})


class CanonicalHashScheduler:
    """Enforces that FULL canonical hashing only occurs at sanctioned boundaries.

    INFRA-197: Full canonical hashing is expensive (sorts and JSON-serialises all
    collections). It must only occur at:
      - tick == 0  (start-of-run baseline)
      - tick == run_end_tick  (end-of-run final hash)
      - reason in {"certification", "audit", "replay"}  (explicit sanctioned call)

    All other full-hash attempts raise HashScheduleViolation (`compute_hash`) or are reported as
    not computed (`compute_digest`). A digest is computed for the current state or reported as not
    computed; it is never served stale (PERF-D5 point 3).

    It also owns the replay hash cadence (PERF-D5 amendment 2026-11-29): `replay_digest` decides each
    tick's `TICK_END` record and `run_start_digest` the tick-0 `RUN_START` one. Callers hold no copy of
    that rule, and a tick it skips does not reach `compute_digest`.
    """

    def __init__(self, run_end_tick: int = -1) -> None:
        self._run_end_tick = run_end_tick

    def allow_full_hash_at(self, tick: int, reason: str) -> bool:
        """Return True if a FULL hash is sanctioned at the given tick and reason."""
        if tick == 0:
            return True
        if self._run_end_tick >= 0 and tick == self._run_end_tick:
            return True
        if reason in _SANCTIONED_REASONS:
            return True
        return False

    @staticmethod
    def not_computed_by_policy(tick: int) -> ProofDigest:
        """The digest record for a tick whose replay policy does not hash: replay is off, or the run is not in audit_mode and its richness is not FULL."""
        return ProofDigest(PROOF_DIGEST_SCHEME, tick, DigestStatus.NOT_COMPUTED_LIVE_POLICY)

    def replay_digest(
        self, state: AuthoritativeState, *, policy: GovernorPolicy, audit_mode: bool, every_tick: bool, memo: CanonicalFragmentMemo,
    ) -> ProofDigest:
        """The digest record of one tick's `TICK_END`: the whole replay hash cadence (PERF-D5 amendment 2026-11-29).

        With `every_tick` (the profile's `replay_digest_every_tick`), every tick the policy hashes is computed with the memo. Without it, an
        audit_mode run computes the multiples of REPLAY_DIGEST_CADENCE_TICKS without the memo, and a live run computes none. A skipped tick
        does not call `compute_digest`.
        """
        tick = state.tick
        if not (policy.replay_allowed and (audit_mode or policy.replay_richness == "FULL")):
            return self.not_computed_by_policy(tick)
        if every_tick:
            return self.compute_digest(state, tick, reason="replay", memo=memo)
        if audit_mode and tick % REPLAY_DIGEST_CADENCE_TICKS == 0:
            return self.compute_digest(state, tick, reason="replay")
        return ProofDigest(PROOF_DIGEST_SCHEME, tick, DigestStatus.NOT_COMPUTED_CADENCE)

    def run_start_digest(self, state: AuthoritativeState, *, policy: GovernorPolicy, audit_mode: bool) -> Optional[ProofDigest]:
        """The tick-0 digest of the `RUN_START` replay event, or None when the run emits none. It does not depend on the per-tick switch."""
        if not (audit_mode and policy.replay_allowed and state.tick == 0):
            return None
        return self.compute_digest(state, state.tick, reason="replay")

    def compute_digest(self, state: AuthoritativeState, tick: int, reason: str = "", memo: Optional[CanonicalFragmentMemo] = None) -> ProofDigest:
        """Return the proof digest of *state* with its scheme, tick and status.

        An unsanctioned boundary is reported as NOT_COMPUTED_UNSANCTIONED_BOUNDARY, not raised.
        """
        if not self.allow_full_hash_at(tick, reason):
            return ProofDigest(PROOF_DIGEST_SCHEME, tick, DigestStatus.NOT_COMPUTED_UNSANCTIONED_BOUNDARY)
        return ProofDigest(PROOF_DIGEST_SCHEME, tick, DigestStatus.COMPUTED, CanonicalStateHasher.get_hash(state, memo))

    def compute_hash(
        self,
        state: AuthoritativeState,
        tick: int,
        reason: str = "",
    ) -> str:
        """Compute the flat proof digest value of *state*.

        Delegates to CanonicalStateHasher.get_hash(state). Raises HashScheduleViolation if
        tick/reason is not sanctioned.
        """
        if not self.allow_full_hash_at(tick, reason):
            raise HashScheduleViolation(
                f"Full canonical hash requested at tick={tick} reason={reason!r} "
                f"but this is not a sanctioned boundary. "
                f"Use reason='certification'|'audit'|'replay', or tick=0/run_end."
            )
        return CanonicalStateHasher.get_hash(state)

"""Social event shaper."""
from __future__ import annotations

from typing import List

from src.core.state import AuthoritativeState
from src.core.updates import StateUpdate
from src.observability.config import ObservabilityMode
from src.observability.events import SimulationEvent


class SocialShaper:
    """SOCIAL domain shaper — social_memory_created, reputation_delta, group_joined,
    group_expelled, contract_offer_created, contract_offer_accepted, contract_completed,
    contract_lapsed, contract_expired_offer, contract_milestone_completed.

    Confirmed against `event_extractor.py:565-722` and `src/core/updates.py`:

    - `group_joined`/`group_expelled`: `EntityUpdate.group_id_set: Optional[int]` uses a `-1`
      sentinel for "left the group" (confirmed by tracing `src/engine/patches.py:210-211`'s
      `gid = None if self.group_id_set == -1 else self.group_id_set` — the actual materialization
      logic), distinct from `None` ("not touched this tick"). This was the one genuinely
      unconfirmed field in this epic's original audit — resolved here by reading the real
      mutation/application code, not assumed either way.
    - `reputation_delta`: `SocialUpdate.reputation_set: Optional[float]` — absolute new value
      (`_set` suffix convention, consistent with every other such field this epic has confirmed).
    - `social_memory_created`: `SocialUpdate.trust_delta: Dict[int, float]` — a genuine delta
      (unlike `reputation_set`), reconstructed against `prior_ent.social.trust_history` for both
      the "is new" and "significant change" checks and the absolute score the payload needs.
    - Contract lifecycle events: `StrategicUpdate.contracts_add_or_update: list[ContractState]` —
      each entry's `.status` is the new value (frozen dataclass, same pattern as `LeadState`),
      compared against `prior_ent.strategic.contracts.get(cid)`. The reap-path
      `contract_expired_offer` (contract removed, not status-transitioned) reads
      `contracts_remove` against `prior_ent`'s contracts for an `OFFERED`-status match.
    - `contract_milestone_completed`: same category of gap `belief_stale`/
      `progression_plateau_detected` already found — a purely time-based check
      (`elapsed = tick - created_tick`) that must re-scan ALL of an entity's currently-ACTIVE
      contracts every visited tick, not just ones touched this tick. Solved with the same
      reconstruction technique: merge `prior_ent.strategic.contracts` with this tick's
      `contracts_add_or_update`/`contracts_remove` deltas, then scan the full merged set.
    """

    # Mirrors EventExtractor's identically-valued class attributes (event_extractor.py:81-82).
    _SOCIAL_MEMORY_THRESHOLD = 0.3
    _CONTRACT_MILESTONE_THRESHOLDS = ((0.25, "25%"), (0.50, "50%"), (0.75, "75%"))

    # Per-run tracking, NOT durable state — mirrors EventExtractor's identically-named caches.
    _emitted_social_memory: set = set()
    _emitted_contract_milestones: set = set()

    @classmethod
    def reset_run_state(cls) -> None:
        """Clear transient per-run state. Call at run start (Kernel.__init__) and in test
        teardown."""
        cls._emitted_social_memory.clear()
        cls._emitted_contract_milestones.clear()

    def shape(
        self,
        prior_state: AuthoritativeState,
        update: StateUpdate,
        tick: int,
        mode: ObservabilityMode = ObservabilityMode.LIGHT,
    ) -> List[SimulationEvent]:
        # No volumization rule applies to any of this shaper's events. `mode` accepted for
        # protocol conformance only.
        events: List[SimulationEvent] = []
        entity_updates = getattr(update, "entity_updates", None) or {}

        for eid, e_upd in entity_updates.items():
            prior_ent = prior_state.entities.get(eid)
            if prior_ent is None:
                continue

            # group_joined / group_expelled — group_id_set uses a -1 sentinel for "left"
            group_id_set = getattr(e_upd, "group_id_set", None)
            if group_id_set is not None:
                if group_id_set == -1:
                    prior_group = getattr(prior_ent, "group_id", None)
                    events.append(SimulationEvent(
                        event_type="group_expelled", event_category="social",
                        tick=tick, entity_id=eid, severity="INFO",
                        source_system="event_shapers", message="",
                        payload={"prior_group_id": str(prior_group)},
                    ))
                else:
                    events.append(SimulationEvent(
                        event_type="group_joined", event_category="social",
                        tick=tick, entity_id=eid, severity="INFO",
                        source_system="event_shapers", message="",
                        payload={"group_id": str(group_id_set)},
                    ))

            social_upd = getattr(e_upd, "social", None)
            prior_social = getattr(prior_ent, "social", None)
            if social_upd is not None and prior_social is not None:
                # reputation_delta — reputation_set is an absolute new value
                new_rep = getattr(social_upd, "reputation_set", None)
                if new_rep is not None:
                    prior_rep = getattr(prior_social, "public_reputation", None)
                    if isinstance(new_rep, (int, float)) and isinstance(prior_rep, (int, float)):
                        delta = new_rep - prior_rep
                        if abs(delta) > 0.05:
                            events.append(SimulationEvent(
                                event_type="reputation_delta", event_category="social",
                                tick=tick, entity_id=eid, severity="INFO",
                                source_system="event_shapers", message="",
                                payload={"entity_id": eid, "delta": round(delta, 6)},
                            ))

                # social_memory_created — trust_delta is a genuine per-other-entity delta
                prior_trust = getattr(prior_social, "trust_history", None) or {}
                for other_id, delta_val in (getattr(social_upd, "trust_delta", None) or {}).items():
                    pair = (eid, other_id)
                    if pair in SocialShaper._emitted_social_memory:
                        continue
                    prior_score = prior_trust.get(other_id)
                    is_new = prior_score is None
                    is_significant = (
                        not is_new
                        and isinstance(delta_val, (int, float))
                        and abs(delta_val) >= SocialShaper._SOCIAL_MEMORY_THRESHOLD
                    )
                    if is_new or is_significant:
                        SocialShaper._emitted_social_memory.add(pair)
                        new_score = (prior_score or 0.0) + delta_val
                        events.append(SimulationEvent(
                            event_type="social_memory_created", event_category="social",
                            tick=tick, entity_id=eid, severity="INFO",
                            source_system="event_shapers", message="",
                            payload={"other_entity_id": other_id, "score": round(float(new_score), 6)},
                        ))

            # Contract lifecycle events
            strategic_upd = getattr(e_upd, "strategic", None)
            prior_strategic = getattr(prior_ent, "strategic", None)
            if strategic_upd is None or prior_strategic is None:
                continue
            prior_contracts = getattr(prior_strategic, "contracts", None) or {}
            # Same-tick removals win — a contract can be BOTH status-transitioned to EXPIRED via
            # contracts_add_or_update (ContractLifecycleSystem.check_expirations()) AND reaped via
            # contracts_remove (ContractLifecycleSystem.reap_expired_offers()) in the SAME tick for
            # the same OFFERED-and-expired contract (confirmed by tracing both call sites,
            # src/systems/social_systems/contracts.py:65-76,316-343). The old extractor is immune
            # to this because it reads a single materialized dict (a contract is either present
            # with a new status OR absent, never both); a shaper reading the raw update records
            # separately must reconcile this itself — found as a real ~2x over-fire on
            # contract_expired_offer via a real kernel run, not assumed correct.
            removed_this_tick = set(getattr(strategic_upd, "contracts_remove", None) or ())

            for cs in (getattr(strategic_upd, "contracts_add_or_update", None) or []):
                cid = cs.id
                if cid in removed_this_tick:
                    continue
                prior_cs = prior_contracts.get(cid)
                new_status = getattr(getattr(cs, "status", None), "name", str(getattr(cs, "status", "")))
                if prior_cs is None:
                    if new_status == "OFFERED":
                        events.append(SimulationEvent(
                            event_type="contract_offer_created", event_category="social",
                            tick=tick, entity_id=eid, severity="INFO",
                            source_system="event_shapers", message="",
                            payload={"contract_id": cid},
                        ))
                    continue
                prior_status = getattr(getattr(prior_cs, "status", None), "name", str(getattr(prior_cs, "status", "")))
                if new_status == prior_status:
                    continue
                if prior_status == "OFFERED" and new_status == "ACTIVE":
                    events.append(SimulationEvent(
                        event_type="contract_offer_accepted", event_category="social",
                        tick=tick, entity_id=eid, severity="INFO",
                        source_system="event_shapers", message="",
                        payload={"contract_id": cid},
                    ))
                elif new_status == "FULFILLED":
                    events.append(SimulationEvent(
                        event_type="contract_completed", event_category="social",
                        tick=tick, entity_id=eid, severity="INFO",
                        source_system="event_shapers", message="",
                        payload={"contract_id": cid},
                    ))
                elif new_status == "EXPIRED":
                    if prior_status == "ACTIVE":
                        events.append(SimulationEvent(
                            event_type="contract_lapsed", event_category="social",
                            tick=tick, entity_id=eid, severity="INFO",
                            source_system="event_shapers", message="",
                            payload={"contract_id": cid},
                        ))
                    elif prior_status == "OFFERED":
                        events.append(SimulationEvent(
                            event_type="contract_expired_offer", event_category="social",
                            tick=tick, entity_id=eid, severity="INFO",
                            source_system="event_shapers", message="",
                            payload={"contract_id": cid},
                        ))

            # contract_expired_offer — reap path (contract removed entirely, not transitioned)
            for cid in (getattr(strategic_upd, "contracts_remove", None) or ()):
                prior_cs = prior_contracts.get(cid)
                if prior_cs is None:
                    continue
                prior_status = getattr(getattr(prior_cs, "status", None), "name", str(getattr(prior_cs, "status", "")))
                if prior_status == "OFFERED":
                    events.append(SimulationEvent(
                        event_type="contract_expired_offer", event_category="social",
                        tick=tick, entity_id=eid, severity="INFO",
                        source_system="event_shapers", message="",
                        payload={"contract_id": cid},
                    ))

            # contract_milestone_completed — purely time-based, must re-scan ALL current ACTIVE
            # contracts every visited tick (same reconstruction pattern as belief_stale)
            current_contracts = dict(prior_contracts)
            for cs in (getattr(strategic_upd, "contracts_add_or_update", None) or []):
                current_contracts[cs.id] = cs
            for cid in (getattr(strategic_upd, "contracts_remove", None) or ()):
                current_contracts.pop(cid, None)

            for cid, cs in current_contracts.items():
                cs_status = getattr(getattr(cs, "status", None), "name", str(getattr(cs, "status", "")))
                if cs_status != "ACTIVE":
                    continue
                expiry = getattr(cs, "expiry_tick", -1)
                created = getattr(cs, "created_tick", 0)
                if not isinstance(expiry, int) or not isinstance(created, int):
                    continue
                if expiry <= 0 or expiry <= created:
                    continue
                elapsed = tick - created
                if elapsed <= 0:
                    continue
                progress = elapsed / (expiry - created)
                source_id = getattr(cs, "source_id", eid)
                for threshold, label in SocialShaper._CONTRACT_MILESTONE_THRESHOLDS:
                    gate_key = f"{cid}:{label}"
                    if gate_key in SocialShaper._emitted_contract_milestones:
                        continue
                    if progress >= threshold:
                        SocialShaper._emitted_contract_milestones.add(gate_key)
                        events.append(SimulationEvent(
                            event_type="contract_milestone_completed", event_category="social",
                            tick=tick, entity_id=source_id, severity="INFO",
                            source_system="event_shapers", message="",
                            payload={"contract_id": cid, "milestone": label,
                                     "kind": str(getattr(cs, "kind", ""))},
                        ))

        return events

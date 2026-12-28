"""Economy event shaper."""
from __future__ import annotations

from typing import List

from src.core.state import AuthoritativeState
from src.core.updates import StateUpdate
from src.observability.config import ObservabilityMode
from src.observability.events import SimulationEvent
from src.observability.extraction.economy import shop_buys, shop_payload

_GOLD_SINK_KINDS = frozenset(("REPAIR_FEE", "SERVICE_FEE", "TAX"))


class EconomyShaper:
    """ECONOMY domain shaper — resource_harvested, item_crafted, shop_transaction,
    trade_executed, quest_reward_dispensed, gold_sink_fired, paid_information_transaction,
    paid_info_transaction, paid_info_changed_goal.

    All 7 read `entity_updates[eid].intent_results[].source_kind` (typed record) — same mechanism
    `event_extractor.py` already uses, just from `prior_state`+`update` instead of post-hoc.

    Deliberately excluded (see epic investigation.md's event-coverage audit, not silently
    dropped):
    - gold_transaction/gold_transferred — pure `entity.inventory.gold` state diff, no typed
      record backs it.
    - resource_node_depleted / resource_node_regenerated / node_recharged — pure
      `state.resource_nodes` dict diff, not per-entity, no typed per-node record.
    - conservation_law_verified — derived from other events already emitted this tick + a
      tick-cadence gate; a meta/aggregate check, not a single update-record read.
    """

    def shape(
        self,
        prior_state: AuthoritativeState,
        update: StateUpdate,
        tick: int,
        mode: ObservabilityMode = ObservabilityMode.LIGHT,
    ) -> List[SimulationEvent]:
        # No volumization rule applies to ECONOMY's migrated events (confirmed: the old
        # extractor's only 3 mode checks are movement, combat_damage, and gold_transaction — the
        # last of which is on this ticket's DEFERRED list, not migrated at all). `mode` accepted
        # for EventShaper protocol conformance only.
        events: List[SimulationEvent] = []
        entity_updates = getattr(update, "entity_updates", None) or {}

        for eid, e_upd in entity_updates.items():
            prior_ent, buys = prior_state.entities.get(eid), shop_buys(update, eid)

            for ir in (getattr(e_upd, "intent_results", None) or []):
                if not getattr(ir, "accepted", False):
                    continue
                src_kind = getattr(ir, "source_kind", None)
                source_id = str(getattr(ir, "source_id", ""))

                if src_kind == "NODE":
                    events.append(SimulationEvent(
                        event_type="resource_harvested", event_category="economy",
                        tick=tick, entity_id=eid, severity="INFO",
                        source_system="event_shapers", message="",
                        payload={"node_id": source_id},
                    ))
                elif src_kind == "CRAFTING":
                    events.append(SimulationEvent(
                        event_type="item_crafted", event_category="economy",
                        tick=tick, entity_id=eid, severity="INFO",
                        source_system="event_shapers", message="",
                        payload={"source_id": source_id},
                    ))
                elif src_kind in ("SHOP_BUY", "SHOP_SELL"):
                    events.append(SimulationEvent(
                        event_type="shop_transaction", event_category="economy",
                        tick=tick, entity_id=eid, severity="INFO",
                        source_system="event_shapers", message="",
                        payload=shop_payload(src_kind, buys),
                    ))
                    events.append(SimulationEvent(
                        event_type="trade_executed", event_category="economy",
                        tick=tick, entity_id=eid, severity="INFO",
                        source_system="event_shapers", message="",
                        payload={"kind": src_kind},
                    ))
                elif src_kind == "QUEST":
                    events.append(SimulationEvent(
                        event_type="quest_reward_dispensed", event_category="economy",
                        tick=tick, entity_id=eid, severity="INFO",
                        source_system="event_shapers", message="",
                        payload={"source_id": source_id},
                    ))
                elif src_kind in _GOLD_SINK_KINDS:
                    events.append(SimulationEvent(
                        event_type="gold_sink_fired", event_category="economy",
                        tick=tick, entity_id=eid, severity="INFO",
                        source_system="event_shapers", message="",
                        payload={"mechanism": src_kind},
                    ))
                elif src_kind == "INFORMATION_PURCHASE":
                    events.append(SimulationEvent(
                        event_type="paid_information_transaction", event_category="economy",
                        tick=tick, entity_id=eid, severity="INFO",
                        source_system="event_shapers", message="",
                        payload={"source_id": source_id},
                    ))
                    events.append(SimulationEvent(
                        event_type="paid_info_transaction", event_category="economy",
                        tick=tick, entity_id=eid, severity="INFO",
                        source_system="event_shapers", message="",
                        payload={"source_id": source_id},
                    ))
                    # paid_info_changed_goal: current_project_id_set is a real, NEW value being
                    # assigned this tick (per the "_set" suffix convention) — comparing it against
                    # prior_state's value derives the same "did the project switch" signal
                    # event_extractor.py gets by comparing post-mutation entity.strategic against
                    # prior_ent.strategic, without needing the materialized post-mutation state.
                    strategic_upd = getattr(e_upd, "strategic", None)
                    new_project_id = getattr(strategic_upd, "current_project_id_set", None)
                    if (prior_ent is not None and strategic_upd is not None
                            and new_project_id is not None
                            and new_project_id != getattr(prior_ent.strategic, "current_project_id", None)):
                        events.append(SimulationEvent(
                            event_type="paid_info_changed_goal", event_category="strategy",
                            tick=tick, entity_id=eid, severity="INFO",
                            source_system="event_shapers", message="",
                            payload={"source_id": source_id},
                        ))

        return events

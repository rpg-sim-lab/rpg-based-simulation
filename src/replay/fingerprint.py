from __future__ import annotations

import hashlib
from typing import TYPE_CHECKING, Any, Dict

from src.core.creature_cards import cards_of
from src.core.state import GROUP_ID_BASE, AuthoritativeState

if TYPE_CHECKING:
    from src.core.state import NavigationComponent
    from src.core.strategic import BlockerState, ContractState, StrategicComponent


def _navigation_tail(nav: "NavigationComponent") -> str:
    """The optional navigation fragments of an entity's fingerprint: ``lodged_in`` only while lodged (F3), the way-round count, best distance, anchor and last tick only while a count is open (2.213)."""
    lodged = "" if nav.lodged_in is None else "lodged_in=%s:" % nav.lodged_in
    wayround = "wayround=%s@%s:%s:%s:" % (nav.wayround_count, nav.wayround_best_distance, nav.wayround_anchor, nav.wayround_last_tick) if nav.wayround_count else ""
    giveups = "giveups=%s:" % (tuple((r.anchor, r.tick) for r in nav.giveup_records),) if nav.giveup_records else ""  # F2: only while a give-up record is held
    purpose = "purpose=%s/%s%s:" % (nav.target_purpose.project_kind, nav.target_purpose.movement_mode, "+gated" if nav.target_gated else "") if nav.target_purpose is not None else ("gated:" if nav.target_gated else "")  # the #996 rework: only while the target carries a purpose or a gate flag
    svcref = "svcref=%s:" % (tuple((r.action, r.building, r.tick) for r in nav.service_refusals),) if nav.service_refusals else ""  # K2 fix B: only while a refusal is held
    return lodged + wayround + giveups + purpose + svcref


def _blocker_ident(blockers: "Dict[str, BlockerState]") -> str:
    """The blockers' fragment of an entity's strategic identity, in id order."""
    return "|".join(
        f"{blocker_id}:"
        f"{blocker.kind}:"
        f"{blocker.subject}:"
        f"{blocker.severity:.3f}:"
        f"{blocker.resolved}"
        for blocker_id, blocker in sorted(blockers.items())
    )


def _task_ident(contract: ContractState) -> str:
    """Empty while the contract names no task, and no place while the task has none, so older fingerprints stay as they were."""
    if contract.task is None:
        return ""
    place = "" if contract.task.place is None else f":{contract.task.place}"
    return f":{contract.task.kind}:{contract.task.target}{place}"


def _memory_ident(strategic: StrategicComponent) -> str:
    """The boredom map, then the ask memory and the agreed tasks, each only while it holds something (older fingerprints stay as
    they were)."""
    boredom = "|".join(f"{kind}:{value:.3f}" for kind, value in sorted(strategic.boredom.items()))
    asked = "|".join(f"{key}:{tick}" for key, tick in sorted(strategic.ask_again_at.items()))
    agreed = "|".join(
        f"{key}:{entry.asker_id}:{entry.task.kind}:{entry.task.target}:{entry.task.place}:{entry.accepted_tick}:{entry.until_tick}"
        for key, entry in sorted(strategic.agreed_tasks.items())
    )
    return (f"boredom=[{boredom}]" + (f";ask_again_at=[{asked}]" if asked else "")
            + (f";agreed_tasks=[{agreed}]" if agreed else ""))


class StateFingerprinter:
    """
    Produces deterministic, domain-specific fingerprints for authoritative state.

    This fingerprint is intentionally lightweight. It is not a full canonical
    save-state serializer. For full replay/certification hashing, use
    CanonicalStateHasher.

    Scope:
        The fingerprint must change when replay-visible gameplay state changes.

    Important:
        Strategic state is replay-visible. Adding/removing projects, blockers,
        leads, directives, concerns, contracts, or changing the current project
        must affect the fingerprint.

    Fraud this catches:
        - strategic changes are applied but invisible to fingerprint
        - replay parity misses project/detour/blocker changes
        - state hash only tracks scalar entity fields
        - group/social/tactical changes are silently ignored
    """

    @staticmethod
    def get_fingerprint(state: AuthoritativeState) -> Dict[str, Any]:
        """
        Produce a deterministic fingerprint of the current state.

        Included domains:
            - entity identity and spatial state
            - combat/readiness/lifecycle state
            - inventory shape
            - strategic projects/blockers/leads/directives/concerns/contracts
            - global resources
            - resource nodes
            - regions
            - local scars
            - group coordination
            - macro world state
        """
        entity_parts = []

        for eid in sorted(state.entities.keys()):
            ent = state.entities[eid]

            strategic_ident = StateFingerprinter._strategic_identity(ent)

            entity_parts.append(
                f"{eid}:"
                f"{ent.kind}:"
                f"role={ent.identity.role}:"
                f"faction={ent.identity.faction}:"
                f"pos={ent.navigation.position}:" f"{_navigation_tail(ent.navigation)}"  # lodged_in only while lodged (F3); the way-round count only while one is open (2.213)
                f"hp={ent.combat.hp}:"
                f"gold={ent.inventory.gold}:"
                f"current_project={ent.strategic.current_project_id}:"
                f"current_objective={ent.strategic.current_objective_id}:"
                f"readiness={ent.combat.readiness}:"
                f"active={ent.lifecycle.active}:"
                f"skills={len(ent.identity.learned_skills)}:"
                f"items={StateFingerprinter._inventory_identity(ent)}:"
                f"bonds={sum(1 for card in cards_of(ent.social) if card.feeling is not None)}:"
                f"reputation={ent.social.public_reputation:.3f}:"
                f"regional_reputation={'|'.join(f'{k}:{v:.3f}' for k, v in sorted(ent.social.regional_reputation.items()))}:"
                f"strategic={strategic_ident}"
            )

        entity_ident = "|".join(entity_parts)

        resource_ident = "|".join(
            f"{k}:{v}"
            for k, v in sorted(state.global_resources.items())
        )

        node_ident = "|".join(
            f"{nid}:{node.remaining_charges}:{node.cooldown_remaining}"
            for nid, node in sorted(state.resource_nodes.items())
        )

        region_ident = "|".join(
            f"{rid}:{region.owner_faction_id}:{region.influence:.3f}:"
            f"{region.hazard_level:.3f}"
            for rid, region in sorted(state.regions.items())
        )

        scar_ident = "|".join(
            f"{scar_id}:{scar.severity}"
            for scar_id, scar in sorted(state.local_scars.items())
        )

        group_ident = StateFingerprinter._group_identity(state)

        macro_ident = (
            f"maturity={state.maturity}:"
            f"last_calamity_tick={state.last_calamity_tick}:"
            f"movement_count={state.movement_count}" + StateFingerprinter._counter_suffix(state)
        )

        raw_data = (
            f"tick={state.tick}|"
            f"seed={state.seed}|"
            f"entities={entity_ident}|"
            f"resources={resource_ident}|"
            f"nodes={node_ident}|"
            f"regions={region_ident}|"
            f"scars={scar_ident}|"
            f"groups={group_ident}|"
            f"macro={macro_ident}"
        )

        state_hash = hashlib.md5(raw_data.encode("utf-8"), usedforsecurity=False).hexdigest()

        return {
            "state_hash": state_hash,
            "tick": state.tick,
            "seed": state.seed,
            "entity_count": len(state.entities),
            "resource_count": len(state.global_resources),
            "maturity": state.maturity,
        }

    @staticmethod
    def _inventory_identity(entity) -> str:
        """
        Return deterministic inventory identity.

        Count-only inventory fingerprints are too weak because replacing one
        item with another could preserve len(items). Include item IDs and
        quantities.
        """
        item_parts = []

        for stack in sorted(
            entity.inventory.items,
            key=lambda item: (
                item.item_id if hasattr(item, "item_id") else str(item)
            ),
        ):
            if hasattr(stack, "item_id"):
                item_parts.append(f"{stack.item_id}:{stack.quantity}")
            else:
                item_parts.append(str(stack))

        return ",".join(item_parts)

    @staticmethod
    def _strategic_identity(entity) -> str:
        """
        Return deterministic strategic identity for replay-visible planning
        state.

        This intentionally includes IDs and core fields instead of only counts.
        A project with ID p1 and a project with ID p2 are different replay
        states even if both have the same count.
        """
        strategic = entity.strategic

        project_ident = "|".join(
            f"{project_id}:"
            f"{project.kind}:"
            f"{project.status}:"
            f"{project.active_objective_id}:"
            f"objectives={','.join(str(obj.id) for obj in project.objectives)}"
            for project_id, project in sorted(strategic.projects.items())
        )

        blocker_ident = _blocker_ident(strategic.blockers)

        lead_ident = "|".join(
            f"{lead_id}:"
            f"{lead.kind}:"
            f"{lead.subject}:"
            f"{lead.certainty}:"
            f"{lead.tested}"
            for lead_id, lead in sorted(strategic.leads.items())
        )

        directive_ident = "|".join(
            f"{directive_id}:"
            f"{directive.kind}:"
            f"{directive.priority}"
            for directive_id, directive in sorted(strategic.directives.items())
        )

        concern_ident = "|".join(
            f"{concern_id}:"
            f"{concern.kind}:"
            f"{concern.source}:"
            f"{concern.urgency:.3f}"
            for concern_id, concern in sorted(strategic.concerns.items())
        )

        contract_ident = "|".join(
            f"{contract_id}:"
            f"{contract.kind}:"
            f"{contract.status}:"
            f"{contract.target_id}"
            f"{_task_ident(contract)}"
            for contract_id, contract in sorted(strategic.contracts.items())
        )

        marriage_ident = "|".join(
            f"{marriage_id}:{m.status}:{m.target_entity_id}"
            for marriage_id, m in sorted(strategic.marriages.items())
        )

        committed_intention_ident = "|".join(
            f"{ci.intention_id}:"
            f"{ci.goal_kind}:"
            f"{ci.sequence_index}:"
            f"{ci.status}:"
            f"{ci.target_hint}"
            for ci in sorted(strategic.committed_intentions, key=lambda c: c.sequence_index)
        )

        return (
            f"projects=[{project_ident}];"
            f"committed_intentions=[{committed_intention_ident}];"
            f"blockers=[{blocker_ident}];"
            f"leads=[{lead_ident}];"
            f"directives=[{directive_ident}];"
            f"concerns=[{concern_ident}];"
            f"contracts=[{contract_ident}];"
            f"marriages=[{marriage_ident}];"
            f"{_memory_ident(strategic)}"
        )

    @staticmethod
    def _counter_suffix(state: AuthoritativeState) -> str:
        """Counters that join the fingerprint only once they differ from their start value (older fingerprints stay as they were)."""
        grief = "" if state.grief_drained_tick == -1 else f":grief_drained_tick={state.grief_drained_tick}"
        group = "" if state.next_group_id == GROUP_ID_BASE else f":next_group_id={state.next_group_id}"
        return grief + group

    @staticmethod
    def _group_identity(state: AuthoritativeState) -> str:
        """
        Return deterministic group coordination identity.

        Important:
            Current GroupRecord does not have the legacy field goal_id.
            Use current fields such as leader_id, member_ids, shared_target_id,
            shared_target_kind/shared_intent if available, and contract_id.
        """
        group_parts = []

        for group_id in sorted(state.groups.keys()):
            group = state.groups[group_id]

            member_ids = ",".join(
                str(member_id)
                for member_id in sorted(group.member_ids)
            )

            shared_target_id = getattr(group, "shared_target_id", None)
            shared_target_kind = getattr(group, "shared_target_kind", None)
            shared_intent = getattr(group, "shared_intent", None)

            if hasattr(shared_intent, "value"):
                shared_intent = shared_intent.value

            group_parts.append(
                f"{group_id}:"
                f"leader={group.leader_id}:"
                f"members={member_ids}:"
                f"target={shared_target_kind}:{shared_target_id}:"
                f"intent={shared_intent}:"
                f"contract={getattr(group, 'contract_id', None)}"
                # Bound groups only: an unbound group's string is byte-identical to before.
                + (f":holder={group.contract_holder_id}" if getattr(group, "contract_holder_id", None) is not None else "")
            )

        return "|".join(group_parts)
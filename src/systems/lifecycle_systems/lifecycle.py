from __future__ import annotations
from typing import TYPE_CHECKING, Dict, List, Optional
from dataclasses import replace
from src.ai.job_eligibility import may_take_open_job
from src.content.creature_card_settings import creature_card_settings
from src.content.open_job import open_job_of
from src.core.creature_cards import card_of, cards_of
from src.core.updates import StateUpdate, EntityUpdate, LifecycleUpdate, InventoryUpdate, IdentityUpdate
from src.core.update_models.combat import CombatUpdate
from src.core.update_models.strategic import StrategicUpdate
from src.core.strategic import end_live_on_death, ended_blocker_stamps
from src.core.inventory import InventoryService
from src.content.life_stages import life_stages
from src.core.life_span import stage_for
from src.core.state import LifeStage
from src.core.death_cause import DeathCause, DeathRecord, death_cause_of
from src.core.region_resolution import resolve_region_among
from src.ai.life_stage import LifeStageService
from src.ai.coming_of_age import choose_archetype, is_excluded_no_birth_record
from src.domains.demographics.cohort import compute_elder_attribute_update
import logging
from src.domains.world_emergence.schema import WorldEvent, WorldEventCategory

logger = logging.getLogger(__name__)


def _pregnancy_ended_events(tick: int, dead: "List[EntityState]", incoming: dict) -> List[WorldEvent]:
    """A PREGNANCY_ENDED event (reason MOTHER_DIED, the litter carried) for each mother who dies pregnant. Decided from this tick's merged update: a pregnancy a birth
    already cleared in it is not ended again (no second clear, no event)."""
    return [
        WorldEvent(category=WorldEventCategory.PREGNANCY_ENDED, tick=tick, subject=str(mother.id), payload={"reason": "MOTHER_DIED", "litter_size": mother.lifecycle.pregnancy.litter_size})
        for mother in dead
        if mother.lifecycle.pregnancy is not None and not (mother.id in incoming and incoming[mother.id].lifecycle and incoming[mother.id].lifecycle.pregnancy_clear)
    ]


def _with_first_job(ent_upd: EntityUpdate, chosen_role: int) -> EntityUpdate:
    """The coming-of-age update with the open job for the chosen role: its occupation and the legacy role it declares, or neither when the catalog has no such job."""
    job = open_job_of(chosen_role)
    if job is None:
        return ent_upd
    first_job = IdentityUpdate(role_set=job.legacy_role, occupation_set=job.role_id)
    return replace(ent_upd, identity=ent_upd.identity.merge(first_job) if ent_upd.identity else first_job)


if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState

class LifecycleSystem:
    """
    Handles entity lifecycle transitions: Aging, Death, Succession, and Heirlooms.
    Phase 9: Hero Lifecycle.
    """

    # Idea 55 (Feuds Outlive the Feuders): the heir's inherited hostility is weaker
    # than the deceased's own -- a starting grudge, not a full transfer.
    INHERITED_NEMESIS_SEVERITY_MULTIPLIER = 0.5

    @staticmethod
    def _estate_transfers(entity: EntityState, ent_upd: Optional[EntityUpdate]) -> list:
        """The transfers that settle a dead entity's estate on its heir (EXCH-02). The estate is what the body holds after this tick's own payments, sales, meals and
        receipts (`ent_upd`, its pending update), coin and goods by the same rule, never what it held when the tick began. INHERIT moves the items and coin it carries, atomically: it
        debits the dead entity's inventory with the heir's receipt, so the body built afterwards holds only what no heir took and nothing is
        copied. entity.inventory.items is a list on a live/authoritative entity but a tuple on a to_readonly() view (src/core/state.py's
        immutability optimization), hence the list() (TCK-20260829-LIFECYCLE-HEIRLOOM-INVENTORY-TUPLE-TYPEERROR). The named heirlooms are the
        entity's declared heirloom list, not inventory: they keep their own CHEST grant, unchanged."""
        from src.core.state import ItemStack
        from src.core.updates import ResourceTransferIntent
        held = InventoryService.held_after(entity.inventory, ent_upd)
        carried = [s for s in held.items if s.quantity > 0]
        transfers = []
        if carried or held.gold > 0:
            transfers.append(ResourceTransferIntent(source_id=entity.id, source_kind="INHERIT", items_add=carried, gold_delta=held.gold,
                                                    transfer_kind="INHERIT", transaction_id=f"inherit:{entity.id}"))
        heirlooms = [ItemStack(item_id=hid, quantity=1) for hid in entity.lifecycle.heirlooms]
        if heirlooms:
            transfers.append(ResourceTransferIntent(source_id=entity.id, source_kind="CHEST", items_add=heirlooms, transfer_kind="AUTO"))
        return transfers

    @staticmethod
    def _transfer_inherited_feud(deceased: EntityState, heir_upd: EntityUpdate) -> EntityUpdate:
        """Idea 55 (Feuds Outlive the Feuders, TCK-20260904-LINEAGE-DEATH-DISPATCH):
        transfer a weakened version of the deceased's active Campaign-mode Nemesis
        blockers to the heir.

        Explicitly scoped to entity.strategic.blockers['nemesis_*'] -- the
        Campaign-mode signal populated by NemesisRelationImporter from
        CampaignState.nemesis_relations (src/domains/campaigns/grief_urgency.py) --
        NOT the sworn enemy mark and grudge of the social cards
        mechanism, which this ticket does not touch (tracked separately by
        TCK-20260824-NEMESIS-MEMORY-UNIT-TESTS). Most default single-episode
        Kernel runs never populate the Campaign-mode signal, so this handler is
        frequently a no-op -- an accepted, disclosed scope limit, not a bug.

        Uses a distinct "inherited_nemesis_{antagonist}" id (not "nemesis_
        {antagonist}") so this never silently overwrites a heir's own,
        independently-formed nemesis blocker against the same antagonist.
        """
        from src.core.strategic import BlockerState
        from src.core.updates import StrategicUpdate

        inherited = [
            replace(
                blocker,
                id=f"inherited_nemesis_{blocker.subject}",
                severity=blocker.severity * LifecycleSystem.INHERITED_NEMESIS_SEVERITY_MULTIPLIER,
                resolved=False,
                suppression_until_tick=0,
            )
            for bid, blocker in sorted(deceased.strategic.blockers.items(), key=lambda kv: kv[0])
            if bid.startswith("nemesis_")
        ]
        if not inherited:
            return heir_upd
        strat_upd = heir_upd.strategic or StrategicUpdate()
        return replace(
            heir_upd,
            strategic=replace(
                strat_upd,
                blockers_add_or_update=list(strat_upd.blockers_add_or_update) + inherited,
            ),
        )

    @staticmethod
    def _seed_dying_wish(
        deceased: EntityState, heir: EntityState, heir_upd: EntityUpdate, death_tick: int
    ) -> EntityUpdate:
        """Idea 58 (A Dying Wish, TCK-20260904-LINEAGE-DEATH-DISPATCH): seed one
        named, source-attributed intention onto the heir's MotivationModel at the
        moment heir_entity_id resolves.

        Honorable, ignorable, or rejectable -- nothing in this codebase reads
        NamedIntentionBundle.status to force an action, so seeding this bundle
        never auto-executes anything.

        Follows the codebase's established read-through-then-replace convention
        for entity.cognition (src/engine/quests.py): reads whatever
        cognition_bundle_set an earlier same-tick phase already staged on this
        heir_upd (falling back to heir.cognition) before replacing, so a same-tick
        collision with another cognition_bundle_set writer never silently clobbers
        either write.

        Wish text is deterministic, not narratively generated: if the deceased has
        an active Campaign-mode Nemesis blocker, the wish names that same
        antagonist (coherent with idea 55's feud transfer above); otherwise it
        falls back to a generic remembrance wish. No new decision-making/narrative
        subsystem is introduced -- a Plan-phase-equivalent scope decision, since no
        existing precedent selects among multiple wish templates.
        """
        from src.core.cognition import NamedIntentionBundle

        nemesis_ids = sorted(bid for bid in deceased.strategic.blockers if bid.startswith("nemesis_"))
        if nemesis_ids:
            antagonist = deceased.strategic.blockers[nemesis_ids[0]].subject
            text = f"avenge me against {antagonist}"
        else:
            text = "honor my memory"

        from src.core.cognition_write import read_through_cognition

        base_cognition = read_through_cognition(heir.cognition, heir_upd)
        new_intention = NamedIntentionBundle(
            text=text,
            source_entity_id=deceased.id,
            created_tick=death_tick,
            status="PENDING",
        )
        new_motivation = replace(base_cognition.motivation, named_intention=new_intention)
        new_cognition = replace(base_cognition, motivation=new_motivation)
        return replace(heir_upd, cognition_bundle_set=new_cognition)

    @staticmethod
    def _death_lifecycle(state: AuthoritativeState, entity: EntityState, ent_upd: EntityUpdate, life_upd: LifecycleUpdate, death_reason: Optional[str]) -> LifecycleUpdate:
        """The lifecycle half of a death update: the permadeath fact, the tick, the reason and the record; a pregnancy the mother carried ends with her (cleared here, in the death's own update)."""
        return replace(life_upd, is_permadeath_set=True, death_tick_set=state.tick, death_reason_set=death_reason,
                       death_record_set=LifecycleSystem._death_record(state, entity, ent_upd, death_reason),
                       pregnancy_clear=life_upd.pregnancy_clear or entity.lifecycle.pregnancy is not None)

    @staticmethod
    def _death_record(state: AuthoritativeState, entity: EntityState, ent_upd: EntityUpdate, death_reason: Optional[str]) -> DeathRecord:
        """The typed record of this death: the cause, the tick, who last hit the body (this tick's damaging attacker, else the one it remembers) and, for a hazard death, the hazard kind of the region it stood in."""
        cause = death_cause_of(death_reason)
        combat = ent_upd.combat if ent_upd else None
        attacker = combat.attacker_id if (combat is not None and combat.attacker_id is not None and combat.damage_taken > 0) else entity.combat.last_attacker_id
        hazard_kind = None
        if cause is DeathCause.HAZARD:
            x, y = entity.navigation.position
            region = resolve_region_among(state.regions.values(), x, y)
            hazard_kind = getattr(region, "hazard_kind", None)
        return DeathRecord(cause=cause, tick=state.tick, last_attacker_id=attacker, hazard_kind=hazard_kind)

    @staticmethod
    def _on_bad_terms(deceased: EntityState, creature_id: int) -> bool:
        """Whether the dead body held a feeling below `heir_feeling_min` about the creature, which then never inherits (divergence 2.359). No card, or no feeling, is not bad terms."""
        feeling = card_of(deceased.social, creature_id).feeling
        return feeling is not None and feeling < creature_card_settings().heir_feeling_min

    @staticmethod
    def _select_default_heir(state: AuthoritativeState, deceased: EntityState) -> Optional[int]:
        candidates = []
        for card in cards_of(deceased.social):
            target_id = card.subject_id
            if card.feeling is None or target_id == deceased.id or LifecycleSystem._on_bad_terms(deceased, target_id):
                continue
            candidate = state.entities.get(target_id)
            if candidate is None or not candidate.lifecycle.active:
                continue
            score = 0.6 * card.familiarity + 0.4 * ((card.feeling + 1.0) / 2.0)
            candidates.append((score, card.renewed_tick, target_id))
        if not candidates:
            return None
        candidates.sort(key=lambda c: (-c[0], -c[1], c[2]))
        return candidates[0][2]

    @staticmethod
    def _end_projects_on_death(entity: EntityState, ent_upd: EntityUpdate, tick: int) -> EntityUpdate:
        """``ent_upd`` with the typed strategic writes of a death (divergence 2.226): every live project (ACTIVE or SUSPENDED, counting what this tick already staged) ends ABANDONED / `DEATH`, the blocker a
        resolve_blocker end names is stamped as at any other end, and the current project and objective are cleared. A body with no live project and no current project gets the update unchanged."""
        staged = ent_upd.strategic or StrategicUpdate()
        written = end_live_on_death(entity.strategic.projects, staged.projects_add_or_update, staged.projects_remove, tick)
        has_current = bool(entity.strategic.current_project_id) or bool(staged.current_project_id_set)
        if not written and not has_current:
            return ent_upd
        return replace(ent_upd, strategic=replace(
            staged,
            projects_add_or_update=staged.projects_add_or_update + written,
            blockers_add_or_update=staged.blockers_add_or_update + ended_blocker_stamps(entity.strategic.blockers, written),
            current_project_id_set="",
            current_objective_id_set="",
        ))

    @staticmethod
    def _apply_death(state: AuthoritativeState, entity: EntityState, death_reason: Optional[str],
                     refined_entity_updates: Dict[int, EntityUpdate], recent_deaths: List[EntityState]) -> None:
        """One death, in the order `resolve_lifecycle` always applied it: the body is marked inactive with its death truth, its live projects end, then its heir and the estate are resolved.
        Writes the death into ``refined_entity_updates`` (the caller's local copy of the update's entity updates, this body's entry and its heir's) and appends the body to ``recent_deaths``;
        ``state`` is only read. The body's id is ``entity.id`` (the key of ``state.entities`` and of ``refined_entity_updates``) and its pending update is ``refined_entity_updates.get(entity.id)``: at the call the loop's own ``ent_upd`` is exactly that dict entry (every branch that rebinds it stores it back first). Extracted from the `if is_dead:` block of `resolve_lifecycle` (TCK-20261031-DEATH-CLOSES-NO-PROJECT, so the function stays within its length ceiling)."""
        ent_upd = refined_entity_updates.get(entity.id) or EntityUpdate(entity_id=entity.id)
        recent_deaths.append(entity)
        # Mark as inactive and record death truth
        life_upd = ent_upd.lifecycle or LifecycleUpdate()
        refined_entity_updates[entity.id] = replace(ent_upd,
            active=False,
            lifecycle=LifecycleSystem._death_lifecycle(state, entity, ent_upd, life_upd, death_reason),
            combat=LifecycleSystem._death_combat(ent_upd, death_reason),
        )
        # Death ends every live project of the body (divergence 2.226): ABANDONED / DEATH through the typed strategic update, the record kept, the current project and objective cleared.
        refined_entity_updates[entity.id] = LifecycleSystem._end_projects_on_death(entity, refined_entity_updates[entity.id], state.tick)
        
        # Process Succession / Heirlooms
        heir_id = entity.lifecycle.heir_entity_id
        if heir_id is None or LifecycleSystem._on_bad_terms(entity, heir_id):  # a named heir on bad terms counts as not named
            heir_id = LifecycleSystem._select_default_heir(state, entity)
            if heir_id is not None:
                life_upd2 = refined_entity_updates[entity.id].lifecycle or LifecycleUpdate()
                refined_entity_updates[entity.id] = replace(refined_entity_updates[entity.id],
                    lifecycle=replace(life_upd2, heir_entity_id_set=heir_id)
                )
        if heir_id is not None:
            heir = state.entities.get(heir_id)
            if heir:
                heir_upd = refined_entity_updates.get(heir_id, EntityUpdate(entity_id=heir_id))

                # On-death lineage dispatch (ideas 55+58): one dispatch point, two
                # thin handlers, both firing here -- right after heir_id resolution,
                # before the heirloom transfer below (TCK-20260904-LINEAGE-DEATH-
                # DISPATCH).
                heir_upd = LifecycleSystem._transfer_inherited_feud(entity, heir_upd)
                heir_upd = LifecycleSystem._seed_dying_wish(entity, heir, heir_upd, state.tick)

                # The estate: what the dead entity carries MOVES to the heir (INHERIT), and the named heirlooms arrive as before.
                heir_upd = replace(heir_upd, resource_transfers=heir_upd.resource_transfers + LifecycleSystem._estate_transfers(entity, refined_entity_updates[entity.id]))

                refined_entity_updates[heir_id] = heir_upd

    @staticmethod
    def _death_combat(ent_upd: EntityUpdate, death_reason: Optional[str]) -> Optional[CombatUpdate]:
        """The body's combat update on its death tick. Old age is no hit: it ends the life here, keeping whatever else the tick already wrote (a blow stays a blow);
        every other cause arrives with its body already ended by the phase that took the health."""
        if death_reason != DeathCause.OLD_AGE.value:
            return ent_upd.combat
        return replace(ent_upd.combat or CombatUpdate(), alive_set=False)

    @staticmethod
    def resolve_lifecycle(state: AuthoritativeState, update: StateUpdate) -> StateUpdate:
        """
        Identify entities that have died and process succession/permadeath.
        """
        refined_entity_updates = dict(update.entity_updates)
        
        # Collect deaths for influence processing (Task 11.4)
        recent_deaths: List[EntityState] = []
        
        for e_id, entity in state.entities.items():
            if not entity.lifecycle.active:
                continue
            
            ent_upd = refined_entity_updates.get(e_id)

            # Age-based life-stage transition (TCK-20260824-LIFE-STAGE-TRANSITIONS). Monotonic
            # forward-only: every founder starts at age_ticks=0 with life_stage=ADULT, so an
            # unconditional recompute-and-overwrite would misclassify it as CHILD at tick 1.
            # A kind that declares no life stages never changes stage.
            stages = life_stages(entity.kind)
            target_stage = stage_for(entity.lifecycle.age_ticks, stages) if stages is not None else entity.identity.life_stage
            if LifeStageService.is_forward_transition(entity.identity.life_stage, target_stage):
                ent_upd = ent_upd or EntityUpdate(entity_id=e_id)
                existing_identity = ent_upd.identity or IdentityUpdate()
                ent_upd = replace(ent_upd, identity=replace(existing_identity, life_stage_set=target_stage))

                if target_stage == LifeStage.ELDER:
                    ent_upd = ent_upd.merge(compute_elder_attribute_update(e_id, entity.attributes))

                # Coming of Age archetype-choice roll (TCK-20260902-COMING-OF-AGE-ARCHETYPE-
                # CHOICE, idea 34). may_take_open_job is required, not optional: without it this
                # branch would also fire for a MONSTER-role CHILD (a newborn of a MONSTER
                # mother), which has a birth record and so is not excluded by
                # is_excluded_no_birth_record() -- a job would make it an incoherent
                # MONSTER_HORDE-faction entity with a citizen occupation.
                if (
                    target_stage == LifeStage.ADULT
                    and entity.identity.life_stage == LifeStage.CHILD
                    and may_take_open_job(entity.identity)
                ):
                    if not is_excluded_no_birth_record(entity):
                        ent_upd = _with_first_job(ent_upd, choose_archetype(entity, state))

                refined_entity_updates[e_id] = ent_upd

            # Check for natural death (old age)
            is_dead = False
            death_reason = None
            
            if entity.lifecycle.max_age_ticks is not None and entity.lifecycle.age_ticks >= entity.lifecycle.max_age_ticks:
                is_dead = True
                death_reason = "OLD_AGE"
            
            # Check for combat death. Hero rebirth/permadeath outcome kinds were retired
            # (TCK-20261001-RETIRE-HERO-REBIRTH-UNDECLARED-RESURRECTION): a lethal hit is an
            # ordinary KILL. This branch already sets is_permadeath_set=True for every recorded
            # death (old age included), so the fold changes nothing about its distribution;
            # `is_permadeath` stays a separately tracked lifecycle fact (LIFE-01) -- currently
            # uniformly True by design, and the hook a future *declared* resurrection process
            # would be the only thing permitted to leave False on a recorded death (STR-02).
            if ent_upd and ent_upd.combat and ent_upd.combat.outcome_kind == "KILL":
                is_dead = True
                death_reason = "COMBAT"

            # Terminal DEFEAT (non-lethal zeroing) and a passive biological
            # zeroing are both final deaths that resolve_lifecycle -- the sole authority for
            # HP-death deactivation -- classifies from persisted typed facts only: this tick's
            # `outcome_kind`, or the cause the passive writer recorded at tick N (readable here from
            # N+1). Never inferred from hunger/sleep_debt thresholds or role (LIMIT-04). One shared
            # idempotency guard: an entity that already carries a final death record is never
            # classified again by these branches (cross-tick property, not branch ordering).
            already_final = entity.lifecycle.death_reason is not None or entity.lifecycle.is_permadeath
            if not is_dead and not already_final:
                if ent_upd and ent_upd.combat and ent_upd.combat.outcome_kind == "DEFEAT":
                    is_dead = True
                    death_reason = "DEFEAT"
                elif (ent_upd and ent_upd.combat and ent_upd.combat.outcome_kind == "HAZARD"
                        and ent_upd.combat.alive_set is False):
                    # Hazard drain was the decisive producer: WorldDynamicsSystem only leaves
                    # outcome_kind="HAZARD" when no terminal combat outcome already held the slot,
                    # and writes alive_set=False only when its own drain reached 0 HP. Both are
                    # persisted facts of this update -- never inferred from HP, region or role.
                    is_dead = True
                    death_reason = "HAZARD"
                elif entity.lifecycle.passive_death_cause is not None:
                    is_dead = True
                    death_reason = entity.lifecycle.passive_death_cause.value

            if is_dead:
                LifecycleSystem._apply_death(state, entity, death_reason, refined_entity_updates, recent_deaths)

        # Apply Influence Shifts
        if recent_deaths:
            from src.world.influence import FactionInfluenceService
            from src.economy.vacancy import EconomicVacancyService
            # Influence Shift
            inf_update = FactionInfluenceService.process_influence_shift(state, recent_deaths)
            # Economic Vacancy Signal (TCK-20260903-ECONOMIC-VACANCY-SIGNAL)
            vac_update = EconomicVacancyService.check_and_emit(state, recent_deaths)

            # Merge world updates (a conquest flips ownership only; it adds no entity, D71)
            new_world_updates = dict(update.world_updates)
            for r_id, extra_upd in inf_update.world_updates.items():
                if r_id in new_world_updates:
                    new_world_updates[r_id] = new_world_updates[r_id].merge(extra_upd)
                else:
                    new_world_updates[r_id] = extra_upd

            update = replace(update,
                world_updates=new_world_updates,
                world_events_add=list(update.world_events_add) + list(vac_update.world_events_add),
            )
                        
        ended = _pregnancy_ended_events(state.tick, recent_deaths, update.entity_updates)
        return replace(update, entity_updates=refined_entity_updates, world_events_add=[*update.world_events_add, *ended] if ended else update.world_events_add)

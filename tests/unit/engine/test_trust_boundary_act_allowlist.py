"""The ENTITY_ACT proposal allowlist (TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE; designer CURRENT RULE and FINAL ALLOWLIST).

`strip_act_proposal(update)` (src/engine/pipeline_phases/trust.py) keeps, for an ENTITY_ACT proposal: `entity_id`, `task`, `navigation` (with `lodged_in_set`), `interaction` with its
progress removed (`replace(interaction, progress_delta=0)`, an int), `resource_transfers = []`, and NOTHING else. The rule is read from the class: a field added to EntityUpdate later is
dropped unless it is listed here, so the test sets EVERY field of EntityUpdate that is not kept to a sentinel and requires its default back.
"""
from __future__ import annotations

import dataclasses
from dataclasses import replace

import pytest

from src.core.update_models.resources import ResourceTransferIntent
from src.core.updates import EntityUpdate, InteractionUpdate, NavigationUpdate, StateUpdate, TaskUpdate
from src.engine.pipeline_phases import trust
from src.engine.pipeline_phases.trust import ACT_PROPOSAL_KEPT_FIELDS, strip_act_proposal
from src.engine.compactor import StateUpdateCompactor

pytestmark = [pytest.mark.domain("engine"), pytest.mark.level("unit")]

KEPT = {"entity_id", "task", "navigation", "interaction"}
_SENTINEL = object()


def _default(f: dataclasses.Field):
    if f.default is not dataclasses.MISSING:
        return f.default
    return f.default_factory()


def _proposal(**over) -> EntityUpdate:
    base = EntityUpdate(
        entity_id=7,
        task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "INTERACT", "target_id": 10000}),
        navigation=NavigationUpdate(lodged_in_set=20003, target_clear=True, failure_reason=None),
        interaction=InteractionUpdate(target_node_id=10000, progress_delta=1.0),
        resource_transfers=[ResourceTransferIntent(source_id=20003, source_kind="TOWN_SERVICE", transfer_kind="REST")],
    )
    return replace(base, **over) if over else base


def test_the_kept_field_names_are_exactly_the_final_allowlist():
    assert set(ACT_PROPOSAL_KEPT_FIELDS) == KEPT


@pytest.mark.parametrize("field", [f.name for f in dataclasses.fields(EntityUpdate) if f.name not in KEPT])
def test_every_other_field_of_entity_update_comes_back_as_its_default(field):
    """A field added to EntityUpdate later is dropped by default: this sets each non-kept field to a sentinel and requires the declared default back."""
    f = next(x for x in dataclasses.fields(EntityUpdate) if x.name == field)
    out = strip_act_proposal(replace(_proposal(), **{field: _SENTINEL}))
    assert getattr(out, field) == _default(f), f"{field} survived the act-proposal strip"


def test_the_task_and_the_navigation_come_back_unchanged_including_the_bed_claim():
    src = _proposal()
    out = strip_act_proposal(src)
    assert out.entity_id == src.entity_id
    assert out.task == src.task
    assert out.navigation == src.navigation and out.navigation.lodged_in_set == 20003


def test_the_interaction_keeps_its_target_kind_and_reset_but_not_its_progress():
    out = strip_act_proposal(_proposal(interaction=InteractionUpdate(target_node_id=10000, kind="harvest", progress_delta=1.0, reset=False)))
    assert out.interaction is not None
    assert (out.interaction.target_node_id, out.interaction.kind, out.interaction.reset) == (10000, "harvest", False)
    assert out.interaction.progress_delta == 0 and type(out.interaction.progress_delta) is int
    assert strip_act_proposal(_proposal(interaction=InteractionUpdate(reset=True, progress_delta=1.0))).interaction.reset is True


def test_no_interaction_stays_no_interaction():
    assert strip_act_proposal(_proposal(interaction=None)).interaction is None


def test_the_resource_transfers_are_emptied_whether_or_not_they_would_have_been_blocked():
    assert strip_act_proposal(_proposal()).resource_transfers == []


def test_the_interaction_survives_the_compactor_with_its_target_and_progress_zero():
    """The strip runs BEFORE refine, and refine's first step prunes a no-op sub-update (an EMPTY InteractionUpdate would become None and a stunned gatherer would keep its progress).
    After strip AND compactor an INTERACT proposal still carries its target and progress 0."""
    from src.core.state import AuthoritativeState

    stripped = strip_act_proposal(_proposal())
    compacted = StateUpdateCompactor.compact_with_metrics(AuthoritativeState(tick=1, seed=1, entities={}), StateUpdate(entity_updates={7: stripped}))[0]
    kept = compacted.entity_updates[7]
    assert kept.interaction is not None and kept.interaction.target_node_id == 10000
    assert kept.interaction.progress_delta == 0 and type(kept.interaction.progress_delta) is int


def test_a_work_proposals_reset_survives_the_strip_and_the_compactor():
    from src.core.state import AuthoritativeState

    stripped = strip_act_proposal(_proposal(interaction=InteractionUpdate(reset=True)))
    compacted = StateUpdateCompactor.compact_with_metrics(AuthoritativeState(tick=1, seed=1, entities={}), StateUpdate(entity_updates={7: stripped}))[0]
    assert compacted.entity_updates[7].interaction is not None and compacted.entity_updates[7].interaction.reset is True


def test_the_function_is_the_one_trust_module_entry_the_kernel_calls():
    """The kernel looks the function up on the module at call time (one call, one revert), so a test can replace it."""
    assert trust.strip_act_proposal is strip_act_proposal

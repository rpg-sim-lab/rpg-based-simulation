"""The ENTITY_ACT proposal allowlist (TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE; designer CURRENT RULE and FINAL ALLOWLIST).

`strip_act_proposal(update)` (src/engine/pipeline_phases/trust.py) keeps, for an ENTITY_ACT proposal: `entity_id`, `task`, `navigation` (with `lodged_in_set`), `resource_transfers = []`, and NOTHING else. The rule is read from the class: a field added to EntityUpdate later is
dropped unless it is listed here, so the test sets EVERY field of EntityUpdate that is not kept to a sentinel and requires its default back.
"""
from __future__ import annotations

import dataclasses
from dataclasses import replace

import pytest

from src.core.update_models.resources import ResourceTransferIntent
from src.core.updates import EntityUpdate, NavigationUpdate, StateUpdate, TaskUpdate
from src.engine.pipeline_phases import trust
from src.engine.pipeline_phases.trust import ACT_PROPOSAL_KEPT_FIELDS, strip_act_proposal

pytestmark = [pytest.mark.domain("engine"), pytest.mark.level("unit")]

KEPT = {"entity_id", "task", "navigation"}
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


def test_the_resource_transfers_are_emptied_whether_or_not_they_would_have_been_blocked():
    assert strip_act_proposal(_proposal()).resource_transfers == []


def test_the_function_is_the_one_trust_module_entry_the_kernel_calls():
    """The kernel looks the function up on the module at call time (one call, one revert), so a test can replace it."""
    assert trust.strip_act_proposal is strip_act_proposal

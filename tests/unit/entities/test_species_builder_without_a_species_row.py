"""A body built through ``species_builder`` with a kind content does not declare is said once, and then never ages out."""
from __future__ import annotations

import dataclasses
import logging

from src.core.state import LifeStage
from src.core.updates import StateUpdate
from src.entities.checked_builder import species_builder
from src.systems.lifecycle_systems.lifecycle import LifecycleSystem
from tests.helpers.entities import make_state

FAR_PAST_ANY_AGE = 10 ** 9


def test_a_body_with_no_species_row_is_warned_of_once_and_never_changes_stage_or_dies_of_age(caplog):
    with caplog.at_level(logging.WARNING, logger="src.entities.checked_builder"):
        body = species_builder(1, "no_such_kind", "test site").location(0.0, 0.0).lifecycle(active=True).build()
    assert [r.getMessage() for r in caplog.records if "no_such_kind" in r.getMessage()] == [
        "test site: 'no_such_kind' is not a species in content; this body never changes life stage and never dies of age"
    ]
    assert body.lifecycle.max_age_ticks is None

    old = dataclasses.replace(body, lifecycle=dataclasses.replace(body.lifecycle, age_ticks=FAR_PAST_ANY_AGE))
    control = species_builder(2, "human", "test site").location(5.0, 0.0).lifecycle(active=True).build()
    old_control = dataclasses.replace(control, lifecycle=dataclasses.replace(control.lifecycle, age_ticks=FAR_PAST_ANY_AGE))
    update = LifecycleSystem.resolve_lifecycle(make_state(entities=[old, old_control], tick=1), StateUpdate())
    change = update.entity_updates.get(1)
    assert update.entity_updates[2].lifecycle.death_reason_set == "OLD_AGE"  # control: a declared species does die

    assert change is None or (change.identity is None or change.identity.life_stage_set is None)
    assert change is None or change.lifecycle is None or change.lifecycle.death_reason_set is None
    assert old.identity.life_stage == LifeStage.ADULT

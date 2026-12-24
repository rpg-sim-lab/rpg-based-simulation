"""A purse never drops below 0 when an update is applied, so two debits on one tick could take less than was credited. A debit written outside the resolver does not
do that: the resolver reads the purse after it, and refuses what is left over. The one such writer is a priced question (behind a flag that is off by default); the coin it takes reaches nobody."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.treasury import total_coin
from src.core.update_models.resources import ResourceTransferIntent
from src.core.updates import EntityUpdate, StateUpdate
from src.domains.optimization.feature_flags import FeatureMode
from src.engine.apply import ApplyPath
from src.engine.intent.action_intent import ActionIntent
from src.engine.pipeline import AuthoritativeApplyPipeline
from tests.helpers.scenario import compile_world

PRICE = 5  # of the question and of the meal


@pytest.mark.parametrize("purse, inn_earns", [(2 * PRICE, PRICE), (PRICE, 0)], ids=["pays_both", "pays_the_question_only"])
def test_a_meal_is_credited_only_what_the_purse_still_holds_after_a_priced_question(purse, inn_earns):
    state = compile_world("frontier_living_world")
    inn = next(b for b in state.buildings.values() if b.kind == "inn")
    eater = next(e for e in state.entities.values() if e.combat.alive)
    eater = replace(eater, inventory=replace(eater.inventory, gold=purse), navigation=replace(eater.navigation, position=inn.position))
    state = replace(state, entities={**state.entities, eater.id: eater},
                    feature_flags={**state.feature_flags, "ENABLE_INFORMATION_INTENT_EXECUTION": FeatureMode.ON})
    question = ActionIntent(kind="ASK_INFORMATION", actor_id=eater.id, target_id="traveler", reason="test",
                            payload={"subject": "iron_ore", "query_kind": "material_source", "cost_paid": PRICE})
    meal = ResourceTransferIntent(source_id=inn.id, source_kind="TOWN_SERVICE", gold_cost=PRICE, transfer_kind="EAT", transaction_id="meal")

    update = StateUpdate(entity_updates={eater.id: EntityUpdate(entity_id=eater.id, pending_action_intent=question, resource_transfers=[meal])})
    after = ApplyPath.apply_generation(state, AuthoritativeApplyPipeline.refine(state, update), next_tick=state.tick + 1)

    assert after.entities[eater.id].inventory.gold == purse - PRICE - inn_earns
    assert after.buildings[inn.id].inventory.gold - inn.inventory.gold == inn_earns
    assert total_coin(after) - total_coin(state) == -PRICE  # the question's coin and nothing more

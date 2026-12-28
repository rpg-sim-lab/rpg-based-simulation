"""
tests/unit/domains/cooperation/test_cooperation_intent_bridge.py
───────────────────────────────────────────────────────────────────────────────
Phase 7 unit tests for CooperationIntentBridge mapping chosen postures to Contract/Strategic Updates.
"""

from dataclasses import replace

import pytest
from src.content.ask_settings import ask_settings
from src.core.ask_memory import AskDropCounts
from src.core.calendar import TICKS_PER_DAY
from src.core.state import AuthoritativeState
from src.core.builder import V2EntityBuilder
from src.domains.cooperation.postures import CooperationPosture
from src.domains.cooperation.services import CooperationDecisionResult, CooperationIntentBridge


def _asking(partner_id: int, tick: int, asked=None):
    req = (V2EntityBuilder(1).kind("HERO").location(0.0, 0.0).build())
    if asked:
        req = replace(req, strategic=replace(req.strategic, ask_again_at=dict(asked)))
    state = AuthoritativeState(entities={1: req}, tick=tick, seed=123)
    decision = CooperationDecisionResult(
        entity_id=1, selected_posture=CooperationPosture.REQUEST_HELP, selected_partner_id=partner_id,
        fit_score=0.8, rejected_partners={}, trace={},
    )
    return CooperationIntentBridge.map_decision(req, decision, state).strategic


def test_defer_no_partner_stores_nothing():
    req = (V2EntityBuilder(1).kind("HERO").location(0.0, 0.0).build())
    state = AuthoritativeState(entities={1: req}, tick=1, seed=123)
    decision = CooperationDecisionResult(
        entity_id=1, selected_posture=CooperationPosture.DEFER_NO_PARTNER, selected_partner_id=None,
        fit_score=0.0, rejected_partners={}, trace={"need_severity": 0.8},
    )

    update = CooperationIntentBridge.map_decision(req, decision, state)

    assert update.strategic.is_noop()
    assert not update.property_updates


def test_the_offer_and_the_memory_of_asking_are_one_update():
    strategic = _asking(2, tick=10)

    assert len(strategic.contracts_add_or_update) == 1
    assert strategic.ask_again_at_add == {"RECRUITMENT:2": 10 + TICKS_PER_DAY}
    assert strategic.ask_again_at_remove == ()


def test_writing_drops_the_expired_entries():
    strategic = _asking(2, tick=10, asked={"RECRUITMENT:3": 10, "RECRUITMENT:4": 11})

    assert strategic.ask_again_at_remove == ("RECRUITMENT:3",)


def test_over_the_cap_the_oldest_live_entry_goes_and_the_drop_is_counted():
    cap = ask_settings().max_entries
    asked = {f"RECRUITMENT:{i}": 100 + i for i in range(10, 10 + cap)}
    AskDropCounts.reset()

    strategic = _asking(2, tick=10, asked=asked)

    assert strategic.ask_again_at_remove == ("RECRUITMENT:10",)
    assert AskDropCounts.dropped() == 1
    AskDropCounts.reset()


def test_request_help_maps_to_recruitment_contract_offer():
    req = (V2EntityBuilder(1).kind("HERO").location(0.0, 0.0).build())
    state = AuthoritativeState(entities={1: req}, tick=1, seed=123)
    
    decision = CooperationDecisionResult(
        entity_id=1,
        selected_posture=CooperationPosture.REQUEST_HELP,
        selected_partner_id=2,
        fit_score=0.8,
        rejected_partners={},
        trace={}
    )
    
    intent_upd = CooperationIntentBridge.map_decision(req, decision, state)
    
    assert intent_upd.strategic is not None
    assert len(intent_upd.strategic.contracts_add_or_update) == 1
    contract = intent_upd.strategic.contracts_add_or_update[0]
    assert contract.source_id == 1
    assert contract.target_id == 2
    assert contract.status.value == "OFFERED"

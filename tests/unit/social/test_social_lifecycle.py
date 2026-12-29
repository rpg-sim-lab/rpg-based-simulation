# Compliance IDs: SOC-222, SOC-223
import pytest
from dataclasses import replace
from src.core.state import EntityState, AuthoritativeState, SocialComponent, InteractionComponent, IdentityComponent, AttributeComponent, InventoryComponent, StrategicComponent, CombatComponent, EquipmentComponent, NavigationComponent, TaskComponent, StaminaComponent, BiologicalComponent, LifecycleComponent, AptitudeComponent, BetrayalRecord
from src.core.strategic import ContractState, ContractKind, ContractStatus, StrategicComponent
from src.systems.social_contract import SocialContractSystem
from src.systems.social_systems.appraisal import SocialAppraisalSystem
from src.core.updates import StrategicUpdate, SocialUpdate
from src.core.builder import V2EntityBuilder
from src.core.enums import ReasonCode

@pytest.fixture
def base_entity():
    return V2EntityBuilder(1).kind("hero").location(0, 0).build()

def test_contract_state_machine_valid():
    """
    Logic ID: SOC-217 (Social updates are authoritative / not direct mutation)
    Logic ID: SOC-208 (Accepted contract creates explicit obligation)
    """
    contract = ContractState(id="c1", kind=ContractKind.RECRUITMENT, source_id=1, target_id=2, status=ContractStatus.OFFERED)
    entity = (V2EntityBuilder(2)
              .kind("hero")
              .location(0, 0)
              .build())
    entity = replace(entity, strategic=replace(entity.strategic, contracts={"c1": contract}))
    
    # Valid: OFFERED -> ACCEPTED
    upd, _ = SocialContractSystem.transition_contract(entity, "c1", ContractStatus.ACCEPTED, 100)
    assert len(upd.contracts_add_or_update) == 1
    assert upd.contracts_add_or_update[0].status == ContractStatus.ACCEPTED

def test_contract_state_machine_invalid():
    contract = ContractState(id="c1", kind=ContractKind.RECRUITMENT, source_id=1, target_id=2, status=ContractStatus.OFFERED)
    entity = (V2EntityBuilder(2)
              .kind("hero")
              .location(0, 0)
              .build())
    entity = replace(entity, strategic=replace(entity.strategic, contracts={"c1": contract}))
    
    # Invalid: OFFERED -> FULFILLED
    upd, _ = SocialContractSystem.transition_contract(entity, "c1", ContractStatus.FULFILLED, 100)
    assert len(upd.contracts_add_or_update) == 0

def test_recruitment_appraisal_trust_impact(base_entity):
    """
    Logic ID: SOC-204 (Contract appraisal uses trust/private bond)
    Logic ID: SOC-193 (Public reputation and private relationship are separate)
    """
    # Offerer has high trust and high public reputation
    offerer_id = 10
    offerer = (V2EntityBuilder(offerer_id)
               .kind("hero")
               .location(0, 0)
               .build())
    
    social = base_entity.social
    social = replace(social, trust_history={offerer_id: 0.9})
    entity = replace(base_entity, social=social)
    
    state = AuthoritativeState(entities={1: entity, offerer_id: offerer}, tick=0, seed=42)
    
    contract = ContractState(id="c1", kind=ContractKind.RECRUITMENT, source_id=offerer_id, target_id=1, terms={"daily_pay": 50})
    
    status, reason, _ = SocialAppraisalSystem.appraise_contract(entity, contract, state)
    assert status == ContractStatus.ACCEPTED
    assert reason == ReasonCode.FAIR_COMPENSATION

def test_recruitment_appraisal_low_trust(base_entity):
    # Offerer has very low trust and low public reputation
    offerer_id = 10
    offerer = (V2EntityBuilder(offerer_id)
               .kind("hero")
               .location(0, 0)
               .build())
    # Set low public reputation
    offerer = replace(offerer, social=replace(offerer.social, public_reputation=0.1))
    
    social = base_entity.social
    social = replace(social, trust_history={offerer_id: -0.8})
    entity = replace(base_entity, social=social)
    
    state = AuthoritativeState(entities={1: entity, offerer_id: offerer}, tick=0, seed=42)
    
    contract = ContractState(id="c1", kind=ContractKind.RECRUITMENT, source_id=offerer_id, target_id=1, terms={"daily_pay": 100})
    
    status, reason, _ = SocialAppraisalSystem.appraise_contract(entity, contract, state)
    assert status == ContractStatus.CANCELLED
    assert reason == ReasonCode.TOTAL_DISTRUST

def test_betrayal_consequences(base_entity):
    """
    Logic ID: SOC-194 (Private betrayal can override public reputation)
    Logic ID: SOC-198 (Turning points persist as narrative/life-event records)
    """
    betrayer_id = 10
    victim = base_entity
    
    social_upd, strat_upd = SocialAppraisalSystem.process_betrayal(victim, betrayer_id, salience=1.0, current_tick=100)
    
    # 1. Trust drop
    assert social_upd.trust_delta[betrayer_id] < -0.5
    assert social_upd.betrayal_increment == 1
    
    # 2. Strategic Turning Point & Avenge Directive
    assert len(strat_upd.turning_points_add) == 1
    assert strat_upd.turning_points_add[0].kind == "betrayal"
    assert any(d.kind == "avenge" for d in strat_upd.directives_add_or_update)

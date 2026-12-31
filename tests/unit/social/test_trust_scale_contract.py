"""TCK-20261228: a first good deed never leaves a body trusted less than a stranger, and a first bad deed never leaves it trusted more, for every reader of trust.

One row per reader: a callable that takes a stored value, or None for a stranger, and returns a number in which higher means trusted more.

Red before the one scale (each took one half for a stranger and read a stored 0.1 as 0.1): the good-deed assertion for the agreed task, social contract, partner fit,
candidate in range, objective alignment, cohesion, contract appraisal, recruitment cost, group objective and shared target rows. Green before and after: every
bad-deed assertion, and grief, campaign grief and party composition, which keep the stored scale.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Callable, Optional

import pytest

import src.core.registries  # noqa: F401
from src.ai.goals.agreed_task import AgreedTaskScorer
from src.ai.goals.social_contract_scorer import SocialContractGoalScorer
from src.core.builder import V2EntityBuilder
from src.core.death_cause import DeathCause, DeathRecord
from src.core.enums import Faction
from src.core.grief_triggers import pending_grief_triggers
from src.core.models.social import CreatureCard
from src.core.state import AuthoritativeState, EntityState, GroupRecord
from src.core.strategic import AgreedTask, ContractKind, ContractState, ContractStatus, ContractTask, ObjectiveKind, ProjectState, ProjectStatus
from src.core.updates import StateUpdate
from src.domains.campaigns.orchestrator import CampaignOrchestrator
from src.domains.campaigns.social_memory import SocialMemoryRecord
from src.domains.campaigns.state import CampaignState, NarrativeLedgerEntry
from src.domains.cooperation.evaluators import HelpNeed, PartnerFitEvaluator, PartnerFitReport
from src.domains.cooperation.providers import AskingView, CandidateBudget, PartnerCandidateProvider
from src.domains.cooperation.services import PartyCohesionService, PartyObjectiveAlignmentService
from src.engine.tactical import TacticalDecisionSystem
from src.systems.social_systems.appraisal import SocialAppraisalSystem
from src.systems.social_systems.party_composition import PartyCompositionScorer
from src.systems.world_systems.groups import GroupSystem
from tests.helpers.chosen_fight import struck_by
from tests.helpers.entities import with_social

Trust = Optional[float]
SELF, OTHER = 1, 2
NEED = HelpNeed("combat_support_needed", 0.8, "need")


def _body(eid: int, at: tuple = (0.0, 0.0), *, toward: int = OTHER, trust: Trust = None) -> EntityState:
    body = V2EntityBuilder(eid).kind("hero").location(*at).identity(faction=Faction.HERO_GUILD).combat(readiness=100.0).lifecycle(active=True).build()
    return with_social(body, cards=[] if trust is None else [CreatureCard(subject_id=toward, trust=trust)])


def _state(*bodies: EntityState, **fields) -> AuthoritativeState:
    return AuthoritativeState(entities={b.id: b for b in bodies}, seed=1, **{"tick": 1, **fields})


def _agreed_task(trust: Trust) -> float:
    helper = _body(SELF, trust=trust)
    entry = AgreedTask("cnt_1", OTHER, ContractTask(ObjectiveKind.REACH_LOCATION.value, "goal", (20.0, 0.0)), 0, 200)
    helper = replace(helper, strategic=replace(helper.strategic, agreed_tasks={entry.agreement_id: entry}))
    return AgreedTaskScorer().score(helper, _state(helper)).utility


def _social_contract(trust: Trust) -> float:
    loan = ContractState(id="c1", kind=ContractKind.LOAN, source_id=OTHER, target_id=SELF, terms={"amount": 100}, status=ContractStatus.ACTIVE)
    body = _body(SELF, trust=trust)
    body = replace(body, strategic=replace(body.strategic, contracts={loan.id: loan}))
    return SocialContractGoalScorer().score(body, _state(body)).metadata["raw_score"]


def _partner_fit(trust: Trust) -> PartnerFitReport:
    requester, candidate = _body(SELF, trust=trust), _body(OTHER)
    return PartnerFitEvaluator.evaluate(requester, candidate, (NEED,), _state(requester, candidate))


def _candidates(trust: Trust, at: tuple) -> tuple:
    requester, candidate = _body(SELF, trust=trust), _body(OTHER, at)
    view = AskingView(_state(requester, candidate), lambda one, other: True, lambda body, objective: None)
    return PartnerCandidateProvider.get_candidates(requester, view, (NEED,), CandidateBudget(spatial_radius=15.0))


def _alignment(trust: Trust) -> float:
    leader, member = _body(OTHER), _body(SELF, trust=trust)
    report = PartyObjectiveAlignmentService.evaluate(leader, (member,), _state(leader, member))
    return float(SELF in report.aligned_member_ids)


def _cohesion(trust: Trust) -> float:
    leader, member = _body(OTHER), _body(SELF, trust=trust)
    group = GroupRecord(id=100, leader_id=OTHER, member_ids={SELF, OTHER}, anchor=(0, 0))
    report = PartyCohesionService.evaluate(100, _state(leader, member, groups={100: group}))
    return float(SELF not in report.issue_member_ids)


def _appraisal(trust: Trust) -> float:
    source = _body(OTHER)
    source = replace(source, social=replace(source.social, public_reputation=1.3))  # a stranger's offer is just accepted
    body = _body(SELF, trust=trust)
    offer = ContractState(id="c1", kind=ContractKind.TEAM_UP, source_id=OTHER, target_id=SELF, status=ContractStatus.OFFERED)
    status, _, _ = SocialAppraisalSystem.appraise_contract(body, offer, _state(body, source))
    return float(status == ContractStatus.ACCEPTED)


def _recruitment_cost(trust: Trust) -> float:
    return -float(SocialAppraisalSystem.calculate_recruitment_cost(_body(OTHER), _body(SELF, trust=trust)))


def _group_objective(trust: Trust) -> float:
    leader = _body(OTHER)
    project = ProjectState(id="p1", kind="harvesting", status=ProjectStatus.ACTIVE)
    leader = replace(leader, strategic=replace(leader.strategic, current_project_id="p1", projects={"p1": project}))
    member = _body(SELF, trust=trust)
    group = GroupRecord(id=100, leader_id=OTHER, member_ids={SELF, OTHER}, anchor=(0, 0))
    update = GroupSystem.update_groups(_state(leader, member, groups={100: group}), StateUpdate(force_full_scan=True))
    mine = update.entity_updates.get(SELF)
    return float(bool(mine and mine.strategic and mine.strategic.directives_add_or_update))


def _shared_target(trust: Trust) -> float:
    """1 when the member strikes the leader's target (99) over an equal one that wins without the leader's word (98, the lower id)."""
    leader = _body(OTHER, (10.0, 10.0))
    member = struck_by(_body(SELF, (2.0, 2.0), trust=trust), 98, 99, tick=1)
    member = replace(member, identity=replace(member.identity, group_id=100), combat=replace(member.combat, tactical_role="VANGUARD"))
    foes = [V2EntityBuilder(eid).kind("monster").location(*at).identity(faction=Faction.MONSTER_HORDE).combat(readiness=100.0).build()
            for eid, at in ((98, (2.0, 1.0)), (99, (3.0, 2.0)))]
    group = GroupRecord(id=100, leader_id=OTHER, member_ids={SELF, OTHER}, anchor=(2, 2), shared_target_id=99)
    update = TacticalDecisionSystem.evaluate_entity_intent(_state(leader, member, *foes, groups={100: group}), member)
    return float(update.task.payload_set["target_id"] == 99)


def _grief(trust: Trust) -> float:
    dead = _body(OTHER)
    dead = replace(dead, lifecycle=replace(dead.lifecycle, active=False, death_record=DeathRecord(cause=DeathCause.COMBAT, tick=5)))
    return sum(urgency for _, _, urgency in pending_grief_triggers(_state(_body(SELF, trust=trust), dead, tick=6)))


def _campaign_grief(trust: Trust) -> float:
    memory = SocialMemoryRecord(entity_id=SELF, relationship_scores={} if trust is None else {OTHER: trust})
    orchestrator = object.__new__(CampaignOrchestrator)
    orchestrator._state = CampaignState(campaign_id="test", episode_index=0, social_memories={SELF: memory})
    death = NarrativeLedgerEntry(episode=0, tick=100, event_type="entity_death", subject_id=str(OTHER), payload={}, significance=0.5)
    orchestrator._advance_grief_urgencies([death], episode_index=0)
    modifier = orchestrator._state.grief_urgencies.get(SELF)
    return modifier.urgency if modifier else 0.0


def _party_composition(trust: Trust) -> float:
    return PartyCompositionScorer.score_trust_bonds(_body(SELF, trust=trust), [_body(OTHER)])


# (reader, the number it gives, whether that number moves with every change of trust)
READERS = [
    ("agreed task", _agreed_task, True),
    ("social contract", _social_contract, True),
    ("partner fit trust", lambda t: _partner_fit(t).trust_score, True),
    ("partner fit score", lambda t: _partner_fit(t).fit_score, True),
    ("candidate in range", lambda t: _candidates(t, (3.0, 4.0))[0].trust_score, True),
    ("objective alignment", _alignment, False),
    ("cohesion", _cohesion, False),
    ("contract appraisal", _appraisal, False),
    ("recruitment cost", _recruitment_cost, True),
    ("group objective", _group_objective, False),
    ("shared target", _shared_target, False),
    ("grief", _grief, False),
    ("campaign grief", _campaign_grief, False),
    ("party composition", _party_composition, True),
]


@pytest.fixture(autouse=True)
def _cornered(monkeypatch: pytest.MonkeyPatch) -> None:
    """No way out, so the shared-target row reads a strike and never a flight."""
    monkeypatch.setattr("src.engine.decision.decide.retreat_destination", lambda *args, **kwargs: None)


@pytest.mark.parametrize("read, graded", [row[1:] for row in READERS], ids=[row[0] for row in READERS])
def test_a_first_good_deed_is_never_below_a_stranger(read: Callable[[Trust], float], graded: bool) -> None:
    stranger, helped = read(None), read(0.1)

    assert helped > stranger if graded else helped >= stranger


@pytest.mark.parametrize("read, graded", [row[1:] for row in READERS], ids=[row[0] for row in READERS])
def test_a_first_bad_deed_is_never_above_a_stranger(read: Callable[[Trust], float], graded: bool) -> None:
    stranger, wronged = read(None), read(-0.1)

    assert wronged < stranger if graded else wronged <= stranger


@pytest.mark.parametrize("trust, kept", [(None, False), (0.1, False), (0.3, False), (0.5, True)])
def test_a_far_body_is_a_candidate_only_when_it_is_trusted_well(trust: Trust, kept: bool) -> None:
    """The cut is a share above 0.7, so a stored trust above 0.4. Red before the one scale: a stored 0.5 was read as 0.5 and dropped."""
    assert bool(_candidates(trust, (40.0, 0.0))) is kept

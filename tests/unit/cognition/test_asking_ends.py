"""Whom a body may ask, asking once about one thing, and the four ways asking ends."""
from __future__ import annotations

import dataclasses

import pytest

from src.core.builder import V2EntityBuilder
from src.core.creature_cards import people_to_ask
from src.core.models.social import CreatureCard
from src.core.self_model import KnowledgeModelComponent, SelfModelBundle, UnknownFact
from src.core.state import AuthoritativeState, EntityState
from src.core.strategic import (
    BLOCKER_QUIET_SPELL_TICKS,
    SUSPENSION_TTL_TICKS,
    LeadCertainty,
    LeadState,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectKind,
    ProjectState,
    ProjectStatus,
    end_record,
)
from src.core.updates import StateUpdate
from src.domains.information.providers import (
    InformationProviderArchetype,
    InformationProviderState,
)
from src.engine.checkpoint_fields import fill_missing_fields
from src.engine.checkpoint_schema import (
    check_schema,
    class_key,
    dump_with_schema,
    load_payload,
)
from src.engine.domain.cognition_extras import InformationNeedDetector
from src.engine.pipeline_phases.paid_information import PaidInformationTransactionSystem
from src.systems.strategic_systems.intelligence import StrategicIntelligenceSystem
from tests.helpers.entities import with_lifecycle, with_social, with_strategic

SUBJECT = "moon_resin.source"
TICK = 500


def _asking(subject: str = SUBJECT, created: int = TICK, project_id: str = "info_seek_1") -> ProjectState:
    objective = ObjectiveState(id=f"ask_{project_id}", kind=ObjectiveKind.ASK_INFORMATION, target=subject, status=ObjectiveStatus.ACTIVE)
    return ProjectState(id=project_id, kind=ProjectKind.INFORMATION_SEEKING, objectives=[objective], active_objective_id=objective.id, created_tick=created)


def _body(knows: tuple = (2,), projects: tuple = (), entity_id: int = 1) -> EntityState:
    knowledge = KnowledgeModelComponent(unknowns={SUBJECT: UnknownFact(subject=SUBJECT, reason="lead_contradicted", priority=0.7)})
    body = V2EntityBuilder(entity_id).inventory(gold=50).replace_self_model(SelfModelBundle(knowledge=knowledge)).build()
    body = with_social(body, cards=[CreatureCard(subject_id=i) for i in knows])
    return with_strategic(body, projects={p.id: p for p in projects})


def _state(body: EntityState, providers: tuple = (2,), others: tuple = (), tick: int = TICK) -> AuthoritativeState:
    entities = {e.id: e for e in (body, *(others or [V2EntityBuilder(i).build() for i in providers]))}
    records = {i: InformationProviderState(entity_id=i, archetype=InformationProviderArchetype.ELDER) for i in providers}
    return AuthoritativeState(tick=tick, seed=1, entities=entities, information_providers=records)


def test_a_body_asks_only_an_informant_it_holds_a_card_of() -> None:
    assert people_to_ask(_body(knows=(3, 2)), _state(_body(), providers=(2, 3, 4))) == [2, 3]
    stranger = _body(knows=())
    assert people_to_ask(stranger, _state(stranger)) == []
    assert InformationNeedDetector.detect_and_generate(stranger, _state(stranger)) is None


@pytest.mark.parametrize("gone", ["dead", "inactive"])
def test_an_informant_that_is_dead_or_inactive_is_not_asked(gone: str) -> None:
    other = V2EntityBuilder(2).build()
    other = with_lifecycle(other, active=False) if gone == "inactive" else dataclasses.replace(other, combat=dataclasses.replace(other.combat, alive=False, hp=0))
    body = _body()

    assert people_to_ask(body, _state(body, others=(other,))) == []


def test_a_second_decision_starts_no_second_asking_about_the_same_thing() -> None:
    body = _body()
    first = InformationNeedDetector.detect_and_generate(body, _state(body))
    assert first is not None
    asking = with_strategic(body, projects={p.id: p for p in first.projects_add_or_update})

    assert InformationNeedDetector.detect_and_generate(asking, _state(asking, tick=TICK + 1)) is None


@pytest.mark.parametrize("end", [ProjectEnd.ANSWERED, ProjectEnd.NOBODY_TO_ASK, ProjectEnd.REFUSED, ProjectEnd.TIME_SPENT])
def test_after_any_end_the_body_asks_again_only_when_the_quiet_spell_is_over(end: ProjectEnd) -> None:
    status = ProjectStatus.COMPLETED if end == ProjectEnd.ANSWERED else ProjectStatus.ABANDONED
    body = _body(projects=(end_record(_asking(), status, end, TICK),))

    assert InformationNeedDetector.detect_and_generate(body, _state(body, tick=TICK + BLOCKER_QUIET_SPELL_TICKS - 1)) is None
    assert InformationNeedDetector.detect_and_generate(body, _state(body, tick=TICK + BLOCKER_QUIET_SPELL_TICKS)) is not None


@pytest.mark.parametrize("certainty,outcome,learned,noted,asks", [
    (LeadCertainty.APPROXIMATE, None, 20, 10, False),
    (LeadCertainty.EXHAUSTED, None, 20, 10, False),       # grown old, not wrong
    (LeadCertainty.EXHAUSTED, "FAILURE", 20, 10, True),   # the answer proved wrong
    (LeadCertainty.APPROXIMATE, None, 20, 30, True),  # the question was noted again after the answer
])
def test_a_question_with_an_answer_is_not_asked_and_paid_again(certainty: LeadCertainty, outcome: str | None, learned: int, noted: int, asks: bool) -> None:
    lead = LeadState(id="lead_info_1", kind="information", subject=SUBJECT, certainty=certainty, source_entity_id=2, discovered_tick=learned, test_outcome=outcome)
    question = UnknownFact(subject=SUBJECT, reason="lead_contradicted", recorded_tick=noted, priority=0.7)
    body = dataclasses.replace(_body(), self_model=SelfModelBundle(knowledge=KnowledgeModelComponent(unknowns={SUBJECT: question})))
    body = with_strategic(body, leads={lead.id: lead})

    assert (InformationNeedDetector.detect_and_generate(body, _state(body)) is not None) == asks


def test_asking_ends_when_nobody_is_left_to_ask() -> None:
    body = _body(knows=(), projects=(_asking(),))
    update = StrategicIntelligenceSystem.evaluate_strategic_intent_with_expiry(_state(body), body)

    (ended,) = [p for p in update.projects_add_or_update if p.kind == ProjectKind.INFORMATION_SEEKING]
    assert (ended.status, ended.ended_by, ended.ended_tick) == (ProjectStatus.ABANDONED, ProjectEnd.NOBODY_TO_ASK, TICK)


@pytest.mark.parametrize("age,ends", [(SUSPENSION_TTL_TICKS - 1, False), (SUSPENSION_TTL_TICKS, True)])
def test_asking_ends_after_its_time_limit(age: int, ends: bool) -> None:
    body = _body(projects=(_asking(created=TICK - age),))
    update = StrategicIntelligenceSystem.suspension_expiry_update(body, TICK, lambda: [2])

    assert (update is not None) == ends
    if ends:
        assert [p.ended_by for p in update.projects_add_or_update] == [ProjectEnd.TIME_SPENT]


def test_a_refused_asking_ends_and_clears_the_current_project() -> None:
    body = with_strategic(_body(projects=(_asking(),)), current_project_id="info_seek_1")
    body = with_social(body, cards=[CreatureCard(subject_id=2, feeling=-0.9)])
    update = PaidInformationTransactionSystem.enforce(_state(body), StateUpdate())

    strategic = update.entity_updates[1].strategic
    assert [(p.status, p.ended_by) for p in strategic.projects_add_or_update] == [(ProjectStatus.ABANDONED, ProjectEnd.REFUSED)]
    assert strategic.current_project_id_set == ""
    assert not update.entity_updates[1].resource_transfers


def test_a_project_this_tick_already_ended_is_not_paid_for() -> None:
    body = _body(projects=(_asking(),))
    first = PaidInformationTransactionSystem.enforce(_state(body), StateUpdate())
    staged = dataclasses.replace(first.entity_updates[1], strategic=first.entity_updates[1].resource_transfers[0].strategic_upd, resource_transfers=[])

    again = PaidInformationTransactionSystem.enforce(_state(body), StateUpdate(entity_updates={1: staged}))

    assert not again.entity_updates[1].resource_transfers


def test_one_answer_ends_every_asking_about_the_same_thing() -> None:
    body = _body(projects=(_asking(), _asking(project_id="info_seek_2"), _asking(subject="iron", project_id="info_seek_3")))
    update = PaidInformationTransactionSystem.enforce(_state(body), StateUpdate())

    (bought,) = update.entity_updates[1].resource_transfers
    assert [(p.id, p.ended_by) for p in bought.strategic_upd.projects_add_or_update] == [("info_seek_1", ProjectEnd.ANSWERED), ("info_seek_2", ProjectEnd.ANSWERED)]


def test_an_asking_whose_time_is_up_is_not_paid_for() -> None:
    """The expiry pass ends it in the same tick; a payment beside that would write a second end."""
    body = _body(projects=(_asking(created=TICK - SUSPENSION_TTL_TICKS),))

    assert 1 not in PaidInformationTransactionSystem.enforce(_state(body), StateUpdate()).entity_updates


def _old_dump(monkeypatch, state):
    """``state`` as a build wrote it whose open questions still had ``seeking_project_id``."""
    fields = [f.name for f in dataclasses.fields(UnknownFact)] + ["seeking_project_id"]
    with monkeypatch.context() as m:
        m.setattr(UnknownFact, "__getstate__", lambda self: [None if n == "seeking_project_id" else getattr(self, n) for n in fields])
        payload, schema = dump_with_schema(state)
    schema = {k: list(v) for k, v in schema.items()}
    schema[class_key(UnknownFact)] = fields
    return payload, schema


def test_an_old_save_with_three_stuck_projects_loads_and_they_end_at_the_next_decision(monkeypatch) -> None:
    stuck = tuple(_asking(created=10 + i, project_id=f"info_seek_{i}") for i in range(3))
    payload, schema = _old_dump(monkeypatch, _state(_body(knows=(), projects=stuck), providers=()))
    check_schema(schema)
    loaded = fill_missing_fields(load_payload(payload, schema))
    body = loaded.entities[1]
    assert body.self_model.knowledge.unknowns[SUBJECT].priority == 0.7

    update = StrategicIntelligenceSystem.evaluate_strategic_intent_with_expiry(loaded, body)

    ended = {p.id: p.ended_by for p in update.projects_add_or_update if p.kind == ProjectKind.INFORMATION_SEEKING}
    assert ended == {p.id: ProjectEnd.NOBODY_TO_ASK for p in stuck}

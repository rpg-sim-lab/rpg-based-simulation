from __future__ import annotations

from dataclasses import replace

from src.core.models.social import CreatureCard
from src.core.strategic import ContractState, ProjectState, SourceTrustEntry
from tests.helpers.entities import make_hero


def make_social_actor(
    entity_id: int = 1,
    *,
    gold: int = 10,
    trust_target_id: int | None = None,
    trust: float | None = None,
    sentiment_target_id: int | None = None,
    sentiment: float | None = None,
    betrayal_count: int | None = None,
    **kwargs,
):
    cards: dict[int, CreatureCard] = {}

    if trust_target_id is not None and trust is not None:
        cards[trust_target_id] = CreatureCard(subject_id=trust_target_id, trust=trust)

    if sentiment_target_id is not None and sentiment is not None:
        held = cards.get(sentiment_target_id, CreatureCard(subject_id=sentiment_target_id))
        cards[sentiment_target_id] = replace(held, feeling=sentiment, familiarity=0.5)

    return make_hero(
        entity_id,
        gold=gold,
        cards=list(cards.values()) if cards else None,
        betrayal_count=betrayal_count,
        **kwargs,
    )


def with_project(entity, project: ProjectState, *, current: bool = True):
    from tests.helpers.entities import with_strategic

    projects = dict(entity.strategic.projects)
    projects[project.id] = project

    changes = {"projects": projects}
    if current:
        changes["current_project_id"] = project.id

    return with_strategic(entity, **changes)


def with_contract(entity, contract: ContractState):
    from tests.helpers.entities import with_strategic

    contracts = dict(entity.strategic.contracts)
    contracts[contract.id] = contract
    return with_strategic(entity, contracts=contracts)


def with_source_trust(entity, source_id: int, entry: SourceTrustEntry):
    from tests.helpers.entities import with_strategic

    source_trust = dict(entity.strategic.source_trust)
    source_trust[source_id] = entry
    return with_strategic(entity, source_trust=source_trust)
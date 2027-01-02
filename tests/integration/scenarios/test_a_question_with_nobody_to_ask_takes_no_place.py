"""A body with an open question starts asking only when it knows somebody it could ask (real kernel).

The scene: a hungry body with coin and an inn it knows. With the question and nobody to ask it must eat on the same tick as the same body without the question;
with a known informant it asks once, gets its answer and does not ask again."""
from __future__ import annotations

from dataclasses import replace
from typing import Dict, Optional, Tuple

import pytest

from src.content.perception_settings import perception_settings
from src.core.builder import V2EntityBuilder
from src.core.cognition import KnownPlace
from src.core.models.social import CreatureCard
from src.core.self_model import KnowledgeModelComponent, SelfModelBundle, UnknownFact
from src.core.state import AuthoritativeState, BuildingState
from src.core.strategic import ProjectEnd, ProjectKind, ProjectState, ProjectStatus
from src.domains.information.providers import (
    InformationProviderArchetype,
    InformationProviderState,
)
from src.engine.executor import LocalSequentialExecutor
from src.engine.known_places import building_sign, with_known_places
from src.engine.service_prices import EAT_PRICE_GOLD
from tests.helpers.entities import with_social
from tests.helpers.scenario import ExecutorFactory, scenario_kernel

SUBJECT = "material.moon_resin.source"
SEEKER, INFORMANT, INN = 1, 2, 100
TICKS = 150  # shorter than the quiet spell, so a second asking inside the run would be a broken rule


def _state(kind: str, question: bool, knows_informant: bool) -> AuthoritativeState:
    body = (V2EntityBuilder(SEEKER).kind(kind).location(0.0, 0.0).biological(hunger=60.0)
            .inventory(gold=EAT_PRICE_GOLD + 50).combat(readiness=100.0).build())
    if question:
        knowledge = KnowledgeModelComponent(unknowns={SUBJECT: UnknownFact(subject=SUBJECT, reason="lead_contradicted", priority=0.7)})
        body = replace(body, self_model=SelfModelBundle(knowledge=knowledge))
    if knows_informant:
        body = with_social(body, cards=[CreatureCard(subject_id=INFORMANT)])
    informant = V2EntityBuilder(INFORMANT).kind("human").location(30.0, 30.0).combat(readiness=100.0).build()
    inn = BuildingState(id=INN, kind="inn", position=(5.0, 5.0))
    provider = InformationProviderState(entity_id=INFORMANT, archetype=InformationProviderArchetype.ELDER)
    state = AuthoritativeState(tick=0, seed=42, world_time=0, entities={SEEKER: body, INFORMANT: informant}, buildings={INN: inn},
                               building_tiles={(5, 5): "inn"}, information_providers={INFORMANT: provider})
    place = KnownPlace(f"building:{INN}", inn.kind, inn.position, 0, building_sign(state, inn, perception_settings()))
    return replace(state, entities={**state.entities, SEEKER: with_known_places(body, [place], 8)})


def _run(kind: str, question: bool, knows_informant: bool, executor: Optional[ExecutorFactory] = LocalSequentialExecutor) -> Tuple[Optional[int], Dict[str, ProjectState]]:
    """The first tick the seeker's hunger fell, and every asking project it held during the run, by id."""
    kernel = scenario_kernel(_state(kind, question, knows_informant), executor=executor)
    asked: Dict[str, ProjectState] = {}
    fed: Optional[int] = None
    try:
        hunger = kernel.state.entities[SEEKER].biological.hunger
        for _ in range(TICKS):
            kernel.tick_once()
            body = kernel.state.entities[SEEKER]
            asked.update({p.id: p for p in body.strategic.projects.values() if p.kind == ProjectKind.INFORMATION_SEEKING})
            if fed is None and body.biological.hunger < hunger - 5.0:
                fed = kernel.state.tick
            hunger = body.biological.hunger
    finally:
        kernel.shutdown()
    return fed, asked


@pytest.mark.parametrize("kind", ["human", "goblin"])
def test_a_question_with_nobody_to_ask_takes_no_place_and_delays_no_meal(kind: str) -> None:
    fed, asked = _run(kind, question=True, knows_informant=False)
    control, _ = _run(kind, question=False, knows_informant=False)

    assert asked == {}
    assert control is not None and fed == control


@pytest.mark.parametrize("executor", [LocalSequentialExecutor, None], ids=["sequential", "the profile's own"])
@pytest.mark.parametrize("kind", ["human", "goblin"])
def test_with_a_known_informant_the_body_asks_once_and_gets_its_answer(kind: str, executor: Optional[ExecutorFactory]) -> None:
    _, asked = _run(kind, question=True, knows_informant=True, executor=executor)

    (project,) = asked.values()
    assert (project.status, project.ended_by) == (ProjectStatus.COMPLETED, ProjectEnd.ANSWERED)

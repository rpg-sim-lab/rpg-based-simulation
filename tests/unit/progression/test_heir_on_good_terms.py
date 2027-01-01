"""A creature the dead body held a feeling below ``heir_feeling_min`` about does not inherit, chosen or named beforehand (Bible ch05, Succession, divergence 2.359)."""
from __future__ import annotations

from dataclasses import replace
from typing import Optional

import pytest

from src.content.creature_card_settings import creature_card_settings
from src.core.builder import V2EntityBuilder
from src.core.models.social import CreatureCard
from src.core.state import AuthoritativeState, EntityState, InventoryComponent
from src.core.strategic import BlockerState
from src.core.updates import StateUpdate
from src.systems.lifecycle_systems import lifecycle
from src.systems.lifecycle_systems.lifecycle import LifecycleSystem
from tests.helpers.entities import with_social

pytestmark = [pytest.mark.domain("progression"), pytest.mark.level("unit")]

DEAD, BEST, OTHER = 1, 2, 3
STEP = 0.01


def _limit() -> float:
    return creature_card_settings().heir_feeling_min


def _body(entity_id: int, *, heir: Optional[int] = None, dies: bool = False) -> EntityState:
    body = V2EntityBuilder(entity_id).location(float(entity_id), 0.0).lifecycle(active=True, age_ticks=100 if dies else 0, max_age_ticks=100, heir_entity_id=heir).build()
    return replace(body, inventory=InventoryComponent(gold=5 if dies else 0))


def _state(*cards: CreatureCard, heir: Optional[int] = None) -> AuthoritativeState:
    dead = with_social(_body(DEAD, heir=heir, dies=True), cards=list(cards))
    nemesis = BlockerState(id="nemesis_99", kind="nemesis", subject="99", severity=1.0)
    dead = replace(dead, strategic=replace(dead.strategic, blockers={nemesis.id: nemesis}))
    return AuthoritativeState(tick=100, seed=42, entities={b.id: b for b in (dead, _body(BEST), _body(OTHER))})


def _card(subject_id: int, feeling: Optional[float], familiarity: float = 0.5) -> CreatureCard:
    return CreatureCard(subject_id=subject_id, feeling=feeling, familiarity=familiarity)


def _heir_and_paid(state: AuthoritativeState) -> "tuple[Optional[int], list[int]]":
    """The heir the death sets (the named one when it sets none), and who is given the estate."""
    refined = LifecycleSystem.resolve_lifecycle(state, StateUpdate())
    chosen = refined.entity_updates[DEAD].lifecycle.heir_entity_id_set
    paid = [i for i, upd in sorted(refined.entity_updates.items()) if upd.resource_transfers]
    return chosen, paid


@pytest.mark.parametrize("offset, inherits", ((-STEP, False), (0.0, True), (STEP, True)), ids=("below", "at", "above"))
def test_the_limit_itself_may_inherit(offset: float, inherits: bool) -> None:
    """A feeling below the limit bars; the limit itself and above do not."""
    chosen, paid = _heir_and_paid(_state(_card(BEST, _limit() + offset)))
    assert (chosen, paid) == ((BEST, [BEST]) if inherits else (None, []))


def test_the_next_on_good_terms_inherits_before_a_better_scored_creature_on_bad_terms() -> None:
    """The score does not lift a barred creature over one on good terms."""
    chosen, paid = _heir_and_paid(_state(_card(BEST, _limit() - STEP, familiarity=1.0), _card(OTHER, _limit() + STEP, familiarity=0.1)))
    assert (chosen, paid) == (OTHER, [OTHER])


def test_the_limit_is_read_from_data(monkeypatch: pytest.MonkeyPatch) -> None:
    """Another limit in the settings gives another answer on the same state."""
    state = _state(_card(BEST, _limit() + STEP))
    assert _heir_and_paid(state)[0] == BEST
    raised = replace(creature_card_settings(), heir_feeling_min=_limit() + 2 * STEP)
    monkeypatch.setattr(lifecycle, "creature_card_settings", lambda: raised)
    assert _heir_and_paid(state)[0] is None


def test_who_does_not_inherit_gets_no_feud_and_no_dying_wish() -> None:
    """Both follow the heir."""
    barred = LifecycleSystem.resolve_lifecycle(_state(_card(BEST, _limit() - STEP)), StateUpdate())
    assert BEST not in barred.entity_updates
    control = LifecycleSystem.resolve_lifecycle(_state(_card(BEST, _limit())), StateUpdate()).entity_updates[BEST]
    assert control.cognition_bundle_set is not None and control.strategic.blockers_add_or_update


def test_a_named_heir_on_bad_terms_is_passed_over_for_the_next_on_good_terms() -> None:
    """Being named beforehand does not lift the bar."""
    chosen, paid = _heir_and_paid(_state(_card(BEST, _limit() - STEP), _card(OTHER, _limit()), heir=BEST))
    assert (chosen, paid) == (OTHER, [OTHER])


def test_a_named_heir_on_bad_terms_with_nobody_else_leaves_the_goods_with_the_body() -> None:
    """Nothing moves."""
    chosen, paid = _heir_and_paid(_state(_card(BEST, _limit() - STEP), heir=BEST))
    assert (chosen, paid) == (None, [])


@pytest.mark.parametrize("cards", ((), (_card(BEST, None),)), ids=("no_card", "no_feeling"))
def test_a_named_heir_the_body_holds_no_feeling_about_inherits(cards: "tuple[CreatureCard, ...]") -> None:
    """No card, or a card without a feeling, is not bad terms."""
    chosen, paid = _heir_and_paid(_state(*cards, heir=BEST))
    assert (chosen, paid) == (None, [BEST]), "the named one stays as it was named"

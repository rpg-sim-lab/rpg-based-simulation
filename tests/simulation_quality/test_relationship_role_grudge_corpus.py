"""Idea 22 (Relationship Roles) corpus proof (TCK-20260906-CORPUS-TEST-ZERO-NEW-WORLD-ASSERTIONS).

CORRECTION, found during Investigate: a repeated-grudge sequence (>= 3.0) does NOT write
the card's `role` (`RelationshipRole`: NEUTRAL/FRIEND/RIVAL) -- `SocialBondUpdate.role_set` has
no production writer in `src/`. The classification at the grudge>=3.0 threshold is
`SocialMemoryService.check_nemesis_promotion()` (src/systems/social_systems/memory.py),
which names the offending entity id for the card's `sworn_enemy` mark -- a different field than
`role`. This test exercises that mechanism instead of the ticket's own `role` framing.
"""
from __future__ import annotations

from src.core.models.social import CreatureCard, SocialComponent
from src.core.state import EntityState
from src.systems.social_systems.memory import SocialMemoryService


def _holding(card: CreatureCard) -> SocialComponent:
    return SocialComponent(cards={card.subject_id: card})


def test_repeated_grudge_at_or_above_3_promotes_to_nemesis():
    social = _holding(CreatureCard(subject_id=7, grudge=3.0))
    entity = EntityState(id=1, kind="citizen", social=social)

    update = SocialMemoryService.check_nemesis_promotion(entity)

    assert update is not None, "grudge >= 3.0 must produce a real nemesis-promotion update"
    assert 7 in update.nemesis_promotion


def test_grudge_below_3_does_not_promote_to_nemesis():
    social = _holding(CreatureCard(subject_id=7, grudge=2.9))
    entity = EntityState(id=1, kind="citizen", social=social)

    update = SocialMemoryService.check_nemesis_promotion(entity)

    assert update is None, "grudge below 3.0 must not promote a nemesis (regression guard)"


def test_already_promoted_nemesis_is_not_re_promoted():
    social = _holding(CreatureCard(subject_id=7, grudge=4.0, sworn_enemy=True))
    entity = EntityState(id=1, kind="citizen", social=social)

    update = SocialMemoryService.check_nemesis_promotion(entity)

    assert update is None, "an existing sworn enemy must not be re-promoted"

"""A species entry only raises how a faction rates a body: an enemy by alignment is still fought from more than 5 tiles (CONFLICT-03).

Two bodies alone on open ground by day, 7 tiles apart, no blow yet. Neither faction of the subject's side has a label for the other, so the alignment
fallback rates the pair. A contextual species entry also covers the two species. The subject is the side whose faction declares a perspective: the
other side was already hostile to it, because it declares nothing and goes by alignment alone.
MAIN     a cult's body (alignment "invader", so an enemy): the subject chooses the fight while still more than 5 tiles away.
CONTROL  the same body in the spirit court (alignment "neutral"): the species entry raises it to "threat" only, and nobody is fought from that far.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content_semantics.faction import get_faction_semantics_service
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, RegionState
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.scenario import run_with_control

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("mechanic_scenario")]

START = 117  # just before the bodies' goal pass
TICKS = 25  # more than one goal pass (every 20 ticks)
APART = 7.0
CONTEXTUAL_TILES = 5
OTHER, SUBJECT = 1, 2  # the subject's goal pass comes first, before the other has closed the distance
NEUTRAL_COURT = "spirit_court"
# subject (species, faction), the other's species, the other's cult
PAIRS = {
    "a_lizardfolk_of_the_swamp_and_a_cult_human": (("lizardfolk", "swamp_tribe"), "human", "moon_cult"),
    "a_merchant_and_a_cult_dragonkin": (("human", "merchant_league"), "dragonkin", "dragon_cult"),
}


def _body(eid, species, faction_id, x):
    bucket = get_faction_semantics_service().get_legacy_faction_bucket(faction_id)
    return (V2EntityBuilder(eid).kind(species).location(x, 20.0).identity(faction=bucket, properties={"species_id": species, "faction_id": faction_id})
            .lifecycle(active=True).inventory(gold=0).combat(hp=100, max_hp=100, atk=10, attack_range=1, alive=True, readiness=100.0).build())


def _state(subject, other_species, other_faction):
    bodies = {OTHER: _body(OTHER, other_species, other_faction, 20.0 + APART), SUBJECT: _body(SUBJECT, *subject, 20.0)}
    return AuthoritativeState(tick=START, seed=42, entities=bodies, world_time=DAY_WORLD_TIME,
                              regions={"field": RegionState(id="field", name="Field", bounds=(0, 0, 60, 60))})


def _chose_the_fight(state):
    return any(project.kind == "combat_engage" for project in state.entities[SUBJECT].strategic.projects.values())


def _apart(state):
    (ax, ay), (bx, by) = state.entities[OTHER].navigation.position, state.entities[SUBJECT].navigation.position
    return abs(ax - bx) + abs(ay - by)


@pytest.mark.parametrize("subject, other_species, cult", PAIRS.values(), ids=PAIRS)
def test_a_contextual_species_entry_does_not_make_an_enemy_wait_for_close_range(subject, other_species, cult):
    def check_setup(state, arm):
        other = state.entities[OTHER].identity.properties
        assert other["faction_id"] == (cult if arm == "treatment" else NEUTRAL_COURT) and other["species_id"] == other_species
        assert _apart(state) == APART > CONTEXTUAL_TILES and not _chose_the_fight(state)
        return True

    def in_the_court(state):
        return replace(state, entities={**state.entities, OTHER: _body(OTHER, other_species, NEUTRAL_COURT, 20.0 + APART)})

    result = run_with_control(lambda: _state(subject, other_species, cult), ticks=TICKS, check_setup=check_setup, until=_chose_the_fight,
                              observe=lambda s: (_chose_the_fight(s), _apart(s)), stage_treatment=lambda s: s, stage_control=in_the_court)

    chose, apart = result.treatment.observed
    assert chose and apart > CONTEXTUAL_TILES, f"an enemy of alignment is fought from beyond {CONTEXTUAL_TILES} tiles: {(chose, apart)}"
    assert result.control.observed == (False, APART), "a threat by species is not fought from that far"

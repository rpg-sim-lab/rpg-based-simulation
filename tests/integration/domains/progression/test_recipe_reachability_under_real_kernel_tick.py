"""
tests/integration/domains/progression/test_recipe_reachability_under_real_kernel_tick.py

A recipe learned through a real Kernel.tick_once() is reported as `recipe_learned` and resolves in the live registry
(TCK-20260904-RECIPE-CATALOG-NAMESPACE-BRIDGE: the ids the blacksmith system writes are the ids
src/core/registries.py::RecipeRegistry knows, which PossessionUnderstandingService reads).

The scene is built by hand. Compiled worlds have no `building_tiles`, and the learning step of the blacksmith system reads only that map,
so no body learns this way in the game today (TCK-20261007-SHOP-AND-BLACKSMITH-TOWN-PATHS-NEVER-RAN-IN-A-COMPILED-WORLD). This test proves
the learn-and-report path, not that a world reaches it.
"""
from src.config.profiles import PROD_SMALL
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole
from src.core.registries import RecipeRegistry
from src.core.state import AuthoritativeState, RegionState
from src.domains.progression.possession import PossessionUnderstandingService
from src.engine.kernel import Kernel
from src.observability.event_extractor import EventExtractor
from src.platform.rng import DeterministicRNG

_SMITHY = (5, 5)
_AT_SMITHY, _ELSEWHERE = 1, 2


def _citizen(entity_id, x, y):
    return (
        V2EntityBuilder(entity_id)
        .kind("citizen")
        .location(x, y)
        .identity(role=EntityRole.CITIZEN)
        .combat(readiness=100.0)
        .build()
    )


def test_recipes_learned_at_a_smithy_are_reported_and_resolve_in_the_live_registry():
    # kind="TOWN": the default "FOREST" lets the spawn service seed a monster beside the two citizens.
    state = AuthoritativeState(
        tick=0, seed=42, world_time=0,
        entities={_AT_SMITHY: _citizen(_AT_SMITHY, 5.0, 5.0), _ELSEWHERE: _citizen(_ELSEWHERE, 15.0, 15.0)},
        regions={"town": RegionState(id="town", name="Town", bounds=(0, 0, 20, 20), kind="TOWN")},
        building_tiles={_SMITHY: "blacksmith"},
    )
    kernel = Kernel(
        profile=PROD_SMALL, state=state, rng=DeterministicRNG(state.seed),
        flags={"audit_mode": True, "no_frame_pacing": True, "no_replay": True},
    )
    gained: set[tuple[int, str]] = set()
    try:
        extractor = EventExtractor()
        prior = kernel.state
        for _ in range(5):
            kernel.tick_once()
            now = kernel.state
            gained = {
                (eid, recipe_id)
                for eid, body in now.entities.items()
                if eid in prior.entities
                for recipe_id in set(body.identity.known_recipes) - set(prior.entities[eid].identity.known_recipes)
            }
            reported = {
                (event.entity_id, event.payload["recipe_id"])
                for event in extractor.extract(prior, now, None, mode=None)
                if event.event_type == "recipe_learned"
            }
            assert reported == gained, f"tick {now.tick}: the recipe_learned events are not the recipes the bodies gained"
            prior = now
            if gained:
                break
    finally:
        kernel.shutdown()

    assert {eid for eid, _ in gained} == {_AT_SMITHY}, "only the body on the smithy tile learns"
    assert not kernel.state.entities[_ELSEWHERE].identity.known_recipes
    for _, recipe_id in gained:
        assert RecipeRegistry.contains(recipe_id), f"the live registry does not know the learned recipe {recipe_id!r}"
    # Must not raise on the set the real run wrote, not only on hand-picked ids.
    PossessionUnderstandingService.evaluate(kernel.state.entities[_AT_SMITHY], kernel.state)

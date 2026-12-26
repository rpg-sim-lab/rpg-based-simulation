"""A smith visit that files crafting blockers keeps what the strategic pass already staged for the body.

TCK-20261226-A-MATERIAL-BLOCKER-NAMES-AN-ITEM-THE-BODY-REALLY-NEEDS. Nothing live sets a crafting target, so this is a unit test."""
from dataclasses import replace

from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState
from src.core.strategic import BlockerState
from src.core.updates import EntityUpdate, StateUpdate, StrategicUpdate
from src.engine.blacksmith import BlacksmithSystem


def test_crafting_blockers_are_added_to_the_staged_strategic_update():
    recipe_id = next(iter(BlacksmithSystem.RECIPES))
    body = V2EntityBuilder(1).kind("human").location(0, 0).lifecycle(active=True).build()
    body = replace(body, identity=replace(body.identity, craft_target=recipe_id, known_recipes={recipe_id}))
    state = AuthoritativeState(entities={1: body}, tick=1, seed=1, building_tiles={(0, 0): "blacksmith"})
    staged = StrategicUpdate(blockers_add_or_update=[BlockerState(id="b_staged", kind="access", subject="(4.0, 4.0)")],
                             current_project_id_set="p1")

    refined = BlacksmithSystem.enforce(state, StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, strategic=staged)}))

    strategic = refined.entity_updates[1].strategic
    ids = [b.id for b in strategic.blockers_add_or_update]
    assert ids[0] == "b_staged"
    assert len(ids) > 1  # the crafting blockers are there too
    assert strategic.current_project_id_set == "p1"

from src.core.builder import V2EntityBuilder
from src.core.models.inventory import ItemStack
from src.core.state import AuthoritativeState
from src.core.updates import StateUpdate
from src.systems.strategic_systems.redirection import StrategicRedirectionSystem


def _entity_with_items(entity_id: int, x: float, y: float):
    return (
        V2EntityBuilder(entity_id)
        .kind("hero")
        .location(x, y)
        .combat(hp=100, max_hp=100, alive=True, readiness=100.0)
        .lifecycle(active=True)
        .inventory(items=[ItemStack(item_id="iron_ore", quantity=1)])
        .build()
    )


def test_redirection_enforce_sends_no_loaded_body_to_town():
    """A body that carries goods and has no goal is written no walk (TCK-20261225-A-BODY-WITH-GOODS-AND-NO-GOAL-IS-WALKED-TO-THE-NEAREST-TOWN)."""
    entity = _entity_with_items(1, 70.0, 70.0)
    # (9 + 1) % 10 == 0 under the default strategic_intelligence cadence, so the pass runs for this body on this tick.
    state = AuthoritativeState(tick=9, seed=1, entities={1: entity}, town_tiles={(10, 10), (60, 60)}, town_center=(10.0, 10.0))

    update = StrategicRedirectionSystem.enforce(state, StateUpdate()).entity_updates.get(1)

    assert update is None or (update.navigation is None and update.interaction is None), update

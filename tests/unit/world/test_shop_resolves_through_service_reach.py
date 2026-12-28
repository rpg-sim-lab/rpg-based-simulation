"""TCK-20261007-SHOP-AND-BLACKSMITH-TOWN-PATHS-NEVER-RAN-IN-A-COMPILED-WORLD (shop half): `ShopSystem.enforce` found its shop through
`state.building_tiles`, which is empty in every compiled world, so the auto-sell and the buy price floor never ran. The shop is now found
through `service_reach` (a subject on a shop tile or orthogonally beside one is at the shop), and a purchase is priced by MarketSystem
(Bible 03 section 4)."""
from dataclasses import replace

from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, BuildingState, InventoryComponent, ItemStack
from src.core.updates import EntityUpdate, StateUpdate
from src.engine.shop import ShopSystem
from src.systems.economy_systems.market import MarketSystem
from src.town.shop import ShopService, shop_at


def _world(entity_pos, shop_gold=0, shop_stock=()):
    shop = BuildingState(id=10, kind="shop", position=(5.0, 5.0), functional=True,
                         inventory=InventoryComponent(gold=shop_gold, items=list(shop_stock)))
    ent = V2EntityBuilder(1).kind("worker").location(*entity_pos).inventory(gold=0).social(public_reputation=0.0).build()
    ent = replace(ent, inventory=replace(ent.inventory, items=[ItemStack("wood", 3)]))
    state = AuthoritativeState(tick=1, seed=1, entities={1: ent}, buildings={10: shop})  # building_tiles stays empty, as in a compiled world
    return state, ent


def _enforce(state, ent):
    update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, new_position=ent.navigation.position)})
    return ShopSystem.enforce(state, update).entity_updates[1]


def test_standing_beside_the_shop_sells_nothing(): 
    """Selling is a chosen act (the SELL action); the shop system no longer sells for whoever is beside it."""
    state, ent = _world((5.0, 6.0), shop_gold=1000)
    assert not [t for t in _enforce(state, ent).resource_transfers if t.source_kind == "SHOP_SELL"]


def test_a_purchase_is_priced_by_market_system():
    state, ent = _world((5.0, 6.0), shop_gold=0, shop_stock=[ItemStack("iron_ore", 10)])
    ent = replace(ent, inventory=replace(ent.inventory, gold=1000))
    state = replace(state, entities={1: ent})
    update = ShopService.buy_item(ent, "iron_ore", 2, state)
    (buy,) = update.entity_updates[1].resource_transfers
    assert buy.gold_cost == MarketSystem.calculate_price(state, state.buildings[10], "iron_ore", is_buy=True) * 2


def _two_shops(entity_pos, far_functional=True):
    """The first shop in the list is far from the body; the second is the one it stands at."""
    far = BuildingState(id=10, kind="shop", position=(20.0, 20.0), functional=far_functional,
                        inventory=InventoryComponent(gold=1000, items=[ItemStack("iron_ore", 10)]))
    near = replace(far, id=11, position=(5.0, 5.0), functional=True)
    ent = V2EntityBuilder(1).kind("worker").location(*entity_pos).inventory(gold=1000).social(public_reputation=0.0).build()
    ent = replace(ent, inventory=replace(ent.inventory, items=[ItemStack("iron_ore", 3)]))
    return AuthoritativeState(tick=1, seed=1, entities={1: ent}, buildings={10: far, 11: near}), ent


def test_a_body_buys_and_sells_at_the_shop_it_stands_at_not_the_first_in_the_list():
    state, ent = _two_shops((5.0, 6.0))
    (buy,) = ShopService.buy_item(ent, "iron_ore", 1, state).entity_updates[1].resource_transfers
    (sell,) = ShopService.sell_item(ent, "iron_ore", 1, state).entity_updates[1].resource_transfers
    assert (buy.source_id, sell.source_id) == (11, 11)
    assert buy.gold_cost == MarketSystem.calculate_price(state, state.buildings[11], "iron_ore", is_buy=True)
    assert sell.gold_delta == MarketSystem.calculate_price(state, state.buildings[11], "iron_ore", is_buy=False)


def test_the_nearer_of_two_reached_shops_serves_then_the_lower_id():
    state, ent = _two_shops((5.0, 6.0))
    beside = replace(state.buildings[11], id=12, position=(5.0, 7.0))   # as near as shop 11
    nearer = replace(state.buildings[11], id=13, position=(5.0, 6.0))
    assert shop_at(ent, [beside, state.buildings[11]]).id == 11
    assert shop_at(ent, [beside, state.buildings[11], nearer]).id == 13


def test_a_body_at_no_shop_neither_buys_nor_sells():
    state, ent = _two_shops((12.0, 12.0))
    assert ShopService.buy_item(ent, "iron_ore", 1, state) is None
    assert ShopService.sell_item(ent, "iron_ore", 1, state) is None

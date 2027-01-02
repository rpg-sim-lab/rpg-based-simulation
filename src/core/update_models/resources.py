from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional, Tuple, TYPE_CHECKING, Any

if TYPE_CHECKING:
    from src.core.models.inventory import ItemStack
    from src.core.updates import (
        BiologicalUpdate, AttributeUpdate, IdentityUpdate, 
        CombatUpdate, StrategicUpdate, EquipmentUpdate, RewardUpdate
    )

@dataclass(frozen=True, slots=True)
class XpGrantTerm:
    """One opponent's share of a combat XP grant (TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES): the opponent, its level and
    species power band as read for the grant, the clamped level and band factors, and the base (fight_xp_base or kill_xp_bonus) they multiply. Recomputes the grant."""
    opponent_id: int
    opponent_level: int
    opponent_band: Optional[str]
    level_factor: float
    band_factor: float
    base: int


@dataclass(frozen=True, slots=True)
class XpGrant:
    """How a combat XP grant was computed: ``kind`` is "FIGHT" (a fight survived) or "KILL" (the kill bonus); ``amount`` = round half up of
    min(sum(base x level_factor x band_factor), factor_sum_cap x base), at least 1 when that total is above 0 (src/progression/combat_xp.py).
    ``factor_sum_cap`` is the fight_xp_max_factor_sum in force on a FIGHT grant (None = no cap) and always None on a KILL grant; every term carries the
    same base, so the amount recomputes from the terms and the cap. Carried on the ResourceTransferIntent so every XP point traces to its grant. Per tick
    only, never checkpointed."""
    kind: str
    terms: Tuple[XpGrantTerm, ...]
    amount: int
    factor_sum_cap: Optional[float] = None


@dataclass(frozen=True, slots=True)
class XpCredit:
    """XP one accepted transfer gave a body this tick, for observers: ``amount`` before any multiplier, the transfer's source kind, and the combat terms when it was
    a fight or kill grant (None for any other XP, such as a quest's). Per tick only: never applied to state."""
    amount: int
    source_kind: str
    grant: Optional[XpGrant] = None


@dataclass(frozen=True, slots=True)
class PurchaseNote:
    """What one accepted shop purchase or repair of this tick moved. Carried on the tick's ``StateUpdate`` for observability only: apply never reads it, so it is in no saved record and no hash.

    A repair has ``mended``, ``(slot, points)`` per piece, and no ``item_ids``; ``with_kit`` says a kit paid and no coin moved."""
    buyer_id: int
    item_ids: tuple
    coin_paid: int
    mended: tuple = ()
    with_kit: bool = False


@dataclass(frozen=True, slots=True)
class ResourceTransferIntent:
    """
    Proposed atomic transfer between a world source and an entity.
    Used by ResourceTransactionResolver to enforce conservation laws.
    VERIFIED v2: ResourceTransferIntent
    """
    source_id: str | int
    source_kind: str # "NODE", "GROUND_ITEM", "CORPSE", "CRAFTING", "SHOP_BUY", "SHOP_SELL"
    items_add: List[ItemStack] = field(default_factory=list)
    items_remove: List[ItemStack] = field(default_factory=list)
    gold_delta: int = 0
    gold_cost: int = 0
    price_multiplier: float = 1.0
    xp_reward: int = 0
    transfer_kind: str = "AUTO" # "HARVEST", "LOOT", "PICKUP", "CRAFT", "BUY", "SELL"
    transaction_id: Optional[str] = None
    group_id: Optional[str] = None
    is_group_required: bool = True
    # Contingent updates (applied only on transaction success)
    biological_upd: Optional[BiologicalUpdate] = None
    attributes_upd: Optional[AttributeUpdate] = None
    identity_upd: Optional[IdentityUpdate] = None
    combat_upd: Optional[CombatUpdate] = None
    strategic_upd: Optional[StrategicUpdate] = None
    equipment_upd: Optional[EquipmentUpdate] = None
    reward_upd: Optional[RewardUpdate] = None
    # An inn bed's readiness (decision 73: nothing is free): contingent like the updates above, so a rejected or rolled-back payment grants none of it.
    readiness_delta: float = 0.0
    # Decision 73, ATOMIC inn law: the service is the full price or nothing, so one with NO payee (`conservation.is_no_payee`) is refused (PAYEE_MISSING), not delivered free.
    # Set only by the ATOMIC service builders (the inn meal, the bed); every other fee and service keeps the debit-0-and-count behaviour.
    requires_payee: bool = False
    # EXCH-02: a faction treasury as a purse in this transfer. `treasury_gold` is the share of the receiver's proceeds (a sale or a wage) paid
    # to the treasury of `treasury_faction` (the tax). When `treasury_pays` is set, the treasury funds `gold_delta` instead of it being minted
    # (a reward): a short treasury pays nothing.
    treasury_faction: Optional[int] = None
    treasury_gold: int = 0
    treasury_pays: bool = False
    # A WAGE for a counted maintenance shift (EXCH-02, ruling 66): the transfer also counts the shift on the building, within what it still needs.
    maintenance_shift: bool = False
    # A COMBAT XP grant's terms (FIGHT_XP or KILL_REWARD): xp_reward == xp_grant.amount. None on every other transfer.
    xp_grant: Optional[XpGrant] = None

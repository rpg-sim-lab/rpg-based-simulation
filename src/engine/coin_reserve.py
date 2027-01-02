"""The coin a body keeps back before it spends on something it can do without: one number for every offer that asks."""
from __future__ import annotations

from typing import Optional

from src.content.coin_settings import coin_settings
from src.content.service_rows import inn_meal


def coin_reserve() -> Optional[int]:
    """The coin kept back. None means none is set, and then nothing that needs one is offered; the settings record always sets it."""
    return coin_settings().coin_reserve_meals * inn_meal().price

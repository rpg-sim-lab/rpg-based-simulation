"""The inn meal's price and relief as the tests read them: the values of its service row."""
from __future__ import annotations

from src.content.service_rows import inn_meal

EAT_PRICE_GOLD = inn_meal().price
INN_MEAL_HUNGER = inn_meal().hunger_relief

"""The bodies table, the early stop, and one short real fight."""
import pytest

from src.core.state import EntityState
from tools.rpg_measure.power_score.arena import decided_early, fight
from tools.rpg_measure.power_score.bodies import (
    RAISED_BASES,
    RAISED_STATS,
    bodies,
    sheet,
)

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("integration")]

FINAL_STATS = ("health", "attack", "defence", "quickness", "graze")


@pytest.fixture(scope="module", name="table")
def _table() -> dict[str, EntityState]:
    return bodies()


def test_thirty_names_and_each_raised_body_differs_in_one_stat(table: dict[str, EntityState]) -> None:
    """A raised body has one other final stat than its base."""
    assert len(table) == 30
    for base in RAISED_BASES:
        before = sheet(base, table[base])
        for stat in RAISED_STATS:
            after = sheet(f"{base}+{stat}", table[f"{base}+{stat}"])
            assert [key for key in FINAL_STATS if after[key] != before[key]] == [stat], (base, stat)
            if stat == "graze":
                assert after[stat] == pytest.approx(0.2)
            else:
                assert after[stat] == pytest.approx(before[stat] * 1.5, rel=0.05), (base, stat)


def test_levels_make_a_body_stronger(table: dict[str, EntityState]) -> None:
    """The game's level-up ran on the grown bodies; the arena fights without skills, so they hold none of those the levels taught."""
    for kind in ("human", "wolf", "goblin", "orc", "troll"):
        first, last = table[f"{kind}-1"], table[f"{kind}-10"]
        assert last.identity.evolution_level == 10
        assert last.combat.max_hp > first.combat.max_hp
        assert not last.identity.learned_skills


def test_a_pair_is_decided_early_only_by_a_clear_winner() -> None:
    """Four wins of one body with over half its health left, and nothing less."""
    row = {"a": "x", "b": "y", "winner": "x", "a_health": 0.8, "b_health": 0.0}

    assert decided_early([row] * 4)
    assert not decided_early([row] * 3)
    assert not decided_early([row] * 3 + [{**row, "winner": "y"}])
    assert not decided_early([row] * 3 + [{**row, "a_health": 0.3}])
    assert not decided_early([{**row, "winner": "limit"}] * 4)


@pytest.mark.parametrize("side", [0, 1], ids=["left", "right"])
def test_a_real_fight_ends_and_the_same_seed_gives_the_same_row(table: dict[str, EntityState], side: int) -> None:
    """Through the real kernel, both sides."""
    first, second = ("orc-5", table["orc-5"]), ("goblin-1", table["goblin-1"])

    row = fight(first, second, side, 1_000)

    print(f"FIGHT {row}")
    assert row["winner"] == "orc-5"
    assert row["a_damage"] > 0 and row["b_damage"] > 0, "both strike"
    assert row["marks"] == []
    assert fight(first, second, side, 1_000) == row

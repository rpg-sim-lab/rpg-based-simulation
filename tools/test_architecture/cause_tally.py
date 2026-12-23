"""Deaths of one cause record as a small table, shared by the nightly batch and the behaviour kit's death table. Standard library only.

The table is ``[cause, victim, killer, count]`` rows, victim and killer written as the record reader writes them (``species/culture``, ``none`` for no
killer). ``REMOVED`` rows stay in the table under their own cause: they are not deaths, and a caller that counts deaths leaves them out.
"""
from __future__ import annotations

from collections import Counter
from typing import Any, Dict, Iterable, List, Mapping, Optional

REMOVED = "REMOVED"
# Humans of this culture are not counted as townspeople: they are human by species only.
OUTSIDE_CULTURE = "bandit_company"


def who(side: Optional[Mapping[str, Any]]) -> str:
    return "none" if side is None else f"{side.get('species')}/{side.get('culture')}"


def species_of_name(name: str) -> str:
    return name.partition("/")[0]


def death_table(death_rows: Iterable[Mapping[str, Any]]) -> List[List[Any]]:
    counts = Counter((row["cause"], who(row), who(row.get("killer"))) for row in death_rows)
    return [[*key, count] for key, count in sorted(counts.items())]


def _sums(table: Iterable[List[Any]], column: int) -> Dict[str, int]:
    out: Counter = Counter()
    for row in table:
        out[row[column]] += row[3]
    return dict(sorted(out.items()))


def table_problems(table: List[List[Any]], reader_deaths: Mapping[str, Any]) -> List[str]:
    """Differences between the table and ``cause_record_reader.deaths`` on the same record; empty when they agree."""
    killers = {name: count for name, count in _sums(table, 2).items() if name != "none"}
    pairs = (
        ("total", sum(row[3] for row in table)),
        ("by_cause", _sums(table, 0)),
        ("by_victim", _sums(table, 1)),
        ("by_killer", killers),
    )
    return [f"{name}: table {mine} != reader {reader_deaths[name]}" for name, mine in pairs if mine != reader_deaths[name]]


def townspeople(body_rows: Iterable[Mapping[str, Any]], death_rows: Iterable[Mapping[str, Any]], ticks_per_day: int) -> Dict[str, int]:
    """Humans outside the bandit company: how many at tick 1, how many at the end (later arrivals included), their deaths on day 1, and the
    starting bandits still alive at the end of day 1."""
    humans = [row for row in body_rows if row["species"] == "human"]
    town = {row["eid"] for row in humans if row["culture"] != OUTSIDE_CULTURE}
    ended: Dict[int, int] = {}
    died: Dict[int, int] = {}
    for row in death_rows:
        ended.setdefault(row["eid"], row["tick"])
        if row["cause"] != REMOVED:
            died.setdefault(row["eid"], row["tick"])
    start = {row["eid"] for row in humans if row["tick"] <= 1}
    return {
        "start": len(start & town),
        "end": len(town - set(ended)),
        "day1_deaths": sum(1 for eid in town if died.get(eid, ticks_per_day + 1) <= ticks_per_day),
        "start_bandits_alive_day1": sum(1 for eid in start - town if ended.get(eid, ticks_per_day + 1) > ticks_per_day),
    }

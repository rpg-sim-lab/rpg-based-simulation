"""Deaths of one cause record as a small table, shared by the nightly batch and the behaviour kit's death table. Standard library only.

The table is ``[cause, victim, killer, count]`` rows, victim and killer written as the record reader writes them (``species/culture``, ``none`` for no
killer). ``REMOVED`` rows stay in the table under their own cause: they are not deaths, and a caller that counts deaths leaves them out.
"""
from __future__ import annotations

from collections import Counter
from typing import Any, Dict, Iterable, List, Mapping, Optional

REMOVED = "REMOVED"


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

"""The "How strong are they?" tables of the daily report, from the ``power`` block of each run of today's batch (``nightly_batch_power``),
all runs added together. No ``src`` import and no yaml. A run without the block is left out and counted; a number that is not there prints "–".
"""
from __future__ import annotations

from collections import Counter
from statistics import median
from typing import Any, Callable, Dict, List, Mapping, Sequence, Tuple

from tools.test_architecture.daily_report_town import NONE, percent
from tools.test_architecture.report_common import left_out_line

# ``Any`` below: cells of summary.json, a serialization boundary
Block = Mapping[str, Any]
TITLE = "### How strong are they?"
HELPED = "With helpers, all kinds"
GAPS = ("Under a fifth", "A fifth to double", "More than double")


def _table(title: str, heads: Sequence[str], rows: Sequence[Sequence[str]]) -> List[str]:
    lines = [f"**{title}**", "", "| " + " | ".join(heads) + " |", "|---" * len(heads) + "|"]
    return lines + ["| " + " | ".join(row) + " |" for row in rows] + [""]


def _sum(rows: Sequence[Sequence[int]]) -> List[int]:
    return [sum(column) for column in zip(*rows)] if rows else [0, 0, 0, 0]


def _began_row(name: str, counts: Sequence[int]) -> List[str]:
    total = sum(counts)
    return [name, f"{total:,}", *(percent((count, total)) if total else NONE for count in counts)]


def _began(blocks: Sequence[Block], order: Sequence[str], label_of: Callable[[str], str], fewest: int) -> List[str]:
    kinds: Dict[str, List[int]] = {}
    for block in blocks:
        for species, counts in block["began"].items():
            name = label_of(species)
            kinds[name] = _sum([kinds.get(name, [0, 0, 0, 0]), counts])
    rows = [_began_row(name, kinds[name]) for name in order if name in kinds]
    rows.append(_began_row(HELPED, _sum([block["began_helped"] for block in blocks])))
    out = _table("Who begins a fight against whom", ("Kind", "Fights begun", "Against a weaker one", "About equal", "Against a stronger one, up to twice",
                                                     "Against one more than twice as strong"), rows)
    watched = [(counts[3] / sum(counts), counts[3], name, sum(counts)) for name, counts in kinds.items() if sum(counts) >= fewest and counts[3]]
    if watched:
        _, count, name, total = max(watched)
        out += [f"Most often against one more than twice as strong: {name.lower()} ({count:,} of {total:,}).", ""]
    return out


def _winners(blocks: Sequence[Block]) -> List[str]:
    rows = []
    for index, gap in enumerate(GAPS):
        total, weaker = (sum(block["winners"][index][part] for block in blocks) for part in (0, 1))
        rows.append([gap, f"{total:,}", f"{percent((weaker, total))} ({weaker:,})" if total else NONE])
    out = _table("Does the stronger win? (one against one)", ("Gap between the two", "Fights with a winner", "Won by the weaker one"), rows)
    open_ended = sum(block["no_winner"] for block in blocks)
    return out + [f"{open_ended:,} more ended without a death. A weaker winner is no fault: wounds, tiredness, skills and flight decide too.", ""]


def _three(values: Sequence[int]) -> List[str]:
    return [f"{min(values):,}", f"{round(median(values)):,}", f"{max(values):,}"] if values else [NONE, NONE, NONE]


def _spread(blocks: Sequence[Block], order: Sequence[str], label_of: Callable[[str], str]) -> List[str]:
    bodies: Dict[str, List[Tuple[int, int]]] = {}
    for block in blocks:
        for species, pairs in block["scores"].items():
            bodies.setdefault(label_of(species), []).extend((level, value) for level, value in pairs)
    rows = []
    for name in order:
        found = bodies.get(name, [])
        levels = Counter(level for level, _ in found)
        level = min(levels, key=lambda one: (-levels[one], one)) if levels else None
        rows.append([name, f"{len(found):,}", *_three([value for _, value in found]), NONE if level is None else str(level),
                     *_three([value for at, value in found if at == level])])
    return _table("How strong bodies of one kind are at the end",
                  ("Kind", "Bodies", "Lowest", "Middle", "Highest", "Level most have", "Lowest there", "Middle there", "Highest there"), rows)


def _order(cells: Sequence[Block], blocks: Sequence[Block], label_of: Callable[[str], str]) -> List[str]:
    """The kinds as the growth table orders them: most creatures first, then by name."""
    creatures: Counter = Counter()
    for cell in cells:
        for species, counts in (((cell.get("activity") or {}).get("growth") or {}).get("kinds") or {}).items():
            creatures[label_of(species)] += counts[3]
    for block in blocks:
        for species in (*block["began"], *block["scores"]):
            creatures[label_of(species)] += 0
    return sorted(creatures, key=lambda name: (-creatures[name], name))


def lines(cells: Sequence[Block], label_of: Callable[[str], str], watch_fewest: int) -> List[str]:
    """The sub-section for the runs of today's batch."""
    head = [TITLE, ""]
    blocks = [block for cell in cells if (block := cell.get("power")) and "not_read" not in block]
    if not blocks:
        return head + ["Not measured: no run has these numbers.", ""]
    left_out = len(cells) - len(blocks)
    if left_out:
        head += [left_out_line(left_out, len(cells)), ""]
    order = _order(cells, blocks, label_of)
    weights = blocks[0]["weights"]
    judged, fights = (sum(block[name] for block in blocks) for name in ("judged", "fights"))
    foot = (f"<sub>A level-1 human is 100. The scores come from a test of melee fights without skills, magic or special gear (weights of "
            f"{weights['date']}, commit {weights['commit'][:9]}). In the first two tables health at that moment counts, which that test did not "
            f"check. Only fights that begin with a hit on an unhurt body can be judged: {judged:,} of {fights:,}.</sub>")
    return head + _began(blocks, order, label_of, watch_fewest) + _winners(blocks) + _spread(blocks, order, label_of) + [foot, ""]

"""The "Exploring and making" section of the daily report, from the ``explore`` block of each run of today's batch (``nightly_batch_explore``),
all runs added together. No ``src`` import and no yaml. A run without the block is left out and counted. It is information: no score, no limit.
"""
from __future__ import annotations

from statistics import median
from typing import Any, Callable, Dict, List, Mapping, Sequence, Set, Tuple

from tools.test_architecture.report_common import left_out_line

# ``Any`` below: cells of summary.json, a serialization boundary
Cells = Mapping[Tuple[str, int], Mapping[str, Any]]
Blocks = Mapping[Tuple[str, int], Mapping[str, Any]]
TITLE = "## Exploring and making"


def _share(part: int, whole: int) -> str:
    return f"{100 * part / whole:.0f}%" if whole else "–"


def _after(tick: int, per_day: int) -> str:
    if tick % per_day == 0:
        days = tick // per_day
        return f"{days} day{'' if days == 1 else 's'}"
    hours = 24 * tick / per_day
    return f"{hours:g} hour{'' if hours == 1 else 's'}"


def _curves(blocks: Blocks, per_day: int) -> List[str]:
    """Land visited and named places reached by each of the ticks, over the runs that lasted that long."""
    found: Dict[int, List[int]] = {}  # tick -> squares visited, squares, places reached, places, runs
    for block in blocks.values():
        reached = dict(block["reached_at"])
        for tick, visited in block["visited_at"]:
            sums = found.setdefault(tick, [0, 0, 0, 0, 0])
            for at, value in enumerate((visited, block["squares"], reached[tick], block["places"], 1)):
                sums[at] += value
    if not found:
        return []
    ticks = sorted(found)
    lines = ["| After | " + " | ".join(_after(tick, per_day) for tick in ticks) + " |", "|---" * (len(ticks) + 1) + "|",
             "| Land visited | " + " | ".join(_share(found[t][0], found[t][1]) for t in ticks) + " |",
             "| Named places reached | " + " | ".join(_share(found[t][2], found[t][3]) for t in ticks) + " |", ""]
    if any(found[tick][4] < len(blocks) for tick in ticks):
        lines += ["Some runs were shorter. A later column counts only the runs that lasted that long.", ""]
    return lines


def _kind_table(blocks: Blocks, label_of: Callable[[str], str]) -> List[str]:
    visited: Dict[str, int] = {}
    squares: Dict[str, int] = {}
    per_body: Dict[str, List[int]] = {}
    explorers: Set[str] = set()
    known = False
    for block in blocks.values():
        if "explorers" in block:
            known, explorers = True, explorers | set(block["explorers"])
        for species, kind in block["kinds"].items():
            visited[species] = visited.get(species, 0) + kind["visited"]
            squares[species] = squares.get(species, 0) + block["squares"]
            per_body.setdefault(species, []).extend(kind["per_body"])

    def rows(some: Sequence[str]) -> List[str]:
        return [f"| {label_of(s)} | {_share(visited[s], squares[s])} | {median(per_body[s]):g} | {max(per_body[s]):,} |"
                for s in sorted(some, key=lambda s: (-visited[s] / squares[s], label_of(s)))]

    lines = ["| Kind | Land visited | Squares per creature, middle | highest |", "|---|---|---|---|"]
    if not known:
        return lines + rows(list(visited)) + [""]
    curious = [species for species in visited if species in explorers]
    rest = [species for species in visited if species not in explorers]
    lines += rows(curious) + (["| **moved about** | | | |"] + rows(rest) if rest else [])
    return lines + ["", "The kinds above the line \"moved about\" are the ones that want to see new places.", ""]


def _world_table(blocks: Blocks) -> List[str]:
    worlds: Dict[str, Tuple[int, int]] = {}
    for (world, _), block in blocks.items():
        visited, squares = worlds.get(world, (0, 0))
        worlds[world] = (visited + block["visited"], squares + block["squares"])
    return ["| World | Land visited |", "|---|---|",
            *(f"| `{world}` | {_share(*worlds[world])} |" for world in sorted(worlds, key=lambda w: (worlds[w][0] / worlds[w][1], w))), ""]


def lines(cells: Cells, label_of: Callable[[str], str]) -> List[str]:
    """The section for the runs of today's batch."""
    head = [TITLE, ""]
    blocks = {key: block for key, cell in cells.items() if (block := (cell.get("activity") or {}).get("explore"))}
    if not blocks:
        return head + ["Land discovered: not measured, because no run has these numbers.", ""]
    left_out = len(cells) - len(blocks)
    if left_out:
        head += [left_out_line(left_out, len(cells)), ""]
    first_key = next(iter(blocks))
    visited = sum(block["visited"] for block in blocks.values())
    squares = sum(block["squares"] for block in blocks.values())
    curious = sum(block["curious_first"] for block in blocks.values())
    head += [f"By the end of the runs, creatures had visited {_share(visited, squares)} of the land (all runs added together). Of the {visited:,} "
             f"squares visited, {curious:,} ({_share(curious, visited)}) were first entered by a creature that was curious.", ""]
    head += _curves(blocks, cells[first_key]["ticks_per_day"])
    head += _kind_table(blocks, label_of) + _world_table(blocks)
    side = blocks[first_key]["square_tiles"]
    return head + [f"<sub>The land is cut into squares of {side} x {side} tiles. The square where a creature began does not count for it. A named "
                   "place (a building, or a place for food or material) is reached when a creature walks onto it or next to it. This is information "
                   "only: it is not part of the score.</sub>", ""]

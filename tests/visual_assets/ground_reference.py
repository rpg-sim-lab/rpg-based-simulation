"""A second implementation of the ground rules, which computes `visual_assets/ground/ground_test_values.json`.

Written from the rules in `docs/assets/pilot_terrain_m5_criteria.md` ("AM5-B") and the rule comments of `pickDetail.ts` and `terrainBorders.ts`, never by running the web code,
so that the test values can show a fault in it. The order, numbers and seed come from `visual_assets/ground/ground_rules.json`; the aliases from the bytes of `names.json`.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from visual_assets.store.catalog.registry import load_registry
from visual_assets.store.names import runtime_names_bytes

GROUND = Path(__file__).resolve().parents[2] / "visual_assets" / "ground"
RULES_PATH = GROUND / "ground_rules.json"
VALUES_PATH = GROUND / "ground_test_values.json"

# name: (dx, dy, quarter turn in degrees clockwise)
SIDES = {"N": (0, -1, 0), "E": (1, 0, 90), "S": (0, 1, 180), "W": (-1, 0, 270)}
# name: (dx, dy, turn, the two sides next to it)
CORNERS = {"NE": (1, -1, 0, "N", "E"), "SE": (1, 1, 90, "E", "S"), "SW": (-1, 1, 180, "S", "W"), "NW": (-1, -1, 270, "W", "N")}

ALL_MASKS = ("edge", "outer_corner", "inner_corner")

# (what it shows, terrain name as recorded, x, y)
PICKS = (
    ("origin", "forest", 0, 0),
    ("inland cell", "forest", 5, 7),
    ("negative cell", "forest", -3, -9),
    ("large cell", "forest", 100000, 2000000),
    ("alias hashes the target key", "plain", 0, 0),
    ("alias hashes the target key", "plain", 3, 2),
    ("alias hashes the target key", "plain", 9, 4),
)
# (neighbour name, x and y of the cell that shows the fringe): the neighbour's tile is the variant picked for the cell itself
FRINGE_TILES = (("forest", 1, 1), ("grassland", 0, 0))

# (name, masks available, rows of terrain names)
MAPS: tuple[tuple[str, tuple[str, ...], tuple[str, ...]], ...] = (
    ("one edge", ALL_MASKS, ("water desert",)),
    ("inner corner", ALL_MASKS, ("water forest water", "water water forest", "water water water")),
    ("outer corners at all four turns", ALL_MASKS, ("forest water forest", "water water water", "forest water forest")),
    ("four sides give two inner corners", ALL_MASKS, ("water forest water", "forest water forest", "water forest water")),
    ("three sides give an edge and an inner corner", ALL_MASKS, ("water forest water", "water water forest", "water forest water")),
    ("three terrains at one cell", ALL_MASKS, ("water forest water", "desert water grassland", "water water water")),
    ("hard edged terrains", ALL_MASKS, ("wall water forest", "water town desert")),
    ("map edge", ALL_MASKS, ("water water", "water forest")),
    ("unknown terrain name", ALL_MASKS, ("water obsidian_flats forest", "water water water")),
    ("alias plain is grassland", ALL_MASKS, ("water plain", "water water")),
    ("no inner corner picture", ("edge", "outer_corner"), ("water forest water", "water water forest", "water water water")),
    ("no edge picture", ("outer_corner", "inner_corner"), ("water forest water", "water water forest", "forest water water")),
    ("no outer corner picture", ("edge", "inner_corner"), ("forest water forest", "water water water", "forest forest water")),
)


def load_rules() -> dict[str, Any]:
    """The committed rules file."""
    return json.loads(RULES_PATH.read_text(encoding="utf-8"))


def terrain_aliases() -> dict[str, str]:
    """Alias name -> terrain name, as a client reads it from `names.json`."""
    data = json.loads(runtime_names_bytes(load_registry(), catalog_id="ground", release_id="rc-0001"))
    prefix = "terrain."
    return {
        alias.removeprefix(prefix): entry["visual_key"].removeprefix(prefix)
        for entry in data["entries"]
        if entry["visual_key"].startswith(prefix)
        for alias in entry["aliases"]
    }


def declared_variants(key: str) -> list[str]:
    """The registry's declared detail values of a key."""
    detail = load_registry().keys[key].detail
    assert detail is not None, key
    return list(detail.values)


def fnv1a32(text: str) -> int:
    """32-bit FNV-1a over the UTF-8 bytes."""
    value = 0x811C9DC5
    for byte in text.encode("utf-8"):
        value = ((value ^ byte) * 0x01000193) % (1 << 32)
    return value


def pick(rules: dict[str, Any], key: str, x: int, y: int, values: list[str]) -> str:
    """The declared value this cell shows."""
    text = rules["hash_texts"]["variant"].format(key=key, x=x, y=y, seed=rules["seed"])
    return values[fnv1a32(text) % len(values)]


def _higher_around(rank: dict[str, int], grid: list[list[str]], x: int, y: int) -> tuple[dict[str, str | None], dict[str, str | None]]:
    """Per side and per corner, the neighbour's name when it outranks cell (x, y), else None."""

    def higher(dx: int, dy: int) -> str | None:
        if not (0 <= y + dy < len(grid) and 0 <= x + dx < len(grid[y + dy])):
            return None
        other = grid[y + dy][x + dx]
        return other if other in rank and rank[other] > rank[grid[y][x]] else None

    sides = {side: higher(dx, dy) for side, (dx, dy, _) in SIDES.items()}
    return sides, {corner: higher(spec[0], spec[1]) for corner, spec in CORNERS.items()}


def _shapes(neighbour: str, sides: dict[str, str | None], corners: dict[str, str | None], has_inner: bool) -> list[tuple[str, int]]:
    """(kind, turn) of one higher neighbour: edges, then inner corners, then outer corners."""
    used: set[str] = set()
    inner: list[tuple[str, int]] = []
    if has_inner:
        for _, _, turn, first, second in CORNERS.values():
            if sides[first] == neighbour and sides[second] == neighbour and not used & {first, second}:
                inner.append(("inner_corner", turn))
                used |= {first, second}
    edges = [("edge", turn) for side, (_, _, turn) in SIDES.items() if sides[side] == neighbour and side not in used]
    outer = [
        ("outer_corner", turn)
        for corner, (_, _, turn, first, second) in CORNERS.items()
        if corners[corner] == neighbour and sides[first] != neighbour and sides[second] != neighbour
    ]
    return edges + inner + outer


def border_pieces(rules: dict[str, Any], grid: list[list[str]], x: int, y: int, masks: dict[str, list[str]]) -> list[dict[str, Any]]:
    """The pieces over cell (x, y) in draw order. `grid` holds resolved names; `masks` maps a piece kind to its variants (a kind that is absent has no picture)."""
    rank = {entry["name"]: index for index, entry in enumerate(rules["border_order"])}
    number = {entry["name"]: entry["number"] for entry in rules["border_order"]}
    if grid[y][x] not in rank:
        return []
    sides, corners = _higher_around(rank, grid, x, y)
    found = {name for name in (*sides.values(), *corners.values()) if name is not None}
    pieces: list[dict[str, Any]] = []
    for neighbour in sorted(found, key=rank.__getitem__):
        for kind, turn in _shapes(neighbour, sides, corners, "inner_corner" in masks):
            if kind not in masks:
                continue
            key = rules["hash_texts"]["border_piece_key"].format(mask_key=rules["mask_keys"][kind], number=number[neighbour], turn=turn)
            pieces.append({"neighbour": neighbour, "kind": kind, "turn": turn, "variant": pick(rules, key, x, y, masks[kind])})
    return pieces


def compute_values(rules: dict[str, Any]) -> dict[str, Any]:
    """The whole content of the values file."""
    aliases = terrain_aliases()
    variants = {kind: declared_variants(key) for kind, key in rules["mask_keys"].items()}
    picks = []
    for shows, name, x, y in PICKS:
        key = f"terrain.{aliases.get(name, name)}"
        values = declared_variants(key)
        picks.append({"shows": shows, "name": name, "key": key, "x": x, "y": y, "values": values, "result": pick(rules, key, x, y, values)})
    fringe_tiles = []
    for neighbour, x, y in FRINGE_TILES:
        key = f"terrain.{neighbour}"
        values = declared_variants(key)
        fringe_tiles.append({"key": key, "x": x, "y": y, "values": values, "result": pick(rules, key, x, y, values)})
    maps = []
    for title, kinds, rows in MAPS:
        named = [row.split() for row in rows]
        grid = [[aliases.get(name, name) for name in row] for row in named]
        masks = {kind: variants[kind] for kind in kinds}
        cells = [
            {"x": x, "y": y, "pieces": border_pieces(rules, grid, x, y, masks)}
            for y in range(len(grid))
            for x in range(len(grid[y]))
        ]
        maps.append({"map": title, "masks": {rules["mask_keys"][k]: v for k, v in masks.items()}, "rows": named, "cells": cells})
    used_aliases = {name: target for name, target in aliases.items() if any(name in row.split() for _, _, rows in MAPS for row in rows)}
    return {"format_version": 1, "seed": rules["seed"], "aliases": used_aliases, "picks": picks, "fringe_tiles": fringe_tiles, "maps": maps}


def render(values: dict[str, Any]) -> str:
    """The text of the values file: one pick or one cell a line."""
    line = json.dumps

    def block(items: list[str], indent: str) -> str:
        return "[\n" + ",\n".join(indent + " " + item for item in items) + "\n" + indent + "]"

    maps = [
        f'{{"map": {line(m["map"])}, "masks": {line(m["masks"])}, "rows": {line(m["rows"])}, "cells": {block([line(c) for c in m["cells"]], "  ")}}}'
        for m in values["maps"]
    ]
    head = "".join(f' "{name}": {line(values[name])},\n' for name in ("format_version", "seed", "aliases"))
    lists = ",\n".join(f' "{name}": {block([line(item) for item in values[name]], " ")}' for name in ("picks", "fringe_tiles"))
    return "{\n" + head + lists + ',\n "maps": ' + block(maps, " ") + "\n}\n"

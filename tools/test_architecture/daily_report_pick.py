"""Pick what stands out in a daily batch for the plain report on issue #1355 (owner #1093 8056159586). Standard library only.

Input is what a batch leaves behind: its ``summary.json`` (``nightly-batch/v1``), its cause records, the last good batch's summary and the earlier
summaries still stored. Two batches are compared on the runs (world and seed) both have; nothing here alarms or blocks.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Set, Tuple

# The two numbers of "normal swing", named in the runbook. With HISTORY_NEEDED earlier batches a count stands out when it leaves their range;
# with fewer the swing is not known, and it must move by MIN_SHARE of the last value. Either way it must move by at least MIN_CHANGE.
MIN_CHANGE = 8
MIN_SHARE = 0.25
HISTORY_NEEDED = 5
RECOVERED_SHARE = 0.25  # a town that ended empty last time counts as back only when this share of it is left
MAX_ITEMS = 5

LOOK, KNOW, GOOD = 0, 1, 2
BANDITS = "human/bandit_company"

Cell = Tuple[str, int]
Records = Mapping[Cell, Sequence[Mapping[str, Any]]]


def cells(summary: Mapping[str, Any]) -> Dict[Cell, Mapping[str, Any]]:
    return {(c["world"], c["seed"]): c for c in summary.get("cells", []) if "error" not in c}


def read_records(batch_dir: Path) -> Dict[Cell, List[Dict[str, Any]]]:
    """The cause records under ``batch_dir``, one list per (world, seed). A line that does not parse is skipped."""
    found: Dict[Cell, List[Dict[str, Any]]] = {}
    for path in sorted(batch_dir.glob("**/cause_record_rpg-gate-*.jsonl")):
        world, _, rest = path.name[len("cause_record_rpg-gate-"):].partition("-s")
        seed = rest.split("-", 1)[0]
        if not seed.isdigit():
            continue
        rows = []
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict) and "type" in row:
                rows.append(row)
        found[(world, int(seed))] = rows
    return found


def totals(side: Mapping[Cell, Mapping[str, Any]], keys: Sequence[Cell]) -> Dict[str, int]:
    """Deaths by cause and townspeople left, summed over ``keys``."""
    out: Counter = Counter()
    for key in keys:
        cell = side[key]
        for cause, _victim, _killer, count in cell.get("deaths", []):
            out[f"deaths:{cause}"] += count
        town = cell.get("townspeople")
        if town:
            out["town:left"] += town["end"]
            out["town:start"] += town["start"]
    return dict(out)


def _stands_out(now: int, last: int, earlier: Sequence[int]) -> bool:
    change = abs(now - last)
    if change < MIN_CHANGE:
        return False
    if len(earlier) >= HISTORY_NEEDED:
        return now > max(earlier) or now < min(earlier)
    return change >= MIN_SHARE * max(last, 1)


def count_items(now: Mapping[Cell, Any], ref: Mapping[Cell, Any], history: Sequence[Mapping[Cell, Any]]) -> List[Dict[str, Any]]:
    shared = sorted(set(now) & set(ref))
    new, old = totals(now, shared), totals(ref, shared)
    known = [(totals(cells(s), shared), s.get("cols")) for s in history if set(shared) <= set(cells(s))]
    items = []
    for name in sorted((set(new) | set(old)) - {"town:start"}):
        value, last = new.get(name, 0), old.get(name, 0)
        earlier = [t.get(name, 0) for t, cols in known if cols is None or name in cols]  # a cause an old report did not store is unknown there, not 0
        if not _stands_out(value, last, earlier):
            continue
        worse = value > last if name.startswith("deaths:") else value < last
        items.append({"id": f"{name}:{'up' if value > last else 'down'}", "kind": "count", "name": name, "severity": LOOK if worse else GOOD, "now": value, "last": last,
                      "shared": len(shared), "earlier": len(earlier), "weight": abs(value - last) / max(last, 1),
                      "cells": [k for k in shared if (totals(now, [k]).get(name, 0) - totals(ref, [k]).get(name, 0)) * (value - last) > 0], "worse": worse})
    return items


def _empty_town(side: Mapping[Cell, Any], world: str) -> Optional[bool]:
    towns = [c["townspeople"] for (w, _), c in side.items() if w == world and c.get("townspeople") and c["townspeople"]["start"]]
    return None if not towns else all(t["end"] == 0 for t in towns)


def town_items(now: Mapping[Cell, Any], ref: Mapping[Cell, Any]) -> List[Dict[str, Any]]:
    """A world whose town ends empty in every seed and did not last time, or is back after that."""
    items = []
    for world in sorted({w for w, _ in now}):
        lost, before = _empty_town(now, world), _empty_town(ref, world)
        keys = sorted(k for k in now if k[0] == world)
        towns = {k: now[k]["townspeople"] for k in keys if now[k].get("townspeople")}
        if lost and not before:
            items.append({"id": f"town-lost:{world}", "kind": "town-lost", "world": world, "severity": KNOW, "new_world": before is None, "cells": keys,
                          "towns": towns, "weight": 1.0})
        elif before and lost is False and sum(t["end"] for t in towns.values()) >= RECOVERED_SHARE * sum(t["start"] for t in towns.values()):
            items.append({"id": f"town-back:{world}", "kind": "town-back", "world": world, "severity": GOOD, "cells": keys, "towns": towns, "weight": 0.5})
    return items


def empty_towns(side: Mapping[Cell, Any]) -> List[Dict[str, Any]]:
    """With nothing to compare with, a town that ends empty in every seed is still worth saying."""
    found = []
    for world in sorted({w for w, _ in side}):
        if _empty_town(side, world):
            keys = sorted(k for k in side if k[0] == world)
            found.append({"id": f"town-lost:{world}", "kind": "town-lost", "world": world, "severity": KNOW, "new_world": False, "compared": False, "cells": keys,
                          "towns": {k: side[k]["townspeople"] for k in keys if side[k].get("townspeople")}, "weight": 1.0})
    return found


def hard_items(summary: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """What already alarms: a crashed cell, people eating people, a hard-law error, a broken hard rule, two hash seeds that differ."""
    found: Dict[str, List[str]] = {}
    for cell in summary.get("cells", []):
        label = f"{cell['world']} seed {cell['seed']}"
        if "error" in cell:
            found.setdefault("did not run or crashed", []).append(label)
            continue
        if cell.get("person_ate_person"):
            found.setdefault("a person ate from a person's body", []).append(label)
        if cell.get("hard_law"):
            found.setdefault("a hard-law error", []).append(label)
        broken = [rule for rule, result in cell.get("hard_rules", {}).items() if result.get("count")]
        if broken:
            found.setdefault(f"hard rule {', '.join(sorted(broken))} broken", []).append(label)
    pair = summary.get("hash_pair")
    if pair:
        twin = cells(summary).get((pair["world"], pair["seed"]))
        if twin and twin.get("final_hash") != pair.get("final_hash"):
            found.setdefault("two hash seeds gave different results", []).append(f"{pair['world']} seed {pair['seed']}")
    return [{"id": f"hard:{what}", "kind": "hard", "what": what, "severity": LOOK, "where": where, "weight": 10.0} for what, where in sorted(found.items())]


def starvation_facts(records: Records) -> List[Dict[str, Any]]:
    """One row per starved body, from the two food records written when it (last) began to starve: hunger crossing the starving line.

    ``knew``: the ways the body itself judged open. ``near``: the kinds of food places within ``reach`` tiles then. ``possible``: ways open in principle
    to a body that knows every place, with no distance limit. None of them says anything about a later tick. ``None``: the body has no such record.
    """
    rows = []
    for cell, record in sorted(records.items()):
        reach = next((r.get("settings", {}).get("food_reach_tiles") for r in record if r["type"] == "header"), None)
        for death in (r for r in record if r["type"] == "death" and r.get("cause") == "STARVATION"):
            mine = [r for r in record if r.get("eid") == death["eid"] and r.get("tick", 0) <= death["tick"]]
            last = {kind: next((r for r in reversed(mine) if r["type"] == kind), None) for kind in ("food_known", "food_true")}
            known, true = last["food_known"], last["food_true"]
            meals = [r["tick"] for r in mine if r["type"] == "meal"]
            rows.append({"cell": cell, "eid": death["eid"], "species": death.get("species"), "died": death["tick"], "last_meal": max(meals) if meals else None,
                         "reach": reach, "tick": true["tick"] if true else None, "knew": known["ways"] if known else None,
                         "near": sorted({p["kind"] for p in true["places"]}) if true else None, "possible": true["ways"] if true else None})
    return rows


def still_empty(summary: Mapping[str, Any], ref: Mapping[str, Any]) -> List[str]:
    """Worlds whose town ended empty in every seed last time and does so again: one short line, not an item a day."""
    side, old = cells(summary), cells(ref)
    return [w for w in sorted({w for w, _ in side}) if _empty_town(side, w) and _empty_town(old, w)]


def counted_differently(items: Sequence[Dict[str, Any]], merged: Sequence[str], changes: Sequence[Mapping[str, Any]]
                        ) -> Tuple[List[Dict[str, Any]], List[str]]:
    """(the items left, one sentence per item dropped). A total a merge of this range counts in another way is not a finding."""
    hit = [c for c in changes if any(sha.startswith(c["sha"]) or c["sha"].startswith(sha) for sha in merged)]
    kept, notes = [], []
    for item in items:
        why = next((c for c in hit if item.get("name") in c["counts"]), None)
        if why is None:
            kept.append(item)
        else:
            notes.append(f"`{item['name']}` went from {item['last']} to {item['now']}; {why['note']}")
    return kept, notes


def pick(now: Mapping[str, Any], ref: Optional[Mapping[str, Any]], history: Sequence[Mapping[str, Any]] = (), records: Optional[Records] = None,
         merged: Sequence[str] = (), changes: Sequence[Mapping[str, Any]] = (),
         watch: Sequence[Mapping[str, Any]] = (), hide: Callable[[Mapping[str, Any]], bool] = lambda item: False) -> Tuple[List[Dict[str, Any]], int, List[str]]:
    """(the items to write, how many more stood out, notes on totals that are only counted differently)."""
    items = hard_items(now) + watch_items(watch) + ([] if ref is not None else empty_towns(cells(now)))
    if ref is not None:
        side, old = cells(now), cells(ref)
        items += count_items(side, old, history) + town_items(side, old)
    items, notes = counted_differently(items, merged, changes)
    items = [i for i in items if not hide(i)]
    for item in items:
        if item["id"] == "deaths:STARVATION:up":
            item["starved"] = starvation_facts({k: v for k, v in (records or {}).items() if k in cells(ref or {})})
    items.sort(key=lambda i: (i["severity"], -i["weight"], i["id"]))
    return items[:MAX_ITEMS], max(len(items) - MAX_ITEMS, 0), notes


def near_misses(now: Mapping[str, Any], ref: Mapping[str, Any], history: Sequence[Mapping[str, Any]] = (), limit: int = 3) -> List[Tuple[str, int, int, int]]:
    """(total, last, now, townspeople at the start) for the totals that moved by half the needed share or more but did not stand out."""
    side, old = cells(now), cells(ref)
    shared = sorted(set(side) & set(old))
    new, last = totals(side, shared), totals(old, shared)
    taken = {i["name"] for i in count_items(side, old, history)}  # shown, hidden, cut or counted differently: each stood out
    moved = [(abs(new.get(n, 0) - last.get(n, 0)) / max(last.get(n, 0), 1), n) for n in set(new) | set(last) if n != "town:start" and n not in taken]
    return [(n, last.get(n, 0), new.get(n, 0), new.get("town:start", 0))
            for share, n in sorted(moved, reverse=True) if share >= MIN_SHARE / 2 and abs(new.get(n, 0) - last.get(n, 0)) >= MIN_CHANGE][:limit]


def watch_results(report_md: str) -> List[Dict[str, Any]]:
    """The watch lines the technical report judged as seen: one row per line, with whether it went wrong and in which worlds."""
    found: List[Dict[str, Any]] = []
    head = None
    for line in report_md.split("### Watch lines", 1)[-1].splitlines() if "### Watch lines" in report_md else []:
        first = re.match(r"- #(\d+) (.*)", line)
        if first:
            head = (int(first.group(1)), first.group(2))
            continue
        result = re.match(r"  - (seen and wrong|seen and fine)\b[^:]*: (.*)", line)
        if result and head:
            found.append({"pr": head[0], "text": head[1], "wrong": result.group(1) == "seen and wrong", "worlds": [w.strip() for w in result.group(2).split(",")]})
    return found


def watch_items(results: Sequence[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    """One item per PR: wrong anywhere makes it one to look at."""
    by_pr: Dict[int, Dict[str, Any]] = {}
    for row in results:
        item = by_pr.setdefault(row["pr"], {"id": f"watch:{row['pr']}", "kind": "watch", "pr": row["pr"], "text": row["text"], "severity": GOOD, "weight": 0.4, "worlds": []})
        if row["wrong"] and item["severity"] != LOOK:
            item.update(severity=LOOK, weight=5.0, text=row["text"], worlds=[])
        if row["wrong"] == (item["severity"] == LOOK):
            item["worlds"] += row["worlds"]
    return [by_pr[pr] for pr in sorted(by_pr)]


def shared_runs(now: Mapping[str, Any], ref: Mapping[str, Any]) -> Tuple[int, int, Set[str]]:
    """(runs both batches have, runs of this batch, worlds only this batch has)."""
    side, old = cells(now), cells(ref)
    return len(set(side) & set(old)), len(side), {w for w, _ in side} - {w for w, _ in old}

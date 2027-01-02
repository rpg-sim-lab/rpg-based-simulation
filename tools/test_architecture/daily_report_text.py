"""Write the daily report's text from the picked items, by templates (owner #1093 8056159586). Standard library only.

Every number comes from the batch. A merge is "may be related", never the cause. Text from a PR is data: it is cut and made harmless.
``python3 -m tools.test_architecture.daily_report_text --batch DIR --reference DIR [--earlier DIR ...] [--merges FILE] --date D --out FILE``
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from tools.test_architecture import daily_report_growth
from tools.test_architecture import daily_report_pick as picker
from tools.test_architecture import daily_report_sections as sections

MARKER = "<!-- daily-world-report -->"
TITLE_LIMIT = 120
COMMENT_LIMIT = 65536  # GitHub refuses a longer issue comment
# A merge of one of these kinds changes what is recorded, tested or written, not what happens, so it is never named as related.
NOT_GAMEPLAY = re.compile(r"^\s*(observability|tests?|testing|tools?|docs?|agent-working)\b[^:]*:", re.IGNORECASE)
FIXED_CAUSES = ("COMBAT", "DEFEAT", "HAZARD", "STARVATION")  # stored every day; another cause is stored when this batch or its reference has it
ICONS = {picker.LOOK: "🔴", picker.KNOW: "🟠", picker.GOOD: "🟢"}
CAUSES = {"COMBAT": "fighting", "DEFEAT": "defeat", "HAZARD": "hazards", "STARVATION": "starvation", "OLD_AGE": "old age", "SLEEP_DEPRIVATION": "no sleep",
          "UNKNOWN": "unknown cause"}
WAYS = {"INN_MEAL": "inn meal", "FORAGE": "foraging", "BUY": "buying", "WORK_SHIFT": "work for food", "TOWN_SERVICE": "town service",
        "HUNT_EAT_RAW": "hunting", "SCAVENGE": "scavenging"}
# Whole words in a merge title that make it "may be related" to an item.
AREAS = {"deaths:STARVATION": r"food|hunger|hungry|eat|eats|eating|eaten|meals?|forag\w*|starv\w*", "deaths:HAZARD": r"hazards?|terrain",
         "deaths:COMBAT": r"combat|fights?|attacks?|damage|raids?", "deaths:DEFEAT": r"combat|fights?|defeat\w*|flee|flight", "town": r"towns?|town's|raids?|guards?|defen[cs]e|guild"}
REPLIES = ("watch", "investigate", "fine")
COUNTING_CHANGES = Path(__file__).with_name("daily_report_counting_changes.json")
LOW = f"low: fewer than {picker.HISTORY_NEEDED} earlier batches, so the normal swing is not known"


def harmless(text: str, limit: int = TITLE_LIMIT) -> str:
    """One line of PR text with no mention, link, HTML or code mark left, cut to ``limit``."""
    text = " ".join(str(text).split())
    text = re.sub(r"[`<>\[\]|]", "", text).replace("@", "(at)").replace("://", " ")
    text = re.sub(r"(?i)\bwww\.", "www ", text)  # GitHub links a bare www. address by itself
    if len(text) <= limit:
        return text
    head = text[: limit - 1]
    return (head.rsplit(" ", 1)[0] if " " in head else head).rstrip(" ,;:") + "…"


_TICKET_COUNT = re.compile(r"\s*\(\d+ tickets?\)\s*$")  # the delivery title's suffix says nothing about the game


def columns(summary: Mapping[str, Any], reference: Optional[Mapping[str, Any]] = None) -> List[str]:
    seen = {row[0] for side in (summary, reference) if side for cell in picker.cells(side).values() for row in cell.get("deaths", [])}
    return [f"deaths:{cause}" for cause in (*FIXED_CAUSES, *sorted(seen - set(FIXED_CAUSES)))] + ["town:left", "town:start"]


def columns_line(cols: Sequence[str]) -> str:
    causes = [harmless(CAUSES.get(c.split(":")[1], c.split(":")[1]), 40) for c in cols if c.startswith("deaths:")]
    return f"Each run's numbers, in order: deaths from {', '.join(causes)}; townspeople left; townspeople at the start."


def _worlds(cells: Sequence[Any]) -> str:
    worlds = sorted({w for w, _ in cells})
    return ", ".join(f"`{w}`" for w in worlds[:4]) + (f" and {len(worlds) - 4} more worlds" if len(worlds) > 4 else "")


def _hits(item: Mapping[str, Any], merges: Sequence[Mapping[str, Any]]) -> List[Mapping[str, Any]]:
    words = AREAS.get("town" if item["id"].startswith("town") else item["id"].rsplit(":", 1)[0])
    return [m for m in merges if words and not NOT_GAMEPLAY.match(str(m.get("title", "")))
            and re.search(rf"\b(?:{words})\b", str(m.get("title", "")), re.IGNORECASE)]


def _related(item: Mapping[str, Any], merges: Optional[Sequence[Mapping[str, Any]]]) -> List[str]:
    if item.get("compared") is False:
        return ["- **Related merges:** none can be named, nothing was compared"]
    if item.get("new_world"):
        return ["- **Related merges:** none can be named, there is no earlier run"]
    if merges is None:
        return ["- **Related merges:** no merge list"]
    hits = _hits(item, merges)
    lines = []
    if hits:
        lines.append("- **May be related:** " + "; ".join((f"#{m['pr']} " if m.get("pr") else "") + harmless(_TICKET_COUNT.sub("", m["title"])) for m in hits[:3])
                     + (f" and {len(hits) - 3} more" if len(hits) > 3 else ""))
    else:
        lines.append(f"- **Related merges:** none found by title among {len(merges)}")
    return lines


def _ways(ways: Sequence[str]) -> str:
    return ", ".join(WAYS.get(w, harmless(w, 30).lower().replace("_", " ")) for w in ways) or "none"


def _starved(item: Mapping[str, Any]) -> List[str]:
    """The starvation lines. They state what the two food records hold and their tick. "Possible in principle" has no distance limit; only a food
    place within reach is called near, and neither says anything about the time of death."""
    rows = item.get("starved") or []
    if not rows:
        return ["- **Why:** no cause record of these bodies was read"]
    never = sum(1 for r in rows if r["last_meal"] is None)
    recorded = [r for r in rows if r["knew"] is not None and r["near"] is not None]
    knew = sum(1 for r in recorded if r["knew"])
    blind = [r for r in recorded if not r["knew"]]
    near = sum(1 for r in blind if r["near"])
    far = sum(1 for r in blind if not r["near"] and r["possible"])
    reach = next((r["reach"] for r in recorded), None)
    lines = [f"- **Meals:** {never} of {len(rows)} starved bodies never ate a meal",
             f"- **When each began to starve:** {knew} knew a way to eat and {len(blind)} knew none. Of those {len(blind)}: {near} had food within "
             f"{reach} tiles, {far} had none that near but a way possible in principle, {len(blind) - near - far} had neither"
             + (f". {len(rows) - len(recorded)} have no record" if len(rows) > len(recorded) else "")]
    if blind:
        body = sorted(blind, key=lambda r: (not r["near"], -len(r["possible"]), r["cell"], r["eid"]))[0]
        ate = f"last ate at tick {body['last_meal']}" if body["last_meal"] is not None else "never ate"
        found = (f"there was food within {body['reach']} tiles ({', '.join(harmless(k, 30) for k in body['near'])})" if body["near"]
                 else f"there was no food within {body['reach']} tiles; possible in principle: {_ways(body['possible'])}")
        lines.append(f"- **Example:** `{body['cell'][0]}` seed {body['cell'][1]}, {body['species']} {body['eid']} {ate}; when it began to starve at tick "
                     f"{body['tick']} it knew no way to eat and {found}; it died at tick {body['died']}")
    return lines


def _killers(item: Mapping[str, Any], summary: Mapping[str, Any]) -> str:
    parts = []
    for key in item["cells"]:
        killed: Counter = Counter()
        for cause, victim, killer, count in picker.cells(summary)[key].get("deaths", []):
            if victim.startswith("human/") and victim != picker.BANDITS:
                killed[killer if cause in ("COMBAT", "DEFEAT") else CAUSES.get(cause, cause)] += count
        if killed:
            who, count = sorted(killed.items(), key=lambda kv: (-kv[1], kv[0]))[0]
            parts.append(f"seed {key[1]}: most by {harmless(who.split('/')[0], 30)} ({count} of {sum(killed.values())})")
    return "; ".join(parts)


def block(number: int, item: Mapping[str, Any], summary: Mapping[str, Any], merges: Optional[Sequence[Mapping[str, Any]]]) -> List[str]:
    """One item in full, for the fold under the table. Its first line starts with the number the owner replies with."""
    if item["kind"] == "hard":
        return [f"**{number}. A hard check failed: {item['what']}.**", "", f"- **Where:** {', '.join(item['where'][:6])}", "- **Confidence:** high"]
    if item["kind"] == "watch":
        head = "said to watch this, and it went wrong" if item["severity"] == picker.LOOK else "said to watch for this, and it happened with nothing wrong"
        lines = [f"**{number}. #{item['pr']} {head}.**", "", f"- **Watch line:** {harmless(item['text'], 200)}",
                 f"- **Seen in:** {', '.join(harmless(w, 40) for w in sorted(set(item['worlds']))[:6])}", "- **Confidence:** high that it was seen; the line is the PR's own"]
        return lines + _explanation(item)
    if item["kind"] == "count":
        lines = [f"**{number}. {_count_head(item)}" + ("" if item["worse"] else " (a gain)") + ".**", "",
                 f"- **What:** {item['now']} now, {item['last']} last time, over the {item['shared']} runs both batches have",
                 f"- **Where:** {'rose' if item['now'] > item['last'] else 'fell'} in {len(item['cells'])} of {item['shared']} runs: {_worlds(item['cells'])}"]
        lines += _starved(item) if item["id"] == "deaths:STARVATION:up" else []
        confidence = LOW if item["earlier"] < picker.HISTORY_NEEDED else f"medium: outside the range of {item['earlier']} earlier batches"
    else:
        lost = item["kind"] == "town-lost"
        left = "; ".join(f"seed {seed}: {t['end']} of {t['start']} left" for (_, seed), t in sorted(item["towns"].items()))
        head = (f"`{item['world']}` ends with no town left in every run" + (" (first time in the batch, no comparison)" if item["new_world"] else " (no comparison)" if item.get("compared") is False else "")) \
            if lost else f"`{item['world']}` keeps some of its town again"
        lines = [f"**{number}. {head}.**", "", f"- **What:** {left}"]
        if lost and _killers(item, summary):
            lines.append(f"- **Who:** {_killers(item, summary)}")
        confidence = "medium: it shows in every run of the world; whether it is wrong is a design question" if lost else "low: a few runs of one world"
    lines += _related(item, merges)
    return lines + [f"- **Confidence:** {confidence}"] + _explanation(item)


def _explanation(item: Mapping[str, Any]) -> List[str]:
    """A gain asks for nothing."""
    return [] if item["severity"] == picker.GOOD else ["- **Explanation:** not explained yet"]


def _count_head(item: Mapping[str, Any]) -> str:
    more = item["now"] > item["last"]
    if item["name"] == "town:left":
        return f"{'More' if more else 'Fewer'} townspeople are left at the end"
    return f"{'More' if more else 'Fewer'} deaths from {CAUSES.get(item['name'].split(':')[1], item['name'])}"


def _starve_head(item: Mapping[str, Any]) -> str:
    rows = item.get("starved") or []
    recorded = [r for r in rows if r["near"] is not None and r["reach"] is not None]
    if not recorded:
        return "More bodies starve"
    near = sum(1 for r in recorded if r["near"])
    reach = recorded[0]["reach"]
    found = f"none with food within {reach} tiles" if not near else f"{near} of {len(recorded)} with food within {reach} tiles"
    missing = f" ({len(rows) - len(recorded)} have no record)" if len(rows) > len(recorded) else ""
    return f"More bodies starve, {found} when they began to starve{missing}"


def _row(item: Mapping[str, Any], merges: Optional[Sequence[Mapping[str, Any]]]) -> Tuple[str, str]:
    """(what, last → now) of one item's table row."""
    if item["kind"] == "hard":
        return f"A hard check failed: {item['what']}", ", ".join(item["where"][:6])
    if item["kind"] == "watch":
        head = "it went wrong" if item["severity"] == picker.LOOK else "it happened with nothing wrong"
        return f"#{item['pr']} said to watch for this, and {head}: {harmless(item['text'], 120)}", ", ".join(harmless(w, 40) for w in sorted(set(item["worlds"]))[:4])
    if item["kind"] == "count":
        what = _starve_head(item) if item["id"] == "deaths:STARVATION:up" else _count_head(item)
        if item["severity"] == picker.GOOD:
            prs = [f"#{m['pr']}" for m in _hits(item, merges or ())[:3] if m.get("pr")]
            what += f"; may be related: {', '.join(prs)}" if prs else ""
        return what, f"{item['last']:,} → {item['now']:,}"
    runs = "both runs" if len(item["towns"]) == 2 else "every run"
    left = " and ".join(sorted({f"{t['end']} of {t['start']}" for t in item["towns"].values()})) + " left"
    if item["kind"] == "town-back":
        return f"`{item['world']}` keeps some of its town again", left
    before = "new world, " if item["new_world"] else "no comparison, " if item.get("compared") is False else ""
    return f"`{item['world']}` loses its whole town in {runs}", before + left


def _reply(number: int, item: Mapping[str, Any], said: Mapping[str, Mapping[str, Any]]) -> str:
    """A gain asks for nothing; an item already answered shows the answer."""
    if item["severity"] == picker.GOOD:
        return ""
    if item["id"] in said:
        return str(said[item["id"]]["word"])
    if item["kind"] == "hard":
        return ""
    options = [f"`{number} {word}`" for word in REPLIES]
    return f"{options[0]}, {options[1]} or {options[2]}"


def table(items: Sequence[Mapping[str, Any]], misses: Sequence[Sequence[Any]], merges: Optional[Sequence[Mapping[str, Any]]],
          said: Mapping[str, Mapping[str, Any]]) -> List[str]:
    """The "What changed" table: the items, then what moved by too little to be one."""
    if not items and not misses:
        return []
    lines = ["| | What | Last → now | Your answer |", "|---|---|---|---|"]
    for number, item in enumerate(items, 1):
        what, value = _row(item, merges)
        mark = ICONS[item["severity"]] + ("" if item["severity"] == picker.GOOD else f" **{number}**")
        lines.append(f"| {mark} | {what} | {value} | {_reply(number, item, said)} |")
    for name, last, now, start in misses:
        if name == "town:left":
            what, value = f"{'More' if now > last else 'Fewer'} townspeople left", f"{last:,} → {now:,} of {start:,}"
        else:
            cause = CAUSES.get(name.split(":")[1], name.split(":")[1].lower())
            what, value = f"{'More' if now > last else 'Fewer'} deaths from {harmless(cause, 40)}", f"{last:,} → {now:,}"
        lines.append(f"| ⚪ | {what}; single runs swing a lot, so this may be chance | {value} | |")
    return lines + [""]


def fold(items: Sequence[Mapping[str, Any]], summary: Mapping[str, Any], merges: Optional[Sequence[Mapping[str, Any]]]) -> List[str]:
    """The items in full, under the table."""
    numbered = list(enumerate(items, 1))
    if not numbered:
        return []
    asked = [str(number) for number, item in numbered if item["severity"] != picker.GOOD]
    name = f"items {' and '.join(filter(None, [', '.join(asked[:-1]), asked[-1]]))}" if len(asked) > 1 else f"item {asked[0]}" if asked else "the gains"
    lines = [f"<details><summary>More about {name}</summary>", ""]
    for number, item in numbered:
        lines += block(number, item, summary, merges) + [""]
    return lines + ["</details>", ""]


def key_numbers(summary: Mapping[str, Any], items: Sequence[Mapping[str, Any]], merges: Optional[Sequence[Mapping[str, Any]]] = (),
                reference: Optional[Mapping[str, Any]] = None, history: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    """What the next reports need once the files have expired: the counts of every run, and the items with their values."""
    side, cols = picker.cells(summary), columns(summary, reference)
    rows = {f"{world}:{seed}": [picker.totals(side, [(world, seed)]).get(name, 0) for name in cols] for world, seed in sorted(side)}
    return {"run": summary["run_id"], "sha": summary["sha"], "prs": [m["pr"] for m in merges or () if m.get("pr")], "cols": cols, "cells": rows,
            "items": [{"n": n, "id": i["id"], "value": i.get("now")} for n, i in enumerate(items, 1)], **({"history": dict(history)} if history else {})}


def render(summary: Mapping[str, Any], reference: Optional[Mapping[str, Any]], items: Sequence[Mapping[str, Any]], more: int,
           merges: Optional[Sequence[Mapping[str, Any]]], date: str, repo: str, notes: Sequence[str] = (), extra: Sequence[str] = (),
           history: Sequence[Mapping[str, Any]] = (),
           why: str = "no earlier batch with runs in common that was compared and raised no alarm",
           records: Optional[picker.Records] = None, ref_records: Optional[picker.Records] = None, rows: Sequence[Mapping[str, Any]] = (),
           said: Optional[Mapping[str, Mapping[str, Any]]] = None, problems: Sequence[str] = (), ref_day: str = "",
           minutes: Optional[int] = None, growth_days: Optional[Sequence[daily_report_growth.DailyRun]] = None) -> str:
    """The five numbered sections, and "Exploring and making" after the third. ``history`` holds the earlier batches' counts, ``rows`` their history rows, ``said`` the owner's replies."""
    before = None if reference is None else sections.Batch(reference, ref_records or {})
    facts = sections.facts(sections.Batch(summary, records or {}), before, date)
    hard = any(i["kind"] == "hard" for i in items)
    lines = [MARKER, f"# Daily world review: {date}", "", sections.in_short(facts, hard), "", "## 1. What changed", ""]
    if not items and reference is not None:
        lines += ["**Nothing needs you today.**", ""]
    misses = picker.near_misses(summary, reference, history) if reference is not None else []
    lines += table(items, misses, merges, said or {})
    if more:
        lines += [f"{more} more in the technical report.", ""]
    if reference is not None and picker.still_empty(summary, reference):
        lines += ["⏳ **Check next time:** Still so: no town left in " + ", ".join(f"`{w}`" for w in picker.still_empty(summary, reference)) + ".", ""]
    for line in [*(f"Counted differently, not an item: {note}" for note in notes), *extra]:
        lines += [line, ""]
    lines += fold(items, summary, merges)
    previous = next((row for row in rows if reference is not None and row["run"] == reference["run_id"]), None)
    lines += sections.score_section(facts, previous) + [""]
    lines += sections.glance_section(facts, ref_day or str((previous or {}).get("day", "")), growth_days) + [""]
    lines += sections.explore_section(facts)
    lines += sections.history_section(sections.history_rows(rows, facts.history)) + [""]
    batches = len({s.get("run_id") for s in history} | ({reference["run_id"]} if reference else set())) + 1
    lines += sections.trust_section(facts, hard, sections.Trust(repo, merges, harmless(why, 200), minutes, batches, problems))
    lines += ["", "<details><summary>Key numbers</summary>", "",
              columns_line(columns(summary, reference)), "", "```json",
              json.dumps(key_numbers(summary, items, merges, reference, facts.history), sort_keys=True, separators=(",", ":")), "```", "</details>", ""]
    return "\n".join(lines)


def _summary(batch: Path) -> Dict[str, Any]:
    found = sorted(batch.glob("**/summary.json"))
    if not found:
        raise SystemExit(f"no summary.json under {batch}")
    summary: Dict[str, Any] = json.loads(found[0].read_text(encoding="utf-8"))
    return summary


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--batch", required=True, type=Path)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--earlier", type=Path, nargs="*", default=[])
    parser.add_argument("--merges", type=Path)
    parser.add_argument("--date", required=True)
    parser.add_argument("--repo", default="rpg-sim-lab/rpg-based-simulation")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    summary = _summary(args.batch)
    reference = _summary(args.reference) if args.reference else None
    merges = json.loads(args.merges.read_text(encoding="utf-8")) if args.merges else []
    technical = sorted(args.batch.glob("**/report.md"))
    watch = picker.watch_results(technical[0].read_text(encoding="utf-8")) if technical else []
    items, more, notes = picker.pick(summary, reference, [_summary(p) for p in args.earlier], picker.read_records(args.batch),
                                     [m["sha"] for m in merges], json.loads(COUNTING_CHANGES.read_text(encoding="utf-8")), watch)
    args.out.write_text(render(summary, reference, items, more, merges, args.date, args.repo, notes, records=picker.read_records(args.batch),
                               ref_records=picker.read_records(args.reference) if args.reference else None), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())

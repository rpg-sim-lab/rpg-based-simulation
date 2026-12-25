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
from typing import Any, Dict, List, Mapping, Optional, Sequence

from tools.test_architecture import daily_report_pick as picker

MARKER = "<!-- daily-world-report -->"
TITLE_LIMIT = 90
ICONS = {picker.LOOK: "🔴", picker.KNOW: "🟠", picker.GOOD: "🟢"}
CAUSES = {"COMBAT": "fighting", "DEFEAT": "defeat", "HAZARD": "hazards", "STARVATION": "starvation"}
WAYS = {"INN_MEAL": "inn meal", "FORAGE": "foraging", "BUY": "buying", "WORK_SHIFT": "work for food", "TOWN_SERVICE": "town service",
        "HUNT_EAT_RAW": "hunting", "SCAVENGE": "scavenging"}
# Whole words in a merge title that make it "may be related" to an item.
AREAS = {"deaths:STARVATION": r"food|hunger|hungry|eat|eats|eating|eaten|meals?|forag\w*|starv\w*", "deaths:HAZARD": r"hazards?|terrain",
         "deaths:COMBAT": r"combat|fights?|attacks?|damage|raids?", "deaths:DEFEAT": r"combat|fights?|defeat\w*|flee|flight", "town": r"towns?|town's|raids?|guards?|defen[cs]e|guild"}
COUNTING_CHANGES = Path(__file__).with_name("daily_report_counting_changes.json")
LOW = f"low: fewer than {picker.HISTORY_NEEDED} earlier batches, so the normal swing is not known"


def harmless(text: str, limit: int = TITLE_LIMIT) -> str:
    """One line of PR text with no mention, link, HTML or code mark left, cut to ``limit``."""
    text = " ".join(str(text).split())
    text = re.sub(r"[`<>\[\]|]", "", text).replace("@", "(at)").replace("://", " ")
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _worlds(cells: Sequence[Any]) -> str:
    worlds = sorted({w for w, _ in cells})
    return ", ".join(f"`{w}`" for w in worlds[:4]) + (f" and {len(worlds) - 4} more worlds" if len(worlds) > 4 else "")


def _related(item: Mapping[str, Any], merges: Sequence[Mapping[str, Any]]) -> List[str]:
    area = "town" if item["id"].startswith("town") else item["id"].rsplit(":", 1)[0]
    words = AREAS.get(area)
    hits = [m for m in merges if words and re.search(rf"\b(?:{words})\b", str(m.get("title", "")), re.IGNORECASE)]
    lines = []
    if hits:
        lines.append("- **May be related:** " + "; ".join((f"#{m['pr']} " if m.get("pr") else "") + harmless(m["title"]) for m in hits[:3])
                     + (f" and {len(hits) - 3} more" if len(hits) > 3 else ""))
    else:
        lines.append(f"- **Related merges:** none found by name among {len(merges)}" if merges else "- **Related merges:** no merge list")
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


def block(number: int, item: Mapping[str, Any], summary: Mapping[str, Any], merges: Sequence[Mapping[str, Any]]) -> List[str]:
    if item["kind"] == "hard":
        return [f"## {ICONS[item['severity']]} {number}. A hard check failed: {item['what']}", f"- **Where:** {', '.join(item['where'][:6])}", "- **Confidence:** high"]
    if item["kind"] == "count":
        up = item["now"] > item["last"]
        if item["name"] == "town:left":
            head = f"{'More' if up else 'Fewer'} townspeople are left at the end"
        else:
            head = f"{'More' if up else 'Fewer'} deaths from {CAUSES.get(item['name'].split(':')[1], item['name'])}"
        lines = [f"## {ICONS[item['severity']]} {number}. {head}" + ("" if item["worse"] else " (a gain)"),
                 f"- **What:** {item['now']} now, {item['last']} last time, over the {item['shared']} runs both batches have",
                 f"- **Where:** {'rose' if up else 'fell'} in {len(item['cells'])} of {item['shared']} runs: {_worlds(item['cells'])}"]
        lines += _starved(item) if item["id"] == "deaths:STARVATION:up" else []
        confidence = LOW if item["earlier"] < picker.HISTORY_NEEDED else f"medium: outside the range of {item['earlier']} earlier batches"
    else:
        lost = item["kind"] == "town-lost"
        left = "; ".join(f"seed {seed}: {t['end']} of {t['start']} left" for (_, seed), t in sorted(item["towns"].items()))
        head = (f"`{item['world']}` ends with no town left in every run" + (" (first time in the batch, no comparison)" if item["new_world"] else "")) \
            if lost else f"`{item['world']}` keeps some of its town again"
        lines = [f"## {ICONS[item['severity']]} {number}. {head}", f"- **What:** {left}"]
        if lost and _killers(item, summary):
            lines.append(f"- **Who:** {_killers(item, summary)}")
        confidence = "medium: it shows in every run of the world; whether it is wrong is a design question" if lost else "low: a few runs of one world"
    lines += _related(item, merges)
    return lines + [f"- **Confidence:** {confidence}", "- **Explanation:** not explained yet", f"- **Answer:** `{number} investigate` / `{number} watch` / `{number} fine`"]


def render(summary: Mapping[str, Any], reference: Optional[Mapping[str, Any]], items: Sequence[Mapping[str, Any]], more: int,
           merges: Sequence[Mapping[str, Any]], date: str, repo: str, notes: Sequence[str] = ()) -> str:
    run = summary["run_id"]
    worlds = {c["world"] for c in summary["cells"]}
    lines = [MARKER, f"# Daily world review: {date}", "",
             f"Run [{run}](https://github.com/{repo}/actions/runs/{run}) on `{summary['sha'][:9]}` · {len(worlds)} worlds, {len(summary['cells'])} runs."]
    if reference is None:
        lines.append("Compared with: no earlier batch, so only the hard checks were read.")
    else:
        shared, total, new_worlds = picker.shared_runs(summary, reference)
        lines.append(f"Compared with run [{reference['run_id']}](https://github.com/{repo}/actions/runs/{reference['run_id']}): {shared} of {total} runs exist in both, "
                     f"{len(merges)} merge(s) to game code or content lie between them." + (f" New world(s): {', '.join(sorted(new_worlds))}." if new_worlds else ""))
    lines.append("")
    if not items:
        lines.append("**Nothing needs you today.**")
    for number, item in enumerate(items, 1):
        lines += block(number, item, summary, merges) + [""]
    if more:
        lines.append(f"{more} more in the technical report.")
    if reference is not None and picker.still_empty(summary, reference):
        lines.append("Still so: no town left in " + ", ".join(f"`{w}`" for w in picker.still_empty(summary, reference)) + ".")
    lines += [f"Counted differently, not an item: {note}" for note in notes]
    if not any(i["kind"] == "hard" for i in items):
        lines += ["## Hard checks", "No crash, no people eating people, no broken hard rule, same result under both hash seeds."
                  if summary.get("hash_pair") else "No crash, no people eating people, no broken hard rule. The hash-seed pair was not read."]
    numbers = {"run": run, "sha": summary["sha"], "items": [{"n": n, "id": i["id"], "value": i.get("now")} for n, i in enumerate(items, 1)]}
    if reference is not None:
        numbers["totals"] = picker.totals(picker.cells(summary), sorted(picker.cells(summary)))
    lines += ["", "<details><summary>Key numbers</summary>", "", "```json", json.dumps(numbers, sort_keys=True), "```", "</details>", ""]
    return "\n".join(lines)


def _summary(batch: Path) -> Dict[str, Any]:
    found = sorted(batch.glob("**/summary.json"))
    if not found:
        raise SystemExit(f"no summary.json under {batch}")
    return json.loads(found[0].read_text(encoding="utf-8"))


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
    items, more, notes = picker.pick(summary, reference, [_summary(p) for p in args.earlier], picker.read_records(args.batch),
                                     [m["sha"] for m in merges], json.loads(COUNTING_CHANGES.read_text(encoding="utf-8")))
    args.out.write_text(render(summary, reference, items, more, merges, args.date, args.repo, notes), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())

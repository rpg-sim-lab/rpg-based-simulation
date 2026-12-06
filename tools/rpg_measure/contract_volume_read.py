"""Executed read of the contract volume of two runs of one test on two trees (PRE and T), by body (TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED, AC 3).

Reads each run's own ``simulation_events.jsonl`` and the ``entity_personality_snapshots.jsonl`` beside it. Counts ``contract_offer_created``, ``contract_offer_accepted``,
``contract_milestone_completed``, ``contract_completed``, ``contract_expired_offer`` and ``contract_lapsed`` per event type, per contract kind (from the contract id) and per body
(the event's ``entity_id``), joins each body's role and class from its first snapshot and its kill tick from ``entity_killed``, and lists the bodies whose counts fall or vanish.
Facts only: it names no cause. Bodies are matched across the two runs by entity id; the id-set and role/class agreement of the two runs is printed first, because a world
regenerated between the trees could make that match wrong.

Usage: contract_volume_read.py --pre <PRE simulation_events.jsonl> --post <T simulation_events.jsonl> [--out report.md]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict
from typing import Any

CONTRACT_EVENTS = ("contract_offer_created", "contract_offer_accepted", "contract_milestone_completed", "contract_completed", "contract_expired_offer", "contract_lapsed")
KIND = re.compile(r"^cnt_([a-z]+)_")


def read_events(path: str) -> list[dict]:
    """The run's events in file order."""
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def read_bodies(events_path: str) -> dict[int, dict]:
    """Each body's role, class and first and last snapshot tick, from the snapshots file beside the events file ({} when absent)."""
    path = os.path.join(os.path.dirname(events_path), "entity_personality_snapshots.jsonl")
    bodies: dict[int, dict] = {}
    if not os.path.isfile(path):
        return bodies
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            row = json.loads(line)
            body = bodies.setdefault(row["entity_id"], {"role": row.get("role"), "class": row.get("class_id"), "first": row["tick"], "last": row["tick"]})
            body["last"] = max(body["last"], row["tick"])
    return bodies


def summarise(events: list[dict]) -> dict[str, Any]:
    """Per event type, per kind, per body counts, the body's contract ticks, and the kill ticks."""
    by_type: Counter = Counter()
    by_kind: dict[str, Counter] = defaultdict(Counter)
    by_body: dict[int, Counter] = defaultdict(Counter)
    ticks: dict[int, list[int]] = defaultdict(list)
    killed: dict[int, int] = {}
    for ev in events:
        etype = ev.get("event_type")
        if etype == "entity_killed":
            killed.setdefault(ev["entity_id"], ev["tick"])
        if etype not in CONTRACT_EVENTS:
            continue
        by_type[etype] += 1
        match = KIND.match(str((ev.get("payload") or {}).get("contract_id", "")))
        by_kind[match.group(1) if match else "?"][etype] += 1
        by_body[ev["entity_id"]][etype] += 1
        ticks[ev["entity_id"]].append(ev["tick"])
    return {"by_type": by_type, "by_kind": by_kind, "by_body": by_body, "ticks": ticks, "killed": killed}


def _n(counter: Counter, key: str) -> int:
    return counter.get(key, 0)


def identity_lines(pre: dict[int, dict], post: dict[int, dict]) -> list[str]:
    """Whether matching bodies by entity id is sound: the id sets and the role/class of the shared ids."""
    shared = sorted(set(pre) & set(post))
    differ = [i for i in shared if (pre[i]["role"], pre[i]["class"]) != (post[i]["role"], post[i]["class"])]
    return [f"- bodies: PRE {len(pre)}, T {len(post)}; shared ids {len(shared)}; only in PRE {len(set(pre) - set(post))}; only in T {len(set(post) - set(pre))}; "
            f"shared ids whose role/class differ {len(differ)}" + (f" (first: {differ[:5]})" if differ else "")]


def body_rows(pre: dict[str, Any], post: dict[str, Any], pre_b: dict[int, dict], post_b: dict[int, dict]) -> list[tuple]:
    """One row per body that has any contract event in either run, with its offers, accepts and milestones in each, sorted by the largest fall in offers+accepts+milestones."""
    rows = []
    for body in sorted(set(pre["by_body"]) | set(post["by_body"])):
        a, b = pre["by_body"].get(body, Counter()), post["by_body"].get(body, Counter())
        tri = ("contract_offer_created", "contract_offer_accepted", "contract_milestone_completed")
        delta = sum(_n(b, k) for k in tri) - sum(_n(a, k) for k in tri)
        info = post_b.get(body) or pre_b.get(body) or {}
        rows.append((delta, body, info.get("role"), info.get("class"), a, b, pre["killed"].get(body), post["killed"].get(body),
                     (pre_b.get(body) or {}).get("last"), (post_b.get(body) or {}).get("last"), min(pre["ticks"].get(body, [0]) or [0]), min(post["ticks"].get(body, [0]) or [0])))
    return sorted(rows)


def report(pre_events: list[dict], post_events: list[dict], pre_bodies: dict[int, dict], post_bodies: dict[int, dict], top: int = 25) -> list[str]:
    """The markdown lines of the read."""
    pre, post = summarise(pre_events), summarise(post_events)
    lines = ["## Contract volume, PRE vs T (executed, by body)", "", *identity_lines(pre_bodies, post_bodies), "",
             "| event type | PRE | T | change |", "|---|---|---|---|"]
    for etype in CONTRACT_EVENTS:
        lines.append(f"| {etype} | {pre['by_type'][etype]} | {post['by_type'][etype]} | {post['by_type'][etype] - pre['by_type'][etype]:+d} |")
    lines += ["", "| contract kind | " + " | ".join(f"{e.replace('contract_', '')} PRE/T" for e in CONTRACT_EVENTS) + " |", "|---|" + "---|" * len(CONTRACT_EVENTS)]
    for kind in sorted(set(pre["by_kind"]) | set(post["by_kind"])):
        lines.append(f"| {kind} | " + " | ".join(f"{pre['by_kind'][kind][e]}/{post['by_kind'][kind][e]}" for e in CONTRACT_EVENTS) + " |")
    rows = body_rows(pre, post, pre_bodies, post_bodies)
    lines += ["", f"Bodies by largest fall in offers+accepts+milestones (top {top}; counts are offer/accept/milestone PRE -> T; kill = entity_killed tick; last = last snapshot tick; first = first contract tick):", "",
              "| delta | entity | role | class | offers | accepts | milestones | kill PRE/T | last PRE/T | first contract PRE/T |", "|---|---|---|---|---|---|---|---|---|---|"]
    for delta, body, role, cls, a, b, kp, kt, lp, lt, fp, ft in rows[:top]:
        lines.append(f"| {delta:+d} | {body} | {role} | {cls} | {_n(a, CONTRACT_EVENTS[0])} -> {_n(b, CONTRACT_EVENTS[0])} | {_n(a, CONTRACT_EVENTS[1])} -> {_n(b, CONTRACT_EVENTS[1])} | "
                     f"{_n(a, CONTRACT_EVENTS[2])} -> {_n(b, CONTRACT_EVENTS[2])} | {kp}/{kt} | {lp}/{lt} | {fp}/{ft} |")
    gained = [r for r in rows if r[0] > 0]
    lines += ["", f"- bodies that lose volume: {sum(1 for r in rows if r[0] < 0)}; gain volume: {len(gained)}; unchanged: {sum(1 for r in rows if r[0] == 0)}; "
              f"net {sum(r[0] for r in rows):+d} (offers+accepts+milestones)",
              "- An event's entity_id is the body the event is logged on (the same id on an offer and its acceptance in the sample read); the other party of a contract is not in the payload.",
              "- This section names no cause. A cause is stated in the report only where a body's own timeline above shows it; otherwise it is reported as unattributed.", ""]
    return lines


def main(argv: list[str]) -> int:
    """CLI: print (and optionally write) the read; exit 0."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pre", required=True)
    ap.add_argument("--post", required=True)
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    text = "\n".join(report(read_events(args.pre), read_events(args.post), read_bodies(args.pre), read_bodies(args.post))) + "\n"
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

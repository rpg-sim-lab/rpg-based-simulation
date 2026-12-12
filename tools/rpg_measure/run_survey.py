"""The run survey: what a saved replay holds, per channel, goal and body. One pass, read-only, standard library only.

TCK-20261207-A-STANDING-THREE-VIEW-REVIEW-OF-ANY-SAVED-REPLAY (ports survey.py / digest.py of the lead's prototypes).
"""

from __future__ import annotations

import html
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional

from tools.rpg_measure.replay_reader import chunk_paths, iter_updates

CHANNELS = ("navigation", "interaction", "combat", "inventory", "biological", "identity", "lifecycle", "social", "strategic", "quest", "reward", "equipment")


def survey(replay_dir: Path | str) -> Dict[str, Any]:
    """Counts over the whole replay: updates per channel, goals chosen, deaths, kills, level-ups, and updates per body."""
    channels: Counter = Counter()
    goals: Counter = Counter()
    per_body: Counter = Counter()
    deaths = kills = level_ups = ticks = 0
    first: Optional[int] = None
    last = 0
    for t, U in iter_updates(replay_dir):
        ticks += 1
        first = t if first is None else first
        last = t
        for sid, u in (U.get("entity_updates") or {}).items():
            per_body[int(sid)] += 1
            for ch in CHANNELS:
                if u.get(ch):
                    channels[ch] += 1
            if u.get("resource_transfers"):
                channels["resource_transfers"] += 1
            tp = (u.get("navigation") or {}).get("target_purpose_set")
            if tp and tp.get("project_kind"):
                goals[tp["project_kind"]] += 1
            c = u.get("combat") or {}
            if c.get("alive_set") is False:
                deaths += 1
                if c.get("attacker_id"):
                    kills += 1
            if (u.get("identity") or {}).get("evolution_level_set"):
                level_ups += 1
    return {"chunks": len(chunk_paths(replay_dir)), "update_ticks": ticks, "first_tick": first, "last_tick": last, "bodies_updated": len(per_body),
            "channels": dict(sorted(channels.items())), "goals": dict(sorted(goals.items(), key=lambda kv: (-kv[1], kv[0]))),
            "deaths": deaths, "kills": kills, "level_ups": level_ups, "per_body": per_body}


def render_survey(s: Dict[str, Any], label: str, top: int = 15, names: Optional[Any] = None) -> str:
    E = html.escape
    pb: List[Any] = sorted(s["per_body"].items(), key=lambda kv: (-kv[1], kv[0]))[:top]
    nm = (lambda i: names.of(i)) if names else (lambda i: f"#{i}")
    rows = lambda d: "".join(f"<tr><td>{E(str(k))}</td><td>{v}</td></tr>" for k, v in d.items())  # noqa: E731
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Run survey: {E(label)}</title><style>body{{font-family:sans-serif;margin:20px}} table{{border-collapse:collapse;font-size:12px;margin-right:30px}} td,th{{border:1px solid #cbd5e1;padding:3px 6px}} .row{{display:flex;align-items:flex-start}}</style></head><body>
<h2>Run survey: {E(label)}</h2>
<p>{s['chunks']} chunks, {s['update_ticks']} updates, ticks {s['first_tick']}–{s['last_tick']}; {s['bodies_updated']} bodies updated; {s['deaths']} deaths ({s['kills']} with an attacker); {s['level_ups']} level-ups.</p>
<div class="row"><div><h3>Updates per channel</h3><table><tr><th>channel</th><th>updates</th></tr>{rows(s['channels'])}</table></div>
<div><h3>Goals chosen</h3><table><tr><th>goal</th><th>times</th></tr>{rows(s['goals'])}</table></div>
<div><h3>Busiest {top} bodies</h3><table><tr><th>body</th><th>updates</th></tr>{"".join(f"<tr><td>{E(nm(i))}</td><td>{n}</td></tr>" for i, n in pb)}</table></div></div></body></html>"""

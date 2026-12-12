"""Pure renderers for the three-view review: life records in, HTML and SVG strings out.

TCK-20261207-A-STANDING-THREE-VIEW-REVIEW-OF-ANY-SAVED-REPLAY. Ported from lead-planner-u24's prototypes
(life.py, tl.py, ledger.py, draw.py). No file access, no clock, no absolute paths: the same input gives the same bytes.
Standard library only; nothing from ``src``.
"""

from __future__ import annotations

import html
import math
from collections import Counter, defaultdict
from typing import Any, Dict, List, Optional, Sequence, Tuple

from tools.rpg_measure.replay_reader import KIND_RE, BodyLife

PALETTE = ("#2563eb", "#16a34a", "#c2410c", "#7c3aed", "#0891b2", "#be185d", "#4d7c0f", "#b45309")
PC = {"fatigue": "#a855f7", "hunger": "#f59e0b", "resolve_blocker": "#94a3b8", "none": "#e5e7eb", "combat_engage": "#dc2626",
      "combat_retreat": "#fb7185", "town_return": "#0ea5e9", "stabilize": "#14b8a6", "recover": "#22c55e"}
MC = {"REGROUP": "#6366f1", "WANDER": "#a3e635", "RETREAT": "#f472b6", "PURSUE": "#ef4444", "INTERCEPT": "#b91c1c",
      "REPOSITION": "#fbbf24", "HOLD": "#64748b"}
RC = {"LOW": "#bbf7d0", "NORMAL": "#fde68a", "HIGH": "#fdba74", "EXTREME": "#ef4444"}
REGION_FILL = {"TOWN": "#fde68a", "SETTLEMENT": "#fef3c7", "ROAD": "#e5e7eb", "WILDERNESS": "#dcfce7", "DUNGEON": "#e9d5ff", "CAMP": "#fecaca", "LAIR": "#fecaca"}
E = html.escape


class Names:
    """Body id -> kind name. A kind that no source knows is shown as unknown, never guessed."""

    def __init__(self, kinds: Dict[int, str], have_state: bool) -> None:
        self.kinds = kinds
        self.why = "kind unknown" if have_state else "kind unknown, no --state"

    def of(self, i: int) -> str:
        k = self.kinds.get(int(i))
        return f"{k}#{i}" if k else f"#{i} ({self.why})"

    def text(self, s: str) -> str:
        return KIND_RE.sub(lambda m: self.of(int(m.group(1))), s)


def _bounds(state: Optional[Dict[str, Any]], lives: Sequence[BodyLife]) -> Tuple[int, int, int, int]:
    xs: List[int] = []
    ys: List[int] = []
    for r in (state or {}).get("regions", {}).values():
        b = r["bounds"]
        xs += [b[0], b[2]]
        ys += [b[1], b[3]]
    if not xs:
        for life in lives:
            for _, x, y in life.pos:
                xs.append(x)
                ys.append(y)
    if not xs:
        return 0, 0, 1, 1
    return min(xs), min(ys), max(xs) + 1, max(ys) + 1


def _buildings(state: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    b = (state or {}).get("buildings") or []
    return sorted(b if isinstance(b, list) else list(b.values()), key=lambda x: x["id"])


def render_map(lives: Sequence[BodyLife], state: Optional[Dict[str, Any]], names: Names) -> str:
    X0, Y0, X1, Y1 = _bounds(state, lives)
    SC = 6.5
    W, H = (X1 - X0) * SC, (Y1 - Y0) * SC
    px = lambda x: (x - X0) * SC  # noqa: E731
    py = lambda y: (y - Y0) * SC  # noqa: E731
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W + 20:.0f}" height="{H + 20:.0f}" font-family="sans-serif"><g transform="translate(10,10)"><rect width="{W}" height="{H}" fill="#f8fafc" stroke="#94a3b8"/>']
    regions = (state or {}).get("regions", {})
    for rid, r in sorted(regions.items(), key=lambda kv: (-(kv[1]["bounds"][2] - kv[1]["bounds"][0]) * (kv[1]["bounds"][3] - kv[1]["bounds"][1]), kv[0])):
        b = r["bounds"]
        o.append(f'<rect x="{px(b[0])}" y="{py(b[1])}" width="{(b[2] - b[0] + 1) * SC}" height="{(b[3] - b[1] + 1) * SC}" fill="{REGION_FILL.get(r.get("kind"), "#f1f5f9")}" fill-opacity="0.55" stroke="#64748b" stroke-width="0.6"/>')
        o.append(f'<text x="{px(b[0]) + 3}" y="{py(b[1]) + 11}" font-size="10" fill="#334155">{E(str(rid))} ({E(str(r.get("kind", "")).lower())}, hazard {r.get("hazard_level", 0):g})</text>')
    for b in _buildings(state):
        x, y = b["position"]
        o.append(f'<rect x="{px(x) - 4}" y="{py(y) - 4}" width="8" height="8" fill="#1f2937"/><text x="{px(x) + 6}" y="{py(y) + 4}" font-size="9" fill="#111">{E(str(b["kind"]))} {b["id"]}</text>')
    for n, life in enumerate(lives):
        col = PALETTE[n % len(PALETTE)]
        P = life.pos
        if not P:
            continue
        o.append(f'<polyline points="{" ".join(f"{px(x):.1f},{py(y):.1f}" for _, x, y in P)}" fill="none" stroke="{col}" stroke-width="1.6" stroke-opacity="0.55"/>')
        t, x, y = P[0]
        o.append(f'<circle cx="{px(x)}" cy="{py(y)}" r="5" fill="white" stroke="{col}" stroke-width="2.5"><title>{E(names.of(life.id))} start t{t}</title></circle>')
        t, x, y = P[-1]
        dead = any("DEATH" in e for _, e in life.events)
        o.append(f'<text x="{px(x) - 5}" y="{py(y) + 5}" font-size="15" fill="{col}" font-weight="bold">{"✝" if dead else "■"}<title>{E(names.of(life.id))} {"died" if dead else "last seen"} t{t}</title></text>')
        for tt, e in life.events:
            if "KILLS" in e:
                q = [p for p in P if p[0] <= tt]
                if q:
                    _, x, y = q[-1]
                    o.append(f'<text x="{px(x) - 5}" y="{py(y) + 5}" font-size="13" fill="#b91c1c">★<title>t{tt} {E(names.text(e))}</title></text>')
    ly = H - 14 - 16 * len(lives) - 24
    o.append(f'<rect x="8" y="{ly - 14}" width="300" height="{16 * len(lives) + 40}" fill="white" fill-opacity="0.9" stroke="#94a3b8"/>')
    for k, life in enumerate(lives):
        o.append(f'<line x1="16" y1="{ly + k * 16}" x2="40" y2="{ly + k * 16}" stroke="{PALETTE[k % len(PALETTE)]}" stroke-width="3"/><text x="46" y="{ly + k * 16 + 4}" font-size="11">{E(names.of(life.id))}</text>')
    o.append(f'<text x="16" y="{ly + 16 * len(lives) + 4}" font-size="10">○ start   ✝ death   ■ last seen   ★ a kill   ▪ building</text></g></svg>')
    return "".join(o)


def _step(last_tick: int) -> int:
    return 500 if last_tick > 2000 else 100 if last_tick > 400 else 20


def render_timelines(lives: Sequence[BodyLife], names: Names, last_tick: int) -> List[str]:
    T = max(last_tick, 1)
    TW, LX, RH = 1100, 150, 16
    tx = lambda t: LX + t / T * TW  # noqa: E731

    def bands(dct: Dict[int, str], y: int, cols: Dict[str, str], label: str) -> List[str]:
        ks = sorted(dct.items())
        s = [f'<text x="4" y="{y + 12}" font-size="11">{E(label)}</text>']
        for n, (t, v) in enumerate(ks):
            t2 = ks[n + 1][0] if n + 1 < len(ks) else T
            s.append(f'<rect x="{tx(t):.1f}" y="{y}" width="{max(tx(t2) - tx(t), 0.6):.1f}" height="{RH - 2}" fill="{cols.get(v, "#cbd5e1")}"><title>t{t}-{t2}: {E(str(v))}</title></rect>')
        return s

    def density(evs: Sequence[Tuple[int, str]], y: int, label: str, col: str, binw: int = 50) -> List[str]:
        cnt: Counter = Counter(t // binw for t, _ in evs)
        mx = max(cnt.values()) if cnt else 1
        s = [f'<text x="4" y="{y + 12}" font-size="11">{E(label)}</text>']
        for b in sorted(cnt):
            s.append(f'<rect x="{tx(b * binw):.1f}" y="{y}" width="{TW * binw / T:.1f}" height="{RH - 2}" fill="{col}" fill-opacity="{0.15 + 0.85 * cnt[b] / mx:.2f}"><title>t{b * binw}: {cnt[b]}</title></rect>')
        return s

    panels = []
    for n, life in enumerate(lives):
        col = PALETTE[n % len(PALETTE)]
        y = 22
        s = [f'<text x="4" y="14" font-size="13" font-weight="bold" fill="{col}">{E(names.of(life.id))}</text>']
        s += bands(life.purpose, y, PC, "pursuing (goal)")
        y += RH
        s += bands(life.mode, y, MC, "moving how")
        y += RH
        risk = {t: l.split("=")[1] for t, l in life.adds.get("belief", []) if "=" in l}
        s += bands(risk, y, RC, "believes: combat risk")
        y += RH
        for kind, c in (("danger", "#dc2626"), ("hunger", "#f59e0b"), ("fatigue", "#a855f7"), ("trauma", "#7c3aed"), ("opportunity", "#16a34a")):
            ev = [(t, l) for t, l in life.adds.get("concern", []) if l == kind]
            if ev:
                s += density(ev, y, f"worried: {kind}", c)
                y += RH
        for kind, c in (("social", "#0ea5e9"), ("access", "#475569")):
            ev = [(t, l) for t, l in life.adds.get("blocker", []) if l == kind]
            if ev:
                s += density(ev, y, f"blocked: {'no partner' if kind == 'social' else 'access/congestion'}", c)
                y += RH
        s.append(f'<text x="4" y="{y + 12}" font-size="11">what happened</text>')
        for t, e in life.events:
            m = None
            if "DEATH" in e:
                m = ("✝", "#000")
            elif "KILLS" in e:
                m = ("★", "#b91c1c")
            elif e.startswith("hit by"):
                m = ("|", "#ef4444")
            elif e.startswith("hits "):
                m = ("|", "#111827")
            elif e.startswith("eats"):
                m = ("●", "#16a34a")
            elif e == "sleeps":
                m = ("●", "#2563eb")
            elif "pregnant" in e:
                m = ("♥", "#db2777")
            if m:
                s.append(f'<text x="{tx(t) - 3:.1f}" y="{y + 12}" font-size="11" fill="{m[1]}">{m[0]}<title>t{t} {E(names.text(e))}</title></text>')
        y += RH + 4
        for t in range(0, T + 1, _step(T)):
            s.append(f'<line x1="{tx(t)}" y1="20" x2="{tx(t)}" y2="{y}" stroke="#cbd5e1" stroke-width="0.5"/><text x="{tx(t) - 8}" y="{y + 11}" font-size="9">t{t}</text>')
        panels.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{LX + TW + 20}" height="{y + 18}" font-family="sans-serif">{"".join(s)}</svg>')
    return panels


def _legend(cols: Dict[str, str]) -> str:
    return " ".join(f'<span style="display:inline-block;width:12px;height:10px;background:{c}"></span> {E(k)}' for k, c in cols.items())


def _notes_block(notes: Sequence[str]) -> str:
    if not notes:
        return ""
    return '<div class="notes"><b>Not in this page</b><ul>' + "".join(f"<li>{E(n)}</li>" for n in notes) + "</ul></div>"


_STYLE = ("body{font-family:sans-serif;margin:20px;color:#111} .leg{font-size:12px;margin:4px 0} p{max-width:1100px} "
          ".notes{background:#fef9c3;border:1px solid #eab308;padding:6px 12px;max-width:1100px;font-size:12px}")


def render_three_lives(lives: Sequence[BodyLife], state: Optional[Dict[str, Any]], names: Names, last_tick: int, label: str, notes: Sequence[str]) -> str:
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Three-view review: {E(label)}</title><style>{_STYLE}</style></head><body>
<h2>Three-view review: {E(label)}, to tick {last_tick}</h2>
<p>From the per-tick replay. Hover any mark for its tick and detail.</p>{_notes_block(notes)}
<h3>Where they went</h3>{render_map(lives, state, names)}
<h3>What they pursued, thought, worried about and were blocked by</h3>
<div class="leg"><b>pursuing:</b> {_legend(PC)}</div><div class="leg"><b>moving how:</b> {_legend(MC)}</div><div class="leg"><b>combat risk belief:</b> {_legend(RC)}</div>
<div class="leg"><b>what happened:</b> <span style="color:#ef4444">|</span> hit taken &nbsp; | hit dealt &nbsp; <span style="color:#b91c1c">★</span> kill &nbsp; <span style="color:#16a34a">●</span> eats &nbsp; <span style="color:#2563eb">●</span> sleeps &nbsp; <span style="color:#db2777">♥</span> pregnancy &nbsp; ✝ death. Worry/blocker rows are shaded by how often each was raised per 50 ticks.</div>
{"<br>".join(render_timelines(lives, names, last_tick))}
</body></html>"""


# ---- decision ledger -------------------------------------------------------------------------------------------------

def episodes(life: BodyLife) -> Tuple[List[Dict[str, Any]], Counter, Dict[str, List[int]]]:
    """One episode per goal change, with the needs, belief, worries and events around it; plus switch counts and durations."""
    rows = life.rows
    lm: Optional[int] = None
    ls = 0
    for rec in rows:
        rec["need"] = {"meal": None if lm is None else rec["t"] - lm, "sleep": rec["t"] - ls}
        if "ate" in rec["ev"]:
            lm = rec["t"]
        if "slept" in rec["ev"]:
            ls = rec["t"]
    eps: List[Dict[str, Any]] = []
    cur: Optional[Dict[str, Any]] = None
    last_goal = None
    belief, group, posture = "?", None, None
    worry: Counter = Counter()
    blk: Counter = Counter()
    evs: List[str] = []

    def close(end: int) -> None:
        if cur is not None:
            cur.update(end=end, worry=worry.most_common(3), blk=blk.most_common(3), evs=evs[:], belief_end=belief)
            eps.append(dict(cur))

    for rec in rows:
        if rec.get("beliefs"):
            belief = rec["beliefs"][-1].split("=")[-1]
        if rec.get("group"):
            group = rec["group"]
        if rec.get("posture"):
            posture = rec["posture"]
        g = rec.get("goal")
        if g and g != last_goal:
            close(rec["t"])
            last_goal = g
            n = rec["need"]
            cur = {"start": rec["t"], "goal": g, "mode": rec.get("mode"), "obj": rec.get("obj"), "target": rec.get("target"), "pos": rec.get("pos"),
                   "meal": n["meal"], "sleep": n["sleep"], "belief": belief, "group": group, "posture": posture, "coop": rec.get("coop")}
            worry, blk, evs = Counter(), Counter(), []
        for k, _s in rec.get("concerns") or []:
            worry[str(k)] += 1
        for k, s in rec.get("blockers") or []:
            blk[f"{k}:{s}"] += 1
        for e in rec["ev"]:
            evs.append(f"t{rec['t']} {e}")
    if rows:
        close(rows[-1]["t"])
    tr: Counter = Counter((a["goal"], b["goal"]) for a, b in zip(eps, eps[1:]))
    dur: Dict[str, List[int]] = defaultdict(list)
    for e in eps:
        dur[e["goal"]].append(e["end"] - e["start"])
    return eps, tr, dict(dur)


def _switch_svg(tr: Counter, dur: Dict[str, List[int]]) -> str:
    goals = sorted(dur, key=lambda g: (-sum(dur[g]), g))
    N = max(len(goals), 1)
    R, cx, cy = 170, 230, 230
    pos = {g: (cx + R * math.cos(2 * math.pi * k / N), cy + R * math.sin(2 * math.pi * k / N)) for k, g in enumerate(goals)}
    mx = max(tr.values()) if tr else 1
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="470" height="470" font-family="sans-serif"><defs><marker id="a" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto"><path d="M0,0 L7,3 L0,6 z" fill="#475569"/></marker></defs>']
    for (a, b), n in sorted(tr.items(), key=lambda kv: (-kv[1], kv[0])):
        (x1, y1), (x2, y2) = pos[a], pos[b]
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy) or 1
        ox, oy = -dy / L * 6, dx / L * 6
        svg.append(f'<line x1="{x1 + ox + dx / L * 34:.0f}" y1="{y1 + oy + dy / L * 34:.0f}" x2="{x2 + ox - dx / L * 34:.0f}" y2="{y2 + oy - dy / L * 34:.0f}" stroke="#475569" stroke-opacity="{0.25 + 0.75 * n / mx:.2f}" stroke-width="{1 + 5 * n / mx:.1f}" marker-end="url(#a)"><title>{E(a)} → {E(b)}: {n}</title></line>')
    big = max((sum(v) for v in dur.values()), default=1) or 1
    for g, (x, y) in pos.items():
        tot = sum(dur[g])
        svg.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{14 + 26 * tot / big:.0f}" fill="#e0e7ff" stroke="#4338ca"><title>{E(g)}: {len(dur[g])} times, {tot} ticks</title></circle><text x="{x:.0f}" y="{y + 4:.0f}" font-size="11" text-anchor="middle">{E(g)}</text>')
    svg.append("</svg>")
    return "".join(svg)


def _fmt(x: Optional[int]) -> str:
    return "?" if x is None else f"{x:.0f}"


def _evsum(evs: Sequence[str], names: Names) -> str:
    c: Counter = Counter(names.text(e).split(" ", 1)[1].split(" for ")[0].split(" (")[0] for e in evs)
    keys = [names.text(e) for e in evs if "DIED" in e or "killed" in e or "slept" in e or "pregnant" in e]
    return "; ".join([f"{k} ×{n}" for k, n in sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[:4]] + keys[:3])


def _trace_for(trace: Optional[List[Dict[str, Any]]], tick: int) -> str:
    """The latest decision-trace entry at or before ``tick``: the chosen route and its runners-up with scores."""
    best = None
    for e in trace or []:
        if e["tick"] <= tick:
            best = e
        else:
            break
    if not best:
        return ""
    return "; ".join(f"{r['route_kind']} {r['score']:.2f}" + (" ✓" if r.get("selected") else "") for r in best.get("routes", [])[:5]) + f" (t{best['tick']})"


def render_ledger(life: BodyLife, state: Optional[Dict[str, Any]], names: Names, last_tick: int, label: str, notes: Sequence[str],
                  trace: Optional[List[Dict[str, Any]]] = None, have_trace: bool = False) -> str:
    eps, tr, dur = episodes(life)
    bld = {str(b["id"]): b["kind"] for b in _buildings(state)}
    fin = ((state or {}).get("entities") or {}).get(str(life.id))
    trs = "".join(f"<tr><td>{E(str(a))}</td><td>→</td><td>{E(str(b))}</td><td>{n}</td></tr>" for (a, b), n in sorted(tr.items(), key=lambda kv: (-kv[1], kv[0]))[:15])
    durs = "".join(f"<tr><td>{E(g)}</td><td>{len(v)}</td><td>{sum(v)}</td><td>{sum(v) // max(1, len(v))}</td></tr>" for g, v in sorted(dur.items(), key=lambda kv: (-sum(kv[1]), kv[0])))
    show_trace = bool(trace)
    rws = ""
    for e in eps:
        if e["end"] - e["start"] < 3 and not e["evs"]:
            continue
        tgt = e.get("obj") or ""
        bid = next((p for p in str(tgt).split("_") if p in bld), None)
        tgt_s = f"{tgt}" + (f" ({bld[bid]})" if bid else "")
        runners = f"<td><small>{E(_trace_for(trace, e['start']))}</small></td>" if show_trace else ""
        rws += (f"<tr><td>t{e['start']}–{e['end']}</td><td><b>{E(str(e['goal']))}</b><br><small>{E(str(e['mode']))} {E(tgt_s)}</small></td>"
                f"<td>last meal {'never' if e['meal'] is None else _fmt(e['meal']) + ' ticks ago'}<br>last sleep {_fmt(e['sleep'])} ticks ago</td><td>{E(str(e['belief']))}</td>"
                f"<td>{E(', '.join(f'{k} ×{n}' for k, n in e['worry']))}</td><td>{E(', '.join(f'{k} ×{n}' for k, n in e['blk']))}</td>"
                f"<td><small>{E(str(e['posture'] or ''))} {E(str(e['coop'] or ''))}<br>group {E(str(e['group'][2]) if e['group'] else '-')}</small></td>"
                f"<td><small>{E(_evsum(e['evs'], names))}</small></td>{runners}</tr>")
    end_state = ""
    if fin:
        b = fin["biological"]
        end_state = f" At the end the stored state reads hunger {b['hunger']:.0f}/100, sleep debt {b['sleep_debt']:.0f}, last sleep t{b['last_sleep_tick']}."
    trace_note = ("The decision trace gives the scored routes beside each row." if show_trace
                  else ("The decision trace has no entries for this body." if have_trace else "Rejected alternatives and their scores are not in this replay (no decision_trace.jsonl)."))
    extra_head = "<th>routes scored (✓ chosen)</th>" if show_trace else ""
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Decision ledger {E(names.of(life.id))}</title><style>{_STYLE} table{{border-collapse:collapse;font-size:12px}} td,th{{border:1px solid #cbd5e1;padding:3px 6px;vertical-align:top}} th{{background:#f1f5f9;position:sticky;top:0}} .row{{display:flex;gap:30px;align-items:flex-start}}</style></head><body>
<h2>Decision ledger: {E(names.of(life.id))}, {E(label)}, to tick {last_tick}</h2>
<p>One row per goal change (rows under 3 ticks with nothing happening are hidden). Needs are shown as ticks since the last meal and last sleep seen in the replay (sleep counted from t0).{E(end_state)} {E(trace_note)}</p>{_notes_block(notes)}
<div class="row"><div><h3>Goal switches</h3>{_switch_svg(tr, dur)}</div><div><h3>Time per goal</h3><table><tr><th>goal</th><th>times picked</th><th>ticks total</th><th>avg ticks</th></tr>{durs}</table>
<h3>Most common switches</h3><table>{trs}</table></div></div>
<h3>Ledger ({len(eps)} goal changes)</h3><table><tr><th>when</th><th>goal (how, objective)</th><th>needs at start</th><th>combat-risk belief</th><th>worries raised</th><th>blocked by</th><th>posture / team-up / group</th><th>what happened</th>{extra_head}</tr>{rws}</table></body></html>"""

"""Read-only reader for a saved kernel replay (a directory of ``chunk_NNNN.json`` files).

TCK-20261207-A-STANDING-THREE-VIEW-REVIEW-OF-ANY-SAVED-REPLAY.

The replay holds per-tick ``REFINED_UPDATE`` records. This module only reads them; it imports nothing from ``src``
(the standard library only), so a run of any tool built on it needs no S9 for importing the engine.

Reusable by the metrics ticket (A2): ``iter_updates`` streams a replay one chunk at a time, ``collect_lives`` gathers
the per-body streams for any set of ids in ONE pass, and ``body_activity`` counts every body's updates in one pass.

What a replay does NOT carry (it comes from the run's canonical state, ``--state``, or is unknown):
regions, buildings, the kind and archetype of a body, end-state needs, and the rejected alternatives of a decision.
"""

from __future__ import annotations

import gzip
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Optional, Set, Tuple

_CHUNK = re.compile(r"^chunk_(\d+)\.json$")
KIND_MARK = "{k:%d}"  # a body id inside an event text; resolved to its kind name at render time
KIND_RE = re.compile(r"\{k:(\d+)\}")
RANGES_SHOWN = 3


class ReplayError(Exception):
    """The replay directory or one of its files cannot be read."""


def chunk_paths(replay_dir: Path | str) -> List[Path]:
    """The chunk files of a replay, in chunk order."""
    d = Path(replay_dir)
    if not d.is_dir():
        raise ReplayError(f"replay directory not found: {d.name}")
    found = sorted((int(m.group(1)), p) for p in d.iterdir() if (m := _CHUNK.match(p.name)))
    if not found:
        raise ReplayError(f"no chunk_NNNN.json files in {d.name}")
    return [p for _, p in found]


def replay_incomplete(manifest: Any) -> Optional[str]:
    """Why the replay this manifest describes is not the whole run, or None.

    A manifest written before the missing-tick fields (``ticks_without_replay``, ``unwritten_chunks``, ``evicted_events``) is judged by its status
    and its dropped events only, and a reason given for one says that missing ticks cannot be seen.
    """
    try:
        status, metrics = manifest["status"], manifest["metrics"]
        dropped = metrics["dropped_events"]
        causes = [f"the replay's status is {status}"] if status != "COMPLETED" else []
        if dropped:
            causes.append(f"the replay dropped {dropped} event(s)")
        if metrics.get("evicted_events"):
            causes.append(f"the replay evicted {metrics['evicted_events']} event(s)")
        missing = manifest.get("ticks_without_replay")
        if missing and missing["total"]:
            ranges = [f"{first}-{last}" for first, last in missing["ranges"][:RANGES_SHOWN]]
            more = ", ..." if len(missing["ranges"]) > RANGES_SHOWN else ""
            causes.append(f"{missing['total']} tick(s) have no replay ({', '.join(ranges)}{more})")
        if manifest.get("unwritten_chunks"):
            causes.append(f"{len(manifest['unwritten_chunks'])} replay chunk(s) were not written")
    except (KeyError, TypeError, ValueError, AttributeError):
        return "no readable replay manifest"
    if causes and missing is None:
        causes.append("this manifest predates the missing-tick fields, so missing ticks cannot be seen")
    return "; ".join(causes) or None


def iter_records(replay_dir: Path | str) -> Iterator[Dict[str, Any]]:
    """Every record of the replay in order, one chunk in memory at a time."""
    for path in chunk_paths(replay_dir):
        try:
            with open(path, encoding="utf-8") as fh:
                records = json.load(fh)
        except (OSError, json.JSONDecodeError) as exc:
            raise ReplayError(f"cannot read {path.name}: {exc}") from exc
        if not isinstance(records, list):
            raise ReplayError(f"{path.name} is not a JSON list of records")
        yield from records


def iter_updates(replay_dir: Path | str) -> Iterator[Tuple[int, Dict[str, Any]]]:
    """(tick, update) for every REFINED_UPDATE record, in order."""
    for rec in iter_records(replay_dir):
        if rec.get("event_type") != "REFINED_UPDATE":
            continue
        yield int(rec["tick"]), rec["payload"]["update"]


def load_state(path: Path | str) -> Dict[str, Any]:
    """The run's canonical state (gzip JSON): regions, buildings and the final entities."""
    try:
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            state = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        raise ReplayError(f"cannot read state {Path(path).name}: {exc}") from exc
    if not isinstance(state, dict):
        raise ReplayError(f"state {Path(path).name} is not a JSON object")
    return state


def load_decision_trace(path: Path | str) -> Dict[int, List[Dict[str, Any]]]:
    """decision_trace.jsonl as entity id -> its entries sorted by tick (src/observability/cognition/decision_trace_writer.py)."""
    out: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    e = json.loads(line)
                    out[int(e["entity_id"])].append(e)
    except (OSError, json.JSONDecodeError, KeyError, ValueError) as exc:
        raise ReplayError(f"cannot read decision trace {Path(path).name}: {exc}") from exc
    for entries in out.values():
        entries.sort(key=lambda e: e["tick"])
    return dict(out)


def kinds_from_state(state: Optional[Dict[str, Any]]) -> Dict[int, str]:
    """body id -> archetype id (else kind) from a canonical state; {} without one."""
    if not state:
        return {}
    return {int(k): (e.get("properties", {}).get("archetype_id") or e.get("kind") or "?") for k, e in state.get("entities", {}).items()}


@dataclass
class BodyLife:
    """Everything one body did in a replay, gathered in one pass."""

    id: int
    pos: List[Tuple[int, int, int]] = field(default_factory=list)  # (tick, x, y)
    mode: Dict[int, str] = field(default_factory=dict)  # tick -> movement mode set
    purpose: Dict[int, str] = field(default_factory=dict)  # tick -> goal (project kind) set
    adds: Dict[str, List[Tuple[int, str]]] = field(default_factory=lambda: defaultdict(list))  # belief/concern/blocker/...
    events: List[Tuple[int, str]] = field(default_factory=list)  # (tick, text); ids are KIND_MARK placeholders
    act: List[Tuple[int, str]] = field(default_factory=list)
    contracts: Counter = field(default_factory=Counter)
    rows: List[Dict[str, Any]] = field(default_factory=list)  # one per replay tick, for the ledger


@dataclass
class RunFacts:
    """Whole-run facts seen on the way."""

    first_tick: Optional[int] = None
    last_tick: Optional[int] = None
    chunks: int = 0
    updates: int = 0
    spawned_kinds: Dict[int, str] = field(default_factory=dict)  # from entities_add / kind_set, when present


def _label_kind(x: Dict[str, Any]) -> str:
    return str(x.get("kind") or x.get("blocker_kind") or x.get("concern_kind") or x.get("reason") or x.get("id"))


def _note_spawns(facts: RunFacts, U: Dict[str, Any], eu: Dict[str, Any]) -> None:
    for e in U.get("entities_add") or []:
        if isinstance(e, dict) and e.get("id") is not None and (e.get("properties", {}).get("archetype_id") or e.get("kind")):
            facts.spawned_kinds[int(e["id"])] = e.get("properties", {}).get("archetype_id") or e["kind"]
    for sid, u in eu.items():
        if u.get("kind_set"):
            facts.spawned_kinds.setdefault(int(sid), str(u["kind_set"]))


def body_activity(replay_dir: Path | str) -> Tuple[Counter, RunFacts]:
    """One pass over everything: updates per body, plus the run facts. Used to pick the busiest bodies."""
    counts: Counter = Counter()
    facts = RunFacts(chunks=len(chunk_paths(replay_dir)))
    for t, U in iter_updates(replay_dir):
        facts.updates += 1
        facts.first_tick = t if facts.first_tick is None else facts.first_tick
        facts.last_tick = t
        eu = U.get("entity_updates") or {}
        for sid in eu:
            counts[int(sid)] += 1
        _note_spawns(facts, U, eu)
    return counts, facts


def busiest(counts: Counter, n: int) -> List[int]:
    """The n bodies with most updates; ties broken by lower id so the choice is deterministic."""
    return [i for i, _ in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:n]]


def collect_lives(replay_dir: Path | str, ids: Iterable[int]) -> Tuple[Dict[int, BodyLife], RunFacts]:
    """One pass over the replay gathering the streams of every id in ``ids``."""
    ids = sorted(set(int(i) for i in ids))
    idset: Set[int] = set(ids)
    sids = {str(i) for i in ids}
    lives = {i: BodyLife(i) for i in ids}
    facts = RunFacts(chunks=len(chunk_paths(replay_dir)))
    lastreg: Dict[int, Any] = {}
    grp: Dict[int, Any] = {}
    for t, U in iter_updates(replay_dir):
        facts.updates += 1
        facts.first_tick = t if facts.first_tick is None else facts.first_tick
        facts.last_tick = t
        eu = U.get("entity_updates") or {}
        _note_spawns(facts, U, eu)
        hits: Dict[int, List[str]] = defaultdict(list)
        for sid, u in eu.items():
            c = u.get("combat")
            if c and c.get("attacker_id") in idset and c.get("damage_taken"):
                a = c["attacker_id"]
                hits[a].append(f"hit {KIND_MARK % int(sid)} for {c['damage_taken']}" + (" (killed)" if c.get("alive_set") is False else ""))
                lives[a].events.append((t, f"hits {KIND_MARK % int(sid)} for {c['damage_taken']}" + (" — KILLS it" if c.get("alive_set") is False else "")))
        rejected: Dict[int, List[str]] = defaultdict(list)
        for x in U.get("rejection_events") or []:
            a = x.get("actor_id")
            if a in idset:
                lives[a].act.append((t, f"blocked:{x['action_kind']}:{x['reason']}"))
                rejected[a].append(f"refused: {x['action_kind']} ({x['reason']})")
        group_now: Dict[int, Tuple[Any, ...]] = {}
        for g in U.get("groups_add_or_update") or []:
            for m in g.get("member_ids", []):
                if m in idset:
                    group_now[m] = (g["id"], g.get("leader_id"), tuple(g["member_ids"]))
                    key = (g["id"], g.get("leader_id"))
                    if grp.get(m) != key:
                        grp[m] = key
                        lives[m].events.append((t, f"in group {g['id']} led by {KIND_MARK % int(g['leader_id']) if g.get('leader_id') is not None else 'nobody'}"
                                                   f" (members {g['member_ids']}, role {g.get('roles', {}).get(str(m))})"))
        for i in ids:
            life = lives[i]
            u = eu.get(str(i))
            rec: Dict[str, Any] = {"t": t, "ev": list(hits.get(i, [])) + rejected.get(i, [])}
            if i in group_now:
                rec["group"] = group_now[i]
            if u:
                _absorb(life, t, u, rec, lastreg, i)
            life.rows.append(rec)
    return lives, facts


def _absorb(life: BodyLife, t: int, u: Dict[str, Any], rec: Dict[str, Any], lastreg: Dict[int, Any], i: int) -> None:
    ev, act = life.events, life.act
    if u.get("new_position"):
        x, y = u["new_position"]
        life.pos.append((t, x, y))
        rec["pos"] = [x, y]
    nav = u.get("navigation") or {}
    tp = nav.get("target_purpose_set")
    mm = nav.get("movement_mode_set")
    it = (u.get("interaction") or {}).get("kind")
    lab = f"interact:{it}" if it else (f"{tp.get('movement_mode')}→{tp.get('project_kind')}" if tp else mm)
    if lab:
        act.append((t, lab))
    if mm:
        life.mode[t] = mm
    if tp and tp.get("project_kind"):
        life.purpose[t] = tp["project_kind"]
    if tp:
        rec["goal"], rec["mode"] = tp.get("project_kind"), tp.get("movement_mode")
    if nav.get("target_set"):
        rec["target"] = nav["target_set"]
    rg = nav.get("region_id_set")
    if rg and lastreg.get(i) != rg:
        lastreg[i] = rg
        ev.append((t, f"enters region {rg}"))
    st = u.get("strategic") or {}
    b = u.get("biological") or {}
    c = u.get("combat") or {}
    pu = u.get("property_updates") or {}
    if st.get("current_objective_id_set") is not None:
        rec["obj"] = st["current_objective_id_set"]
        life.adds["objective"].append((t, str(st["current_objective_id_set"])))
    rec["bio"] = {k: b.get(k) for k in ("hunger_delta", "hunger_set", "sleep_debt_delta", "sleep_debt_set", "last_sleep_tick_set", "last_meal_tick_set")} if b else None
    rec["concerns"] = [(x.get("kind"), x.get("source")) for x in st.get("concerns_add_or_update") or []]
    rec["blockers"] = [(x.get("kind"), x.get("subject")) for x in st.get("blockers_add_or_update") or []]
    rec["beliefs"] = [f"{x.get('subject')}={x.get('claim')}" for x in st.get("beliefs_add_or_update") or []]
    for x in st.get("blockers_add_or_update") or []:
        life.adds["blocker"].append((t, str(x.get("kind") or x.get("blocker_kind") or x.get("reason") or x.get("id"))))
    for x in st.get("concerns_add_or_update") or []:
        life.adds["concern"].append((t, str(x.get("kind") or x.get("concern_kind") or x.get("id"))))
    for x in st.get("beliefs_add_or_update") or []:
        life.adds["belief"].append((t, f"{x.get('subject')}={x.get('claim')}"))
    for key, cat in (("projects_add_or_update", "project"), ("committed_intentions_add_or_update", "intention"), ("leads_add_or_update", "lead")):
        for x in st.get(key) or []:
            life.adds[cat].append((t, _label_kind(x)))
    for x in st.get("contracts_add_or_update") or []:
        life.contracts[x.get("kind") or x.get("contract_kind") or x.get("type") or str(sorted(x.keys())[:3])] += 1
    for x in st.get("turning_points_add") or []:
        ev.append((t, f"TURNING POINT {x}"))
    if c.get("damage_taken"):
        by = c.get("attacker_id")
        who = KIND_MARK % int(by) if by else "hazard"
        ev.append((t, f"hit by {who} for {c['damage_taken']}" + (f" (hazard {c['hazard_damage']})" if c.get("hazard_damage") else "") + (" — DIES" if c.get("alive_set") is False else "")))
        rec["ev"].append(f"took {c['damage_taken']} from {who}" + (" (DIED)" if c.get("alive_set") is False else ""))
    idn = u.get("identity") or {}
    if idn.get("evolution_points_delta"):
        ev.append((t, f"+{idn['evolution_points_delta']} XP"))
    if idn.get("evolution_level_set"):
        ev.append((t, f"LEVEL UP → {idn['evolution_level_set']}"))
    for k in ("learned_skills", "recipes_learned", "traits_add", "breakthroughs_add"):
        if idn.get(k):
            ev.append((t, f"{k}: {idn[k]}"))
    if idn.get("role_set") is not None or idn.get("class_id_set"):
        ev.append((t, f"role/class → {idn.get('role_set')}/{idn.get('class_id_set')}"))
    inv = u.get("inventory") or {}
    if inv.get("items_add") or inv.get("items_remove") or inv.get("gold_delta"):
        ev.append((t, f"inventory +{inv.get('items_add')} -{inv.get('items_remove')} gold {(inv.get('gold_delta') or 0):+}"))
    for rt in u.get("resource_transfers") or []:
        ev.append((t, f"transfer {rt.get('transfer_kind')} " + json.dumps({k: v for k, v in sorted(rt.items()) if v not in (None, 0, [], {}, "") and k != "transfer_kind"})[:160]))
    if (b.get("hunger_delta") or 0) <= -20:
        ev.append((t, f"eats (hunger {b['hunger_delta']:+})"))
        rec["ev"].append("ate")
    if b.get("last_sleep_tick_set") is not None:
        ev.append((t, "sleeps"))
        rec["ev"].append("slept")
    lc = u.get("lifecycle") or {}
    if lc.get("pregnancy_set"):
        p = lc["pregnancy_set"]
        ev.append((t, f"becomes pregnant (father {KIND_MARK % int(p['father_entity_id'])}, due t{p['due_tick']})"))
        rec["ev"].append("became pregnant")
    if lc.get("death_reason_set"):
        ev.append((t, f"DEATH: {lc['death_reason_set']}"))
    if lc.get("dependent_entity_ids_add"):
        ev.append((t, f"gains dependent {lc['dependent_entity_ids_add']}"))
    so = u.get("social") or {}
    if so.get("nemesis_promotion"):
        ev.append((t, f"nemesis: {so['nemesis_promotion']}"))
    for x in so.get("contracts_add") or []:
        ev.append((t, f"contract {str(x)[:120]}"))
    if so.get("heroism_delta"):
        ev.append((t, f"heroism {so['heroism_delta']:+.2f}"))
    if pu.get("last_combat_posture"):
        rec["posture"] = f"{pu['last_combat_posture']} vs #{pu.get('last_combat_posture_target')}"
    if pu.get("last_cooperation_decision"):
        rec["coop"] = pu["last_cooperation_decision"]

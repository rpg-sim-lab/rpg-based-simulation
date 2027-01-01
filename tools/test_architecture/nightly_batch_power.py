"""The power score of one run's creatures and fights (the nightly batch's ``power`` block), from the run's cause record, its
``combat_engagement_started`` events and the final stats of the living. No ``src`` import.

A fight is put together from the blows of one pair of bodies, never from the start events: a struck body that hits back at an unhurt attacker
writes a second one. It ends when more than ``gap_ticks`` ticks pass without a blow of the pair, or with the death of one of them. Who began is
the striker of the first blow (of two blows in that one tick, the first row of the record).

Block: ``weights`` date and commit; ``settings``; ``began`` kind of the beginner -> ``[stronger, about equal, weaker, less than half]`` (fights of
two); ``began_helped`` the same for all helped fights; ``winners`` per gap ``[fights with a winner, won by the weaker]`` (fights of two);
``no_winner``; ``fights``; ``judged`` (fights with a score for both); ``scores`` kind -> ``[level, score]`` of the bodies alive at the end.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from tools.test_architecture.nightly_batch_activity import Power

WEIGHTS = Path(__file__).resolve().parents[1] / "rpg_measure" / "power_score" / "first_test_result.yaml"
STATS = ("health", "attack", "defence", "quickness", "graze")
SNAPSHOT_FIELDS = {"health": "hp", "attack": "atk", "defence": "def_stat", "quickness": "quickness", "graze": "graze"}  # current health
KILL_WITHIN_TICKS = 2  # a death this long after a pair's last blow is that blow's


@dataclass(frozen=True)
class Weights:
    """The score's weights and scale, with the day and commit they come from."""

    date: str
    commit: str
    human_level_1: float
    weights: Mapping[str, float]


@dataclass(frozen=True)
class Fight:
    """One fight of two bodies."""

    beginner: int
    other: int
    kind: str  # of the beginner
    first: int
    last: int
    helped: bool
    winner: Optional[int]


def load_weights(path: Path = WEIGHTS) -> Weights:
    """The weights file of the arena test."""
    import yaml  # noqa: PLC0415 - as nightly_batch_activity.load_settings

    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return Weights(str(data["date"]), str(data["fought_on_commit"]), float(data["human_level_1"]),
                   {name: float(data["weights"][name]) for name in STATS})


def score(stats: Mapping[str, Any], weights: Weights) -> Optional[float]:
    """A level-1 human is 100. ``None`` for a missing stat or a graze of 1 or more; 0 without health, attack or quickness."""
    if any(stats.get(name) is None for name in STATS) or stats["graze"] >= 1:
        return None
    if min(stats["health"], stats["attack"], stats["quickness"]) <= 0:
        return 0.0
    w = weights.weights
    product = (stats["health"] ** w["health"] * stats["attack"] ** w["attack"] * max(0.0, 1 + stats["defence"]) ** w["defence"]
               * stats["quickness"] ** w["quickness"] / (1 - stats["graze"]) ** w["graze"])
    return float(100 / weights.human_level_1 * product)


def _parts(blows: Sequence[Mapping[str, Any]], died: Sequence[int], gap_ticks: int) -> List[List[Mapping[str, Any]]]:
    """The blows of one pair, in order, parted into fights."""
    out: List[List[Mapping[str, Any]]] = []
    for blow in blows:
        last = out[-1][-1]["tick"] if out else None
        if last is None or blow["tick"] - last > gap_ticks or any(last <= tick < blow["tick"] for tick in died):
            out.append([])
        out[-1].append(blow)
    return out


def fights_of(attacks: Sequence[Mapping[str, Any]], deaths: Sequence[Mapping[str, Any]], gap_ticks: int) -> List[Fight]:
    """Every fight of the run from the record's ``attack`` and ``death`` rows."""
    pairs: Dict[Tuple[int, int], List[Mapping[str, Any]]] = defaultdict(list)
    struck: Dict[int, List[Tuple[int, int]]] = defaultdict(list)  # body -> (tick, the other side of each of its blows)
    for row in sorted(attacks, key=lambda one: one["tick"]):
        a, b = row["attacker"]["eid"], row["victim"]["eid"]
        if a != b:
            pairs[(min(a, b), max(a, b))].append(row)
            struck[a].append((row["tick"], b))
            struck[b].append((row["tick"], a))
    died: Dict[int, List[Mapping[str, Any]]] = defaultdict(list)
    for row in deaths:
        died[row["eid"]].append(row)
    out = []
    for pair, blows in sorted(pairs.items()):
        ends = [row["tick"] for eid in pair for row in died[eid]]
        for part in _parts(blows, ends, gap_ticks):
            first, last = part[0]["tick"], part[-1]["tick"]
            beginner = part[0]["attacker"]["eid"]
            other = part[0]["victim"]["eid"]
            helped = any(first <= tick <= last and third not in pair for eid in pair for tick, third in struck[eid])
            winner = next((winner for winner, loser in (pair, pair[::-1]) for row in died[loser]
                           if last <= row["tick"] <= last + KILL_WITHIN_TICKS and (row.get("killer") or {}).get("eid") == winner), None)
            out.append(Fight(beginner, other, part[0]["attacker"]["species"], first, last, helped, winner))
    return out


def _starts(events: Sequence[Mapping[str, Any]]) -> Dict[Tuple[int, int, int], Mapping[int, Any]]:
    """``(tick, lower id, higher id)`` -> body id -> its snapshot, from the first start event of that pair and tick."""
    out: Dict[Tuple[int, int, int], Mapping[int, Any]] = {}
    for event in events:
        struck, striker = event.get("entity_id"), event.get("target_id")
        if struck is None or striker is None:
            continue
        struck, striker = int(struck), int(striker)
        payload = event["payload"]
        out.setdefault((event["tick"], min(struck, striker), max(struck, striker)),
                       {struck: payload.get("defender_snapshot"), striker: payload.get("attacker_snapshot")})
    return out


def _scores_at_start(fight: Fight, starts: Mapping[Tuple[int, int, int], Mapping[int, Any]], weights: Weights) -> Optional[Tuple[float, float]]:
    """The beginner's and the other's score, or ``None``. Only an event of the fight's first tick has no blow of the pair before it."""
    found = starts.get((fight.first, min(fight.beginner, fight.other), max(fight.beginner, fight.other)))
    if found is None:
        return None
    out = []
    for eid in (fight.beginner, fight.other):
        snapshot = found.get(eid)
        value = None if snapshot is None else score({name: snapshot.get(key) for name, key in SNAPSHOT_FIELDS.items()}, weights)
        if value is None:
            return None
        out.append(value)
    return out[0], out[1]


def began_bucket(beginner: float, other: float, settings: Power) -> int:
    """0 the beginner is the stronger, 1 about equal, 2 the weaker, 3 less than half as strong (``settings.double``)."""
    if beginner > other * settings.equal_up_to:
        return 0
    if beginner * settings.double < other:
        return 3
    return 2 if beginner * settings.equal_up_to < other else 1


def gap_bucket(one: float, two: float, settings: Power) -> int:
    """0 under a fifth, 1 a fifth to double, 2 more than double."""
    low, high = sorted((one, two))
    if high > low * settings.double:
        return 2
    return 1 if high > low * settings.equal_up_to else 0


def power_of(events: Sequence[Mapping[str, Any]], attacks: Sequence[Mapping[str, Any]], deaths: Sequence[Mapping[str, Any]],
             final_bodies: Sequence[Tuple[str, int, Mapping[str, Any]]], weights: Weights, settings: Power) -> Dict[str, Any]:
    """The block the module docstring describes. ``final_bodies``: ``(kind, level, stats at full health)`` of the living."""
    fights = fights_of(attacks, deaths, settings.gap_ticks)
    starts = _starts(events)
    began: Dict[str, List[int]] = {}
    helped = [0, 0, 0, 0]
    winners = [[0, 0], [0, 0], [0, 0]]
    judged = no_winner = 0
    for fight in fights:
        scores = _scores_at_start(fight, starts, weights)
        if scores is None:
            continue
        judged += 1
        bucket = began_bucket(*scores, settings)
        if fight.helped:
            helped[bucket] += 1
            continue
        began.setdefault(fight.kind, [0, 0, 0, 0])[bucket] += 1
        if fight.winner is None:
            no_winner += 1
        elif scores[0] != scores[1]:
            row = winners[gap_bucket(*scores, settings)]
            row[0] += 1
            row[1] += fight.winner == (fight.beginner if scores[0] < scores[1] else fight.other)
    living: Dict[str, List[List[int]]] = {}
    for kind, level, stats in final_bodies:
        value = score(stats, weights)
        if value is not None:
            living.setdefault(kind, []).append([level, round(value)])
    return {"weights": {"date": weights.date, "commit": weights.commit}, "settings": asdict(settings), "began": dict(sorted(began.items())),
            "began_helped": helped, "winners": winners, "no_winner": no_winner, "fights": len(fights), "judged": judged,
            "scores": {kind: sorted(rows) for kind, rows in sorted(living.items())}}

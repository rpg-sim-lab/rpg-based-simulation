"""The daily report's numbers: the stability score per world, the glance tables and the history row
(TCK-20261225-THE-DAILY-REPORT-SHOWS-A-STABILITY-SCORE-AND-THE-WORLD-AT-A-GLANCE). No ``src`` import.

Input is one batch as the report job has it: the ``summary.json`` cells and the cause records, both keyed (world, seed). Nothing is read or
written here except the settings file. A number that cannot be computed is ``None``, never 0: a run without a whole record makes every number
that needs records ``None`` for the set it belongs to, so a partial set is never compared with a whole one.
"""
from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Set, Tuple

from tools.test_architecture import cause_tally
from tools.test_architecture import daily_report_pick as picker

CONFIG = Path(__file__).with_name("nightly_batch") / "daily_report_score.yaml"
LAND_BLOCK = "land_towns"
STARVATION, HAZARD, COMBAT = "STARVATION", "HAZARD", "COMBAT"

Cell = picker.Cell
Cells = Mapping[Cell, Mapping[str, Any]]  # ``Any``: rows of summary.json, a serialization boundary
Records = picker.Records
Parts = Dict[str, Optional[float]]


@dataclass(frozen=True)
class Settings:
    """The content of the settings file."""

    life_weights: Mapping[str, float]
    land_weights: Mapping[str, float]
    half_weights: Mapping[str, float]
    colours: Sequence[Tuple[int, str]]
    top_colour: str
    kind_groups: Mapping[str, Sequence[str]]
    meal_sources: Mapping[str, Sequence[str]]
    fight_rows: int
    land_worlds_left_out: int  # up to this many worlds without the land record are left out of the total
    died_out_percent: int  # "nearly die out": died out in at least this share of the runs that start with the kind
    never_ate_percent: int  # "never ate": at least this share of those that lived a day or more


@dataclass(frozen=True)
class Body:
    """One body of one run, from its record."""

    species: str
    culture: str
    kind_group: str
    born: int
    ended: Optional[int]  # the tick of its death or removal


@dataclass(frozen=True)
class Run:
    """What one whole record says."""

    bodies: Mapping[int, Body]
    deaths: Sequence[Mapping[str, Any]]  # the record's death rows without removals
    meals: Sequence[Mapping[str, Any]]
    last_tick: int


@dataclass(frozen=True)
class Score:
    """One world, or the total: ``score`` is ``None`` when Life cannot be computed; ``land`` is ``None`` when it is not recorded."""

    score: Optional[float]
    life: Optional[float]
    land: Optional[float]
    parts: Parts  # the Life parts that apply to this world
    land_parts: Parts


@dataclass(frozen=True)
class KindRow:
    """Who survives, one row. ``runs`` is the number of runs that start with the kind."""

    label: str
    at_start: int
    alive: int
    died_out: int
    runs: int


@dataclass(frozen=True)
class TwoRuns:
    """How the two runs of one world differ. A field is ``None`` when it cannot be computed."""

    worlds: int
    cause_differs: Optional[int]
    town_mean_difference: Optional[float]
    town_max_difference: Optional[int]


@dataclass(frozen=True)
class Glance:
    """Every number of the glance tables over one set of runs."""

    kinds: Sequence[KindRow]
    town_start: Optional[int]
    town_left: Optional[int]
    town_day1_deaths: Optional[int]
    deaths_by_day: Optional[List[int]]
    fights: Optional[Mapping[Tuple[str, str], int]]  # (killer species, victim species)
    bandits_killed_townspeople: Optional[int]
    townspeople_killed_bandits: Optional[int]
    meals: Optional[Mapping[str, int]]
    never_ate: Optional[Mapping[str, Tuple[int, int]]]  # species -> (never ate, lived a day or more)
    two_runs: TwoRuns


@dataclass(frozen=True)
class HistoryRow:
    """One batch over one set of runs."""

    total: Optional[float]
    life: Optional[float]
    land: Optional[float]
    starved: Optional[int]
    hazard: Optional[int]
    combat: Optional[int]


def load_settings(path: Path = CONFIG) -> Settings:
    """The settings file."""
    import yaml  # noqa: PLC0415 - the posting job imports this module with the standard library alone

    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    data["colours"] = [(int(limit), str(name)) for limit, name in data["colours"]]
    return Settings(**data)


def rounded(value: Optional[float]) -> Optional[int]:
    """Half up, so 44.5 reads 45."""
    return None if value is None else math.floor(value + 0.5)


def colour(score: float, settings: Settings) -> str:
    """The colour of a score as it is printed."""
    printed = math.floor(score + 0.5)
    return next((name for limit, name in settings.colours if printed < limit), settings.top_colour)


def weakest(parts: Parts) -> List[str]:
    """The names of the lowest part as printed; more than one on a tie."""
    known = {name: rounded(value) for name, value in parts.items() if value is not None}
    low = min((v for v in known.values() if v is not None), default=None)
    return [name for name, value in known.items() if value == low]


def shown_parts(mine: Score, land_counted: bool) -> Parts:
    """The parts a world's weakest part is chosen from: the Life parts, and the land parts when the land half counts. The world
    table and the "What it says" line both use it."""
    return {**mine.parts, **(mine.land_parts if land_counted and mine.land is not None else {})}


def read_run(rows: Sequence[Mapping[str, Any]]) -> Optional[Run]:
    """The run of one record, or ``None`` when the record is not whole (no footer, or rows lost)."""
    footer = next((row for row in rows if row["type"] == "footer"), None)
    if footer is None or any(footer.get(name) for name in ("dropped", "errors", "write_failures")):
        return None
    ends: Dict[int, int] = {}
    deaths = []
    for row in rows:
        if row["type"] == "death":
            ends.setdefault(row["eid"], row["tick"])
            if row["cause"] != cause_tally.REMOVED:
                deaths.append(row)
    bodies = {row["eid"]: Body(row["species"], str(row.get("culture")), str(row.get("kind_group") or ""), row["tick"], ends.get(row["eid"]))
              for row in rows if row["type"] == "body"}
    return Run(bodies, deaths, [row for row in rows if row["type"] == "meal"], int(footer["tick"]))


def runs_of(records: Records, keys: Sequence[Cell]) -> Optional[Dict[Cell, Run]]:
    """The runs of ``keys``, or ``None`` when any of them has no whole record."""
    found: Dict[Cell, Run] = {}
    for key in keys:
        run = read_run(records.get(key, ()))
        if run is None:
            return None
        found[key] = run
    return found if found else None


def _share(part: float, whole: float) -> float:
    return 100.0 if not whole else min(100.0, 100.0 * part / whole)


def _weighted(values: Parts, weights: Mapping[str, float]) -> Optional[float]:
    """The weighted average of the parts given; ``None`` when one of them is unknown or there is none."""
    known = {name: value for name, value in values.items() if value is not None}
    if not values or len(known) != len(values):
        return None
    return sum(value * weights[name] for name, value in known.items()) / sum(weights[name] for name in known)


def _record_counts(runs: Mapping[Cell, Run]) -> Counter:
    """Start, end, newcomers, deaths and kinds, each counted per run and added."""
    out: Counter = Counter()
    for run in runs.values():
        start = [b for b in run.bodies.values() if b.born <= 1]
        alive = [b for b in run.bodies.values() if b.ended is None]
        kinds = {b.species for b in start}
        out.update(start=len(start), end=len(alive), new=len(run.bodies) - len(start), dead=len({d["eid"] for d in run.deaths}),
                   kinds_start=len(kinds), kinds_end=len(kinds & {b.species for b in alive}))
    return out


def life_parts(side: Cells, records: Records, keys: Sequence[Cell]) -> Parts:
    """The Life parts of the runs ``keys`` added together. Townspeople is left out where none start."""
    runs = runs_of(records, keys)
    counts = _record_counts(runs) if runs else None
    parts: Parts = {
        "creatures": _share(counts["end"], counts["start"]) if counts else None,
        "replacement": _share(counts["new"], counts["dead"]) if counts else None,
        "kinds": _share(counts["kinds_end"], counts["kinds_start"]) if counts else None,
    }
    towns = [side[key].get("townspeople") for key in keys]
    if any(town is None for town in towns):
        parts["townspeople"] = None
    elif sum(town["start"] for town in towns if town):
        parts["townspeople"] = _share(sum(t["end"] for t in towns if t), sum(t["start"] for t in towns if t))
    return parts


def land_parts(side: Cells, keys: Sequence[Cell], settings: Settings) -> Parts:
    """The ``land_towns`` values averaged over the runs; a value is ``None`` when any run lacks the block or says ``not_read``."""
    blocks = [side[key].get(LAND_BLOCK) or {} for key in keys]
    out: Parts = {}
    for name in settings.land_weights:
        values = [None if "not_read" in block else block.get(name) for block in blocks]
        out[name] = None if not values or any(v is None for v in values) else sum(min(100.0, float(v or 0)) for v in values) / len(values)
    return out


def world_score(side: Cells, records: Records, keys: Sequence[Cell], settings: Settings) -> Score:
    """One world from its runs ``keys``."""
    parts = life_parts(side, records, keys)
    life = _weighted(parts, settings.life_weights)
    land_values = land_parts(side, keys, settings)
    land = _weighted(land_values, settings.land_weights)
    halves: Parts = {"life": life} if land is None else {"life": life, "land": land}
    return Score(_weighted(halves, settings.half_weights), life, land, parts, land_values)


def world_keys(keys: Sequence[Cell]) -> Dict[str, List[Cell]]:
    """world -> its runs."""
    out: Dict[str, List[Cell]] = {}
    for key in sorted(keys):
        out.setdefault(key[0], []).append(key)
    return out


def world_scores(side: Cells, records: Records, keys: Sequence[Cell], settings: Settings) -> Dict[str, Score]:
    """Every world of ``keys``."""
    return {world: world_score(side, records, mine, settings) for world, mine in world_keys(keys).items()}


def _mean(values: Sequence[Optional[float]]) -> Optional[float]:
    known = [v for v in values if v is not None]
    return None if not values or len(known) != len(values) else sum(known) / len(known)


def total(scores: Mapping[str, Score], worlds: Sequence[str]) -> Score:
    """The average over ``worlds`` (those both days have). ``land`` needs every one of them. ``parts`` are the plain averages of the world parts."""
    mine = [scores[world] for world in worlds]
    names = {name for score in mine for name in score.parts}
    parts = {name: _mean([s.parts[name] for s in mine if name in s.parts]) for name in sorted(names)}
    return Score(_mean([s.score for s in mine]), _mean([s.life for s in mine]), _mean([s.land for s in mine]), parts, {})


def pooled_parts(side: Cells, records: Records, keys: Sequence[Cell]) -> Parts:
    """The Life parts with every run of ``keys`` added together as if one world (the section 2 rows of the accepted draft)."""
    return life_parts(side, records, keys)


def kind_rows(side: Cells, keys: Sequence[Cell], settings: Settings) -> List[KindRow]:
    """Who survives, from the summary cells: the listed groups first, then any unlisted species."""
    seen: Set[str] = {name for key in keys for name in side[key].get("species", {})}
    listed = {name for names in settings.kind_groups.values() for name in names}
    groups = {**settings.kind_groups, **{name: [name] for name in sorted(seen - listed)}}
    rows = []
    for label, names in groups.items():
        per_run = [[side[key]["species"][n] for n in names if n in side[key].get("species", {})] for key in keys]
        started = [run for run in per_run if sum(v["at_start"] for v in run)]
        if any(per_run):
            rows.append(KindRow(label, sum(v["at_start"] for run in per_run for v in run), sum(v["alive_end"] for run in per_run for v in run),
                                sum(1 for run in started if not sum(v["alive_end"] for v in run)), len(started)))
    return rows


def _deaths_by_day(side: Cells, runs: Mapping[Cell, Run]) -> Optional[List[int]]:
    days: Counter = Counter()
    for key, run in runs.items():
        per_day = side[key].get("ticks_per_day")
        if not per_day:
            return None
        for death in run.deaths:
            days[(death["tick"] - 1) // per_day + 1] += 1
    return [days[day] for day in range(1, max(days, default=0) + 1)]


def _is_townsperson(side_of: Mapping[str, Any]) -> bool:
    return side_of.get("species") == "human" and side_of.get("culture") != cause_tally.OUTSIDE_CULTURE


def _is_bandit(side_of: Mapping[str, Any]) -> bool:
    return side_of.get("species") == "human" and side_of.get("culture") == cause_tally.OUTSIDE_CULTURE


def _fights(runs: Mapping[Cell, Run]) -> Tuple[Dict[Tuple[str, str], int], int, int]:
    """(kills by (killer, victim) species, townspeople killed by bandits, bandits killed by townspeople)."""
    pairs: Counter = Counter()
    by_bandits = by_town = 0
    for run in runs.values():
        for death in run.deaths:
            killer = death.get("killer")
            if not killer:
                continue
            pairs[(killer["species"], death["species"])] += 1
            by_bandits += _is_bandit(killer) and _is_townsperson(death)
            by_town += _is_townsperson(killer) and _is_bandit(death)
    return dict(pairs), by_bandits, by_town


def _meals(runs: Mapping[Cell, Run], settings: Settings) -> Dict[str, int]:
    """Meals by source; a meal with two sources counts in both, and twice from one source counts once."""
    out = {label: 0 for label in settings.meal_sources}
    for run in runs.values():
        for meal in run.meals:
            ways = {part["way"] for part in meal["ate"]}
            for label, names in settings.meal_sources.items():
                out[label] += bool(ways & set(names))
    return out


def _never_ate(side: Cells, runs: Mapping[Cell, Run]) -> Optional[Dict[str, Tuple[int, int]]]:
    """Of the bodies that eat and lived a day or more, those with no meal, per species."""
    never: Counter = Counter()
    lived: Counter = Counter()
    for key, run in runs.items():
        per_day = side[key].get("ticks_per_day")
        if not per_day:
            return None
        ate = {meal["eid"] for meal in run.meals}
        for eid, body in run.bodies.items():
            end = run.last_tick if body.ended is None else body.ended
            if end - body.born >= per_day and body.kind_group and "none" not in body.kind_group:
                lived[body.species] += 1
                never[body.species] += eid not in ate
    return {species: (never[species], count) for species, count in sorted(lived.items())}


def _main_cause(run: Run) -> Optional[str]:
    """The most common killer species, or cause where there is no killer; the first seen wins a tie."""
    counts = Counter((death.get("killer") or {}).get("species") or death["cause"] for death in run.deaths)
    return counts.most_common(1)[0][0] if counts else None


def two_runs(side: Cells, records: Records, keys: Sequence[Cell]) -> TwoRuns:
    """Over the worlds with two runs or more in ``keys``."""
    worlds = {w: mine for w, mine in world_keys(keys).items() if len(mine) > 1}
    runs = runs_of(records, [k for mine in worlds.values() for k in mine])
    differs = None if runs is None else sum(1 for mine in worlds.values() if len({_main_cause(runs[k]) for k in mine}) > 1)
    spreads: List[int] = []
    for mine in worlds.values():
        towns = [side[k].get("townspeople") for k in mine]
        if all(towns) and any(t["start"] for t in towns if t):
            ends = [t["end"] for t in towns if t]
            spreads.append(max(ends) - min(ends))
    return TwoRuns(len(worlds), differs, sum(spreads) / len(spreads) if spreads else None, max(spreads) if spreads else None)


def _town_sum(side: Cells, keys: Sequence[Cell], name: str) -> Optional[int]:
    towns = [side[key].get("townspeople") for key in keys]
    if not towns or any(t is None or (t and name not in t) for t in towns):
        return None  # a number one run does not have is not summed over the others
    return sum(t[name] for t in towns if t)


def glance(side: Cells, records: Records, keys: Sequence[Cell], settings: Settings) -> Glance:
    """The glance tables over the runs ``keys``."""
    keys = sorted(keys)
    runs = runs_of(records, keys)
    fights = _fights(runs) if runs else None
    return Glance(
        kinds=kind_rows(side, keys, settings),
        town_start=_town_sum(side, keys, "start"),
        town_left=_town_sum(side, keys, "end"),
        town_day1_deaths=_town_sum(side, keys, "day1_deaths"),
        deaths_by_day=_deaths_by_day(side, runs) if runs else None,
        fights=fights[0] if fights else None,
        bandits_killed_townspeople=fights[1] if fights else None,
        townspeople_killed_bandits=fights[2] if fights else None,
        meals=_meals(runs, settings) if runs else None,
        never_ate=_never_ate(side, runs) if runs else None,
        two_runs=two_runs(side, records, keys),
    )


def history_row(side: Cells, records: Records, keys: Sequence[Cell], settings: Settings) -> HistoryRow:
    """The history numbers of one batch over the runs ``keys``."""
    scores = world_scores(side, records, keys, settings)
    all_worlds = total(scores, sorted(scores))
    runs = runs_of(records, keys)
    causes = None if runs is None else Counter(death["cause"] for run in runs.values() for death in run.deaths)
    return HistoryRow(all_worlds.score, all_worlds.life, all_worlds.land, None if causes is None else causes[STARVATION],
                      None if causes is None else causes[HAZARD], None if causes is None else causes[COMBAT])


@dataclass(frozen=True)
class Day:
    """One of the two days compared. ``worlds`` holds every world's score; a score is its Life half without the land half in the total, and
    for a world left out of the total because a land record is missing, so its two days compare."""

    worlds: Mapping[str, Score]
    total: Score
    land_counted: bool
    parts: Parts  # the Life parts with every counted run added together
    land_parts: Parts  # the land parts averaged over the counted worlds; empty when the total has no land half


@dataclass(frozen=True)
class Comparison:
    """Today against the batch before it. ``last`` is ``None`` without that batch or without any of its records."""

    now: Day
    last: Optional[Day]
    counted: Sequence[str]  # the worlds in the total, the same for both days
    no_record: Sequence[str]  # left out of both totals: a run has no whole record
    no_land: Sequence[str]  # left out of both totals: no land record
    land_missing: int  # worlds without a land record when the total has no land half for that reason
    records_gone: bool  # there is an earlier batch and none of its cause records could be read


@dataclass(frozen=True)
class _Scored:
    """One day's cells and records with each world's score and the runs it was read over."""

    side: Cells
    records: Records
    scores: Mapping[str, Score]
    keys: Mapping[str, List[Cell]]


def _day(mine_of: _Scored, counted: Sequence[str], land: bool, left: Set[str]) -> Day:
    side, records, scores, keys = mine_of.side, mine_of.records, mine_of.scores, mine_of.keys
    shown = {world: score if land and world not in left else replace(score, score=score.life) for world, score in scores.items()}
    mine = [world for world in counted if world in shown]
    summed = total(shown, mine)
    run_keys = [key for world in mine for key in keys[world]]
    averaged = {name: _mean([shown[w].land_parts.get(name) for w in mine]) for name in shown[mine[0]].land_parts} if land and mine else {}
    return Day(shown, summed if land else replace(summed, land=None), land, pooled_parts(side, records, run_keys), averaged)


def compare_days(now: Cells, now_records: Records, ref: Optional[Cells], ref_records: Records, settings: Settings) -> Comparison:
    """Both days over the same runs. A world both days have is read over the runs both have; a world only one day has, over its own."""
    both = sorted(set(now) & set(ref or {}))
    shared_worlds = world_keys(both)
    now_keys = {world: shared_worlds.get(world, mine) for world, mine in world_keys(list(now)).items()}
    ref_keys = dict(shared_worlds)
    gone = ref is not None and not any(ref_records.get(key) for key in both)
    now_scores = {world: world_score(now, now_records, keys, settings) for world, keys in now_keys.items()}
    ref_scores = {} if ref is None else {world: world_score(ref, ref_records, keys, settings) for world, keys in ref_keys.items()}
    common = sorted(ref_keys) if ref is not None else sorted(now_keys)
    no_record = sorted({w for w in common if now_scores[w].life is None or (ref is not None and not gone and ref_scores[w].life is None)}
                       | {w for w in now_keys if now_scores[w].life is None})
    usable = [w for w in common if w not in no_record]
    days = [now_scores] if ref is None or gone else [now_scores, ref_scores]
    lacking = [{w for w in usable if day[w].land is None} for day in days]
    has = [len(missing) <= settings.land_worlds_left_out and len(missing) < len(usable) for missing in lacking]
    left: Set[str] = set().union(*(missing for missing, land in zip(lacking, has) if land))
    missing_count = 0
    if any(has) and (len(left) > settings.land_worlds_left_out or len(left) >= len(usable)):
        missing_count, has, left = len(left), [False] * len(has), set()
    elif not has[0]:
        missing_count = len(lacking[0]) if len(lacking[0]) < len(usable) else 0  # all of them: not recorded at all
    counted = [w for w in usable if w not in left]
    today = _day(_Scored(now, now_records, now_scores, now_keys), counted, has[0], left)
    last = None if ref is None or gone else _day(_Scored(ref, ref_records, ref_scores, ref_keys), counted, has[1], left)
    return Comparison(today, last, counted, no_record, sorted(left), missing_count, gone)

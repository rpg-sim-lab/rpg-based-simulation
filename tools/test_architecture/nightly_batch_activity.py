"""What each creature did in one run, summed from its review record (docs/observability/review_record.md). No ``src`` import.

``Activity`` is fed the record's rows in order, so it is only right for a whole record; the caller drops the summary of any other. A living tick
is a tick row or key row from tick 1 on in which the body is alive, so the death tick is not one. Summary: ``ticks`` species -> activity row ->
living ticks; ``bodies`` species -> one ``[living ticks, tiles walked, different goals]`` per body; ``other`` and ``unlisted`` raw goal name ->
ticks (in the "Other" row, and in no row's list); ``last_tick``; ``danger`` ``{"span_ticks": n, "spans": [[blows, living ticks], ...]}``, one
pair per ``n`` ticks from tick 1 up to ``last_tick``, where a blow is one ``fight`` mark; ``growth`` (``nightly_batch_growth``), made from the last
level and full health of every body ever seen, the dead ones too (a body that never had both is left out); only when a bed price is given and
the record has its header row, ``town`` (``nightly_batch_town``); and, only when ``is_night`` is given, ``stands`` (``nightly_batch_stand``); and,
only when the header's map can be read, ``explore`` (``nightly_batch_explore``), with ``explorers`` (the species that hold a curiosity drive) when
they are given; and, only when ``ticks_per_day`` is given and the record carries wounds, ``wounds`` (``nightly_batch_wounds``).
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Set, Tuple

from tools.test_architecture import (
    nightly_batch_explore,
    nightly_batch_growth,
    nightly_batch_stand,
    nightly_batch_town,
    nightly_batch_wounds,
)

CONFIG = Path(__file__).with_name("nightly_batch") / "daily_report_activity.yaml"


@dataclass(frozen=True)
class Danger:
    """The settings of the danger column; a rate is blows per living creature per day."""

    span_ticks: int
    low_below: float
    too_much_from: float
    runs_out_below_share: float


@dataclass(frozen=True)
class Growth:
    """The settings of the "creatures of one kind grow apart" numbers (``nightly_batch_growth``)."""

    pair_level_from: int
    apart_percent: float
    grown_level: int
    target_percent: float  # read by the report only: not written into a run's ``growth`` block and not one of its limits


@dataclass(frozen=True)
class Power:
    """The settings of the power score numbers (``nightly_batch_power``, ``daily_report_power``)."""

    gap_ticks: int
    equal_up_to: float
    double: float
    watch_fewest: int


@dataclass(frozen=True)
class Stands:
    """The settings of the long stands (``nightly_batch_stand``, ``daily_report_stand``)."""

    longer_than: int
    rest_row: str
    rows_shown: int


@dataclass(frozen=True)
class Explore:
    """The settings of "Exploring and making" (``nightly_batch_explore``)."""

    square_tiles: int
    curve_ticks: Sequence[int]
    curious_goal: str


@dataclass(frozen=True)
class Settings:
    """The content of the settings file."""

    rows: Mapping[str, Sequence[str]]
    other_row: str
    no_goal_row: str
    generic_project_kinds: Sequence[str]
    columns: Mapping[str, Sequence[str]]
    other_column: str
    fewest_creatures: int
    name_other_above_percent: int
    names_shown: int
    danger: Danger
    growth: Growth
    power: Power
    stands: Stands
    explore: Explore


def load_settings(path: Path = CONFIG) -> Settings:
    """The settings file."""
    import yaml  # noqa: PLC0415 - the posting job imports the report modules with the standard library alone

    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    data["danger"] = Danger(**data["danger"])
    data["growth"] = Growth(**data["growth"])
    data["power"] = Power(**data["power"])
    data["stands"] = Stands(**data["stands"])
    data["explore"] = Explore(**data["explore"])
    return Settings(**data)


def goal_name(goal: Mapping[str, Any], settings: Settings) -> str:
    """The name that decides a goal's row: the project's kind, or the objective's when the project's is missing or generic."""
    project, objective = goal.get("project_kind"), goal.get("objective_kind")
    if not project or project in settings.generic_project_kinds:
        return str(objective or project or "unnamed")
    return str(project)


@dataclass
class _Body:
    fields: Dict[str, Any] = field(default_factory=dict)
    lived: int = 0
    tiles: int = 0
    rows: Set[str] = field(default_factory=set)


class Activity:
    """The running sum over one record."""

    def __init__(self, settings: Settings, bed_price: Optional[int] = None, is_night: Optional[Callable[[int], bool]] = None,
                 explorers: Optional[Sequence[str]] = None, ticks_per_day: Optional[int] = None, needless: Optional[Sequence[str]] = None) -> None:
        self.settings = settings
        self.wounds = None if ticks_per_day is None else nightly_batch_wounds.WoundSum(ticks_per_day)
        self.explorers = explorers
        self.explore: Optional[nightly_batch_explore.ExploreSum] = None
        self.bed_price = bed_price
        self.stands: Optional[nightly_batch_stand.StandSum] = None
        if is_night is not None:
            self.stands = nightly_batch_stand.StandSum(settings.stands.longer_than, settings.rows[settings.stands.rest_row], is_night, needless)
        self.town: Optional[nightly_batch_town.TownSum] = None
        self.row_of = {name: row for row, names in settings.rows.items() for name in names}
        self.species: Dict[int, str] = {}
        self.work: Dict[int, Optional[str]] = {}
        self.bodies: Dict[int, _Body] = {}  # every body ever seen
        self.followed: Dict[int, _Body] = {}  # alive as of the last tick
        self.ticks: Counter = Counter()  # (species, row)
        self.other: Counter = Counter()
        self.unlisted: Counter = Counter()
        self.blows: Counter = Counter()  # span -> fight marks
        self.living: Counter = Counter()  # span -> living ticks
        self.last_tick = 0

    def feed(self, row: Mapping[str, Any]) -> None:
        """Add one row of the record."""
        kind = row["type"]
        if kind == "header":
            self._header(row)
        elif kind == "body":
            self.species[row["id"]] = row["kind"]
            self.work[row["id"]] = row.get("occupation")
        elif kind == "mark" and row["kind"] == "gone":
            self.followed.pop(row["body"], None)
        elif kind == "mark" and row["kind"] == "fight" and row["t"] >= 1:
            self.blows[self._span(row["t"])] += 1
            self._hit(row)
        elif kind in ("key", "tick"):
            self._tick(row)

    def _header(self, row: Mapping[str, Any]) -> None:
        limits = self.settings.explore
        self.explore = nightly_batch_explore.of_world(row.get("world"), limits.square_tiles, limits.curve_ticks, limits.curious_goal)
        if self.bed_price is not None:
            inns = [building["position"] for building in row["world"]["buildings"] if building["kind"] == "inn"]
            self.town = nightly_batch_town.TownSum(inns, self.bed_price, self.settings.danger.span_ticks)

    def _explore(self, tick: int) -> None:
        """Tick 0 too: it gives every body of the start its start square."""
        if self.explore is None:
            return
        self.explore.tick(tick, ((eid, self.species[eid], None if (goal := body.fields.get("goal")) is None else goal_name(goal, self.settings),
                                  body.fields.get("position")) for eid, body in self.followed.items()))

    def _tick(self, row: Mapping[str, Any]) -> None:
        tick, changed = row["t"], {int(eid): fields for eid, fields in row["bodies"].items()}
        if row["type"] == "key":  # a body missing from a key is gone
            self.followed = {eid: body for eid, body in self.followed.items() if eid in changed}
        for eid, fields in changed.items():
            body = self.followed[eid] = self.followed.get(eid) or self.bodies.setdefault(eid, _Body())
            before = body.fields.get("position")
            body.fields.update(fields)
            after = body.fields.get("position")
            if tick >= 1 and before is not None and after is not None:
                body.tiles += int(abs(after[0] - before[0]) + abs(after[1] - before[1]))
        for eid in [eid for eid, body in self.followed.items() if not body.fields.get("alive", True)]:
            del self.followed[eid]
        self._explore(tick)
        if tick >= 1:
            self.living[self._span(tick)] += len(self.followed)
            for eid, body in self.followed.items():
                self._count(eid, body)
            if self.town is not None:
                self.town.tick(tick, ((self.species[eid], body.fields) for eid, body in self.followed.items()))
            self._stand(tick)
            if self.wounds is not None:
                self.wounds.tick(tick, ((eid, body.fields) for eid, body in self.followed.items()))
        self.last_tick = tick

    def _hit(self, mark: Mapping[str, Any]) -> None:
        """A blow ends the stands of both; its mark comes before the tick's row, so that tick can begin the next one."""
        if self.stands is not None:
            self.stands.hit(mark["attacker"])
            self.stands.hit(mark["victim"])
        if self.wounds is not None:
            self.wounds.hit(mark["t"], mark["attacker"])
            self.wounds.hit(mark["t"], mark["victim"])

    def _stand(self, tick: int) -> None:
        if self.stands is None:
            return
        self.stands.tick(tick, ((eid, self.species[eid], None if (goal := body.fields.get("goal")) is None else goal_name(goal, self.settings),
                                 body.fields) for eid, body in self.followed.items()))

    def _span(self, tick: int) -> int:
        """The span of a tick from 1 on: ticks 1 to ``span_ticks`` are span 0."""
        return (tick - 1) // self.settings.danger.span_ticks

    def _count(self, eid: int, body: _Body) -> None:
        species, goal = self.species[eid], body.fields.get("goal")
        body.lived += 1
        if goal is None:
            self.ticks[(species, self.settings.no_goal_row)] += 1
            return
        name = goal_name(goal, self.settings)
        row = self.row_of.get(name, self.settings.other_row)
        if name not in self.row_of:
            self.unlisted[name] += 1
        if row == self.settings.other_row:
            self.other[name] += 1
        body.rows.add(row)
        self.ticks[(species, row)] += 1

    def summary(self) -> Dict[str, Any]:
        """The block the module docstring describes."""
        ticks: Dict[str, Dict[str, int]] = {}
        for (species, row), count in sorted(self.ticks.items()):
            ticks.setdefault(species, {})[row] = count
        bodies: Dict[str, List[Tuple[int, int, int]]] = {}
        for eid, body in sorted(self.bodies.items()):
            if body.lived:
                bodies.setdefault(self.species[eid], []).append((body.lived, body.tiles, len(body.rows)))
        span = self.settings.danger.span_ticks
        spans = [[self.blows[at], self.living[at]] for at in range(-(-self.last_tick // span))]
        limits = self.settings.growth
        grown = nightly_batch_growth.growth_of(
            ((self.species[eid], self.work.get(eid), body.fields["level"], body.fields["max_hp"]) for eid, body in sorted(self.bodies.items())
             if body.fields.get("level") is not None and body.fields.get("max_hp") is not None),
            limits.pair_level_from, limits.apart_percent, limits.grown_level)
        out = {"ticks": ticks, "bodies": bodies, "other": dict(self.other), "unlisted": dict(self.unlisted), "last_tick": self.last_tick,
               "danger": {"span_ticks": span, "spans": spans}, "growth": grown}
        if self.town is not None:
            out["town"] = self.town.summary()
        if self.stands is not None:
            out["stands"] = self.stands.summary()
        if self.wounds is not None and (wounds := self.wounds.summary()) is not None:
            out["wounds"] = wounds
        if self.explore is not None:
            out["explore"] = self.explore.summary()
            if self.explorers is not None:
                out["explore"]["explorers"] = sorted(self.explorers)
        return out


def of_rows(rows: Sequence[Mapping[str, Any]], settings: Optional[Settings] = None) -> Dict[str, Any]:
    """The summary of rows already read (tests and one-off checks)."""
    activity = Activity(settings or load_settings())
    for row in rows:
        activity.feed(row)
    return activity.summary()

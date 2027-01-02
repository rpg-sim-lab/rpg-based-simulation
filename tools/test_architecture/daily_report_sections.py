"""The daily report's score, glance, history and trust sections, and its "In short" line, written from the numbers of
``daily_report_score`` by fixed rules. No ``src`` import. A number that is not there prints as "–", never as 0.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Mapping, Optional, Sequence

from tools.test_architecture import (
    daily_report_activity,
    daily_report_explore,
    daily_report_growth,
    daily_report_mending,
    daily_report_power,
    daily_report_restarts,
    daily_report_stand,
    daily_report_town,
    daily_report_wounds,
    nightly_batch_activity,
)
from tools.test_architecture import daily_report_danger as danger
from tools.test_architecture import daily_report_pick as picker
from tools.test_architecture import daily_report_score as score

NONE = "–"
ICONS = {"red": "🔴", "orange": "🟠", "yellow": "🟡", "green": "🟢"}
PART_NAMES = {"creatures": "creatures left", "replacement": "replacement", "kinds": "kinds left", "townspeople": "townspeople left",
              "resources": "resources", "livable_land": "livable land", "working_buildings": "working buildings"}
LIFE_ROWS = (("creatures", "**Creatures left**", "Few and far apart, they may not find a mate; undead and spirits never breed"),
             ("replacement", "**Replacement** (newcomers per death)", "Below 100 the world shrinks until it is empty"),
             ("kinds", "**Kinds left**", "A kind that died out does not come back by itself, except undead that rise from corpses"),
             ("townspeople", "**Townspeople left**", "Nothing sets out to settle an empty town again"))
LAND_ROWS = (("resources", "**Resources** (what the land can still give)", "Food emptied faster than it regrows starves everyone"),
             ("livable_land", "**Livable land** (no more dangerous than at the start)",
              "Much violence makes a region deadlier, and nothing lowers it again"),
             ("working_buildings", "**Working buildings** (shops, inns and others still open)",
              "A closed one reopens only when its upkeep can be paid"))
WEAK_SENTENCES = {"creatures": "Few of the creatures at the start are left at the end.", "kinds": "Kinds are dying out.",
                  "townspeople": "Few townspeople are left at the end.",
                  "resources": "The land can give less than it could at the start.",
                  "livable_land": "More of the land is dangerous than at the start.",
                  "working_buildings": "Fewer buildings are open than at the start."}
HISTORY_FIELDS = ("total", "life", "land", "starved", "hazard", "combat")


@dataclass(frozen=True)
class Facts:
    """Everything the sections read. ``last`` is ``None`` without an earlier batch."""

    summary: Mapping[str, Any]
    reference: Optional[Mapping[str, Any]]
    compare: score.Comparison
    now: score.Glance
    last: Optional[score.Glance]
    settings: score.Settings
    keys: Sequence[score.Cell]  # the runs both batches have; all of today's without an earlier batch
    history: Mapping[str, Any]  # today's history row
    days: Optional[int]
    activity: nightly_batch_activity.Settings  # the activity settings file, read once per page


@dataclass(frozen=True)
class Batch:
    """One batch as read: its summary and its cause records."""

    summary: Mapping[str, Any]
    records: picker.Records


@dataclass(frozen=True)
class Trust:
    """What the trust section says about the run itself. ``batches`` is how many batches can be compared, today's included."""

    repo: str
    merges: Optional[Sequence[Mapping[str, Any]]]
    why: str
    minutes: Optional[int]
    batches: int
    problems: Sequence[str] = ()


def facts(today: Batch, before: Optional[Batch], date: str, settings: Optional[score.Settings] = None) -> Facts:
    """Compute everything the sections read, today and for the batch before."""
    summary, records = today.summary, today.records
    reference, ref_records = (None, {}) if before is None else (before.summary, before.records)
    settings = settings or score.load_settings()
    side = picker.cells(summary)
    old = None if reference is None else picker.cells(reference)
    compare = score.compare_days(side, records, old, ref_records, settings)
    keys = sorted(set(side) & set(old)) if old is not None else sorted(side)
    counts = score.history_row(side, records, keys, settings)
    total = compare.now.total
    row = {"run": summary["run_id"], "day": date, **asdict(counts), "total": total.score, "life": total.life, "land": total.land}
    runs = score.runs_of(records, keys)
    lengths = [run.last_tick // side[key]["ticks_per_day"] for key, run in (runs or {}).items() if side[key].get("ticks_per_day")]
    return Facts(summary, reference, compare, score.glance(side, records, keys, settings),
                 None if old is None else score.glance(old, ref_records, keys, settings), settings, keys, row, max(lengths, default=None),
                 nightly_batch_activity.load_settings())


def num(value: Optional[float]) -> str:
    """A whole number as printed, or the dash for one that is not there."""
    rounded = score.rounded(value)
    return NONE if rounded is None else f"{rounded:,}"


def _join(words: Sequence[str]) -> str:
    return " and ".join(filter(None, [", ".join(words[:-1]), words[-1]])) if words else ""


def _names(worlds: Sequence[str]) -> str:
    return _join([f"`{world}`" for world in worlds])


def _change(last: Optional[float], now: Optional[float], of: str = "") -> str:
    return f"{num(last)} → **{num(now)}**{of}"


def _short_kind(label: str) -> str:
    return label.split(",")[0]


def _kind_of(species: str, settings: score.Settings) -> str:
    found = next((label for label, names in settings.kind_groups.items() if species in names), species)
    return _short_kind(found)


def _last_total(f: Facts) -> Optional[float]:
    return None if f.compare.last is None else f.compare.last.total.score


def _replacement_short(f: Facts) -> bool:
    value = f.compare.now.parts.get("replacement")
    return value is not None and value < 100


def _score_sentence(f: Facts) -> str:
    total = f.compare.now.total.score
    if total is None:
        return "The stability score could not be computed."
    last = "" if f.reference is None else f" (last: {num(_last_total(f))})"
    only = "" if f.compare.now.land_counted else ", so far for living things only"
    births = "; births do not make up for deaths" if _replacement_short(f) else ""
    return f"The stability score is {num(total)} of 100{last}{only}{births}."


def _world_sentence(f: Facts) -> str:
    town = ""
    now, old = f.now.town_left, f.last.town_left if f.last else None
    if now is not None and old is not None:
        town = "As many townspeople lived as last time" if now == old else f"{'More' if now > old else 'Fewer'} townspeople lived than last time"
    clauses = []
    gone = [_short_kind(k.label).lower() for k in f.now.kinds if k.runs and 100 * k.died_out >= f.settings.died_out_percent * k.runs]
    if gone:
        clauses.append(f"{_join(gone)} nearly die out")
    day1, left, start = f.now.town_day1_deaths, f.now.town_left, f.now.town_start
    if day1 is not None and left is not None and start is not None and start > left and 2 * day1 > start - left:
        clauses.append("most of the townspeople who die do so on day 1")
    hungry = sorted(((100 * never / lived, species) for species, (never, lived) in (f.now.never_ate or {}).items()
                     if lived and 100 * never >= f.settings.never_ate_percent * lived), key=lambda pair: (-pair[0], pair[1]))
    if hungry:
        clauses.append(f"many {_join([_kind_of(species, f.settings).lower() for _, species in hungry])} live for a day or more without a single meal")
    said = ", ".join(clauses[:-1]) + (", and " if len(clauses) > 1 else "") + clauses[-1] if clauses else ""
    text = f"{town}, but {said}" if town and said else town or said
    return f"{text[0].upper()}{text[1:]}." if text else ""


def in_short(f: Facts, hard: bool) -> str:
    """Without an earlier batch it says so, and never that nothing stands out."""
    first = ("a hard check failed" if hard else "nothing broke") + ("" if f.reference is not None else "; no comparison was possible today")
    return " ".join(filter(None, [f"**In short:** {first}.", _score_sentence(f), _world_sentence(f)]))


def _land_line(f: Facts) -> str:
    compare = f.compare
    if compare.now.land_counted:
        return ""
    if compare.land_missing:
        return (f" **Land and towns is missing in {compare.land_missing} worlds, more than {f.settings.land_worlds_left_out}, so today's score is "
                "Life only.**")
    when = "today" if compare.last is not None and compare.last.land_counted else "yet"
    return f" **Land and towns is not recorded {when} (–), so today's score is Life only.**"


def _notes(f: Facts, previous: Optional[Mapping[str, Any]]) -> List[str]:
    """What makes today's and the last score read differently from before."""
    compare, last, lines = f.compare, f.compare.last, []
    if compare.records_gone:
        lines.append("The cause records of the last batch could not be read, so “last” shows – for every number that comes from them.")
    if compare.no_record:
        lines.append(f"Left out of both days' score, because a run has no whole record: {_names(compare.no_record)}.")
    if compare.no_land:
        lines.append(f"Left out of both days' score, because there is no Land and towns record: {_names(compare.no_land)}.")
    if last is not None and last.land_counted != compare.now.land_counted:
        lines.append(f"Land and towns is in the score of only one of the two days, so the score jumped for that reason. Life half alone: "
                     f"{_change(last.total.life, compare.now.total.life)}.")
    printed, today = (previous or {}).get("total"), _last_total(f)
    if printed is not None and today is not None and score.rounded(printed) != score.rounded(today):
        lines.append(f"The report of that day gave {num(printed)}; it reads {num(today)} here because a different set of runs is counted.")
    return lines


def _score_cell(f: Facts, world: str) -> str:
    now = f.compare.now.worlds[world]
    last = f.compare.last.worlds.get(world) if f.compare.last else None
    new = f.reference is not None and world not in {w for w, _ in picker.cells(f.reference)}
    before = "new" if new else num(None if last is None else last.score)
    return f"{before} → **{num(now.score)}**"


def _world_rows(f: Facts) -> List[str]:
    rows = ["| World | Score, last → now | Life | Land and towns | Weakest part | Danger, first → last day |", "|---|---|---|---|---|---|"]
    worlds = f.compare.now.worlds
    for world in sorted(worlds, key=lambda w: (worlds[w].score is None, worlds[w].score or 0, w)):
        mine = worlds[world]
        parts = score.shown_parts(mine, f.compare.now.land_counted)
        weak = score.weakest(parts) if mine.score is not None else []
        said = f"{_join([PART_NAMES[name] for name in weak])} ({num(parts[weak[0]])})" if weak else NONE
        icon = f"{ICONS[score.colour(mine.score, f.settings)]} " if mine.score is not None else ""
        blows = danger.cell_text([c for c in f.summary.get("cells", []) if c["world"] == world], f.activity)
        rows.append(f"| {icon}`{world}` | {_score_cell(f, world)} | {num(mine.life)} | {num(mine.land)} | {said} | {blows} |")
    return rows


def _colour_line(settings: score.Settings) -> str:
    said, low = [], None
    for limit, name in settings.colours:
        said.append(f"{ICONS[name]} below {limit}" if low is None else f"{ICONS[name]} {low} to {limit - 1}")
        low = limit
    return " · ".join(said + [f"{ICONS[settings.top_colour]} {low} or more"]) + "."


def _says(f: Facts) -> str:
    found: Dict[str, int] = {}
    scored = [s for s in f.compare.now.worlds.values() if s.score is not None]
    for mine in scored:
        for name in score.weakest(score.shown_parts(mine, f.compare.now.land_counted)):
            found[name] = found.get(name, 0) + 1
    if not found:
        return ""
    name = max(found, key=lambda n: (found[n], n == "replacement", n))
    value = f.compare.now.parts.get(name)
    tail = WEAK_SENTENCES.get(name, "")
    if name == "replacement" and value is not None and value < 100:
        tail = "Births do not come close to making up for deaths." if value < 50 else "Births do not make up for deaths."
    return f"**What it says:** {PART_NAMES[name]} is the weakest part in {found[name]} of the {len(scored)} worlds. {tail}".strip()


def _how(f: Facts) -> List[str]:
    days = NONE if f.days is None else str(f.days)
    return ["<details><summary>How the score works, and what it cannot tell yet</summary>", "",
            f"- Each part is 0 to 100. More than 100 counts as 100. **Life:** creatures, kinds and townspeople left after {days} days as a share of "
            "the start, and newcomers per 100 deaths. A half is the average of its parts, and a world's score is the average of its two halves, both "
            f"runs added together. The score at the top is the average of the {len(f.compare.counted)} worlds that both days have.",
            "- **Land and towns**, once recorded: **resources** = how full food places and material places were over the last day, as a share of the "
            "start, and the lower of the two (a world with one sort counts that one); **livable land** = the share of the land whose danger has not "
            "grown by more than 0.1 since the start; **working buildings** = open buildings as a share of the start.",
            "- When the second half is first recorded the score will jump for that reason alone. The report will say so on that day and show the Life "
            "half next to it, so days stay comparable.",
            f"- **Livable land** will probably stay near 100 in {days}-day runs. It starts to matter in longer ones.",
            "- Money, prices, weather and who owns a region are left out: they swing back. They belong in \"World at a glance\".",
            f"- **Generations** cannot be tested yet. A newborn needs 1,440 game days to grow up and a run lasts {days}. A high score means "
            f"\"nothing is being lost for good in {days} days\", not \"this lasts for generations\". It was decided on 2026-12-25 that bodies age in "
            "days, not years; that is being built in TCK-20261225-LIFE-STAGES-ARE-DECLARED-PER-SPECIES-AND-FOUNDERS-START-AT-SPREAD-AGES.",
            "- SimQ grades how rich and correct the behaviour is. This score asks only whether the world can go on.",
            "- The parts, their equal weight and the colours are a first proposal.", "", "</details>"]


def score_section(f: Facts, previous: Optional[Mapping[str, Any]] = None) -> List[str]:
    """Section 2: the total, the part rows, the world table and how the score works."""
    compare, last = f.compare, f.compare.last
    before = "" if f.reference is None else f" (last: {num(_last_total(f))})"
    lines = ["## 2. World stability score", "",
             f"**{num(compare.now.total.score)} of 100**{before}. 100 means the world lost nothing it cannot get back. The score has two halves of "
             f"equal weight.{_land_line(f)}", ""]
    for note in _notes(f, previous):
        lines += [note, ""]
    lines += ["| Half | What is scored | Why it is hard to undo | Last → now |", "|---|---|---|---|"]
    for half, rows, now, old in (("Life", LIFE_ROWS, compare.now.parts, last.parts if last else {}),
                                 ("Land and towns", LAND_ROWS, compare.now.land_parts, last.land_parts if last else {})):
        for at, (name, what, why) in enumerate(rows):
            value = NONE if now.get(name) is None and old.get(name) is None else _change(old.get(name), now.get(name))
            lines.append(f"| {f'**{half}**' if not at else ''} | {what} | {why} | {value} |")
    lines += ["", "The part rows count all worlds together, so their average can differ a little from the score at the top.", ""]
    lines += _world_rows(f) + ["", _colour_line(f.settings), "", danger.sentence(f.activity), ""]
    said = _says(f)
    return lines + ([said, ""] if said else []) + _how(f)


def _kind_table(f: Facts) -> List[str]:
    old = {k.label: k for k in f.last.kinds} if f.last else {}
    lines = ["### Who survives", "", "| Kind | At start | Alive at the end, last → now | Died out in, last → now |", "|---|---|---|---|"]
    for at, kind in enumerate(f.now.kinds):
        was = old.get(kind.label)
        label = kind.label if kind.label in f.settings.kind_groups else kind.label.replace("_", " ")
        lines.append(f"| {label} | {kind.at_start:,} | {_change(None if was is None else was.alive, kind.alive)} | "
                     f"{_change(None if was is None else was.died_out, kind.died_out, f' of {kind.runs}' + (' runs' if not at else ''))} |")
    return lines + ["", "\"Alive at the end\" counts newcomers too, so it is not a pure survival rate.", ""]


def _death_table(f: Facts) -> List[str]:
    old = f.last.deaths_by_day if f.last else None
    days = max(len(f.now.deaths_by_day or []), len(old or []))
    lines = ["### When they die", ""]
    if days:
        lines += ["| | " + " | ".join(f"Day {n}" for n in range(1, days + 1)) + " |", "|---" * (days + 1) + "|"]
        for label, row, mark in (("All deaths, last", old, ""), ("All deaths, now", f.now.deaths_by_day, "**")):
            values = [NONE if row is None else f"{mark}{(row[n] if n < len(row) else 0):,}{mark}" for n in range(days)]
            lines.append(f"| {label} | " + " | ".join(values) + " |")
    else:
        lines.append(f"All deaths by day: {NONE}")
    before = f.last.town_day1_deaths if f.last else None
    return lines + ["", f"Townspeople who died on day 1: {_change(before, f.now.town_day1_deaths)} of {num(f.now.town_start)}.", ""]


def _fight_table(f: Facts) -> List[str]:
    now, old = f.now.fights, f.last.fights if f.last else None
    lines = ["### Fighting", "", "| Who killed whom | Last → now |", "|---|---|"]
    if now is None:
        return lines + [f"| All | {NONE} |", ""]
    for killer, victim in sorted(now, key=lambda pair: (-now[pair], pair))[: f.settings.fight_rows]:
        label = f"{_kind_of(killer, f.settings).replace('_', ' ')} killed {_kind_of(victim, f.settings).lower().replace('_', ' ')}"
        label = label[0].upper() + label[1:]
        if (killer, victim) == ("human", "human"):
            label += (f" (now: bandits killed {num(f.now.bandits_killed_townspeople)} townspeople, townspeople killed "
                      f"{num(f.now.townspeople_killed_bandits)} bandits)")
        lines.append(f"| {label} | {_change(None if old is None else old.get((killer, victim), 0), now[(killer, victim)])} |")
    return lines + [""]


def _food_tables(f: Facts) -> List[str]:
    old_meals = f.last.meals if f.last else None
    lines = ["### Food", "", "| Where meals came from | Last → now |", "|---|---|"]
    for label in f.settings.meal_sources:
        lines.append(f"| {label} | {_change(None if old_meals is None else old_meals[label], None if f.now.meals is None else f.now.meals[label])} |")
    now, old = f.now.never_ate, f.last.never_ate if f.last else None
    lines += ["", "| Lived a day or more and never ate | Last → now |", "|---|---|"]
    if now is None:
        return lines + [f"| All | {NONE} |", ""]

    def cell(counts: Optional[Mapping[str, Any]], species: str, mark: str) -> str:
        if counts is None or species not in counts:
            return NONE
        never, lived = counts[species]
        return f"{mark}{never:,} of {lived:,}{mark}"

    listed = [s for s in {*now, *(old or {})} if now.get(s, (0, 0))[0] or (old or {}).get(s, (0, 0))[0]]
    for species in sorted(listed, key=lambda s: (-(now[s][0] / now[s][1]) if s in now else 1.0, s)):
        lines.append(f"| {_kind_of(species, f.settings).replace('_', ' ')} | {cell(old, species, '')} → {cell(now, species, '**')} |")
    return lines + [""]


def _two_runs(f: Facts) -> List[str]:
    now, old = f.now.two_runs, f.last.two_runs if f.last else None
    before = "" if f.reference is None else f" (last: {num(None if old is None else old.cause_differs)} of {num(None if old is None else old.worlds)})"
    return ["### How different two runs of one world are", "",
            f"In **{num(now.cause_differs)} of {now.worlds}** worlds the main cause of death differed between the two runs{before}. The number of "
            f"townspeople left differed by **{num(now.town_mean_difference)}** on average, and by up to **{num(now.town_max_difference)}**.", ""]


def _only_today(f: Facts) -> List[daily_report_growth.DailyRun]:
    """The growth columns when the earlier days were not looked up: today's batch, and two days without one."""
    day = str(f.history["day"])
    before = [daily_report_growth.DailyRun(one, None, None, None) for one in daily_report_growth.previous_days(day)]
    return [*before, daily_report_growth.DailyRun(day, f.summary.get("run_id"), True, daily_report_growth.batch_growth(f.summary))]


def glance_section(f: Facts, ref_day: str = "", growth_days: Optional[Sequence[daily_report_growth.DailyRun]] = None) -> List[str]:
    """Section 3, folded: who survives, when they die, fighting, food and the two runs."""
    lines = ["## 3. World at a glance", "", "<details><summary>Open for who survives, when they die, fighting and food</summary>", ""]
    if f.reference is None:
        lines.append(f"The same numbers every day, also when nothing changed. There is no earlier batch, so \"last\" shows {NONE}.")
    else:
        when = f"the run of {ref_day}" if ref_day else f"run {f.reference['run_id']}"
        left = sorted({w for w, _ in picker.cells(f.summary)} - {w for w, _ in f.keys})
        out = f", so {_names(left)} {'is' if len(left) == 1 else 'are'} left out" if left else ""
        lines.append(f"The same numbers every day, also when nothing changed. \"Last\" is {when}. Both columns cover the {len(f.keys)} runs that both "
                     f"days have{out}.")
    lines += [""] + _kind_table(f) + _death_table(f) + _fight_table(f) + _food_tables(f) + _two_runs(f)
    lines += daily_report_activity.lines(picker.cells(f.summary), None if f.reference is None else picker.cells(f.reference), f.activity)
    lines += daily_report_town.lines(picker.cells(f.summary), None if f.reference is None else picker.cells(f.reference))
    lines += daily_report_growth.lines(_only_today(f) if growth_days is None else growth_days,
                                       daily_report_growth.read_runs(daily_report_growth.BEFORE),
                                       daily_report_growth.read_runs(daily_report_growth.AFTER), f.activity.growth.target_percent,
                                       lambda species: _kind_of(species, f.settings).replace("_", " "))
    lines += daily_report_power.lines(list(picker.cells(f.summary).values()), lambda species: _kind_of(species, f.settings).replace("_", " "),
                                      f.activity.power.watch_fewest)
    lines += daily_report_stand.lines(picker.cells(f.summary), lambda species: _kind_of(species, f.settings).replace("_", " "),
                                      f.activity.stands.rows_shown)
    lines += daily_report_mending.lines(picker.cells(f.summary), lambda species: _kind_of(species, f.settings).replace("_", " "))
    lines += daily_report_restarts.lines(picker.cells(f.summary))
    lines += daily_report_wounds.lines(picker.cells(f.summary))
    return lines + ["### Not measured yet", "", "| Number | When |", "|---|---|",
                    "| Where experience came from | Recorded since #1359, not in this report yet |",
                    "| Share of attacks that miss | Not recorded; only hits are |", "", "</details>"]


def explore_section(f: Facts) -> List[str]:
    """"Exploring and making", a section of its own after section 3: no part of the score."""
    return daily_report_explore.lines(picker.cells(f.summary), lambda species: _kind_of(species, f.settings).replace("_", " "))


def history_rows(stored: Sequence[Mapping[str, Any]], today: Mapping[str, Any]) -> List[Mapping[str, Any]]:
    """One row per batch, oldest first; a later row of the same run replaces the earlier one."""
    rows = {row["run"]: row for row in [*stored, today]}
    return sorted(rows.values(), key=lambda row: (str(row.get("day")), row["run"]))


def history_section(rows: Sequence[Mapping[str, Any]]) -> List[str]:
    """Section 4: one row per batch."""
    lines = ["## 4. History", "", "| Day | Stability score | Life | Land and towns | Starved | Hazard deaths | Combat deaths |",
             "|---|---|---|---|---|---|---|"]
    days = [str(row.get("day", "")) for row in rows]
    for row in rows:
        day = str(row.get("day", ""))[5:] or NONE
        if days.count(str(row.get("day", ""))) > 1:  # two batches of one date are told apart by their run
            day += f" (run {row['run']})"
        lines.append(f"| {day} | " + " | ".join(num(row.get(name)) for name in HISTORY_FIELDS) + " |")
    return lines + ["", "One row per batch, over the runs it shares with the batch before it."]


def trust_section(f: Facts, hard: bool, run: Trust) -> List[str]:
    """Section 5: the hard checks, what ran, what it is compared with and what could not be read."""
    repo, merges, why, minutes, batches, problems = run.repo, run.merges, run.why, run.minutes, run.batches, run.problems
    cells = f.summary.get("cells", [])
    ran = picker.cells(f.summary)
    worlds = {c["world"] for c in cells}
    seeds = {c["seed"] for c in cells}
    done = f"All {len(cells)} runs are complete." if len(ran) == len(cells) else f"{len(ran)} of {len(cells)} runs are complete."
    if hard:
        checks = "- 🔴 A hard check failed; see What changed."
    else:
        pair = ", same result under both hash seeds." if f.summary.get("hash_pair") else ". The hash-seed pair was not read."
        checks = f"- ✅ No crash, no people eating people, no broken hard rule{pair}"
    days = "" if f.days is None else f", {f.days} game days"
    spent = "" if minutes is None else f", finished in {minutes} minutes"

    def link(run: Any, word: str) -> str:
        return f"[{word} {run}](https://github.com/{repo}/actions/runs/{run})"

    head = f"- {link(f.summary['run_id'], 'Run')} on {'main ' if f.summary.get('batch') else ''}`{f.summary['sha'][:9]}`"
    if f.reference is None:
        head += f", compared with nothing: {why}."
    else:
        word = "test run" if f.reference.get("batch") is False else "run"
        shared = f"{len(f.keys)} of {len(ran)} runs exist in both"
        between = "No merge list." if merges is None else (f"{len(merges)} merge{'' if len(merges) == 1 else 's'} to game code or content "
                                                           f"{'lies' if len(merges) == 1 else 'lie'} between them.")
        head += f", compared with {link(f.reference['run_id'], word)}; {shared}. {between}"
    lines = ["## 5. Can you trust this run?", "", checks, f"- {len(worlds)} worlds, {len(seeds)} runs each{days}{spent}. {done}", head]
    if batches <= picker.HISTORY_NEEDED:
        count = "one run" if batches == 1 else f"{'two' if batches == 2 else batches} comparable runs"
        lines.append(f"- With only {count} the normal day-to-day swing is not known, so small differences mean little.")
    return lines + [f"- {problem}" for problem in problems]

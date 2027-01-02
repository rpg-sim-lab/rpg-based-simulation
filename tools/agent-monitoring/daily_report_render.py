"""The daily report as Markdown, from one day file (TCK-20261228-A-DAILY-REPORT-ABOUT-THE-AGENTS-WORK-IS-POSTED-EACH-MORNING).

Headings and columns follow the approved form. The optional `text` holds the written parts:
`{"summary": str, "notes": {number name: str}, "built": {domain name: str}}`; without it the report says they are missing.
"""
from __future__ import annotations

import datetime as dt
from collections import Counter
from typing import Any

from daily_report_numbers import Rules, metrics, stopped_early

NONE = "not available"
ORANGE, RED, GREEN, GREY = "🟠", "🔴", "🟢", "⚪"
_CHECKER = "agent-working-planner"


def _clean(value: object) -> str:
    """Safe in a table cell: one line, no column bar, no mention and no HTML."""
    text = " ".join(str(value).split())
    return text.replace("<", "&lt;").replace("|", "\\|").replace("@", "@\u200b")


def _num(value: float | None) -> str:
    if value is None:
        return NONE
    return f"{value:.0f}" if abs(value) >= 10 else f"{round(value, 1):g}"


def _colour(value: float | None, usual: float | None, rules: Rules) -> str:
    """For a number where lower is better."""
    if value is None or usual is None:
        return GREY
    band = rules["limits"]["change_band"]
    if value < usual * (1 - band):
        return GREEN
    return ORANGE if value > usual * (1 + band) else GREY


def _host(record: dict) -> tuple[str, dict]:
    return next(iter(record["hosts"].items()))


def _planners(runs: list[dict]) -> str:
    return ", ".join(sorted({_clean(r["planner"]) for r in runs})) or "their planner"


def _reason(run: dict) -> str:
    """Why one stopped run stopped, in plain words."""
    if run["status"] == "stalled":
        return "were cut off at their time limit"
    if run["status"] == "question":
        asked = run.get("question_for")
        return f"had a question for {_clean(asked)}" if asked else "had a question"
    if run["denials"]:
        return "had a refused command"
    return "could not go on" if run["status"] == "blocked" else "ended with an error"


def _reasons(runs: list[dict]) -> str:
    found = Counter(_reason(r) for r in runs if stopped_early(r))
    return ", ".join(f"{n} {why}" for why, n in found.most_common())


def _titles(record: dict) -> dict[str, str]:
    tickets = record["project"].get("tickets") or {}
    listed = [t for key in ("new", "closed", "in_progress") for t in tickets.get(key, ())]
    return {t["id"]: t["title"] for t in listed if t["title"]}


# ---- warnings ----------------------------------------------------------------------------------
# Each gives rows of (level, what went wrong, why it matters, who acts).

Row = tuple[str, str, str, str]


def _still_waiting(run: dict) -> bool:
    """Nobody went on with the run's ticket yet."""
    return not (run["ticket_done"] or run["taken_up"])


def _since(stopped: list[dict]) -> str:
    """What became of the stopped runs' tickets; nothing for a day file made before 2027-01-01, which does not know."""
    if any("ticket_done" not in r for r in stopped):
        return ""
    found = (("finished", sum(r["ticket_done"] for r in stopped)),
             ("in a new run", sum(r["taken_up"] and not r["ticket_done"] for r in stopped)),
             ("still waiting", sum(_still_waiting(r) for r in stopped)))
    return ". Their tickets since then: " + ", ".join(f"{n} {what}" for what, n in found if n)


def _who_goes_on(stopped: list[dict]) -> str:
    """The planners whose tickets still wait, and nobody when each one went on."""
    if any("ticket_done" not in r for r in stopped):
        return _planners(stopped)
    waiting = [r for r in stopped if _still_waiting(r)]
    return _planners(waiting) if waiting else "nobody, all went on"


def _stopped_runs(record: dict, rules: Rules) -> list[Row]:
    runs = _host(record)[1].get("worker_runs") or []
    stopped = [r for r in runs if stopped_early(r)]
    if not stopped:
        return []
    return [(ORANGE, f"**{len(stopped)} of {len(runs)} worker runs stopped early:** {_reasons(runs)}{_since(stopped)}",
             "Each stop needs the planner and a new run", _who_goes_on(stopped))]


_ENDS = {"ok": "finished their step", "waiting_host": "ended while a test waited", "question": "had a question",
         "running": "still running", "stalled": "were cut off at their time limit"}


def _ends(by_status: dict[str, int]) -> str:
    found: Counter[str] = Counter()
    for status, n in by_status.items():
        found[_ENDS.get(status, "stopped for another reason")] += n
    return ", ".join(f"{n} {how}" for how, n in found.most_common())


def _many_runs(record: dict, rules: Rules) -> list[Row]:
    """Runs that ended while a test waited are by design and do not count toward the limit. A day file made before
    2026-12-30 has no `ticket_run_ends`: nothing is said."""
    runs = _host(record)[1].get("worker_runs") or []
    titles, rows = _titles(record), []
    for ticket, ends in sorted({r["ticket"]: r.get("ticket_run_ends") or {} for r in runs}.items()):
        total = sum(ends.values())
        if total - ends.get("waiting_host", 0) > rules["limits"]["worker_runs_per_ticket"]:
            rows.append((ORANGE, f"**One ticket needed {total} worker runs** "
                                 f"(\"{_clean(titles.get(ticket, ticket))}\"): {_ends(ends)}",
                         "Each run starts with an empty memory and reads its way in again",
                         _planners([r for r in runs if r["ticket"] == ticket])))
    return rows


def _full_memories(record: dict, rules: Rules) -> list[Row]:
    counted = _host(record)[1].get("transcripts") or {}
    return [(ORANGE, f"**{_clean(seat)} filled its memory {n} times** in one day",
             "It reads its notes again each time, which costs money", "lead")
            for seat, n in (counted.get("compactions") or {}).items()
            if n > rules["limits"]["compactions_per_seat_day"]]


def _stale_tickets(record: dict, rules: Rules) -> list[Row]:
    tickets = record["project"].get("tickets") or {}
    limit = rules["limits"]["stale_in_progress_days"]
    stale = _stale(tickets.get("in_progress", ()), limit)
    if not stale:
        return []
    since = min((t["touched"] for t in stale if t.get("touched")), default=NONE)
    return [(ORANGE, f"**{len(stale)} tickets are marked \"in progress\" but nobody touched them for {limit} days "
                     f"or more**, the oldest since {since}",
             "They look active and are not", "Their planners: go on, or put them back")]


def _stale(in_progress: Any, limit: int) -> list[dict]:
    return [t for t in in_progress if (t["days_untouched"] or 0) >= limit]


def _checks_without_note(record: dict, rules: Rules) -> list[Row]:
    checks = record["project"].get("closing_checks") or {}
    open_ones = checks.get("unresolved") or []
    if not open_ones:
        return []
    named = sorted({_clean(c["ticket"]) for c in open_ones if not c["old"]})
    older = sum(1 for c in open_ones if c["old"])
    what = f"**{len(open_ones)} failed closing checks have no note on what was done**"
    what += f": {', '.join(named)}" if named else ""
    what += f"; {older} more are older" if older else ""
    return [(ORANGE, what, "We can't tell if they were fixed or skipped", _CHECKER)]


def _closed_failed(record: dict, rules: Rules) -> list[Row]:
    checks = record["project"].get("closing_checks") or {}
    failed = checks.get("closed_failed") or []
    if not failed:
        return []
    return [(RED, f"**{len(failed)} tickets were closed with a failed last check:** "
                  f"{', '.join(_clean(t) for t in failed)}",
             "They are marked done and the check does not say so", _CHECKER)]


def _full_disks(record: dict, rules: Rules) -> list[Row]:
    rows = []
    for disk in _host(record)[1].get("disk") or []:
        if disk["free_gb"] < rules["limits"]["disk_free_gb"]:
            name = "The system disk" if disk["path"] == "/" else f"The disk of {_clean(disk['path'])}"
            rows.append((ORANGE, f"**{name} is {disk['used_share'] * 100:.0f}% full**, {_num(disk['free_gb'])} GB free",
                         "A full disk stops every seat on this computer", "lead"))
    return rows


def _switched_off(record: dict, rules: Rules) -> dict[str, str]:
    """The hosts of the rules that were off on purpose that day, with the day they were switched off."""
    return {h: since for h, since in rules["switched_off"].items()
            if h not in record["hosts"] and since <= record["day"]}


def _missing(record: dict, rules: Rules) -> list[Row]:
    rows = []
    if record["missing"]:
        parts = ", ".join(sorted({m["part"] for m in record["missing"]}))
        rows.append((ORANGE, f"**These parts could not be read:** {parts}", "The report is not complete", _CHECKER))
    absent = [h for h in rules["hosts"] if h not in record["hosts"] and h not in _switched_off(record, rules)]
    if absent:
        rows.append((ORANGE, f"**No numbers from {', '.join(absent)}**",
                     "Its cost, worker runs and disk are not in this report", "lead"))
    return rows


_WARNINGS = (_stopped_runs, _many_runs, _full_memories, _stale_tickets, _checks_without_note, _closed_failed,
             _full_disks, _missing)


def warnings(record: dict, usual: dict, rules: Rules) -> list[Row]:
    """The warnings of the day, from the limits in the rules."""
    return [row for find in _WARNINGS for row in find(record, rules)]


def _warning_lines(rows: list[Row]) -> list[str]:
    lines = ["### Errors and warnings", ""]
    if rows:
        lines += ["| | What went wrong | Why it matters | Who acts |", "|---|---|---|---|"]
        lines += [f"| {level} | {what} | {why} | {who} |" for level, what, why, who in rows]
    else:
        lines.append("No warnings for this day.")
    if not any(level == RED for level, *_ in rows):
        lines += ["", f"{RED} Serious problems: none."]
    return lines + ["", "Questions for you are asked in the session, not here.", ""]


# ---- how tickets moved -------------------------------------------------------------------------


def _of(part: int | None, whole: int | None, unit: str) -> str:
    return NONE if part is None or whole is None else f"{part} of {whole} {unit}"


def _pr_check_row(record: dict, rules: Rules) -> tuple[str, str, str]:
    prs = record["project"].get("pull_requests") or {}
    before = record.get("day_before") or {}
    now = (prs.get("failed_check"), prs.get("merged"))
    then = (before.get("failed_check_prs"), before.get("merged_prs"))
    shares = [f / m if f is not None and m else None for f, m in (now, then)]
    note = "" if None in then else f"{_colour(shares[0], shares[1], rules)} the day before: {_of(*then, 'PRs')}"
    return ("Failed a PR check at least once", _of(*now, "PRs"), note)


def _closing_row(record: dict) -> tuple[str, str, str]:
    checks = record["project"].get("closing_checks")
    label = "Failed the closing check first"
    if not checks:
        return (label, NONE, "")
    note = ""
    if checks["closed_failed"]:
        note = f"{len(checks['closed_failed'])} tickets closed with a failed last check"
    elif checks["failed_first"]:
        note = "no ticket was closed with a failed last check"
    return (label, _of(checks["failed_first"], checks["checks"], "checks"), note)


def _waiting_note(now: int, before: int | None) -> str:
    if before is None:
        return ""
    if now == before:
        return "the same as the day before"
    return f"{abs(now - before)} {'more' if now > before else 'fewer'} than the day before"


def _closed_rows(closed: list[dict]) -> list[tuple[str, str, str]]:
    tiers = Counter(t["tier"] for t in closed)
    note = f"{tiers['standard']} normal, {tiers['hotfix']} small fixes"
    other = len(closed) - tiers["standard"] - tiers["hotfix"]
    note += f", {other} other" if other else ""
    ages = [t["age_days"] for t in closed if t["age_days"] is not None]
    quick = sum(1 for a in ages if a <= 1)
    oldest = f"the oldest was open for {max(ages)} days" if ages and max(ages) > 1 else ""
    return [("Closed", str(len(closed)), note),
            ("Time from new to closed", f"0 to 1 day for {quick} of {len(ages)}" if ages else "–", oldest)]


def _moves(record: dict, rules: Rules) -> list[tuple[str, str, str]]:
    tickets = record["project"].get("tickets")
    if not tickets:
        names = ("New tickets", "Built by background workers", "Closed", "Time from new to closed",
                 "Still waiting to start", "In progress")
        rows = {name: (name, NONE, "") for name in names}
        return [rows[names[0]], rows[names[1]], _pr_check_row(record, rules), _closing_row(record),
                *(rows[name] for name in names[2:])]
    new, closed = tickets["new"], tickets["closed"]
    same_day = len({t["id"] for t in new} & {t["id"] for t in closed})
    built = _host(record)[1].get("worker_built")
    stuck = len(_stale(tickets["in_progress"], rules["limits"]["stale_in_progress_days"]))
    before = (record.get("day_before") or {}).get("waiting")
    return [
        ("New tickets", str(len(new)), f"{same_day} of them were closed the same day"),
        ("Built by background workers", NONE if built is None else str(len(built)), "the rest by seats"),
        _pr_check_row(record, rules),
        _closing_row(record),
        *_closed_rows(closed),
        ("Still waiting to start", str(tickets["waiting"]), _waiting_note(tickets["waiting"], before)),
        ("In progress", str(len(tickets["in_progress"])), f"{stuck} of them stuck, see above" if stuck else ""),
    ]


# ---- numbers -----------------------------------------------------------------------------------

# (label, number, lower is better)
NUMBERS = (
    ("Merged PRs", "merged_prs", False),
    ("Tickets closed", "tickets_closed", False),
    ("Cost, USD ¹", "cost_usd", False),
    ("Cost per merged PR ¹", "cost_per_pr", True),
    ("– planners, designer, lead", "planning_usd", False),
    ("– helper agents", "helpers_usd", False),
    ("– building: seats and workers", "building_usd", False),
    ("Messages per merged PR", "messages_per_pr", True),
    ("PRs that failed a check", "failed_check_prs", True),
    ("Worker runs that stopped early", "stopped_runs", True),
    ("Worker runs that ended while a test waited", "waited_runs", False),
    ("Full memories, all seats", "compactions", True),
    ("Checks done to merge, middle PR", "wait_minutes_middle", True),
)


def _share(part: float | None, whole: float | None) -> float | None:
    return part / whole if part is not None and whole else None


def _script_notes(record: dict, now: dict, usual: dict, rules: Rules) -> dict[str, str]:
    """The cells of the last column that are counted, not written."""
    here = _host(record)[1]
    counted, prs = here.get("transcripts") or {}, record["project"].get("pull_requests") or {}
    notes = {}
    share = _share(now["planning_usd"], now["cost_usd"])
    if share is not None:
        then = _share(usual.get("planning_usd"), usual.get("cost_usd"))
        notes["planning_usd"] = f"{share:.0%} of all cost" + (f", usually {then:.0%}" if then is not None else "")
    if now["workers_usd"] is not None:
        notes["building_usd"] = f"workers alone: {_num(now['workers_usd'])}"
    notes["stopped_runs"] = _reasons(here.get("worker_runs") or [])
    if counted.get("compactions"):
        seat, most = max(counted["compactions"].items(), key=lambda item: item[1])
        notes["compactions"] = f"most: {_clean(seat)}, {most}"
    if prs.get("waited_over_limit") is not None:
        hours = rules["limits"]["merge_wait_hours"]
        notes["wait_minutes_middle"] = f"{prs['waited_over_limit']} waited over {hours:g} hours"
    return {name: note for name, note in notes.items() if note}


def _planning_colour(now: dict, usual: dict, rules: Rules) -> str:
    share, then = _share(now["planning_usd"], now["cost_usd"]), _share(usual.get("planning_usd"), usual.get("cost_usd"))
    if share is None or then is None:
        return GREY
    return ORANGE if share - then > rules["limits"]["planning_share_above_usual"] else GREY


def _number_lines(record: dict, usual: dict, rules: Rules, text: dict, short_day: str) -> list[str]:
    now, values = metrics(record, _host(record)[0]), usual.get("values", {})
    notes = {**{k: _clean(v) for k, v in (text.get("notes") or {}).items()}, **_script_notes(record, now, values, rules)}
    full = rules["usual_days"]
    head = f"{GREEN} good · {GREY} normal · {ORANGE} worth a look. Usual = average of the {full} days before."
    if usual.get("days", 0) < full:
        head += f" Only {usual.get('days', 0)} of them are there."
    lines = ["### Numbers", "", head, "", f"| | {short_day} | Usual | | In short |", "|---|---:|---:|---|---|"]
    for label, name, lower in NUMBERS:
        unit = " min" if name == "wait_minutes_middle" else ""
        value, then = now[name], values.get(name)
        shown = _num(value) + (unit if value is not None else "")
        if value is None and name.endswith("_per_pr") and now["merged_prs"] == 0:
            shown = "–"
        before = _num(then) + (unit if then is not None else "")
        held = usual.get("counts", {}).get(name, full)
        if then is not None and held < full:
            before += f" ({held} days)"
        if name == "planning_usd":
            colour = _planning_colour(now, values, rules)
        else:
            colour = _colour(value, then, rules) if lower else GREY
        lines.append(f"| {label} | {shown} | {before} | {colour} | {notes.get(name, '')} |")
    return lines + ["", _quota_line(record, rules), ""]


def _quota_line(record: dict, rules: Rules) -> str:
    label = "**Account quota, all projects and both computers:**"
    quota = _host(record)[1].get("quota")
    if not quota:
        return f"{label} {NONE}"
    zone = dt.timezone(dt.timedelta(hours=rules["utc_offset_hours"]))
    colour, parts = GREY, []
    if quota["new_week"]:
        parts.append("a new week has begun and nothing is recorded yet")
    else:
        parts.append(f"{_num(quota['week_used'])}% of the week used")
        if quota["days_left"] is not None:
            parts.append(f"{_num(quota['days_left'])} days to the reset")
        if quota["expected"] is None:
            parts.append("no forecast yet")
        else:
            colour = ORANGE if quota["expected"] > rules["limits"]["quota_expected_share"] else GREEN
            parts.append(f"about {quota['expected']}% expected at the reset")
    used = "the day's use was not fully recorded" if quota["day_points"] is None else (
        f"{_num(quota['day_points'])} points of the 5-hour limit used that day")
    line = f"{label} {colour} {', '.join(parts)}; {used}."
    if quota["recorded_at"] is not None:
        at = dt.datetime.fromtimestamp(quota["recorded_at"], zone)
        line += f" Last recorded {at.day} {at:%b %H:%M}."
    return line


# ---- the rest ----------------------------------------------------------------------------------


def domain_of(layer: str, rules: Rules) -> str:
    """The plain name a ticket layer is shown under."""
    return next((d["name"] for d in rules["domains"] if layer in d["layers"]), rules["other_domain"])


def _built_lines(record: dict, rules: Rules, text: dict) -> list[str]:
    lines = ["### Extra: what the agents built", ""]
    tickets = record["project"].get("tickets")
    if not tickets:
        return lines + [NONE, ""]
    if not tickets["closed"]:
        return lines + ["No tickets were closed.", ""]
    domains = Counter(domain_of(t["layer"], rules) for t in tickets["closed"])
    said = text.get("built") or {}
    lines += ["| Domain | Tickets | In short |", "|---|---:|---|"]
    lines += [f"| {_clean(name)} | {n} | {_clean(said.get(name, ''))} |"
              for name, n in sorted(domains.items(), key=lambda item: (-item[1], item[0]))]
    return lines + [""]


def _summary(text: dict) -> str:
    written = " ".join(str(text.get("summary", "")).split())
    if not written:
        return "**The written text is missing today:** no summary, short meanings or lines on what was built."
    first, stop, rest = written.partition(". ")
    return f"**{first}{'.' if stop else ''}** {rest}".rstrip()


def _footnotes(record: dict, rules: Rules) -> list[str]:
    host, here = _host(record)
    lines = [f"¹ Estimate from list prices. PRs from both computers, cost only of {_clean(host)}: good for comparing "
             "days, not a real price."]
    for name, since in _switched_off(record, rules).items():
        lines += ["", f"The computer {_clean(name)} is switched off since {since}."]
    unpriced = (here.get("transcripts") or {}).get("models_without_price")
    if unpriced:
        lines += ["", f"The cost leaves out models without a price: {', '.join(_clean(m) for m in unpriced)}."]
    return lines


def fit(report: str, limit: int) -> str:
    """A report that fits a comment: a too long one loses its "what was built" part, then is cut."""
    if len(report) <= limit:
        return report
    head, _, tail = report.partition("### Extra: what the agents built")
    footnotes = tail[tail.find("¹ "):] if "¹ " in tail else ""
    short = f"{head}### Extra: what the agents built\n\nLeft out: the report was too long.\n\n{footnotes}"
    return short if len(short) <= limit else short[:limit]


def render(record: dict, usual: dict, rules: Rules, text: dict | None = None) -> str:
    """The whole report of one day file."""
    day = dt.date.fromisoformat(record["day"])
    short_day = f"{day.day} {day:%b}"
    written = text or {}
    lines = [f"## Agent work, {day.day} {day:%B %Y}", f"<!-- daily-agent-report {day.isoformat()} -->", "",
             _summary(written), ""]
    lines += _warning_lines(warnings(record, usual, rules))
    lines += ["### How tickets moved", "", f"| Step | {short_day} | |", "|---|---:|---|"]
    lines += [f"| {label} | {value} | {note} |" for label, value, note in _moves(record, rules)] + [""]
    lines += _number_lines(record, usual, rules, written, short_day)
    lines += _built_lines(record, rules, written)
    lines += _footnotes(record, rules)
    return "\n".join(lines) + "\n"

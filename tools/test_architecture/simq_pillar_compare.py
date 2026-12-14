"""One reading of a SimQ pillar (report, anchor or proof row) and one comparison of an anchor against a live pillar.

TCK-20261013-SIMQ-NO-DATA-PILLAR-IN-GRADE-REGRESSION. The grade regression tests, the corpus-diversity guards, ``simq_reanchor`` and ``evaluate_simq`` all read pillars
through this module, so the status handling cannot drift between them.

A pillar has a status: ``ok`` (a grade and a score) or ``no-data`` (fewer than ``min_events`` events: no grade, no score). An anchor may also be ``at_the_line``
(TCK-20261214-A-PILLAR-STOPS-FLIPPING-TO-NO-SCORE-ON-TWO-VERSUS-THREE-EVENTS, owner ruling #1093 7695079193): the measured runs of that cell straddle ``min_events``, so a
live no-data passes, a live ok passes the usual band and score check, and every compare prints the cell with its live event count. Three shapes read into :class:`Pillar`:

* a live report pillar ``{"status"?, "grade", "normalized_score", "event_count"?, "min_events"?}``  (:func:`parse_report_pillar`)
* a committed anchor ``{"grade", "score"}`` / ``{"status": "ok", "grade", "score"}`` / ``{"status": "no-data", "reason": "below_min_events", "min_events": k}`` /
  ``{"status": "at_the_line", "grade", "score", "min_events": k, "events_min", "events_max"}``  (:func:`parse_anchor`)
* a re-anchor proof row ``{"grade", "norm", ...}`` plus the same status fields  (:func:`parse_row_pillar`)

A pillar with no ``status`` field (every report before rpg's scorer change) is ``ok`` only when its grade is a letter and its score a number. Anything else is a
:class:`PillarContractError`; there is no default, so a missing or malformed pillar is never read as a grade.

:func:`compare_pillar` is the verdict (anchor ok/no-data/at_the_line against live ok/no-data); :func:`no_data_sets_equal` is the overall's comparability rule.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Optional

from src.observability.reporting.run_determinism import NonAuditRunError, require_host_independent_runs

GRADE_ORDER = ("F", "D", "C", "B", "A", "S")
SCORE_ABS_FLOOR, SCORE_REL_PCT = 0.05, 0.20  # mirrors test_grade_regression; a test pins that they agree

OK, NO_DATA, AT_THE_LINE = "ok", "no-data", "at_the_line"
BELOW_MIN_EVENTS = "below_min_events"

ANCHOR_OK_KEYS = ({"grade", "score"}, {"status", "grade", "score"})
ANCHOR_NO_DATA_KEYS = {"status", "reason", "min_events"}
ANCHOR_AT_THE_LINE_KEYS = {"status", "grade", "score", "min_events", "events_min", "events_max"}
AT_THE_LINE_LABEL = "line:"  # the one-column grade label of an at_the_line anchor is this plus its grade

# verdict codes
PASS, STILL_NO_DATA, NO_DATA_AT_THE_LINE = "pass", "still-no-data", "no-data-at-the-line"
BAND, SCORE = "band", "score"
MISSING, LOST_DATA, GAINED_DATA, THRESHOLD_CHANGED, CONTRACT = "missing", "lost-data", "gained-data", "threshold-changed", "contract"


class PillarContractError(ValueError):
    """A pillar (report, anchor or row) is malformed; the message names what is wrong."""


class HostIndependenceRefused(ValueError):
    """The live run is not recorded as host-independent, so a comparison of it with an anchor would measure host speed as well (TCK-20261014-SIMQ-COMPARE-TOOLS-...)."""


def require_host_independent(run_key: str, live_manifest: Optional[Mapping[str, Any]]) -> None:
    """Refuse unless ``live_manifest`` records ``signals_zeroed is True`` (``audit_mode`` or a pinned governor), through rpg's one definition of host-independent.

    ``live_manifest`` is the run's own record (``simq_run_record.load_sidecar`` or a run manifest). No manifest at all, a missing field and a null field all count as not recorded.
    The anchor side is not checked here: anchors carry no manifest, and they can only be written by ``simq_reanchor``, which refuses a run that is not audit_mode.
    There is no switch that skips this: re-run the run under ``--audit-mode``."""
    try:
        require_host_independent_runs({run_key: live_manifest if live_manifest is not None else {}})
    except NonAuditRunError as exc:
        raise HostIndependenceRefused(f"{run_key}: the live run is not recorded as host-independent; re-run it under audit_mode (calibrate_simq --audit-mode). {exc}") from exc


@dataclass(frozen=True)
class Pillar:
    status: str  # OK, NO_DATA, or (anchor only) AT_THE_LINE
    grade: Optional[str] = None
    score: Optional[float] = None
    min_events: Optional[int] = None  # no-data and at_the_line
    events_min: Optional[int] = None  # at_the_line: the event counts measured
    events_max: Optional[int] = None
    event_count: Optional[int] = field(default=None, compare=False)  # a measured pillar's events, when it carries them
    report_min_events: Optional[int] = field(default=None, compare=False)  # a measured ok pillar's min_events, when it carries one


@dataclass(frozen=True)
class Verdict:
    ok: bool
    code: str
    message: str
    pillar: str = ""  # the pillar the verdict is about, so a caller never parses it out of the message


def within_band(actual: str, anchor: str, tolerance: int = 1) -> bool:
    return actual in GRADE_ORDER and anchor in GRADE_ORDER and abs(GRADE_ORDER.index(actual) - GRADE_ORDER.index(anchor)) <= tolerance


def within_score(actual: float, anchor: float, abs_floor: float = SCORE_ABS_FLOOR, rel_pct: float = SCORE_REL_PCT) -> bool:
    return abs(actual - anchor) <= max(abs_floor, rel_pct * abs(anchor))


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _integer(value: Any) -> Optional[int]:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _event_count(data: Mapping[str, Any]) -> Optional[int]:
    count = _integer(data.get("event_count"))  # a report pillar says event_count, a proof row says events
    return count if count is not None else _integer(data.get("events"))


def _parse(name: str, data: Any, score_key: str) -> Pillar:
    if not isinstance(data, Mapping):
        raise PillarContractError(f"{name}: expected a pillar object, got {data!r}")
    status = data.get("status")
    grade, score = data.get("grade"), data.get(score_key)
    if status in (None, OK):
        if grade not in GRADE_ORDER:
            raise PillarContractError(f"{name}: status {status or '(absent)'!s} needs a grade in {list(GRADE_ORDER)}, got {grade!r}")
        if not _number(score):
            raise PillarContractError(f"{name}: status {status or '(absent)'!s} needs a numeric {score_key}, got {score!r}")
        return Pillar(OK, grade, float(score), event_count=_event_count(data), report_min_events=_integer(data.get("min_events")))
    if status == NO_DATA:
        if grade is not None or score is not None:
            raise PillarContractError(f"{name}: status no-data must carry no grade or score, got grade={grade!r} {score_key}={score!r}")
        min_events = data.get("min_events")
        if isinstance(min_events, bool) or not isinstance(min_events, int) or min_events < 1:
            raise PillarContractError(f"{name}: status no-data needs an integer min_events >= 1, got {min_events!r}")
        for count_key in ("event_count", "events"):
            count = data.get(count_key)
            if isinstance(count, int) and not isinstance(count, bool) and count >= min_events:
                raise PillarContractError(f"{name}: status no-data contradicts itself: {count_key}={count} is not below min_events={min_events}")
        return Pillar(NO_DATA, None, None, min_events, event_count=_event_count(data))
    raise PillarContractError(f"{name}: unknown status {status!r} (expected 'ok' or 'no-data')")


def parse_report_pillar(name: str, data: Any) -> Pillar:
    """A pillar of ``quality_report.json`` (score key ``normalized_score``)."""
    return _parse(name, data, "normalized_score")


def parse_row_pillar(name: str, data: Any) -> Pillar:
    """A pillar of a re-anchor proof row (score key ``norm``)."""
    return _parse(name, data, "norm")


def parse_anchor(name: str, data: Any) -> Pillar:
    """A committed anchor, strictly: exactly one of the three shapes, no other keys (so a no-data anchor can not carry a grade)."""
    if not isinstance(data, Mapping):
        raise PillarContractError(f"{name}: expected an anchor object, got {data!r}")
    keys = set(data)
    if data.get("status") == AT_THE_LINE:
        return _parse_at_the_line(name, data)
    if data.get("status") == NO_DATA:
        if keys != ANCHOR_NO_DATA_KEYS or data.get("reason") != BELOW_MIN_EVENTS:
            raise PillarContractError(
                f"{name}: a no-data anchor is exactly {{status: no-data, reason: {BELOW_MIN_EVENTS}, min_events: k}}, got {dict(data)!r}"
            )
    elif keys not in ANCHOR_OK_KEYS or ("status" in data and data["status"] != OK):
        raise PillarContractError(f"{name}: an ok anchor is exactly {{grade, score}} (status 'ok' optional), got {dict(data)!r}")
    return _parse(name, data, "score")


def _parse_at_the_line(name: str, data: Mapping[str, Any]) -> Pillar:
    missing, extra = sorted(ANCHOR_AT_THE_LINE_KEYS - set(data)), sorted(set(data) - ANCHOR_AT_THE_LINE_KEYS)
    if missing or extra:
        raise PillarContractError(f"{name}: an at_the_line anchor is exactly {sorted(ANCHOR_AT_THE_LINE_KEYS)}; missing {missing}, extra {extra}")
    grade, score = data["grade"], data["score"]
    if grade not in GRADE_ORDER or not _number(score):
        raise PillarContractError(f"{name}: an at_the_line anchor needs a grade in {list(GRADE_ORDER)} and a numeric score, got {grade!r} / {score!r}")
    low, floor, high = _integer(data["events_min"]), _integer(data["min_events"]), _integer(data["events_max"])
    if low is None or floor is None or high is None or not 0 <= low < floor <= high:
        raise PillarContractError(
            f"{name}: an at_the_line anchor needs integers 0 <= events_min < min_events <= events_max, "
            f"got events_min={data['events_min']!r} min_events={data['min_events']!r} events_max={data['events_max']!r}"
        )
    return Pillar(AT_THE_LINE, grade, float(score), floor, events_min=low, events_max=high)


TOO_FEW_PILLARS = "too_few_pillars_scored"


def parse_report_overall(report: Any) -> Pillar:
    """The overall of a report, read from its flat top-level keys: ``overall_grade``, ``overall_score``, ``overall_status`` (ok | no-data),
    ``overall_reason`` and the integers ``pillars_scored`` / ``pillars_no_data``.

    No ``overall_status`` with a letter grade and a numeric score is ok (a report from before the field). A no-data overall has a null grade and score and the reason
    ``too_few_pillars_scored``, and no ``min_events``. When ``pillars_no_data`` / ``pillars_scored`` and a ``pillars`` object are present, the counts must match the
    pillars' own statuses; a mismatch is a contract error. No overall is anchored today, so there is no overall anchor shape here."""
    if not isinstance(report, Mapping):
        raise PillarContractError(f"overall: expected a report object, got {report!r}")
    status, grade, score = report.get("overall_status"), report.get("overall_grade"), report.get("overall_score")
    if status in (None, OK):
        if grade not in GRADE_ORDER or not _number(score):
            raise PillarContractError(f"overall: status {status or '(absent)'!s} needs a letter overall_grade and a numeric overall_score, got {grade!r} / {score!r}")
        result = Pillar(OK, grade, float(score))
    elif status == NO_DATA:
        if grade is not None or score is not None:
            raise PillarContractError(f"overall: status no-data must carry no grade or score, got overall_grade={grade!r} overall_score={score!r}")
        if report.get("overall_reason") != TOO_FEW_PILLARS:
            raise PillarContractError(f"overall: status no-data needs overall_reason {TOO_FEW_PILLARS!r}, got {report.get('overall_reason')!r}")
        result = Pillar(NO_DATA)
    else:
        raise PillarContractError(f"overall: unknown overall_status {status!r} (expected 'ok' or 'no-data')")
    pillars = report.get("pillars")
    if isinstance(pillars, Mapping):
        no_data = sum(1 for v in pillars.values() if isinstance(v, Mapping) and v.get("status") == NO_DATA)
        for key, expected in (("pillars_no_data", no_data), ("pillars_scored", len(pillars) - no_data)):
            if key in report and report[key] != expected:
                raise PillarContractError(f"overall: {key}={report[key]!r} but the report's pillars give {expected}")
    return result


def compare_pillar(
    name: str, anchor: Pillar, live: Optional[Pillar], *, band: int = 1, abs_floor: float = SCORE_ABS_FLOOR, check_score: bool = True,
) -> Verdict:
    """The verdict of one pillar. ``live`` is None when the report has no such pillar (a failure naming it). ``anchor`` at_the_line accepts a live no-data with the same
    ``min_events`` and checks a live ok like an ok anchor; a different ``min_events`` on either fails.

    ``check_score=False`` leaves the score tolerance to the caller (a guard that averages trials), for the ok/ok cell only; the other cells are unchanged."""
    if live is None:
        return Verdict(False, MISSING, f"{name}: pillar missing from the report", pillar=name)
    if anchor.status == AT_THE_LINE:
        floor = live.min_events if live.status == NO_DATA else live.report_min_events
        if floor is not None and floor != anchor.min_events:
            return Verdict(False, THRESHOLD_CHANGED,
                           f"{name}: threshold changed (min_events anchor={anchor.min_events} live={floor}): re-anchor under a ruling", pillar=name)
        if live.status == NO_DATA:
            return Verdict(True, NO_DATA_AT_THE_LINE, f"{name}: no-data, accepted at the line", pillar=name)
    if anchor.status in (OK, AT_THE_LINE) and live.status == OK:
        if not within_band(live.grade, anchor.grade, band):
            return Verdict(False, BAND, f"{name}: actual={live.grade!r} is outside ±{band} band of anchor={anchor.grade!r}", pillar=name)
        if check_score and not within_score(live.score, anchor.score, abs_floor):
            return Verdict(False, SCORE, f"{name}: actual_score={live.score!r} outside tolerance of anchor_score={anchor.score!r}", pillar=name)
        return Verdict(True, PASS, f"{name}: ok", pillar=name)
    if anchor.status == NO_DATA and live.status == NO_DATA:
        if anchor.min_events != live.min_events:
            return Verdict(False, THRESHOLD_CHANGED,
                           f"{name}: threshold changed (min_events anchor={anchor.min_events} live={live.min_events}): re-anchor under a ruling", pillar=name)
        return Verdict(True, STILL_NO_DATA, f"{name}: still no-data (min_events={live.min_events})", pillar=name)
    if anchor.status == OK:
        return Verdict(False, LOST_DATA, f"{name}: pillar lost its data (anchor={anchor.grade!r}, live has fewer than min_events={live.min_events} events)", pillar=name)
    return Verdict(False, GAINED_DATA, f"{name}: pillar gained data (anchor is no-data, live={live.grade!r}): re-anchor under a ruling", pillar=name)


def no_data_pillars(pillars: Mapping[str, Pillar]) -> list[str]:
    return sorted(name for name, p in pillars.items() if p.status == NO_DATA)


def no_data_sets_equal(anchor: Mapping[str, Pillar], live: Mapping[str, Pillar]) -> bool:
    """The overall is comparable only when the anchor's and the live report's no-data pillar sets are equal (at_the_line cells count in neither)."""
    return no_data_pillars(anchor) == [name for name in no_data_pillars(live) if not _is_at_the_line(anchor, name)]


def _is_at_the_line(anchor: Mapping[str, Pillar], name: str) -> bool:
    return name in anchor and anchor[name].status == AT_THE_LINE


def at_the_line_entries(anchor: Mapping[str, Pillar], live: Mapping[str, Pillar]) -> list[str]:
    """One entry per at_the_line anchor: its live event count, the recorded range, and ``OUTSIDE`` when the count is outside it (report only, never a failure)."""
    entries = []
    for name in sorted(n for n in anchor if _is_at_the_line(anchor, n)):
        low, high = anchor[name].events_min, anchor[name].events_max
        assert low is not None and high is not None  # parse_anchor gives every at_the_line anchor both
        count = live[name].event_count if name in live else None
        outside = " OUTSIDE" if count is not None and not low <= count <= high else ""
        entries.append(f"{name} live_events={'?' if count is None else count} (recorded {low}-{high}){outside}")
    return entries


def at_the_line_line(run_key: str, entries: list[str]) -> str:
    """The report-only line every compare prints, also when there is nothing at the line."""
    return f"{run_key}: at_the_line: {'; '.join(entries) if entries else 'none'}"


def compare_report(
    run_key: str, anchors: Mapping[str, Any], report: Mapping[str, Any], *, live_manifest: Optional[Mapping[str, Any]],
    band_overrides: Optional[Mapping[tuple, int]] = None, floor_overrides: Optional[Mapping[tuple, float]] = None,
) -> tuple[list[Verdict], dict[str, list[str]]]:
    """Every anchored pillar of ``run_key`` against ``report`` -> ``(verdicts, {"anchor_no_data": [...], "live_no_data": [...], "at_the_line": [...]})``.
    ``at_the_line`` holds :func:`at_the_line_entries`; those cells are in neither no-data list. The caller prints :func:`at_the_line_line`.

    A malformed anchor or live pillar is a contract verdict, not an exception. ``report["pillars"]`` is read without any default per pillar.
    ``live_manifest`` is required (no default): a live run that is not recorded host-independent raises :class:`HostIndependenceRefused` before anything is compared."""
    require_host_independent(run_key, live_manifest)
    band_overrides, floor_overrides = band_overrides or {}, floor_overrides or {}
    live_raw = report.get("pillars")
    verdicts: list[Verdict] = []
    anchor_parsed: dict[str, Pillar] = {}
    live_parsed: dict[str, Pillar] = {}
    if not isinstance(live_raw, Mapping):
        return [Verdict(False, CONTRACT, f"{run_key}: the report has no pillars object")], {"anchor_no_data": [], "live_no_data": [], "at_the_line": []}
    for pillar, raw in anchors.items():
        label = f"{run_key}/{pillar}"
        try:
            anchor = anchor_parsed[pillar] = parse_anchor(label, raw)
        except PillarContractError as exc:
            verdicts.append(Verdict(False, CONTRACT, f"contract (anchor) {exc}", pillar=pillar))
            continue
        live = None
        if pillar in live_raw:
            try:
                live = live_parsed[pillar] = parse_report_pillar(label, live_raw[pillar])
            except PillarContractError as exc:
                verdicts.append(Verdict(False, CONTRACT, f"contract (report) {exc}", pillar=pillar))
                continue
        verdicts.append(compare_pillar(
            pillar, anchor, live, band=band_overrides.get((run_key, pillar), 1), abs_floor=floor_overrides.get((run_key, pillar), SCORE_ABS_FLOOR),
        ))
    return verdicts, {
        "anchor_no_data": no_data_pillars(anchor_parsed),
        "live_no_data": [name for name in no_data_pillars(live_parsed) if not _is_at_the_line(anchor_parsed, name)],
        "at_the_line": at_the_line_entries(anchor_parsed, live_parsed),
    }


def grade_label(name: str, data: Any) -> str:
    """The grade letter of a report pillar, or the literal ``no-data`` (for a one-column grade table); a malformed pillar raises."""
    pillar = parse_report_pillar(name, data)
    return pillar.grade if pillar.status == OK else NO_DATA


def anchor_grade_label(name: str, data: Any) -> str:
    pillar = parse_anchor(name, data)
    if pillar.status == AT_THE_LINE:
        return f"{AT_THE_LINE_LABEL}{pillar.grade}"
    return pillar.grade if pillar.status == OK else NO_DATA

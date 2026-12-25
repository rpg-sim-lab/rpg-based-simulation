#!/usr/bin/env python3
"""The rules-in-force page's format and a report on stale seat notes (TCK-20261213-SEAT-NOTES-FOLLOW-ONE-RULES-PAGE-AND-ONE-TEMPLATE).

    python3 tools/sessions/seat_notes.py check            # report only, always exit 0
    python3 tools/sessions/seat_notes.py rules [--fetch]  # format of the rules page; exit 1 on a bad row

A handover note is stale when it has no `Reconciled against:` line naming a `rules_in_force <sha|date>`, when that
version is older than the last change to the page, or when it cites a superseded rule's comment id, outside its Lessons
and History sections, on a line that does not say it is superseded. The page is read from `origin/main` as last fetched, so a stale worktree hides no change.
`precompact_state` and `precompact_text` are what `seat_hook.py` runs before a pilot seat's compaction, minutes to hours
early; `compacted_note_line` is the same check at the SessionStart after it, and
`compact_rules_text` is what it prints after any compaction: the rules in force, joined from both copies of the page.
`--fetch` asks GitHub for each comment id; it is run by hand, never by a test or a hook.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools.agent_working_paths import AGENT_WORKING_ROOT  # noqa: E402
from tools.handover_home import HANDOVER_CAP_CHARS, handover_base  # noqa: E402
from tools.sessions import state as st  # noqa: E402
from tools.sessions.context_size import COMPACTION_PILOT_SEATS, append_row  # noqa: E402
from tools.sessions.roster import Roster, handover_rel, load_roster  # noqa: E402

RULES_REL = AGENT_WORKING_ROOT / "lead" / "rules_in_force.md"
GUIDE_REL = Path("docs/guidelines/session_roles/handover_notes.md")
_HEADER = ["id", "rule", "date", "status"]
_ID = re.compile(r"^#(\d+) (\d+)$")
_SUPERSEDED = re.compile(r"^SUPERSEDED BY (#\d+ \d+)$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_RECONCILED = re.compile(r"^[\s>*_-]*reconciled against\b(.*)$", re.IGNORECASE | re.MULTILINE)
_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
_PAST_SECTIONS = ("lessons", "history")  # the template's sections that record the past: a superseded id there is fine
_VERSION = re.compile(r"rules_in_force[\s:=`]+(\d{4}-\d{2}-\d{2}|[0-9a-f]{7,40})\b")
# A message that opens with the word, after the sender's own seat name if it leads with one (how seats write a
# dispatch: "Dispatch (hotfix): ...", "testing-planner DISPATCH: ...", "..., work: ..."), or carries the guide's type line.
_DISPATCH = re.compile(r"\A\W*(?:[\w-]+-(?:planner|implementer|designer)(?:-\w+)*[,:]?\s+)?\W*"
                       r"(?:(?:dispatch|request|handoff)\b|work:)|^\s*type:\s*(?:request|handoff)\b",
                       re.IGNORECASE | re.MULTILINE)
# About four stretches between compactions: a dispatch the check saw before a compaction must still be found after it
DISPATCH_TAIL_BYTES = 8 * 1024 * 1024
STALE_TOLERANCE_SECONDS = 600  # covers writing the note just before the commit or dispatch it records
PRECOMPACT_ROWS_KIND = "precompact"
PRECOMPACT_TEXT_CAP = 2000
# Claude Code saves a hook output over 10,000 characters to a file and shows the session only a preview of it
RULES_TEXT_CAP = 9500
# The hook entry is stopped after 5 seconds, and it runs three of these commands after finding the main checkout
RULES_GIT_TIMEOUT_SECONDS = 1.0


@dataclass(frozen=True)
class Rule:
    """One row of the rules page."""

    ref: str  # `#<issue> <comment id>`
    text: str
    date: str
    status: str

    @property
    def superseded(self) -> bool:
        """True when another row replaced this one."""
        return bool(_SUPERSEDED.match(self.status))


@dataclass(frozen=True)
class Page:
    """The rules page and its last change on the ref it was read from."""

    rules: tuple[Rule, ...]
    change_sha: str | None
    change_date: str | None


def _row_errors(rule: Rule, earlier: list[Rule]) -> list[str]:
    checks = (
        (not _ID.match(rule.ref), f"id {rule.ref!r} is not `#<issue> <comment id>`"),
        (any(rule.ref == other.ref for other in earlier), f"id {rule.ref!r} appears twice"),
        (not rule.text, "empty rule"),
        (not _DATE.match(rule.date), f"date {rule.date!r} is not YYYY-MM-DD"),
        (rule.status != "IN FORCE" and not rule.superseded,
         f"status {rule.status!r} is not `IN FORCE` or `SUPERSEDED BY #<issue> <id>`"),
    )
    return [why for bad, why in checks if bad]


def parse_rules(text: str) -> tuple[list[Rule], list[str]]:
    """(rows, format errors) of the page's `| id | rule | date | status |` table."""
    rules: list[Rule] = []
    errors: list[str] = []
    in_table = False
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.startswith("|"):
            in_table = False
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if cells == _HEADER:
            in_table = True
            continue
        if not in_table or all(set(cell) <= {"-", ":"} for cell in cells):
            continue
        if len(cells) != len(_HEADER):
            errors.append(f"line {number}: {len(cells)} cells, expected {len(_HEADER)}")
            continue
        rule = Rule(*cells)
        errors += [f"line {number}: {why}" for why in _row_errors(rule, rules)]
        rules.append(rule)
    refs = {rule.ref for rule in rules}
    for rule in rules:
        match = _SUPERSEDED.match(rule.status)
        if match and match.group(1) not in refs:
            errors.append(f"{rule.ref}: replaced by {match.group(1)}, which is not a row")
    if not any(line.startswith("|") and [c.strip() for c in line.strip().strip("|").split("|")] == _HEADER
               for line in text.splitlines()):
        errors.append("no `| id | rule | date | status |` table")
    return rules, errors


def _git(root: Path, *args: str, timeout: float = 10) -> str | None:
    out = subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True, timeout=timeout)
    return out.stdout if out.returncode == 0 else None


def load_page(root: Path) -> Page | None:
    """The page on `origin/main`; the working file when `origin/main` has none; None when neither exists."""
    path = RULES_REL.as_posix()
    text = _git(root, "show", f"origin/main:{path}")
    ref = "origin/main"
    if text is None:
        file = Path(root) / RULES_REL
        if not file.is_file():
            return None
        text, ref = file.read_text(encoding="utf-8"), "HEAD"
    last = (_git(root, "log", "-1", "--format=%H %cs", ref, "--", path) or "").split()
    sha, date = (last[0], last[1]) if len(last) == 2 else (None, None)
    return Page(tuple(parse_rules(text)[0]), sha, date)


def _current_rows(note: str) -> list[str]:
    """The note's lines outside its Lessons and History sections (a `#` or `##` heading ends a section)."""
    rows: list[str] = []
    past = False
    for row in note.splitlines():
        heading = _HEADING.match(row)
        if heading and len(heading.group(1)) <= 2:
            past = heading.group(2).strip().lower().startswith(_PAST_SECTIONS)
        if not past:
            rows.append(row)
    return rows


def note_flags(note: str, page: Page | None, root: Path) -> list[str]:
    """Why a note is stale; empty when it is not."""
    line = _RECONCILED.search(note)
    if not line:
        return ["no `Reconciled against:` line"]
    if page is None:
        return []
    flags: list[str] = []
    version = _VERSION.search(line.group(1))
    if not version:
        flags.append("the `Reconciled against:` line names no rules_in_force <sha|date>")
    elif page.change_sha:
        seen = version.group(1)
        older = (seen < (page.change_date or "") if _DATE.match(seen)
                 else _git(root, "merge-base", "--is-ancestor", page.change_sha, seen) is None)
        if older:
            flags.append(f"reconciled against rules_in_force {seen}, older than its change of {page.change_date} "
                         f"({page.change_sha[:9]})")
    current = _current_rows(note)
    for rule in page.rules:
        match = _ID.match(rule.ref)
        if not rule.superseded or not match:
            continue
        cited = re.compile(rf"(?<!\d){match.group(2)}(?!\d)")
        if any(cited.search(row) and "supersed" not in row.lower() for row in current):
            flags.append(f"cites {rule.ref}, {rule.status}")
    return flags


def seat_notes(root: Path, roster: Roster | None = None) -> list[tuple[str, Path]]:
    """(seat, note path) of every roster role and instance that has a note in the main checkout. History and draft files
    are no seat's note."""
    roster = roster or load_roster()
    base = handover_base(root)
    found = []
    for role in roster.roles:
        for number in range(1, max(role.max_sessions, 1) + 1):
            seat = role.role if number == 1 else f"{role.role}-{number}"
            path = base / handover_rel(role, seat)
            if path.is_file():
                found.append((seat, path))
    return found


def start_lines(rel_note: str, root: Path) -> str:
    """What SessionStart adds for a seat that has a note: reread both, then this note's flags; "" when it has none."""
    path = handover_base(root) / rel_note
    if not path.is_file():
        return ""
    lines = [f"seat-notes: reread {rel_note} and {RULES_REL.as_posix()} before your next step (template: {GUIDE_REL.as_posix()})."]
    for flag in note_flags(path.read_text(encoding="utf-8", errors="replace"), load_page(root), root):
        lines.append(f"seat-notes: your note is stale: {flag}")
    return "\n".join(lines)


def cap_warning(path: Path) -> str:
    """One line when the note at `path` is over the cap SessionStart shows; "" otherwise or when it cannot be read."""
    try:
        length = len(Path(path).read_text(encoding="utf-8", errors="replace").strip())
    except OSError:
        return ""
    if length <= HANDOVER_CAP_CHARS:
        return ""
    return (f"seat-notes: {Path(path).name} is {length} chars, over the {HANDOVER_CAP_CHARS} cap; only the first "
            f"{HANDOVER_CAP_CHARS} are shown at the next session start. Compact it now.")


def _has_now_item(note: str) -> bool:
    inside = False
    for row in note.splitlines():
        heading = _HEADING.match(row)
        if heading and len(heading.group(1)) <= 2:
            inside = heading.group(2).strip().upper().startswith("NOW")
        elif inside and row.lstrip().startswith("- "):
            return True
    return False


def _last_own_commit(root: Path) -> float | None:
    """The time of the newest commit made in this worktree; merged or fetched commits of others do not count."""
    out = _git(root, "log", "-g", "--grep-reflog=^commit", "-1", "--format=%ct", "HEAD")
    return float(out.strip()) if out and out.strip() else None


def _dispatch_time(row: dict) -> float | None:
    """When this transcript row sent a `request` or `handoff`, else None."""
    if row.get("type") != "assistant" or row.get("isSidechain"):
        return None
    content = (row.get("message") or {}).get("content")
    for block in content if isinstance(content, list) else []:
        if (isinstance(block, dict) and block.get("type") == "tool_use" and block.get("name") == "SendMessage"
                and _DISPATCH.search(str((block.get("input") or {}).get("message") or ""))):
            return datetime.fromisoformat(str(row["timestamp"]).replace("Z", "+00:00")).timestamp()
    return None


def _last_sent_dispatch(transcript: Path) -> float | None:
    """The newest dispatch in the transcript's last `DISPATCH_TAIL_BYTES`."""
    with transcript.open("rb") as handle:
        size = handle.seek(0, os.SEEK_END)
        handle.seek(max(0, size - DISPATCH_TAIL_BYTES))
        lines = handle.read().split(b"\n")
    for line in reversed(lines):
        if b'"SendMessage"' not in line:
            continue
        try:
            found = _dispatch_time(json.loads(line))
        except (ValueError, KeyError, AttributeError):
            continue
        if found is not None:
            return found
    return None


def last_activity(root: Path, transcript: str | None) -> float | None:
    """The later of the seat's own last commit and its last sent dispatch."""
    times = [_last_own_commit(root)]
    if transcript and Path(transcript).is_file():
        times.append(_last_sent_dispatch(Path(transcript)))
    return max((t for t in times if t is not None), default=None)


def precompact_state(note_path: Path, page: Page | None, root: Path,
                     activity: float | None) -> tuple[str, list[str]]:
    """(`current` | `stale` | `missing`, reasons) of the note a compaction is about to summarise around."""
    if not note_path.is_file():
        return "missing", ["no handover note"]
    note = note_path.read_text(encoding="utf-8", errors="replace")
    reasons = note_flags(note, page, root)
    if not _has_now_item(note):
        reasons.append("no `## NOW` heading with an item")
    if activity is not None and activity - note_path.stat().st_mtime > STALE_TOLERANCE_SECONDS:
        reasons.append("the note is older than your last commit or dispatch")
    return ("stale" if reasons else "current"), reasons


def _checked_state(note_path: Path, root: Path, transcript: str | None) -> tuple[str, list[str]]:
    """`precompact_state` from the live page and activity; `unknown` when the check fails."""
    try:
        return precompact_state(note_path, load_page(root), root, last_activity(root, transcript))
    except Exception:  # noqa: BLE001 - a broken check costs neither the summary nor the card
        return "unknown", []


def compacted_note_line(payload: dict, root: Path, seat: str, rel_note: str) -> str | None:
    """The note check after a pilot seat's compaction: one line when the note is stale or missing, else None. Writes the
    `precompact` row with `check: after`."""
    state, reasons = _checked_state(handover_base(root) / rel_note, root, payload.get("transcript_path"))
    append_row(PRECOMPACT_ROWS_KIND, {"session_id": str(payload.get("session_id") or ""), "seat": seat, "check": "after",
                                      "state": state, "reasons": reasons}, payload.get("cwd") or str(root))
    if state not in ("stale", "missing"):
        return None
    return f"seat-notes: your note was {state} at the compaction ({'; '.join(reasons)}): update it before any other step."


def precompact_text(payload: dict) -> str | None:
    """For a pilot seat: what the compaction summary must keep, plus a line when the note is stale; None for any other
    seat. Writes one `precompact` row. Never blocks."""
    cwd = payload.get("cwd") or "."
    session_id = str(payload.get("session_id") or "")
    from tools.sessions.guard import find_session_instance  # noqa: PLC0415 - fail-open

    seat = find_session_instance(st.state_root(cwd), session_id)
    if seat not in COMPACTION_PILOT_SEATS:
        return None
    from tools.sessions.stop_advisory import role_of  # noqa: PLC0415 - fail-open

    role = role_of(seat, load_roster())
    rel = handover_rel(role, seat)
    lines = [f"Keep in the summary: the handover note path ({rel}), open items, branch heads, PR, ticket and job ids."]
    state, reasons = "unknown", []
    try:
        root = Path((_git(Path(cwd), "rev-parse", "--show-toplevel") or cwd).strip())
        state, reasons = _checked_state(handover_base(root) / rel, root, payload.get("transcript_path"))
    except Exception:  # noqa: BLE001 - a broken lookup still steers the summary
        pass
    if state in ("stale", "missing"):
        lines.append(f"The note was {state} at compaction ({'; '.join(reasons)}): update it before any other step.")
    append_row(PRECOMPACT_ROWS_KIND, {"session_id": session_id, "seat": seat, "check": "before",
                                      "trigger": payload.get("trigger"), "state": state, "reasons": reasons}, cwd)
    return "\n".join(lines)[:PRECOMPACT_TEXT_CAP]


def _copy_rows(text: str | None) -> tuple[list[Rule], int]:
    """(rows, number of format errors) of one copy of the page; no rows when it could not be read."""
    rules, errors = parse_rules(text or "")
    return rules, len(errors)


def _rules_git(base: Path, *args: str) -> str | None:
    """`_git` for the compaction hook: a short timeout, and None instead of an exception."""
    try:
        return _git(base, *args, timeout=RULES_GIT_TIMEOUT_SECONDS)
    except (OSError, subprocess.SubprocessError):
        return None


def _file_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def _newer_row(checkout: Rule, fetched: Rule, old: Rule | None) -> Rule:
    """The copy that changed since `old`, the row at the copies' merge base; both wordings when that does not decide."""
    if checkout.text == fetched.text or checkout == old:
        return fetched
    if fetched == old:
        return checkout
    return replace(checkout, text=f"{checkout.text} [`origin/main` words this rule differently: {fetched.text}]")


def rules_in_force(root: Path) -> tuple[list[Rule], list[str]]:
    """(rules in force oldest first, one line per problem), joined by id from the main checkout's page and
    `origin/main` as last fetched.

    The lead edits the page in one checkout and the rows reach main later, so either copy can be the newer one. A rule
    counts when a copy has it `IN FORCE` and neither has it superseded. Where the two word a row differently, see
    `_newer_row`."""
    base = handover_base(root)
    page = RULES_REL.as_posix()
    checkout, checkout_errors = _copy_rows(_file_text(base / RULES_REL))
    fetched, fetched_errors = _copy_rows(_rules_git(base, "show", f"origin/main:{page}"))
    if not checkout and not fetched:
        return [], [f"The owner rules in force could not be read from the main checkout's {page} or from `origin/main`: "
                    "find and read the page before your next step."]
    notes = []
    for name, rows, errors, other in (("the main checkout", checkout, checkout_errors, "`origin/main`"),
                                      ("`origin/main`", fetched, fetched_errors, "the main checkout")):
        if not rows:
            notes.append(f"The rules page could not be read from {name}; the rules below are from {other} only.")
        elif errors:
            notes.append(f"The rules page in {name} has {errors} format error(s), so a rule may be missing below: read {page} there.")
    fork = (_rules_git(base, "merge-base", "HEAD", "origin/main") or "").strip()
    old = {rule.ref: rule for rule in _copy_rows(_rules_git(base, "show", f"{fork}:{page}"))[0]} if fork else {}
    joined = {rule.ref: rule for rule in checkout}
    for rule in fetched:
        mine = joined.get(rule.ref)
        joined[rule.ref] = _newer_row(mine, rule, old.get(rule.ref)) if mine else rule
    superseded = {rule.ref for rule in (*checkout, *fetched) if rule.superseded}
    in_force = [r for r in joined.values() if r.status == "IN FORCE" and r.ref not in superseded]
    return sorted(in_force, key=lambda r: r.date), notes


def _fit(rules: list[Rule], head: Callable[[int], str]) -> tuple[str, int] | None:
    """(text, number of oldest rules left out) with as many of the newest rules as `RULES_TEXT_CAP` allows; `head` gets
    the number left out. None when even the head alone is too long."""
    rows = [f"{rule.ref}: {rule.text}" for rule in rules]
    for skip in range(len(rows) + 1):
        text = "\n".join((head(skip), *rows[skip:]))
        if len(text) <= RULES_TEXT_CAP:
            return text, skip
    return None


def compact_rules_text(payload: dict, part: int = 1) -> str | None:
    """After a compaction, the owner rules in force (id and text); None at any other start.

    Each of the two parts is its own hook entry, because Claude Code limits each hook output on its own. Part 1 has the
    newest rules that fit, part 2 the next ones and the ids of those that still do not, so none is dropped silently.
    Part 2 is None when part 1 holds them all."""
    if payload.get("source") != "compact":
        return None
    rules, notes = rules_in_force(Path(payload.get("cwd") or "."))
    if not rules:
        return "\n".join(notes) if notes and part == 1 else None
    page = RULES_REL.as_posix()
    total = len(rules)

    def newest(skip: int) -> str:
        older = f" The {skip} older rules are in a separate hook output." if skip else ""
        return "\n".join((f"Owner rules in force ({total - skip} of {total}, from {page}), printed because this session "
                          f"was compacted.{older}", *notes))

    first = _fit(rules, newest)
    skipped = first[1] if first else total
    if part == 1:
        return first[0] if first else None
    if not skipped:
        return None

    def older(skip: int) -> str:
        if not skip:
            return f"Owner rules in force, the {skipped} older ones:"
        return (f"Owner rules in force, {skipped - skip} older ones. INCOMPLETE LIST: before your next step read the other {skip} "
                f"in the main checkout's {page} (or `git show origin/main:{page}`): "
                f"{', '.join(rule.ref for rule in rules[:skip])}")

    second = _fit(rules[:skipped], older)
    return second[0] if second else f"{skipped} older owner rules are too many to name: read {page} before your next step."


def _missing_comments(rules: list[Rule]) -> list[str]:
    errors = []
    for rule in rules:
        match = _ID.match(rule.ref)
        if not match:
            continue
        issue, comment = match.groups()
        out = subprocess.run(["gh", "api", f"repos/{{owner}}/{{repo}}/issues/comments/{comment}", "-q", ".issue_url"],
                             capture_output=True, text=True, timeout=30)
        found = out.stdout.strip()
        if out.returncode != 0 or not found.endswith(f"/issues/{issue}"):
            errors.append(f"{rule.ref}: not a comment of issue {issue} ({found or out.stderr.strip()[:120]})")
        else:
            print(f"fetched {rule.ref}")
    return errors


def main(argv: list[str] | None = None) -> int:
    """The CLI: `check` reports and exits 0; `rules` exits 1 on a bad page."""
    ap = argparse.ArgumentParser(description="Rules-in-force page format and stale seat notes.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    sub.add_parser("rules").add_argument("--fetch", action="store_true")
    a = ap.parse_args(argv)
    root = _REPO_ROOT
    if a.cmd == "rules":
        file = root / RULES_REL
        if not file.is_file():
            print(f"{RULES_REL.as_posix()}: missing")
            return 1
        rules, errors = parse_rules(file.read_text(encoding="utf-8"))
        if a.fetch:
            errors += _missing_comments(rules)
        print("\n".join(errors) if errors else f"OK: {len(rules)} rule(s)")
        return 1 if errors else 0
    try:
        page = load_page(root)
        for seat, path in seat_notes(root):
            flags = note_flags(path.read_text(encoding="utf-8", errors="replace"), page, root)
            print(f"{seat}: {'; '.join(flags) if flags else 'ok'}")
    except Exception as exc:  # noqa: BLE001 - report only
        print(f"seat-notes: could not check ({type(exc).__name__}: {exc})", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())

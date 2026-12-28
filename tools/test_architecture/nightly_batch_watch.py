"""Watch lines of merged pull requests, judged against the event counts of a daily batch. Standard library only; nothing here changes the verdict.

A line in a PR body reads ``Watch: <what a full world should show>. Wrong if: <what would be wrong> [count=<event>; wrong=<event>]``. The bracket
part is optional, and so is each of its two names. A plain name is an event type; ``record:<kind>`` is a cause-record row kind. PR text is untrusted:
it is only ever matched and shown, shortened, inside a code span.

The event after ``wrong=`` counts as wrong only if the last good batch, which ran without the change, did not have it: an event that ordinary runs
write too cannot say that something broke. Such a line, and one with no last good batch to hold it against, is listed for reading by hand.

State carried in ``summary.json`` under ``watch``: ``open`` (lines no world has shown yet, with their age in batches), ``done`` (lines settled
whose PR may still be listed) and ``unread`` (PRs whose body could not be read, to try again, with their age).
"""
from __future__ import annotations

import ast
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Set, Tuple

SCOPE = ("src/", "data/", "config/")
MAX_AGE = 7
MAX_SHOWN = 200
ROW_PREFIX = "record:"

_COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.DOTALL)
_FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
_LINE = re.compile(r"^\s*(?:(?:[-*+]|\d+[.)])\s+)?Watch:\s*(.*?)\s*$")
_BRACKET = re.compile(r"\[([^\[\]]*)\]\s*\.?$")
_NAME = re.compile(r"[A-Za-z0-9_.:-]+")
_PR = re.compile(r"\s*\(#(\d+)\)\s*$")


@dataclass(frozen=True)
class Watch:
    count: Optional[str] = None
    wrong: Optional[str] = None
    malformed: Optional[str] = None


def watch_lines(body: str) -> List[str]:
    """The text after ``Watch:`` of every counting line: HTML comments and fenced code removed first."""
    out: List[str] = []
    fence = ""
    for line in _COMMENT.sub("", body).splitlines():
        opening = _FENCE.match(line)
        if fence:
            if opening and opening.group(1).startswith(fence):
                fence = ""
        elif opening:
            fence = opening.group(1)
        else:
            found = _LINE.match(line)
            out += [found.group(1)] if found else []
    return out


def parse(text: str) -> Watch:
    if "Wrong if:" not in text:
        return Watch(malformed="no 'Wrong if:'")
    bracket = _BRACKET.search(text)
    if not bracket or "=" not in bracket.group(1):
        return Watch(malformed="the bracket part cannot be read") if re.search(r"\b(count|wrong)=", text) else Watch()
    names: Dict[str, str] = {}
    for part in filter(None, (p.strip() for p in bracket.group(1).split(";"))):
        key, _, value = (piece.strip() for piece in part.partition("="))
        if key not in ("count", "wrong") or key in names or not _NAME.fullmatch(value):
            return Watch(malformed="the bracket part cannot be read")
        names[key] = value
    return Watch(names.get("count"), names.get("wrong")) if names else Watch(malformed="the bracket part is empty")


def string_literals(root: Path) -> Set[str]:
    """Every string constant in ``src/``. There is no registry of event names, so this is what "the code knows the name" means."""
    found: Set[str] = set()
    for path in sorted((root / "src").rglob("*.py")):
        nodes = ast.walk(ast.parse(path.read_text(encoding="utf-8")))
        found.update(n.value for n in nodes if isinstance(n, ast.Constant) and isinstance(n.value, str))
    return found


def _count(cell: Mapping[str, Any], name: str) -> int:
    if name.startswith(ROW_PREFIX):
        return int(cell["rows"].get(name[len(ROW_PREFIX):], 0))
    return int(cell["events"].get(name, 0))


def _is_read(cell: Mapping[str, Any]) -> bool:
    return "error" not in cell and "events" in cell and "rows" in cell


def unknown_names(watch: Watch, cells: Sequence[Mapping[str, Any]], literals: Set[str]) -> List[str]:
    def known(name: str) -> bool:
        bare = name[len(ROW_PREFIX):] if name.startswith(ROW_PREFIX) else name
        return bare in literals or any(_is_read(c) and _count(c, name) for c in cells)

    return [name for name in (watch.count, watch.wrong) if name and not known(name)]


def _world_result(watch: Watch, cells: Sequence[Mapping[str, Any]]) -> str:
    read = [c for c in cells if _is_read(c)]
    unread = len(read) < len(cells)
    wrong = sum(_count(c, watch.wrong) for c in read) if watch.wrong else 0
    seen = sum(_count(c, watch.count) for c in read) if watch.count else 0
    if wrong:
        return f"seen and wrong (`{watch.wrong}` x{wrong})"
    if unread and (watch.wrong or not seen):
        return "not read"
    if seen:
        return "seen and fine" if watch.wrong else "seen, read by hand"
    return f"never happened (`{watch.count}`)" if watch.count else f"wrong not seen (`{watch.wrong}`)"


def judge(watch: Watch, cells: Sequence[Mapping[str, Any]]) -> Tuple[Dict[str, List[str]], bool]:
    """(result -> worlds, whether the batch settles the line)."""
    results: Dict[str, List[str]] = {}
    for world in sorted({c["world"] for c in cells}):
        results.setdefault(_world_result(watch, [c for c in cells if c["world"] == world]), []).append(world)
    read = [c for c in cells if _is_read(c)]
    if watch.wrong and any(_count(c, watch.wrong) for c in read):
        return results, True
    seen = bool(watch.count) and any(_count(c, watch.count) for c in read)
    if watch.wrong:
        return results, len(read) == len(cells) and bool(cells) and (seen or not watch.count)
    return results, seen


@dataclass(frozen=True)
class Basis:
    """What a line is judged against: the names the code holds, and the last good batch's cells (``None`` without that batch)."""

    literals: Set[str]
    last_good: Optional[Sequence[Mapping[str, Any]]] = None


def unjudged(watch: Watch, cells: Sequence[Mapping[str, Any]], basis: Basis) -> Optional[Tuple[str, List[str]]]:
    """(why the ``wrong`` event cannot turn this line red, the worlds that have it), when this batch has the event and the last good one does not
    show that it is new. ``None`` when there is nothing to hold back."""
    if not watch.wrong:
        return None
    worlds = sorted({c["world"] for c in cells if _is_read(c) and _count(c, watch.wrong)})
    if not worlds:
        return None
    if basis.last_good is None:
        return "there is no last good batch", worlds
    if any(_is_read(c) and _count(c, watch.wrong) for c in basis.last_good):
        return f"`{watch.wrong}` was in the last good batch too", worlds
    if not basis.last_good or not all(_is_read(c) for c in basis.last_good):
        return "the last good batch's counts cannot be read", worlds
    return None


def safe(text: str) -> str:
    """Untrusted text as one shortened code span: nothing in it can mention, link or format."""
    flat = " ".join(text.replace("`", "").split())
    return f"`{flat[:MAX_SHOWN]}{'...' if len(flat) > MAX_SHOWN else ''}`" if flat else "`(empty)`"


def pr_of(subject: str) -> Tuple[Optional[int], str]:
    found = _PR.search(subject)
    return (int(found.group(1)), _PR.sub("", subject)) if found else (None, subject)


def _judged_line(pr: int, text: str, age: int, cells: Sequence[Mapping[str, Any]], basis: Basis) -> Tuple[List[str], bool]:
    """(report lines, whether the line is finished: settled, unjudgeable or too old)."""
    watch = parse(text)
    head = f"- #{pr} {safe(text)}"
    if watch.malformed:
        return [head, f"  - malformed: {watch.malformed}"], True
    if not watch.count and not watch.wrong:
        return [head, "  - read by hand"], True
    unknown = unknown_names(watch, cells, basis.literals)
    if unknown:
        return [head, f"  - unknown event: {', '.join(f'`{n}`' for n in unknown)}"], True
    held = unjudged(watch, cells, basis)
    if held:
        return [head, f"  - cannot be judged by this event ({held[0]}), read by hand: {', '.join(held[1])}"], True
    results, settled = judge(watch, cells)
    lines = [head] + [f"  - {result}: {', '.join(worlds)}" for result, worlds in results.items()]
    if settled:
        return lines, True
    if age >= MAX_AGE:
        return lines + [f"  - never seen in {MAX_AGE} batches: dropped"], True
    return lines + [f"  - carried (age {age})"], False


def evaluate(merges: Sequence[Mapping[str, Any]], read_body: Callable[[int], str], previous: Mapping[str, Any],
             cells: Sequence[Mapping[str, Any]], basis: Basis) -> Tuple[List[str], Dict[str, Any]]:
    """The report section and the next state. ``merges`` are ``{sha, subject}``; ``read_body`` raising means that PR's body was not read."""
    titles = {}
    listed: List[str] = []
    for merge in merges:
        pr, title = pr_of(merge["subject"])
        if pr is None:
            listed.append(f"- `{merge['sha'][:9]}` {safe(title)}: no PR number")
        else:
            titles[pr] = (merge["sha"][:9], title)

    open_ages = {(row["pr"], row["text"]): row["age"] + 1 for row in previous.get("open", [])}
    done = {(row["pr"], row["text"]) for row in previous.get("done", [])}
    lines_of: Dict[Tuple[int, str], int] = dict(open_ages)
    unread: List[Dict[str, int]] = []
    tried = {row["pr"]: row["age"] + 1 for row in previous.get("unread", [])}
    for pr in sorted(set(titles) | set(tried)):
        sha, title = titles.get(pr, ("", ""))
        label = f"- `{sha}` #{pr} {safe(title)}" if sha else f"- #{pr}"
        try:
            found = watch_lines(read_body(pr))
        except Exception as exc:  # noqa: BLE001 - one unreadable body must not cost the report
            age = tried.get(pr, 0)
            if age < MAX_AGE:
                unread.append({"pr": pr, "age": age})
            gone = f"; dropped after {MAX_AGE} batches" if age >= MAX_AGE else ""
            listed.append(f"{label}: PR body not read ({safe(str(exc))}){gone}")
            continue
        for text in found:
            lines_of.setdefault((pr, text), 0)
        listed += [f"{label}: {f'{len(found)} watch line(s)' if found else 'no watch line'}"] if sha else []

    judged: List[str] = []
    state: Dict[str, Any] = {"open": [], "done": [], "unread": unread}
    for (pr, text), age in sorted(lines_of.items()):
        if (pr, text) not in done:
            lines, finished = _judged_line(pr, text, age, cells, basis)
            judged += lines
            if not finished:
                state["open"].append({"pr": pr, "text": text, "age": age})
                continue
            done.add((pr, text))
    state["done"] = [{"pr": pr, "text": text} for pr, text in sorted(done) if pr in titles]
    section = [f"### Merged since the reference batch ({len(merges)})"] + (listed or ["- none"])
    section += (["### Watch lines (listed; they never change the verdict)"] + judged) if judged else []
    return section, state


def lost_event_lines(cells: Sequence[Mapping[str, Any]]) -> List[str]:
    lost = [f"- {c['world']} seed {c['seed']}: {c['events_lost']['shed']} shed, {c['events_lost']['queue']} not queued"
            for c in cells if any(c.get("events_lost", {}).values())]
    return (["### Events missing from the event file (the counts above are complete)"] + lost) if lost else []

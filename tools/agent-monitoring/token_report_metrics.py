"""The epic's cut metrics for one window, and before against after: tokens per changed line and per PR, PRs
merged per day, start context, headless runs, and whether the cost-weighted figures moved.

Pure functions over what `token_report` has already read; the only outside call is `git log`, for changed lines
and for the files of the merged PRs.
TCK-20261219-SEAT-COMMS-TOKEN-REPORT-CUT-METRICS, steps 3-5. Cost is the modelled cost of `token_report`
(one data table); there is no billing source.
"""
from __future__ import annotations

import datetime as dt
import re
import statistics
import subprocess
from collections import defaultdict
from pathlib import Path
from typing import Any, Callable, Dict, List, NamedTuple, Optional, Sequence, Tuple

SRC_DATA = ("src/", "data/")
_SQUASH_NUMBER_RE = re.compile(r"\(#(\d+)\)$")
START_KINDS = ("implementer", "coordination", "RPG seats", "all roster seats")
JUDGED = (("cost per src PR", "rpg_cost_per_src_pr"), ("cost per changed src+data line", "rpg_cost_per_src_line"))


class Lookups(NamedTuple):
    """What the caller knows about a message: its roster role (None outside the roster) and modelled cost."""

    role_of: Callable[[Any], Optional[str]]
    cost: Callable[[Any], float]


def _iso(stamp: float) -> str:
    return dt.datetime.fromtimestamp(stamp, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _numstat_total(text: str) -> int:
    """Added plus deleted lines; a binary file's "-" counts 0."""
    total = 0
    for line in text.splitlines():
        parts = line.split("\t")
        if len(parts) == 3:
            total += sum(int(n) for n in parts[:2] if n.isdigit())
    return total


def changed_lines(since: float, until: float, repo: Path,
                  run: Callable[..., Any] = subprocess.run) -> Tuple[Optional[int], Optional[int]]:
    """(src+data, all) lines changed on origin/main between two times, by committer date; None where git fails."""
    base = ["git", "-C", str(repo), "log", "origin/main", f"--since={_iso(since)}", f"--until={_iso(until)}",
            "--format=", "--numstat"]
    totals: List[Optional[int]] = []
    for paths in (["--", "src", "data"], []):
        try:
            done = run(base + paths, capture_output=True, text=True, timeout=300)
        except (OSError, subprocess.SubprocessError):
            done = None
        totals.append(_numstat_total(done.stdout) if done and done.returncode == 0 else None)
    return totals[0], totals[1]


def merged_pr_files(since: float, repo: Path,
                    run: Callable[..., Any] = subprocess.run) -> Optional[Dict[int, List[str]]]:
    """{PR number: files added or changed} from the squash commits `... (#N)` on origin/main; None where git fails.
    One local read for every PR: asking `gh` for the files of hundreds of PRs is one call each."""
    command = ["git", "-C", str(repo), "log", "origin/main", f"--since={_iso(since)}", "--diff-filter=AMR",
               "--name-only", "--format=%x01%s"]
    try:
        done = run(command, capture_output=True, text=True, timeout=300)
    except (OSError, subprocess.SubprocessError):
        return None
    if done.returncode != 0:
        return None
    found: Dict[int, List[str]] = {}
    for commit in done.stdout.split("\x01")[1:]:
        subject, _, names = commit.partition("\n")
        number = _SQUASH_NUMBER_RE.search(subject)
        if number:
            found[int(number.group(1))] = [name for name in names.splitlines() if name]
    return found


def _ratio(top: float, bottom: Optional[float]) -> Optional[float]:
    return top / bottom if bottom else None


def _tokens(messages: Sequence[Any], cost: Callable[[Any], float]) -> Tuple[int, float]:
    return sum(sum(m.usage) for m in messages), sum(cost(m) for m in messages)


def start_contexts(messages: Sequence[Any], inside: Callable[[float], bool],
                   role_of: Callable[[Any], Optional[str]], kinds_of: Callable[[str], List[str]]) -> Dict[str, Any]:
    """Per seat kind, the median context of a session's first main-session message, over sessions that began in
    the window: the base prompt plus whatever was read into it before the first answer."""
    first: Dict[Tuple[str, str], Any] = {}
    for message in messages:
        if message.turn.is_sub or not any(message.usage):
            continue
        key = message.turn.seat_key
        if key not in first or message.timestamp < first[key].timestamp:
            first[key] = message
    found: Dict[str, List[int]] = {kind: [] for kind in START_KINDS}
    for message in first.values():
        role = role_of(message)
        if role is None or not inside(message.timestamp):
            continue
        cache_read, cache_write, fresh, _ = message.usage
        for kind in [*kinds_of(role), "all roster seats"]:
            found[kind].append(cache_read + cache_write + fresh)
    return {kind: {"sessions": len(v), "median": statistics.median(v) if v else None} for kind, v in found.items()}


def window_metrics(window: Sequence[Any], days: float, prs: Sequence[Any],
                   lines: Tuple[Optional[int], Optional[int]], look: Lookups) -> Dict[str, Any]:
    """One window's numbers, from its messages and the PRs merged in it; "rpg" sums the `rpg-` roster seats,
    main and subagent messages alike."""
    rpg_tokens, rpg_cost = _tokens([m for m in window if (look.role_of(m) or "").startswith("rpg-")], look.cost)
    all_tokens, all_cost = _tokens(window, look.cost)
    src_prs = sum(1 for pr in prs if pr.touches_src)
    src_lines, every_line = lines
    out: Dict[str, Any] = {
        "days": days, "src_lines": src_lines, "all_lines": every_line, "prs": len(prs), "src_prs": src_prs,
        "prs_per_day": _ratio(len(prs), days), "src_prs_per_day": _ratio(src_prs, days),
    }
    for name, tokens, modelled in (("rpg", rpg_tokens, rpg_cost), ("all", all_tokens, all_cost)):
        out.update({
            f"{name}_tokens": tokens, f"{name}_cost": modelled,
            f"{name}_tokens_per_src_pr": _ratio(tokens, src_prs), f"{name}_cost_per_src_pr": _ratio(modelled, src_prs),
            f"{name}_tokens_per_src_line": _ratio(tokens, src_lines),
            f"{name}_cost_per_src_line": _ratio(modelled, src_lines),
            f"{name}_tokens_per_line": _ratio(tokens, every_line), f"{name}_cost_per_line": _ratio(modelled, every_line),
        })
    return out


_ROWS = (
    ("RPG seats tokens", "rpg_tokens"), ("RPG seats cost (modelled)", "rpg_cost"),
    ("all tokens", "all_tokens"), ("all cost (modelled)", "all_cost"),
    ("changed lines, src+data", "src_lines"), ("changed lines, all", "all_lines"),
    ("PRs merged, all", "prs"), ("PRs merged that touch src/", "src_prs"),
    ("PRs merged per day, all", "prs_per_day"), ("PRs merged per day, touching src/", "src_prs_per_day"),
    ("RPG tokens per src PR", "rpg_tokens_per_src_pr"), ("RPG cost (modelled) per src PR", "rpg_cost_per_src_pr"),
    ("RPG tokens per changed src+data line", "rpg_tokens_per_src_line"),
    ("RPG cost (modelled) per changed src+data line", "rpg_cost_per_src_line"),
    ("RPG tokens per changed line", "rpg_tokens_per_line"),
    ("RPG cost (modelled) per changed line", "rpg_cost_per_line"),
    ("all tokens per src PR", "all_tokens_per_src_pr"), ("all cost (modelled) per src PR", "all_cost_per_src_pr"),
    ("all tokens per changed src+data line", "all_tokens_per_src_line"),
    ("all cost (modelled) per changed src+data line", "all_cost_per_src_line"),
    ("all tokens per changed line", "all_tokens_per_line"), ("all cost (modelled) per changed line", "all_cost_per_line"),
)


def _show(value: Optional[float]) -> str:
    if value is None:
        return "-"
    return f"{value:,.1f}" if isinstance(value, float) and value < 100 else f"{value:,.0f}"


def money(value: Optional[float]) -> str:
    """A USD amount: four decimals under 100, so a cost per line does not read as nothing."""
    if value is None:
        return "-"
    return f"{value:,.4f}" if abs(value) < 100 else f"{value:,.2f}"


def _change(before: Optional[float], after: Optional[float]) -> Optional[float]:
    return None if before is None or after is None or not before else after / before - 1


def verdict(before: Dict[str, Any], after: Dict[str, Any], band: float) -> str:
    """One plain sentence on the two judged cost-weighted figures."""
    moved = [(label, _change(before["metrics"][key], after["metrics"][key])) for label, key in JUDGED]
    judged = [(label, change) for label, change in moved if change is not None]
    if len(judged) < len(moved):
        return ("Cost-weighted change cannot be judged: a window has no src PR, no changed src+data line "
                "or no RPG seat cost.")
    text = " and ".join(f"{label} {change:+.0%}" for label, change in judged)
    if all(abs(change) <= band for _, change in judged):
        return f"No cost-weighted change: {text} (RPG seats), inside the ±{band:.0%} noise band."
    return f"Cost-weighted change outside the ±{band:.0%} noise band (RPG seats): {text}."


def _cut_rows(windows: Sequence[Dict[str, Any]]) -> List[Tuple[str, List[str], str]]:
    """(metric, one cell per window, change)."""
    rows = []
    for label, key in _ROWS:
        values = [w["metrics"][key] for w in windows]
        change = _change(values[0], values[-1]) if len(values) > 1 else None
        show = money if "_cost" in key else _show
        rows.append((label, [show(v) for v in values], "-" if change is None else f"{change:+.0%}"))
    for kind in windows[0]["split"]["peer"]:
        for label, key in (("peer turn share", "turn_share"), ("peer cost-weighted share (modelled)", "cost_share"),
                           ("planner_dispatch turn share", "dispatch_share")):
            values = [w["split"]["peer"][kind][key] for w in windows]
            moved = len(values) > 1 and None not in values
            rows.append((f"{label}, {kind}", ["-" if v is None else f"{v:.0%}" for v in values],
                         f"{(values[-1] - values[0]) * 100:+.0f} points" if moved else "-"))
    for kind in START_KINDS:
        values = [w["start"][kind]["median"] for w in windows]
        change = _change(values[0], values[-1]) if len(values) > 1 else None
        cells = [f"{_show(v)} ({w['start'][kind]['sessions']} sessions)" for v, w in zip(values, windows)]
        rows.append((f"start context tokens, median, {kind}", cells, "-" if change is None else f"{change:+.0%}"))
    return rows


def cut_sections(data: Dict[str, Any], table: Callable[..., List[str]]) -> List[str]:
    """The cut metrics as markdown: one column, or before, after and change."""
    labels = ("window",) if data["cut"] is None else ("before", "after")
    windows = [data["windows"][label] for label in labels]
    header = ["metric", *labels] + (["change"] if len(labels) > 1 else [])
    rows = [[name, *cells] + ([change] if len(labels) > 1 else []) for name, cells, change in _cut_rows(windows)]
    lines = table("Cut metrics", header, rows)
    lines += ["", "Changed lines are added plus deleted on origin/main by committer date; PRs count by merge time. "
              "Start context is the first main-session message's input, cache read and cache write, so it "
              "includes the base prompt and the start pack."]
    if len(labels) > 1:
        lines += ["", verdict(windows[0], windows[1], data["noise_band"])]
    return lines


def pr_line_sections(messages: Sequence[Any], prs: Sequence[Any],
                     shares: Callable[[Any], Dict[int, float]], cost: Callable[[Any], float],
                     table: Callable[..., List[str]]) -> List[str]:
    """Per PR: tokens and modelled cost per changed src+data line and per changed line."""
    tokens: Dict[int, float] = defaultdict(float)
    modelled: Dict[int, float] = defaultdict(float)
    for message in messages:
        for number, share in shares(message).items():
            tokens[number] += sum(message.usage) * share
            modelled[number] += cost(message) * share
    rows = []
    for pr in sorted(prs, key=lambda p: p.number):
        total, price = tokens[pr.number], modelled[pr.number]
        rows.append([f"#{pr.number}", _show(pr.src_lines), _show(pr.lines), _show(_ratio(total, pr.src_lines)),
                     money(_ratio(price, pr.src_lines)), _show(_ratio(total, pr.lines)), money(_ratio(price, pr.lines))])
    return table("Per merged PR: per changed line (heuristic)",
                 ["PR", "src+data lines", "lines", "tokens per src+data line", "cost (modelled) per src+data line",
                  "tokens per line", "cost (modelled) per line"], rows)


def run_sections(messages: Sequence[Any], runs: Dict[Tuple[str, str], Any], inside: Callable[[float], bool],
                 cost: Callable[[Any], float], table: Callable[..., List[str]]) -> List[str]:
    """One row per headless run with a message in the window: role, slot, ticket, phase and what it used."""
    grouped: Dict[Tuple[str, str], List[Any]] = defaultdict(list)
    for message in messages:
        if message.turn.seat_key in runs and inside(message.timestamp):
            grouped[message.turn.seat_key].append(message)
    rows = []
    for key in sorted(grouped, key=lambda k: runs[k].run_id):
        run, found = runs[key], grouped[key]
        total, price = _tokens(found, cost)
        rows.append([run.run_id, run.ticket_id, run.phase, run.role, run.seat, f"{len(found):,}",
                     _show(total), money(price)])
    if not rows:
        return ["", "## Headless runs", "", "No headless run record matches a transcript in the window."]
    return table("Headless runs",
                 ["run", "ticket", "phase", "role", "slot", "messages", "tokens", "cost (modelled)"], rows)

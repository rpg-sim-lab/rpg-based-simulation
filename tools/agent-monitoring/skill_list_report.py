#!/usr/bin/env python3
"""Which listed skills do the seats use, and which could be disabled (TCK-20261216-SKILL-LIST-USAGE-AND-DISABLE-PROPOSAL).

Read-only. The skill list is read from the newest initial `skill_listing` attachment in a transcript; uses are counted
from this host's transcripts in three channels: a `Skill` tool call, a `/name` slash command, and `loaded`: a `Workflow`
tool call by name, or an injected "Base directory for this skill:" row that no `Skill` call or slash command caused.
An agent that only reads a SKILL.md file is not counted. Only skill names, dates, seat titles
and counts are kept; no transcript prose. It changes no setting, plugin or skill file.

  python3 tools/agent-monitoring/skill_list_report.py [--days 30] [--root DIR] [--listing-from FILE] [--json]
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import re
import sys
from collections.abc import Iterable, Iterator
from pathlib import Path

_HERE = Path(__file__).resolve().parent
for _path in (_HERE, _HERE.parent, _HERE.parent.parent):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from real_token_usage import DEFAULT_TRANSCRIPT_ROOT, iter_transcript_files  # noqa: E402

REPO = _HERE.parent.parent
CHANNELS = ("skill_tool", "slash", "loaded")
CHARS_PER_TOKEN = 3
EXTRA_PROJECT_GLOB = "*rpg-wt*"
_BASE_DIR = "Base directory for this skill:"
_COMMAND = re.compile(r"<command-name>/?([^<]+)</command-name>")


def parse_listing(content: str, names: list[str]) -> tuple[dict[str, int], dict[str, str]]:
    """`({name: chars its entry adds}, {alias: name})`. An entry runs from its `- name` line to the next entry."""
    starts: list[tuple[int, str]] = []
    aliases: dict[str, str] = {}
    for name in names:
        match = re.search(rf"^- {re.escape(name)}(?: \(([\w:-]+)\))?(?=:\s|:$|$)", content, re.M)
        if match is None:
            continue
        starts.append((match.start(), name))
        if match.group(1):
            aliases[match.group(1)] = name
    starts.sort()
    ends = [pos for pos, _ in starts[1:]] + [len(content) + 1]
    return {name: end - pos for (pos, name), end in zip(starts, ends)}, aliases


def _rows(path: Path, needles: tuple[str, ...]) -> Iterator[dict]:
    """The file's JSON rows that hold any needle; a substring test first, so most lines are never parsed."""
    try:
        handle = open(path, encoding="utf-8", errors="replace")
    except OSError:
        return
    with handle:
        for line in handle:
            if not any(needle in line for needle in needles):
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict):
                yield row


def latest_listing(paths: Iterable[Path]) -> tuple[str, list[str], str] | None:
    """`(content, names, timestamp)` of the newest initial `skill_listing` in a main (not sub-agent) transcript."""
    best: tuple[str, list[str], str] | None = None
    for path in paths:
        if "subagents" in path.parts:
            continue
        for row in _rows(path, ('"skill_listing"',)):
            att = row.get("attachment") or {}
            stamp = row.get("timestamp") or ""
            if att.get("type") == "skill_listing" and att.get("isInitial") and (best is None or stamp > best[2]):
                best = (att.get("content") or "", list(att.get("names") or []), stamp)
    return best


def _text_of(message: dict) -> str:
    content = message.get("content")
    if isinstance(content, str):
        return content
    blocks = content if isinstance(content, list) else []
    return "".join(b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text")


def _tool_events(content: object) -> Iterator[tuple[str, str]]:
    """The `Skill` and `Workflow` calls in an assistant row's content blocks."""
    for block in content if isinstance(content, list) else []:
        if not isinstance(block, dict) or block.get("type") != "tool_use":
            continue
        data = block.get("input") or {}
        if block.get("name") == "Skill" and data.get("skill"):
            yield "skill_tool", str(data["skill"]).lstrip("/")
        elif block.get("name") == "Workflow":
            name = data.get("name") or Path(str(data.get("scriptPath") or "")).stem
            if name:
                yield "loaded", str(name)


def _user_events(row: dict, message: dict, last_slash: str | None) -> Iterator[tuple[str, str]]:
    """A slash command, or a skill load nothing else in the transcript accounts for."""
    text = _text_of(message).lstrip()
    if text.startswith(("<command-name>", "<command-message>")):
        match = _COMMAND.search(text)
        if match:
            yield "slash", match.group(1).strip()
    elif text.startswith(_BASE_DIR) and not row.get("sourceToolUseID"):
        name = Path(text[len(_BASE_DIR):].split("\n", 1)[0].strip()).name
        if name and name != (last_slash or "").split(":")[-1]:
            yield "loaded", name


def _events(row: dict, last_slash: str | None) -> Iterator[tuple[str, str]]:
    """`(channel, skill name)` for one transcript row."""
    message = row.get("message")
    if not isinstance(message, dict):
        return
    if row.get("type") == "assistant":
        yield from _tool_events(message.get("content"))
    elif row.get("type") == "user":
        yield from _user_events(row, message, last_slash)


def collect_uses(paths: Iterable[Path], root: Path, since: str | None) -> dict[str, dict]:
    """`{skill: {"counts": {channel: n}, "last": "YYYY-MM-DD", "seats": set}}` from `since` on. A row copied into a
    resumed session is counted once, by its uuid."""
    found: list[tuple[str, str, str, str]] = []
    seats: dict[str, str] = {}
    seen: set[str] = set()
    needles = ('"Skill"', '"Workflow"', "<command-name>", _BASE_DIR, '"custom-title"', '"agent-name"')
    for path in paths:
        parts = path.relative_to(root).parts
        session = f"{parts[0]}/{parts[1].removesuffix('.jsonl')}" if len(parts) > 1 else path.stem
        last_slash: str | None = None
        for row in _rows(path, needles):
            if row.get("type") in ("custom-title", "agent-name"):
                title = row.get("customTitle") or row.get("agentName")
                if title and "subagents" not in parts:
                    seats[session] = title
                continue
            day = (row.get("timestamp") or "")[:10]
            events = list(_events(row, last_slash))
            if not events:
                continue
            uuid = row.get("uuid")
            for channel, name in events:
                if channel == "slash":
                    last_slash = name
                if (since and day < since) or (uuid and f"{uuid}:{channel}:{name}" in seen):
                    continue
                seen.add(f"{uuid}:{channel}:{name}")
                found.append((name, channel, day, session))
    uses: dict[str, dict] = {}
    for name, channel, day, session in found:
        entry = uses.setdefault(name, {"counts": dict.fromkeys(CHANNELS, 0), "last": "", "seats": set()})
        entry["counts"][channel] += 1
        entry["last"] = max(entry["last"], day)
        entry["seats"].add(seats.get(session) or session.split("/")[0])
    return uses


def canonical(name: str, listed: Iterable[str], aliases: dict[str, str]) -> str:
    """The listed name a used name refers to: itself, its alias, or the one `plugin:name` entry it is the tail of."""
    names = list(listed)
    if name in names:
        return name
    if name in aliases:
        return aliases[name]
    tails = [n for n in names if n.split(":")[-1] == name]
    return tails[0] if len(tails) == 1 else name


def merge_uses(uses: dict[str, dict], listed: Iterable[str], aliases: dict[str, str]) -> dict[str, dict]:
    """`uses` keyed by listed names."""
    out: dict[str, dict] = {}
    for name, entry in uses.items():
        key = canonical(name, listed, aliases)
        into = out.setdefault(key, {"counts": dict.fromkeys(CHANNELS, 0), "last": "", "seats": set()})
        for channel in CHANNELS:
            into["counts"][channel] += entry["counts"][channel]
        into["last"] = max(into["last"], entry["last"])
        into["seats"] |= entry["seats"]
    return out


def source_of(name: str, repo: Path = REPO, home: Path | None = None) -> str:
    """`project skill`, `project workflow`, `user`, `synced (claude.ai)`, `plugin <x>` or `built-in`."""
    home = home or Path.home()
    if name.startswith("anthropic-skills:"):
        return "synced (claude.ai)"
    if ":" in name:
        return f"plugin {name.split(':', 1)[0]}"
    if (repo / ".claude" / "skills" / name / "SKILL.md").is_file():
        return "project skill"
    if (repo / ".claude" / "workflows" / f"{name}.js").is_file():
        return "project workflow"
    if (home / ".claude" / "skills" / name / "SKILL.md").is_file():
        return "user"
    return "built-in"


def disable_instruction(name: str, source: str) -> str:
    """The setting that removes the entry, from code.claude.com/docs (settings-reference, skills; read 2026-12-22).
    Every one is an owner decision; this tool never writes it. Undocumented cases say so."""
    override = f'`skillOverrides`: `{{"{name}": "off"}}`'
    if source.startswith("plugin "):
        plugin = source.removeprefix("plugin ")
        return f'`enabledPlugins`: `"{plugin}@<marketplace>": false` (the whole plugin; `skillOverrides` does not apply)'
    if source == "synced (claude.ai)":
        return ('`syncClaudeAiSkills: false` in `~/.claude/settings.json` (all synced skills; a per-skill override for '
                'this prefix is not documented)')
    if source == "built-in":
        return f"{override} in settings.json (not documented for this name; `disableBundledSkills: true` drops all bundled)"
    if source == "user":
        return f"{override} in `~/.claude/settings.json`"
    note = " (not documented for workflows)" if source == "project workflow" else ""
    return f"{override} in `.claude/settings.json`{note}"


def build_rows(sizes: dict[str, int], uses: dict[str, dict], tag_routed: set[str], repo: Path = REPO,
               home: Path | None = None) -> list[dict]:
    """One row per listed skill, largest entry first."""
    empty = {"counts": dict.fromkeys(CHANNELS, 0), "last": "", "seats": set()}
    rows = []
    for name, chars in sizes.items():
        entry = uses.get(name, empty)
        total = sum(entry["counts"].values())
        source = source_of(name, repo, home)
        routed = total == 0 and source == "project skill" and name in tag_routed
        rows.append({"skill": name, "source": source, "chars": chars, "uses": total, **entry["counts"],
                     "last": entry["last"], "seats": sorted(entry["seats"]), "tag_routed": routed,
                     "propose": total == 0 and not routed})
    return sorted(rows, key=lambda r: (-r["chars"], r["skill"]))


def render(rows: list[dict], *, listing_chars: int, listing_stamp: str, since: str, unlisted: list[str]) -> str:
    """Markdown: the table, then the disable proposal grouped by source."""
    total = sum(r["chars"] for r in rows)
    out = [f"Skill list of {listing_stamp[:10]}: {len(rows)} entries, {total} chars parsed, {listing_chars} chars in "
           f"the listing. Uses since {since}.", "",
           "| skill | source | chars | uses (tool/slash/loaded) | last use | seats |", "|---|---|---|---|---|---|"]
    for r in rows:
        counts = "/".join(str(r[c]) for c in CHANNELS)
        out.append(f"| {r['skill']} | {r['source']} | {r['chars']} | {r['uses']} ({counts}) | {r['last'] or '-'} | "
                   f"{', '.join(r['seats']) or '-'} |")
    routed = [r["skill"] for r in rows if r["tag_routed"]]
    proposed = [r for r in rows if r["propose"]]
    saving = sum(r["chars"] for r in proposed)
    out += ["", f"## Disable proposal: {len(proposed)} skills, {saving} chars (about {saving // CHARS_PER_TOKEN} tokens)"]
    out += ["", '`"user-invocable-only"` in place of `"off"` also removes the entry and keeps `/name` for the owner.']
    for source in sorted({r["source"] for r in proposed}):
        group = [r for r in proposed if r["source"] == source]
        out += ["", f"### {source}: {len(group)} skills, {sum(r['chars'] for r in group)} chars"]
        out += [f"- {r['skill']} ({r['chars']}): {disable_instruction(r['skill'], source)}" for r in group]
    out += ["", f"Not proposed, no use but routed by ticket tags: {', '.join(routed) or 'none'}."]
    out.append(f"Used but not in this list: {', '.join(unlisted) or 'none'}.")
    return "\n".join(out) + "\n"


def transcript_paths(root: Path, since: str | None) -> list[Path]:
    """This repo's transcripts, plus those of the rpg trees outside it."""
    extra = glob.glob(str(root / EXTRA_PROJECT_GLOB / "**" / "*.jsonl"), recursive=True)
    return sorted(set(iter_transcript_files(root, since)) | {Path(p) for p in extra})


def _tag_routed_skills() -> set[str]:
    from tag_registry import get_skill_mapping  # noqa: PLC0415 - reads the registry file

    return {(e.get("skill") or "").lstrip("/") for e in get_skill_mapping(REPO).values()} - {""}


def main(argv: list[str] | None = None) -> int:
    """Print the report. Exit 0 when unavailable too: a machine without transcripts is not a failure."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--root", type=Path, default=DEFAULT_TRANSCRIPT_ROOT)
    parser.add_argument("--listing-from", type=Path, help="take the skill list from this transcript")
    parser.add_argument("--json", action="store_true", help="print the rows as JSON")
    args = parser.parse_args(argv)
    since = (dt.date.today() - dt.timedelta(days=args.days)).isoformat()
    paths = transcript_paths(args.root, since)
    listing = latest_listing([args.listing_from] if args.listing_from else paths)
    if listing is None:
        print("unavailable: no skill_listing in the transcripts")
        return 0
    content, names, stamp = listing
    sizes, aliases = parse_listing(content, names)
    uses = merge_uses(collect_uses(paths, args.root, since), sizes, aliases)
    rows = build_rows(sizes, uses, _tag_routed_skills())
    if args.json:
        print(json.dumps(rows, indent=2))
        return 0
    # A slash-only name that is not listed is a built-in command such as /clear, not a skill.
    unlisted = sorted(f"{n} ({sum(uses[n]['counts'].values())})" for n in set(uses) - set(sizes)
                      if uses[n]["counts"]["skill_tool"] or uses[n]["counts"]["loaded"])
    print(render(rows, listing_chars=len(content), listing_stamp=stamp, since=since, unlisted=unlisted), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

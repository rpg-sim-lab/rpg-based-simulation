#!/usr/bin/env python3
"""Read-only list of every non-archive document: status, last change, dead-path count, restatements.

TCK-20261116-DOC-CLASSIFICATION-LIST. Every read is a git command against one resolved commit, so the working
tree is never read; nothing is written (the report goes to stdout).

Usage: python3 tools/search/doc_classification_list.py [--ref <commit>]
"""
from __future__ import annotations

import argparse
import posixpath
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, NamedTuple, Optional, Set

DOCS_PREFIX = "docs/"
ARCHIVE_PREFIX = "docs/archive/"
BRAINSTORM_PREFIX = "docs/brainstorm/"
PATH_PREFIXES = (
    "src/", "tools/", "tests/", ".claude/", ".github/", "registries/", "docs/", "frontend/", "scripts/",
)
GLOB_CHARS = frozenset("*?[]{}<>")
RESTATE_OVERLAP = 0.75
RESTATE_MIN_WORDS = 3
TITLE_STOPWORDS = frozenset(("a", "an", "the", "and", "or", "of", "for", "to", "in", "on", "with"))

FROZEN_STATUSES = frozenset({"historical"})  # a closed plan is frozen (R16): its paths are not counted dead
_BACKTICKED = re.compile(r"`([^`\n]+)`")
_FRONTMATTER = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
_H1 = re.compile(r"^# +(.+?) *$", re.MULTILINE)
_WORD = re.compile(r"[a-z0-9]+")


class Row(NamedTuple):
    """One document of the list."""
    path: str
    status: Optional[str]
    last_changed: str
    dead_paths: int
    restated_by: List[str]


def _git(root: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-c", "core.quotepath=false", *args], cwd=root, capture_output=True, check=True,
    )
    return proc.stdout.decode("utf-8", errors="replace")


def frontmatter_status(text: str) -> Optional[str]:
    """The `status:` value of the frontmatter block, or None."""
    block = _FRONTMATTER.match(text)
    if not block:
        return None
    found = re.search(r"^status:[ \t]*(\S+)", block.group(1), re.MULTILINE)
    return found.group(1).strip("\"'") if found else None


def title_words(text: str) -> frozenset:
    """Words of the frontmatter `title`, else of the first H1. Numbers and stopwords are dropped."""
    block = _FRONTMATTER.match(text)
    found = re.search(r"^title:[ \t]*(.+)$", block.group(1), re.MULTILINE) if block else None
    body = text[block.end():] if block else text
    heading = found or _H1.search(body)
    if not heading:
        return frozenset()
    return frozenset(
        w for w in _WORD.findall(heading.group(1).lower()) if not w.isdigit() and w not in TITLE_STOPWORDS
    )


def cited_paths(text: str) -> Set[str]:
    """Backticked repo paths, with any command arguments, `::test` or `:<line>` suffix cut off."""
    found: Set[str] = set()
    for raw in _BACKTICKED.findall(text):
        if not raw.startswith(PATH_PREFIXES):
            continue
        token = raw.split()[0].split("::")[0]
        token = re.sub(r":\d+(-\d+)?$", "", token).rstrip("/.,;")
        if token and not GLOB_CHARS.intersection(token):
            found.add(token)
    return found


def tracked_entries(paths: List[str]) -> Set[str]:
    """Tracked files and every directory above them."""
    entries = set(paths)
    for path in paths:
        parent = posixpath.dirname(path)
        while parent and parent not in entries:
            entries.add(parent)
            parent = posixpath.dirname(parent)
    return entries


def restatements(words_by_path: Dict[str, frozenset]) -> Dict[str, List[str]]:
    """Map each document to the others whose title words overlap with its own."""
    candidates = sorted((p, w) for p, w in words_by_path.items() if len(w) >= RESTATE_MIN_WORDS)
    found: Dict[str, List[str]] = {}
    for index, (path, words) in enumerate(candidates):
        for other, other_words in candidates[index + 1:]:
            if len(words & other_words) / len(words | other_words) >= RESTATE_OVERLAP:
                found.setdefault(path, []).append(other)
                found.setdefault(other, []).append(path)
    return found


def last_changed_dates(root: Path, pin: str) -> Dict[str, str]:
    """Newest commit date per path under docs/, in one `git log` pass (newest first, so first seen wins)."""
    dates: Dict[str, str] = {}
    current = ""
    for line in _git(root, "log", "--format=%x01%cs", "--name-only", pin, "--", DOCS_PREFIX).splitlines():
        if line.startswith("\x01"):
            current = line[1:]
        elif line and line not in dates:
            dates[line] = current
    return dates


def build_rows(root: Path, pin: str) -> List[Row]:
    """One row per non-archive document, all read at the commit `pin`."""
    tracked = _git(root, "ls-tree", "-r", "--name-only", pin).splitlines()
    existing = tracked_entries(tracked)
    docs = sorted(
        p for p in tracked
        if p.startswith(DOCS_PREFIX) and p.endswith(".md") and not p.startswith(ARCHIVE_PREFIX)
    )
    texts = {p: _git(root, "show", f"{pin}:{p}") for p in docs}
    dates = last_changed_dates(root, pin)
    restated = restatements({p: title_words(t) for p, t in texts.items()})
    return [
        Row(
            path=p,
            status=frontmatter_status(texts[p]),
            last_changed=dates.get(p, "unknown"),
            dead_paths=0 if frontmatter_status(texts[p]) in FROZEN_STATUSES else len(cited_paths(texts[p]) - existing),
            restated_by=restated.get(p, []),
        )
        for p in docs
    ]


def render(rows: List[Row], pin: str) -> str:
    """The markdown report."""
    unset = [r.path for r in rows if r.path.startswith(BRAINSTORM_PREFIX) and r.status is None]
    lines = [
        f"# Document classification list at {pin}",
        "",
        "Generated by `tools/search/doc_classification_list.py`. A list for the owner; no document was changed.",
        "",
        f"- Documents: {len(rows)} tracked `docs/**/*.md`, `docs/archive/` excluded.",
        f"- With no `status:`: {sum(r.status is None for r in rows)}.",
        f"- With at least one dead path: {sum(r.dead_paths > 0 for r in rows)}.",
        f"- Restated by another document: {sum(bool(r.restated_by) for r in rows)}.",
        "",
        "## Method and limits",
        "",
        "- Status: the `status:` frontmatter line; `-` means none.",
        "- Last change: committer date of the newest commit that names the path. A rename or bulk edit counts.",
        "- Dead paths: distinct backticked strings starting with " + ", ".join(f"`{p}`" for p in PATH_PREFIXES)
        + " that are neither a tracked file nor a directory of one. Command arguments, `::test` and `:<line>` are cut"
        + " off and strings with a glob character are skipped. A generated or untracked file counts as dead; a path"
        + " written without backticks is not seen. A document with `status: historical` is frozen (R16, its Landed line"
        + " points at what replaced it) and shows 0, so a closed plan's old paths are not reported.",
        f"- Restates: a heuristic on titles only (frontmatter `title`, else the first H1). Two documents match when"
        f" their title words overlap by {RESTATE_OVERLAP:.0%} or more (Jaccard) and each has at least"
        f" {RESTATE_MIN_WORDS} words. It does not read bodies: it misses restatements under a different title and"
        f" reports same-titled documents about different things.",
        "",
        f"## `{BRAINSTORM_PREFIX}` documents with no status ({len(unset)})",
        "",
        *[f"- `{p}`" for p in unset],
        "",
        "## All documents",
        "",
        "| Document | Status | Last change | Dead paths | Restated by |",
        "|---|---|---|---|---|",
    ]
    for row in rows:
        others = ", ".join(row.restated_by) or "-"
        lines.append(f"| {row.path} | {row.status or '-'} | {row.last_changed} | {row.dead_paths} | {others} |")
    return "\n".join(lines) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    """Print the report for one commit."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ref", default="HEAD", help="commit to read (default: HEAD)")
    parser.add_argument("--root", default=str(Path(__file__).resolve().parents[2]), help="repository root")
    args = parser.parse_args(argv)
    root = Path(args.root)
    pin = _git(root, "rev-parse", "--verify", f"{args.ref}^{{commit}}").strip()
    sys.stdout.write(render(build_rows(root, pin), pin))
    return 0


if __name__ == "__main__":
    sys.exit(main())

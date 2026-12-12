"""The "new unowned red" block of the slow report: its owner table, its comment form and its reader.

TCK-20261208-A-NEW-UNOWNED-SLOW-RED-BECOMES-A-ROUTED-TICKET-DRAFT. `slow_regression_report` posts the blocks on the rolling
issue; `slow_red_ticket_draft` turns one into a ticket. Each block is JSON inside a code fence, so a test id or a traceback
line holding `@` notifies nobody, and no line of the JSON can close the fence.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from tools.test_architecture import core_rpg_report

SCHEMA = "slow-new-red/1"
MARKER = "<!-- slow-new-red -->"
MESSAGE_MAX_LINES = 20
MESSAGE_MAX_CHARS = 1500
COMMENT_MAX_CHARS = 60000  # GitHub refuses a comment over 65536
_BLOCK_RE = re.compile(r"^```json\n(\{\n.*?\n\})\n```$", re.S | re.M)

# First match wins: test path prefix -> (domain, owning seat). A test under none of these that imports `src` is rpg's.
TESTING_PREFIXES = ("tests/architecture/", "tests/mutation/")
TESTING_IMPORT = "tools.test_architecture"
PATH_OWNERS: Tuple[Tuple[str, str, str], ...] = (
    ("tests/perf/", "perf", "perf-planner"),
    ("tests/unit/perf/", "perf", "perf-planner"),
    ("tests/codebase/", "codebase", "codebase-planner"),
    ("tests/unit/api/", "platform", "platform-planner"),
    ("tests/integration/api/", "platform", "platform-planner"),
    ("tests/api/", "platform", "platform-planner"),
    ("tests/tools/", "agent-working", "agent-working-planner"),
    ("tests/unit/tools/", "agent-working", "agent-working-planner"),
)


def test_file_of(test_id: str, root: Path) -> Optional[str]:
    """`a.b.test_x.Cls::test_f[p]` -> `a/b/test_x.py` when that file exists under ``root``."""
    parts = test_id.partition("::")[0].split(".")
    for end in range(len(parts), 0, -1):
        candidate = "/".join(parts[:end]) + ".py"
        if (root / candidate).is_file():
            return candidate
    return None


test_file_of.__test__ = False  # not a test, whatever its name says


def owner_of_test(test_id: str, root: Path) -> Tuple[str, str]:
    """(domain, owning seat) of the test's file, by the table above; testing-planner triages what nothing places."""
    rel = test_file_of(test_id, root)
    if rel is None:
        return "unknown", "testing-planner"
    imports = core_rpg_report.imports_of(root / rel) or []
    if rel.startswith(TESTING_PREFIXES) or any(i == TESTING_IMPORT or i.startswith(TESTING_IMPORT + ".") for i in imports):
        return "testing", "testing-planner"
    for prefix, domain, seat in PATH_OWNERS:
        if rel.startswith(prefix):
            return domain, seat
    if any(i == "src" or i.startswith("src.") for i in imports):
        domains = core_rpg_report.gameplay_domains(imports)
        return "rpg" + (f" ({', '.join(domains)})" if domains else ""), "rpg-planner"
    return "unknown", "testing-planner"


def message_lines(message: str) -> List[str]:
    """A failure message as at most ``MESSAGE_MAX_LINES`` lines and ``MESSAGE_MAX_CHARS`` characters."""
    text = message[:MESSAGE_MAX_CHARS]
    lines = text.splitlines()[:MESSAGE_MAX_LINES]
    if len(message) > len(text) or len(text.splitlines()) > len(lines):
        lines.append("[cut; the rest is in the junit text]")
    return lines


def build_block(
    test_id: str, step: str, repo: str, run_id: str, sha: str, last_green: Optional[str], message: str, root: Path
) -> Dict[str, object]:
    domain, seat = owner_of_test(test_id, root)
    return {
        "schema": SCHEMA,
        "test_id": test_id,
        "step": step,
        "first_red_sha": sha,
        "last_green_sha": last_green,
        "compare_url": f"https://github.com/{repo}/compare/{last_green}...{sha}" if last_green else None,
        "run_url": f"https://github.com/{repo}/actions/runs/{run_id}",
        "domain": domain,
        "owner": seat,
        "message": message_lines(message),
    }


def render_comments(blocks: Sequence[Dict[str, object]], max_chars: int = COMMENT_MAX_CHARS) -> List[str]:
    """The blocks as one or more comment bodies, each under ``max_chars``; every block appears exactly once."""
    head = (
        f"{MARKER}\nNew unowned slow red(s): {len(blocks)}. To draft a ticket, save this comment and run "
        "`python3 -m tools.test_architecture.slow_red_ticket_draft draft --comment-file <file>`."
    )
    bodies: List[List[str]] = []
    for block in blocks:
        fenced = "```json\n" + json.dumps(block, indent=1) + "\n```"
        if not bodies or len("\n\n".join([head, *bodies[-1], fenced])) > max_chars:
            bodies.append([])
        bodies[-1].append(fenced)
    return ["\n\n".join([head, *body]) for body in bodies]


def parse_blocks(text: str) -> List[Dict[str, object]]:
    """Every new-red block in a saved comment (or several); other fenced JSON is ignored."""
    found: List[Dict[str, object]] = []
    for match in _BLOCK_RE.finditer(text.replace("\r\n", "\n")):
        try:
            data = json.loads(match.group(1))
        except ValueError:
            continue
        if isinstance(data, dict) and data.get("schema") == SCHEMA:
            found.append(data)
    return found

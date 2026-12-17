"""Turn one "new red" block of the slow report into a todo ticket draft, and print its 14-day known-red entry.

TCK-20261208-A-NEW-UNOWNED-SLOW-RED-BECOMES-A-ROUTED-TICKET-DRAFT. `draft` writes one ticket file and nothing else;
`known-red` prints yaml and writes nothing. The triage seat reviews, commits and files both. An entry is never
extended here: an id any entry already matches is refused, because an extension is an owner ask.

    python3 -m tools.test_architecture.slow_red_ticket_draft draft --comment-file <file> [--test-id ID]
    python3 -m tools.test_architecture.slow_red_ticket_draft known-red --test-id ID --ticket TCK-... --owner SEAT
"""

from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from tools.agent_working_paths import TICKETS, posix
from tools.test_architecture import slow_new_red
from tools.test_architecture.known_reds import load_known_reds, lint_known_reds, owner_of

REPO_ROOT = Path(__file__).resolve().parents[2]
KNOWN_REDS = Path(__file__).with_name("slow_known_reds.yaml")
ENTRY_DAYS = 14
SLUG_MAX_CHARS = 80


def ticket_id_for(test_id: str, today: dt.date) -> str:
    module, _, name = test_id.partition("::")
    slug = re.sub(r"[^A-Z0-9]+", "-", f"{name or module}".upper()).strip("-")[:SLUG_MAX_CHARS].rstrip("-")
    return f"TCK-{today:%Y%m%d}-SLOW-RED-{slug}"


def render_ticket(block: Dict[str, object], today: dt.date) -> str:
    ticket_id = ticket_id_for(str(block["test_id"]), today)
    test_id, owner, domain = block["test_id"], block["owner"], block["domain"]
    first_red, last_green = block["first_red_sha"], block["last_green_sha"]
    green = f"`{last_green}`, compare {block['compare_url']}" if last_green else "unknown"
    message = "\n".join(f"    {line}" for line in block["message"]) or "    (no message in the junit file)"
    return f"""---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: {ticket_id}
phase: open
date: {today.isoformat()}
tags: [testing, regression]
---

# {ticket_id}

## Title
A slow test is newly red on main and had no owner: `{test_id}`

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 1; src 0; layers 1

## Request Summary
Drafted from the slow report's new-red block. Owner: {owner} (domain: {domain}). The cause is not read yet.

- Test: `{test_id}` (step: {block['step']})
- First red: `{first_red}`, run {block['run_url']}
- Last green: {green}
- Failure message:

{message}

## Scope
1. Find the cause in the commit range above.
2. Fix it, or re-anchor under the baseline change policy.
3. Remove the known-red entry that cites this ticket.

## Out of Scope
- Extending the known-red entry (an owner ask).

## Acceptance Criteria
- [ ] The test passes on main, or a recorded decision says why it stays red.
- [ ] No known-red entry cites this ticket after close.

## Related Tickets
TCK-20261208-A-NEW-UNOWNED-SLOW-RED-BECOMES-A-ROUTED-TICKET-DRAFT

## Related Docs
- `docs/testing/regression_policy.md`
- `docs/plans/test_architecture/reference/baseline_change_policy.md`

## Related Stored Artifacts
None.

## Related Code Areas
None yet.

## Assumptions / Open Questions
Route and estimate are the draft's defaults; the filer corrects them.

## Durable state, lifecycle and clocks
The known-red entry that cites this ticket expires {ENTRY_DAYS} days after it is filed.

## Problem
N/A: the cause is not read yet, so there is no line to cite. `{test_id}` fails in the slow suite from `{first_red}`.

## Approach
Read the range and the message, then fix or re-anchor.

## Revert Path
Revert the fix; the test is red again.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
"""


def write_draft(block: Dict[str, object], out_dir: Path, today: dt.date) -> Path:
    path = out_dir / f"{ticket_id_for(str(block['test_id']), today)}.md"
    with path.open("x", encoding="utf-8") as handle:  # never overwrites
        handle.write(render_ticket(block, today))
    return path


def known_red_entry(test_id: str, ticket: str, owner: str, today: dt.date, known: Sequence[dict]) -> str:
    """The yaml lines for one `broken` entry that matches exactly ``test_id``; ValueError when it may not be filed."""
    existing = owner_of(test_id, known)
    if existing is not None:
        raise ValueError(f"already matched by the entry {existing['match']!r} ({existing['ticket']}); an extension is an owner ask")
    entry = {
        "match": glob.escape(test_id),
        "ticket": ticket,
        "owner": owner,
        "added_on": today.isoformat(),
        "expires_on": (today + dt.timedelta(days=ENTRY_DAYS)).isoformat(),
        "kind": "broken",
    }
    problems = lint_known_reds([*known, entry])
    if problems:
        raise ValueError("the entry would not pass the lint: " + "; ".join(problems))
    lines = [f"  - match: {json.dumps(entry['match'])}"]
    lines += [f"    {key}: {json.dumps(entry[key]) if key.endswith('_on') else entry[key]}"
              for key in ("ticket", "owner", "added_on", "expires_on", "kind")]
    return "\n".join(lines)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    draft = sub.add_parser("draft")
    draft.add_argument("--comment-file", required=True, help="the saved issue comment, or - for stdin")
    draft.add_argument("--test-id", help="needed when the comment holds more than one block")
    draft.add_argument("--out-dir", type=Path, default=REPO_ROOT / posix(TICKETS) / "todos")
    entry = sub.add_parser("known-red")
    for name in ("--test-id", "--ticket", "--owner"):
        entry.add_argument(name, required=True)
    entry.add_argument("--known-reds", type=Path, default=KNOWN_REDS)
    for parser in (draft, entry):
        parser.add_argument("--today", type=dt.date.fromisoformat, default=None, help="ISO date; default today")
    args = ap.parse_args(argv)
    today = args.today or dt.date.today()

    try:
        if args.cmd == "known-red":
            print(known_red_entry(args.test_id, args.ticket, args.owner, today, load_known_reds(args.known_reds)))
            return 0
        text = sys.stdin.read() if args.comment_file == "-" else Path(args.comment_file).read_text(encoding="utf-8")
        blocks = slow_new_red.parse_blocks(text)
        if args.test_id:
            blocks = [b for b in blocks if b["test_id"] == args.test_id]
        if len(blocks) != 1:
            ids: List[str] = [str(b["test_id"]) for b in blocks]
            raise ValueError(f"need exactly one new-red block, found {len(blocks)}: {', '.join(ids)}")
        print(write_draft(blocks[0], args.out_dir, today))
        return 0
    except (ValueError, OSError) as exc:
        print(f"slow_red_ticket_draft: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

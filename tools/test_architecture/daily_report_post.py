"""Post the daily report on its issue, and read the owner's answers there (owner #1093 8056159586). Standard library and the ``gh`` CLI only.

The posting job runs this and nothing from a pull request: it gets the report as a file and hands it to GitHub as a file, never through a shell line.
``post --repo R --issue N --run-id ID --body FILE`` writes one comment per run (a second attempt changes it).
``explain --repo R --issue N --run-id ID --item N --text-file F`` puts a seat's explanation into that comment (never the workflow).
``outage --kind failed|skipped --run-id ID --date D --out FILE`` writes the text for a run that left no batch.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence

from tools.test_architecture.daily_report_pick import MIN_CHANGE, MIN_SHARE
from tools.test_architecture.daily_report_text import COMMENT_LIMIT, MARKER, harmless

BOT = "github-actions[bot]"
OWNER = "ttnhan18062000"
_ANSWER = re.compile(r"^([1-9]) (fine|watch|investigate)$")
_TICKET = re.compile(r"\bticket (\S+) (TCK-[0-9]{8}-[A-Z0-9-]+)")  # how a seat records the ticket for an item asked to be investigated
NOT_EXPLAINED = "- **Explanation:** not explained yet"
EXPLANATION_LIMIT = 800
_HEAD = re.compile(r"^## \S+ (\d)\. ")
_NUMBER = re.compile(r"(?<![A-Za-z_0-9])[0-9]+")  # the digits of a world name such as generated_frontier_3_42 are not numbers
_TICKET_ID = re.compile(r"TCK-[0-9]{8}-[A-Z0-9-]+")
_NUMBERS = re.compile(r"```json\n(\{.*\})\n```")
_TITLE = re.compile(r"^# Daily world review: (\d{4}-\d{2}-\d{2})", re.MULTILINE)
OUTAGES = {"failed": "**The run failed, so there is no report today.** Open the run for the step that failed.",
           "skipped": "**No run today:** game code and content are unchanged since the last completed batch."}


def run_mark(run_id: Any) -> str:
    return f"<!-- run={int(run_id)} -->"


def reports(comments: Sequence[Mapping[str, Any]]) -> List[Mapping[str, Any]]:
    """The report comments the workflow wrote, oldest first. A comment by any other login is never one, whatever it holds."""
    return [c for c in comments if c["login"] == BOT and c["body"].startswith(MARKER)]


def numbers_of(body: str) -> Optional[Dict[str, Any]]:
    found = _NUMBERS.search(body)
    try:
        return json.loads(found.group(1)) if found else None
    except ValueError:
        return None


def days_without_report(comments: Sequence[Mapping[str, Any]], today: str) -> List[str]:
    """The dates between the newest report and ``today`` that have none."""
    seen = sorted(m.group(1) for c in reports(comments) for m in [_TITLE.search(c["body"])] if m and m.group(1) < today)
    if not seen:
        return []
    last, end = date.fromisoformat(seen[-1]), date.fromisoformat(today)
    return [(last + timedelta(days=n)).isoformat() for n in range(1, (end - last).days)]


def answers(comments: Sequence[Mapping[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """item id -> {word, value, url}: the owner's latest reply for each item. A reply counts only when the login is the owner's and the whole text is a
    number and a word; the number names an item of the newest report before it. A seat's comment carries a marker or other text, so it never matches."""
    state: Dict[str, Dict[str, Any]] = {}
    latest: Dict[int, Mapping[str, Any]] = {}
    for comment in comments:
        if comment["login"] == BOT and comment["body"].startswith(MARKER):
            latest = {i["n"]: i for i in (numbers_of(comment["body"]) or {}).get("items", [])}
            continue
        said = _ANSWER.match(comment["body"].strip()) if comment["login"] == OWNER else None
        if said and int(said.group(1)) in latest:
            item = latest[int(said.group(1))]
            state[item["id"]] = {"word": said.group(2), "value": item.get("value"), "url": comment["url"]}
    return state


def hidden(item: Mapping[str, Any], state: Mapping[str, Mapping[str, Any]]) -> bool:
    """``fine`` hides an item until it is clearly worse than at the reply: by the same two numbers that make a count stand out."""
    said = state.get(item["id"])
    if not said or said["word"] != "fine" or item.get("kind") == "hard":
        return False
    value, then = item.get("now"), said.get("value")
    if value is None or then is None:
        return True
    worse_by = value - then if str(item.get("name", "")).startswith("deaths:") else then - value  # more deaths, or fewer townspeople left
    return worse_by < max(MIN_CHANGE, MIN_SHARE * then)


def answer_lines(state: Mapping[str, Mapping[str, Any]], items: Sequence[Mapping[str, Any]], comments: Sequence[Mapping[str, Any]]) -> List[str]:
    """What the replies did: every hidden item with the reply that hid it, what is watched, and what waits for a ticket."""
    ticketed = {m.group(1): m.group(2) for c in comments if c["login"] == OWNER for m in _TICKET.finditer(c["body"])}
    shown = {i["id"] for i in items}
    lines = []
    for item_id, said in sorted(state.items()):
        where = f"([your reply]({said['url']}))"
        if said["word"] == "fine" and item_id not in shown:
            lines.append(f"Hidden until clearly worse (by {MIN_CHANGE} and {MIN_SHARE:.0%}): `{item_id}` {where}.")
        elif said["word"] == "watch":
            lines.append(f"Watching: `{item_id}` {where}.")
        elif said["word"] == "investigate":
            lines.append(f"Asked to investigate: `{item_id}` {where}, " + (f"ticket {ticketed[item_id]}." if item_id in ticketed else "no ticket yet."))
    return lines


def fit(body: str) -> str:
    if len(body) <= COMMENT_LIMIT:
        return body
    note = "\n\n(cut: the report was longer than one comment holds; the full text is in the run's artifact)"
    return body[: COMMENT_LIMIT - len(note)] + note


def with_run_mark(body: str, run_id: Any) -> str:
    return fit(body.replace(MARKER, f"{MARKER}\n{run_mark(run_id)}", 1))


def post(comments: Sequence[Mapping[str, Any]], run_id: Any, body: str, create: Callable[[str], None], update: Callable[[int, str], None]) -> str:
    text = with_run_mark(body, run_id)
    same = [c for c in reports(comments) if run_mark(run_id) in c["body"]]
    if same:
        update(same[-1]["id"], keep_explanations(same[-1]["body"], text))
        return "updated"
    create(text)
    return "created"


def _blocks(body: str) -> Dict[str, str]:
    """item id -> its Explanation line, for the items that have one."""
    ids = {i["n"]: i["id"] for i in (numbers_of(body) or {}).get("items", [])}
    found, number = {}, None
    for line in body.splitlines():
        head = _HEAD.match(line)
        if head:
            number = int(head.group(1))
        elif line.startswith("- **Explanation") and number in ids:
            found[ids[number]] = line
    return found


def _put(body: str, item_id: str, explanation: str) -> str:
    numbers = {i["id"]: i["n"] for i in (numbers_of(body) or {}).get("items", [])}
    lines, number = body.split("\n"), None
    for at, line in enumerate(lines):
        head = _HEAD.match(line)
        if head:
            number = int(head.group(1))
        elif line.startswith("- **Explanation") and number is not None and number == numbers.get(item_id):
            lines[at] = explanation
    return "\n".join(lines)


def keep_explanations(old: str, new: str) -> str:
    """A second attempt of a run writes its report again; what a seat explained stays with the same item."""
    for item_id, line in _blocks(old).items():
        if line != NOT_EXPLAINED:
            new = _put(new, item_id, line)
    return fit(new)


def _known_numbers(body: str, batch: Optional[Path]) -> set:
    """Every number the report holds, the totals of its stored counts, and with ``batch`` every number of its summary and cause records."""
    texts = [body]
    numbers = numbers_of(body) or {}
    texts += [str(sum(column)) for column in zip(*numbers.get("cells", {}).values())]
    for path in sorted(batch.glob("**/*")) if batch else []:
        if path.name == "summary.json" or path.name.startswith("cause_record_"):
            texts.append(path.read_text(encoding="utf-8"))
    return {found for text in texts for found in _NUMBER.findall(text)}


def explain(body: str, item: int, said: str, batch: Optional[Path] = None) -> str:
    """The report with a seat's explanation at one item. Refused: an item the report does not have, an item that asks for none, and any number
    that is not in the data of that batch (ticket ids aside)."""
    ids = {i["n"]: i["id"] for i in (numbers_of(body) or {}).get("items", [])}
    if ids.get(item) not in _blocks(body):
        raise ValueError(f"item {item} of this report takes no explanation")
    said = harmless(said, EXPLANATION_LIMIT)
    unknown = sorted(set(_NUMBER.findall(_TICKET_ID.sub(" ", said))) - _known_numbers(body, batch), key=int)
    if unknown:
        raise ValueError(f"not in the data of this batch: {', '.join(unknown)}")
    return fit(_put(body, ids[item], f"- **Explanation (by a seat):** {said}"))


class Gh:
    """The issue's comments through ``gh api``. A body goes in as a JSON file on stdin."""

    def __init__(self, repo: str, issue: int) -> None:
        self.repo, self.issue = repo, int(issue)

    def _call(self, args: List[str], body: Optional[str] = None) -> str:
        given = None if body is None else json.dumps({"body": body})
        return subprocess.run(["gh", "api", *args, *(["--input", "-"] if body is not None else [])], input=given, capture_output=True, text=True, check=True).stdout

    def comments(self) -> List[Dict[str, Any]]:
        out = self._call([f"repos/{self.repo}/issues/{self.issue}/comments?per_page=100", "--paginate", "--jq",
                          ".[] | {id: .id, login: .user.login, body: .body, url: .html_url}"])
        return [json.loads(line) for line in out.splitlines() if line.strip()]

    def create(self, body: str) -> None:
        self._call([f"repos/{self.repo}/issues/{self.issue}/comments", "-X", "POST"], body)

    def update(self, comment_id: int, body: str) -> None:
        self._call([f"repos/{self.repo}/issues/comments/{int(comment_id)}", "-X", "PATCH"], body)


def outage_text(kind: str, run_id: int, day: str, repo: str) -> str:
    return "\n".join([MARKER, f"# Daily world review: {day}", "", f"Run [{run_id}](https://github.com/{repo}/actions/runs/{run_id}).", "", OUTAGES[kind], ""])


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("post"); p.add_argument("--repo", required=True); p.add_argument("--issue", required=True, type=int)
    p.add_argument("--run-id", required=True, type=int); p.add_argument("--body", required=True, type=Path)
    o = sub.add_parser("outage"); o.add_argument("--kind", required=True, choices=sorted(OUTAGES)); o.add_argument("--run-id", required=True, type=int)
    o.add_argument("--date", required=True); o.add_argument("--repo", required=True); o.add_argument("--out", required=True, type=Path)
    e = sub.add_parser("explain"); e.add_argument("--repo", required=True); e.add_argument("--issue", required=True, type=int)
    e.add_argument("--run-id", required=True, type=int); e.add_argument("--item", required=True, type=int); e.add_argument("--text-file", required=True, type=Path)
    e.add_argument("--batch", type=Path); e.add_argument("--out", type=Path, help="write the new text here and change nothing on the issue")
    args = parser.parse_args(argv)
    if args.cmd == "outage":
        args.out.write_text(outage_text(args.kind, args.run_id, args.date, args.repo), encoding="utf-8")
        return 0
    client = Gh(args.repo, args.issue)
    if args.cmd == "explain":
        found = [c for c in reports(client.comments()) if run_mark(args.run_id) in c["body"]]
        if not found:
            raise SystemExit(f"no report of run {args.run_id} on issue {args.issue}")
        try:
            body = explain(found[-1]["body"].replace("\r\n", "\n"), args.item, args.text_file.read_text(encoding="utf-8"), args.batch)
        except ValueError as refused:
            raise SystemExit(f"refused: {refused}")
        if args.out:
            args.out.write_text(body, encoding="utf-8")
        else:
            client.update(found[-1]["id"], body)
        return 0
    print(post(client.comments(), args.run_id, args.body.read_text(encoding="utf-8"), client.create, client.update))
    return 0


if __name__ == "__main__":
    sys.exit(main())

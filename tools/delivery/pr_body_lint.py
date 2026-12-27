"""Lint a PR body for an attribution trailer (TCK-20261006-PR-BODY-ATTRIBUTION-TRAILER-NOT-CHECKED) and for the
required durable-state line in `## Behaviour change` (formerly `## Verification`; TCK-20261118-REQUIRED-DURABLE-STATE-LIFECYCLE-CLOCKS-SECTION-IN-TICKETS-AND-PR-BODIES).

Repo law (`docs/guides/delivery_process.md`, "PR Lifecycle" step 3): no attribution trailer in a PR body.
That means no "Generated with [Claude Code]" line, no `claude.ai/code/session_...` link and no
`Co-Authored-By:` line. Commit-message trailers are unaffected.

This is the one pattern list. `pr_render.check_against_live` imports `find_attribution` and the CI job
`.github/workflows/pr-body-lint.yml` runs this file as a script on `github.event.pull_request.body`.

The patterns are anchored on the real trailer shapes, so prose that only mentions the rule
("no Generated with line") is not a hit.

stdlib only: the CI job runs it without installing the project.
"""
import os
import re
import sys
from typing import List, Optional

# TCK-20261118-REQUIRED-DURABLE-STATE-LIFECYCLE-CLOCKS-SECTION-IN-TICKETS-AND-PR-BODIES: a template-shaped PR body
# (one with a `## Tickets` heading) that lists at least one ticket whose id date (TCK-YYYYMMDD-...) is on or after
# LIFECYCLE_REQUIRED_FROM should carry this line in its Behaviour change section, or `## Verification` for a body rendered before the template file (ADVISORY: reported, never failing, until the owner promotes it), with a non-empty answer on the
# line itself (pr_render writes one such line per ticket). `pr_render.py` renders it (`N/A: no src change` when the diff touches no
# `src/`), so a PR rendered from the template never fails. Bodies without `## Tickets` (Dependabot, hand-written
# one-offs) are not template-shaped and are not checked.
LIFECYCLE_LINE = "- Durable state, lifecycle and clocks:"
# Same day as tools/ticket_field_values.py::LIFECYCLE_SECTION_REQUIRED_FROM (2026-11-19), without dashes; a test pins the two together.
# A body that lists only older tickets (an open PR from before the rule) is never failed for the missing line.
LIFECYCLE_REQUIRED_FROM = "20261119"
_TICKET_DATE_RE = re.compile(r"\bTCK-(\d{8})-")
_H2_RE = re.compile(r"^##\s", re.MULTILINE)
_TICKETS_H2_RE = re.compile(r"^## Tickets\s*$", re.MULTILINE)
_VERIFICATION_H2_RE = re.compile(r"^## Verification\s*$", re.MULTILINE)
# TCK-20261130-PR-BODY-RENDERED-FROM-A-TEMPLATE-FILE: the lifecycle line now lives in the section whose filler is
# `behaviour_change` in the PR body template (stdlib read, so the CI job needs only that file beside this one).
TEMPLATE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates", "pr_body.md")
DEFAULT_LIFECYCLE_HEADING = "## Behaviour change"
_TEMPLATE_HEADING_RE = re.compile(r"^(## .+?)\s*$")
_BEHAVIOUR_FILLER_RE = re.compile(r"\{\{\s*behaviour_change\b")


def lifecycle_heading(template_path: str = TEMPLATE_PATH) -> str:
    """The H2 heading of the template section whose filler is `behaviour_change`; `## Behaviour change` when the template
    file is missing or unreadable (an old base without it)."""
    try:
        with open(template_path, encoding="utf-8") as handle:
            heading = None
            for line in handle:
                match = _TEMPLATE_HEADING_RE.match(line)
                if match:
                    heading = match.group(1)
                elif heading and _BEHAVIOUR_FILLER_RE.search(line):
                    return heading
    except OSError:
        pass
    return DEFAULT_LIFECYCLE_HEADING


def _h2_section(body: str, heading: str) -> Optional[str]:
    start = re.search(rf"^{re.escape(heading)}\s*$", body, re.MULTILINE)
    if start is None:
        return None
    rest = body[start.end():]
    nxt = _H2_RE.search(rest)
    return rest if nxt is None else rest[: nxt.start()]


def _verification_section(body: str) -> Optional[str]:
    return _h2_section(body, "## Verification")


def _tickets_section(body: str) -> Optional[str]:
    start = _TICKETS_H2_RE.search(body)
    if start is None:
        return None
    rest = body[start.end():]
    nxt = _H2_RE.search(rest)
    return rest if nxt is None else rest[: nxt.start()]


def find_missing_lifecycle(body: Optional[str]) -> Optional[str]:
    """Return a reason when a template-shaped PR body that lists a ticket dated on or after `LIFECYCLE_REQUIRED_FROM` lacks a
    non-empty lifecycle line in the template's lifecycle section (or `## Verification`, during the cut-over), else None. Known bypass: a hand-written body with no `## Tickets` heading skips it."""
    text = body or ""
    tickets = _tickets_section(text)
    if tickets is None or not any(d >= LIFECYCLE_REQUIRED_FROM for d in _TICKET_DATE_RE.findall(tickets)):
        return None
    # Cut-over rule: the line is accepted in the template's lifecycle section, or in `## Verification` (bodies rendered before
    # the switch keep passing).
    heading = lifecycle_heading()
    sections = [sec for sec in (_h2_section(text, heading), _verification_section(text)) if sec is not None]
    if not sections:
        return f"no {heading} section"
    found = [line for sec in sections for line in sec.splitlines() if line.startswith(LIFECYCLE_LINE)]
    if not found:
        return f"no `{LIFECYCLE_LINE}` line"
    # The template placeholder (an HTML comment) is not an answer.
    if any(line[len(LIFECYCLE_LINE):].strip() and not line[len(LIFECYCLE_LINE):].strip().startswith("<!--") for line in found):
        return None
    return f"the `{LIFECYCLE_LINE}` line is empty"

# TCK-20261211-PR-BODY-STATES-SIMQ-COVERAGE-FOR-RPG-BEHAVIOUR (owner decision #1093 7608097334): a template-shaped body with a
# `## SimQ coverage` section must say something in it when the PR's diff touches `src/`. pr_render writes `n/a: no src/ change`
# without src/ and an HTML-comment placeholder with it. The file list comes from the CI job (`PR_FILES_FILE`, written by
# `gh api .../pulls/N/files`); when it cannot be read the check warns and passes (report, never block on tooling failure).
# No src/ path: pass whatever the section says. A src/ path and a template-shaped body: the section must be present and hold
# written text (the placeholder comment is not text), and whether it is right is the reviewer's call. "None, on purpose" is no
# longer an answer (owner decision #1093 8110827018): it is reported as a warning and does not fail. A body with no `## Tickets` heading is not template-shaped and is not checked.
SIMQ_HEADING = "## SimQ coverage"
# Equal to pr_render.NO_SRC_SIMQ_NA (this script runs alone in a sparse checkout, so it cannot import it; a test pins the two together).
NO_SRC_SIMQ_NA = "n/a: no src/ change"
_HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
_OLD_ANSWER_RE = re.compile(r"\bnone\W+on purpose\b", re.IGNORECASE)
SIMQ_ANSWER = ("name the event this PR records for its new logic, then what SimQ still cannot see, and for each piece whether it is "
               'worth measuring; or write "no new logic" and why')


def find_missing_simq_coverage(body: Optional[str], files: Optional[list]) -> Optional[str]:
    """A reason when the diff (`files`) touches `src/` and a template-shaped body's `## SimQ coverage` section is absent, empty
    or still the UNFILLED placeholder, else None. `files` None (unreadable) is not judged here; `main` warns."""
    if files is None or not any(f.startswith("src/") for f in files):
        return None
    text = body or ""
    if _tickets_section(text) is None:
        return None
    section = _h2_section(text, SIMQ_HEADING)
    if section is None:
        return f"the PR touches src/ and has no {SIMQ_HEADING} section"
    written = _HTML_COMMENT_RE.sub("", section).strip()
    if not written:
        return f"the PR touches src/ and its {SIMQ_HEADING} section is empty or still UNFILLED"
    if written == NO_SRC_SIMQ_NA:
        return (f"the PR touches src/ but its {SIMQ_HEADING} section still says \"{NO_SRC_SIMQ_NA}\" "
                "(the body was rendered before the branch's first src/ commit)")
    return None


def says_none_on_purpose(body: Optional[str], files: Optional[list]) -> bool:
    """True when a src/ PR's `## SimQ coverage` section still gives the answer the owner ruled out."""
    section = _h2_section(body or "", SIMQ_HEADING)
    touches_src = any(f.startswith("src/") for f in files or ())
    return touches_src and section is not None and bool(_OLD_ANSWER_RE.search(_HTML_COMMENT_RE.sub("", section)))


def read_changed_files(environ) -> Optional[list]:
    """The PR's changed file paths from the file named by `PR_FILES_FILE`, or None when it is unset or unreadable."""
    path = environ.get("PR_FILES_FILE")
    if not path:
        return None
    try:
        with open(path, encoding="utf-8") as handle:
            return [line.strip() for line in handle if line.strip()]
    except OSError:
        return None


# A trailer is its own line: the robot emoji and markdown punctuation may precede "Generated with", but prose that
# quotes the phrase mid-sentence is not one. The session link needs a real id character after `session_`
# (a literal `session_...` in prose does not match).
ATTRIBUTION_PATTERNS = (
    re.compile(r"^[\W_]*Generated with \[?Claude Code", re.IGNORECASE),
    re.compile(r"claude\.ai/code/session_[A-Za-z0-9]", re.IGNORECASE),
    re.compile(r"^\s*Co-Authored-By:", re.IGNORECASE),
    re.compile("^[\\W_]*\U0001F916\\s*Generated", re.IGNORECASE),
)


def find_attribution(body: Optional[str]) -> List[str]:
    """Return each body line (stripped) that matches an attribution pattern, in order, once each."""
    hits: List[str] = []
    for line in (body or "").splitlines():
        if any(pattern.search(line) for pattern in ATTRIBUTION_PATTERNS):
            hits.append(line.strip())
    return hits


def main(argv=None, environ=None) -> int:
    """Read the body from the `PR_BODY` environment variable (no shell interpolation of untrusted text)."""
    env = os.environ if environ is None else environ
    body = env.get("PR_BODY")
    hits = find_attribution(body)
    missing = find_missing_lifecycle(body)
    files = read_changed_files(env)
    simq = find_missing_simq_coverage(body, files)
    if not hits:
        print("PR body has no attribution trailer.")
    for line in hits:
        print(f"::error::attribution trailer in PR body: {line}")
    if hits:
        print("Remove it and PATCH the body again (docs/guides/delivery_process.md, PR Lifecycle step 3).")
    if missing:
        # Advisory first (owner decision #715 6972698325): REPORTED, never failed; promotion to blocking is a later owner decision
        # after the fill-rate baseline. The exit code stays driven by the attribution check alone.
        print(f"::warning::PR body lifecycle line (advisory, not failing): {missing}. Re-render with tools/delivery/pr_render.py "
              "(it writes `N/A: no src change` when the diff touches no src/).")
        print("durable-state line check: ran, REPORTED (advisory).")
    else:
        print("durable-state line check: ran, OK (line present, or no ticket dated 2026-11-19 or later in the body, or not template-shaped).")
    if simq:
        print(f"::error::PR body: {simq}. Re-render the body with tools/delivery/pr_render.py, or write the section: {SIMQ_ANSWER}.")
    elif files is None:
        print("::warning::SimQ coverage check skipped: the PR's changed-file list could not be read (reported, not failing).")
    else:
        print("SimQ coverage check: ran, OK (no src/ path, or the section holds text, or the body is not template-shaped).")
    if says_none_on_purpose(body, files):
        print(f'::warning::PR body: "none, on purpose" is no longer an answer in {SIMQ_HEADING} (reported, not failing): {SIMQ_ANSWER}.')
    return 1 if hits or simq else 0


if __name__ == "__main__":
    sys.exit(main())

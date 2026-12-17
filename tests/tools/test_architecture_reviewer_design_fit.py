"""Text pins for architecture-reviewer's design-fit mode
(TCK-20261217-ARCHITECTURE-REVIEW-DESIGN-FIT-ON-TRIGGERED-PLANS)."""

import re
from pathlib import Path

import yaml

from tools.agent_working_paths import TICKETS

_ROOT = Path(__file__).resolve().parents[2]
_CARD = (_ROOT / ".claude" / "agents" / "architecture-reviewer.md").read_text(encoding="utf-8")
_GUIDE = (_ROOT / "docs" / "guides" / "delivery_process.md").read_text(encoding="utf-8")


def _section(text: str, heading: str) -> str:
    """The level-2 section under `heading`, skipping headings inside code fences."""
    start = text.index(f"\n## {heading}") + 1
    body = text[start:]
    fence = False
    lines = []
    for line in body.splitlines():
        if line.startswith("```"):
            fence = not fence
        elif lines and not fence and line.startswith("## "):
            break
        lines.append(line)
    return "\n".join(lines)


_MODE = _section(_CARD, "Design fit (mode `design-fit`)")
_RULE = _section(_GUIDE, "Design-fit review")


def test_description_names_the_mode() -> None:
    """The agent description advertises the mode."""
    frontmatter = yaml.safe_load(_CARD.split("---")[1])
    assert "design-fit" in frontmatter["description"]
    assert "a plan that changes src/" in frontmatter["description"]


def test_mode_asks_the_three_questions() -> None:
    """The card asks principles, coupling and consumer questions."""
    for question in ("- Principles:", "- One-use-case coupling:", "- Seams:", "- Consumer test:"):
        assert question in _MODE


def test_mode_states_each_read_cap() -> None:
    """Each read and reply cap is written in the card."""
    for cap in (
        "at most 10 tool calls",
        "investigation.md, first 150 lines",
        "up to 80 lines",
        "At most 5 entries",
        "600 characters",
        "up to 40 lines",
        "at most 2 of its children",
        "at most 150 words",
    ):
        assert cap in _MODE, cap


def test_reply_shape_and_verdicts() -> None:
    """Reply fields, three verdicts and the NOT REVIEWABLE reply."""
    for field in ("DESIGN-FIT", "Identity:", "Lifecycle:", "Consumers:", "Coupling:", "Seams:", "Principles:", "Reason:"):
        assert field in _MODE, field
    assert "Verdict: FIT | COUPLED | OWNER_DECISION" in _MODE
    assert "NOT REVIEWABLE: <what is missing>" in _MODE
    assert "add the key and lifecycle to plan.md or that section and rerun" in _MODE
    assert "NOT REVIEWABLE is never a pass" in _MODE
    assert "NOT REVIEWABLE: no seam list" in _MODE


def test_an_owner_accepted_coupling_is_not_escalated_again() -> None:
    """An owner-ruled coupling is FIT with its id, which the reviewer does not verify."""
    assert "Accepted coupling: <id> | none" in _MODE
    assert "is `FIT` with `Accepted coupling: <id>`" in _MODE
    assert "do not verify the id" in _MODE
    assert "the worst verdict wins (COUPLED, then OWNER_DECISION, then FIT)" in _MODE


def test_guide_limits_the_review_to_src_plans() -> None:
    """A tooling-only plan is not triggered, and the merge-command lead seat checks it ran."""
    assert "when a plan that changes `src/` adds a durable record or field" in _RULE
    assert "a plan whose files are all outside `src/`" in _RULE
    assert "the lead seat that hands the owner its merge command checks that it ran" in _RULE


def test_mode_is_a_separate_run_from_the_rule_review() -> None:
    """The mode neither replaces the rule review nor writes files."""
    assert "The rule review is a separate run of this agent" in _MODE
    assert "Write no files." in _MODE


def test_guide_states_the_trigger_and_the_exclusions() -> None:
    """The guide states the three trigger cases and the exclusion."""
    for case in (
        "adds a durable record or field",
        "adds a shared or reusable mechanism",
        "crosses a domain seam",
        "Do not run it on any other plan",
        "its seam list",
    ):
        assert case in _RULE, case


def test_guide_epic_path_resolves() -> None:
    """The named milestone epic exists in some ticket state."""
    names = re.findall(r"agent-working/tickets/\S*?/(TCK-[A-Z0-9-]+\.md)", _RULE)
    assert len(names) == 1
    root = _ROOT / TICKETS
    found = [p for state in ("todos", "inprogress", "done") for p in (root / state).rglob(names[0])]
    assert found, names[0]

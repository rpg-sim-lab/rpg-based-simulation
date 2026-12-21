"""Tests for the delivery templates shipped by TCK-20260924-DELIVERY-CONTRACT-AND-TEMPLATES:
.github/pull_request_template.md, tools/delivery/templates/pr_body.md, and .gitmessage.
"""
import re
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_PR_TEMPLATE = _REPO_ROOT / ".github" / "pull_request_template.md"
_TEMPLATE = _REPO_ROOT / "tools" / "delivery" / "templates" / "pr_body.md"
_GITMESSAGE = _REPO_ROOT / ".gitmessage"

_ATTRIBUTION_MARKERS = ("Co-Authored-By:", "Claude-Session:", "Generated with", "claude.ai/code")


def _pr_template_body_only() -> str:
    """The PR template's real content, excluding its own leading HTML comment block (which
    itself mentions Co-Authored-By/attribution to explain the *rule*, not to violate it)."""
    text = _PR_TEMPLATE.read_text(encoding="utf-8")
    end_of_comment = text.index("-->")
    return text[end_of_comment + len("-->"):]


def test_pr_template_exists_and_has_no_attribution_trailer_in_its_body():
    body = _pr_template_body_only()
    for marker in _ATTRIBUTION_MARKERS:
        assert marker not in body, f"attribution marker {marker!r} found in PR body content"


def _h2s(text: str) -> list:
    return re.findall(r"^## .+?$", text, flags=re.MULTILINE)


def _template_required_h2s() -> list:
    """The template's non-optional H2 headings, in order. A heading is optional when its own filler line ends in `?`; the
    optional `{{governing_paths?}}` section writes its heading itself, so it has no H2 line in the template file."""
    from tools.delivery import pr_render
    return [s.heading for s in pr_render.load_template(_TEMPLATE) if s.heading.startswith("##") and not s.optional]


def test_pr_template_h2_list_equals_the_template_files_non_optional_h2_list_in_order():
    """TCK-20261130-PR-BODY-RENDERED-FROM-A-TEMPLATE-FILE (T12): the hand-written skeleton mirrors the template file."""
    assert _h2s(_pr_template_body_only()) == _template_required_h2s()
    body = _pr_template_body_only()
    assert "Closes:" in body and body.index("## Review notes") < body.index("Closes:")


def test_the_template_file_marks_review_notes_as_the_only_hand_written_section():
    from tools.delivery import pr_render
    assert [s.heading for s in pr_render.load_template(_TEMPLATE) if s.filler == "hand_filled"] == ["## Review notes"]


def test_the_governing_and_filed_sections_are_the_only_optional_sections_and_the_governing_one_is_absent_from_the_skeleton():
    from tools.delivery import pr_render
    optional = [s.heading for s in pr_render.load_template(_TEMPLATE) if s.optional]
    assert optional == ["## Governing paths touched", "## Filed tickets"]
    assert "## Governing paths touched" not in _pr_template_body_only()


def test_the_old_spec_file_is_gone():
    assert not (_REPO_ROOT / "tools" / "delivery" / "pr_template_spec.json").exists()


def test_gitmessage_exists_and_is_comment_only():
    text = _GITMESSAGE.read_text(encoding="utf-8")
    real_lines = [line for line in text.splitlines() if line.strip() and not line.startswith("#")]
    assert real_lines == [], (
        f"expected every non-blank .gitmessage line to be a comment, found: {real_lines}"
    )


def test_gitmessage_documents_the_full_contract_shape():
    text = _GITMESSAGE.read_text(encoding="utf-8")
    for fragment in ("TCK-YYYYMMDD-SHORT-SCOPE", "Tests:", "Refs:", "Co-Authored-By:", "Claude-Session:"):
        assert fragment in text

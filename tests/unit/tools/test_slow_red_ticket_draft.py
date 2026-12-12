"""`slow_red_ticket_draft`: one new-red block becomes a valid todo ticket, and the known-red entry matches exactly one id."""

import datetime as dt
import fnmatch
import sys
from pathlib import Path

import pytest
import yaml

from tools.agent_working_paths import TICKETS, posix
from tools.test_architecture import slow_new_red, slow_red_ticket_draft as draft
from tools.test_architecture.known_reds import lint_known_reds, load_known_reds, owner_of

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))

import ticket_field_values  # noqa: E402
import validate_frontmatter  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[3]
TODAY = dt.date(2026, 12, 12)
TEST_ID = "tests.unit.combat.test_x.TestCls::test_wins[5000]"


def _block(test_id=TEST_ID, last_green="c" * 40, message="assert 1 == 2"):
    return slow_new_red.build_block(test_id, "slow tests", "o/r", "5", "a" * 40, last_green, message, REPO_ROOT)


def _saved_comment(tmp_path, *blocks):
    path = tmp_path / "comment.md"
    path.write_text("\n".join(slow_new_red.render_comments(list(blocks))), encoding="utf-8")
    return path


@pytest.mark.parametrize("last_green", ["c" * 40, None])
def test_the_draft_passes_the_ticket_validators_and_names_the_owner(tmp_path, capsys, last_green):
    comment = _saved_comment(tmp_path, _block(last_green=last_green))
    out_dir = tmp_path / posix(TICKETS) / "todos"
    out_dir.mkdir(parents=True)
    assert draft.main(["draft", "--comment-file", str(comment), "--out-dir", str(out_dir), "--today", "2026-12-12"]) == 0
    path = Path(capsys.readouterr().out.strip())
    assert path.name == "TCK-20261212-SLOW-RED-TEST-WINS-5000.md"
    text = path.read_text(encoding="utf-8")
    assert validate_frontmatter.validate_file(path, None, validate_frontmatter.load_registry()) == []
    assert [r["status"] for r in ticket_field_values.check_ticket_field_values(path)] == ["PASS"]
    for check in (ticket_field_values.check_lifecycle_section, ticket_field_values.check_pr_fields):
        status, reason = check(path)
        assert status == "PASS", reason
    assert "Owner: " in text and ("compare https://" in text) is bool(last_green)


def test_a_second_draft_of_the_same_red_is_refused_and_two_blocks_need_an_id(tmp_path, capsys):
    comment = _saved_comment(tmp_path, _block(), _block("tests.unit.combat.test_x::test_other"))
    args = ["draft", "--comment-file", str(comment), "--out-dir", str(tmp_path), "--today", "2026-12-12"]
    assert draft.main(args) == 1
    assert draft.main([*args, "--test-id", TEST_ID]) == 0
    assert draft.main([*args, "--test-id", TEST_ID]) == 1
    capsys.readouterr()


def test_the_entry_lints_expires_in_14_days_and_matches_only_its_own_id(tmp_path):
    lines = draft.known_red_entry(TEST_ID, "TCK-20261212-SLOW-RED-X", "rpg-planner", TODAY, [])
    path = tmp_path / "reds.yaml"
    path.write_text("known_reds:\n" + lines + "\n", encoding="utf-8")
    entries = load_known_reds(path)
    assert lint_known_reds(entries) == []
    assert yaml.safe_load(path.read_text())["known_reds"][0]["expires_on"] == "2026-12-26"
    assert entries[0]["kind"] == "broken"
    assert owner_of(TEST_ID, entries) is entries[0]
    for sibling in (TEST_ID.replace("[5000]", "[500]"), TEST_ID.replace("[5000]", "5"), TEST_ID.replace("[5000]", "[0]")):
        assert owner_of(sibling, entries) is None
    assert not fnmatch.fnmatchcase(TEST_ID + "x", entries[0]["match"])


@pytest.mark.parametrize("expires", ["2026-12-31", "2026-12-01"])
def test_an_id_any_entry_matches_is_refused_expired_included(expires):
    known = [{"match": "tests.unit.combat.*", "ticket": "TCK-OLD", "owner": "x", "added_on": "2026-11-01",
              "expires_on": expires, "kind": "broken"}]
    with pytest.raises(ValueError, match="extension is an owner ask"):
        draft.known_red_entry(TEST_ID, "TCK-NEW", "rpg-planner", TODAY, known)


@pytest.mark.parametrize("test_id,seat", [
    ("tests.architecture.test_x::t", "testing-planner"),
    ("tests.unit.tools.test_slow_red_ticket_draft::t", "testing-planner"),  # imports tools.test_architecture
    ("tests.tools.test_working_log_writer::t", "agent-working-planner"),
    ("no.such.module::t", "testing-planner"),
])
def test_the_owner_table_places_a_test_by_file(test_id, seat):
    assert slow_new_red.owner_of_test(test_id, REPO_ROOT)[1] == seat


def test_an_escaped_bracket_passes_the_lint_and_a_bare_one_does_not():
    entry = {"ticket": "T", "owner": "o", "added_on": "2026-12-12", "expires_on": "2026-12-26", "kind": "broken"}
    assert lint_known_reds([{**entry, "match": "a::t[[]5000]"}]) == []
    assert lint_known_reds([{**entry, "match": "a::t[5000]"}]) != []
    assert lint_known_reds([{**entry, "match": "a::*"}, {**entry, "match": "a::t[[]5]"}]) != []  # still sees a shadowed entry

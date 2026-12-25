"""Tests for tools/test_architecture/slow_regression_report.py (TCK-20261001-SIMQ-GRADE-ANCHORS-RED-ON-MAIN-UNREPORTED).

Proves the mechanism reports a seeded failure and decides the run's verdict: JUnit fixtures go in, a fake client
records what would have been posted to GitHub."""

import datetime as dt
import re
import subprocess
from pathlib import Path

import pytest

from tools.test_architecture import slow_new_red
from tools.test_architecture import slow_regression_report as srr

TODAY = dt.date(2026, 10, 7)
NOW = dt.datetime(2026, 10, 7, 12, 0, tzinfo=dt.timezone.utc)
WEEK_MARKER = srr.DIGEST_MARKER_FMT.format(week="2026-W41")


def _entry(match, ticket="TCK-X", owner="someone", kind="broken", added="2026-10-01", expires="2026-12-01"):
    return {"match": match, "ticket": ticket, "owner": owner, "added_on": added, "expires_on": expires, "kind": kind}


KNOWN = [
    _entry("tests.perf.test_perf_combat*", "TCK-PERF", "perf-owner"),
    _entry("tests.regression.test_gone*", "TCK-GONE"),
    _entry("tests.old.test_expired*", "TCK-OLD", expires="2026-10-06"),
]
KW = dict(repo="o/r", run_id="111", sha="a" * 40, today=TODAY, now=NOW)
ALL_STEPS = set(srr.EXPECTED_STEPS)


def _issue(body, number=7, user=srr.BOT_LOGIN, labels=(srr.LABEL,), created_at="2026-10-07T01:00:00+00:00"):
    return {"number": number, "body": body, "user_login": user, "labels": list(labels), "created_at": created_at}


class FakeClient:
    def __init__(self, issues=None, comments=None, closed_body=None):
        self.issues = issues or []
        self.closed_body = closed_body
        self.comment_bodies = [WEEK_MARKER] if comments is None else comments
        self.created = []
        self.updated = []
        self.comments = []
        self.closed = []

    def list_issues(self):
        return self.issues

    def list_comment_bodies(self, number):
        return self.comment_bodies

    def create_issue(self, title, body):
        self.created.append((title, body))
        return 9

    def latest_closed_body(self):
        return self.closed_body

    def update_issue(self, number, title, body):
        self.updated.append((number, title, body))

    def comment(self, number, text):
        self.comments.append((number, text))

    def close_issue(self, number):
        self.closed.append(number)


def _junit(path: Path, cases):
    """cases: (classname, name, kind) with kind in pass|fail|error|skip|xpass."""
    items = []
    for classname, name, kind in cases:
        inner = {
            "pass": "",
            "fail": '<failure message="boom">x</failure>',
            "error": '<error message="boom">x</error>',
            "skip": '<skipped message="xfail"/>',
            "xpass": '<failure message="[XPASS(strict)] why">x</failure>',
        }[kind]
        items.append(f'<testcase classname="{classname}" name="{name}">{inner}</testcase>')
    path.write_text(f'<testsuites><testsuite>{"".join(items)}</testsuite></testsuites>', encoding="utf-8")


def _body(failing, first_seen=None, known=KNOWN):
    return srr.render_body(failing, known, "o/r", "100", "b" * 40, first_seen or {}, TODAY)


def _issue_with(failing, first_seen=None, number=7):
    return _issue(_body(failing, first_seen), number=number)


def _state(client):
    return srr.parse_state(client.updated[-1][2])


def _run(client, failing, steps=ALL_STEPS, known=KNOWN, **extra):
    return srr.run_report(client, failing, steps, known, unmeasured=extra.pop("unmeasured", None), **{**KW, **extra})


REPO_ROOT = Path(__file__).resolve().parents[3]
MAPPED = "tests.perf.test_perf_combat::test_a"
REAL_KNOWN_REDS = Path(srr.__file__).with_name("slow_known_reds.yaml")
CORPUS = "tests.unit.worldassembly.test_corpus_diversity::test_"


# ── NEW / FIXED / unchanged / closed / first run ─────────────────────────────────────────────


def test_seeded_new_failure_yields_a_new_comment_with_the_test_id():
    previous = {MAPPED: "slow tests"}
    client = FakeClient([_issue_with(previous)])
    result = _run(client, {**previous, "tests.unit.x::test_seeded": "slow tests"})
    assert len(client.comments) == 2  # the NEW line, and the unowned id's ticket block in a comment of its own
    [text] = [t for _, t in client.comments if t.startswith("NEW: ")]
    assert "tests.unit.x::test_seeded" in text
    assert "111" in text and "a" * 40 in text
    [blocks] = [t for _, t in client.comments if slow_new_red.MARKER in t]
    assert [b["test_id"] for b in slow_new_red.parse_blocks(blocks)] == ["tests.unit.x::test_seeded"]
    assert result.exit_code == 1  # that new id matches no entry: UNOWNED


def test_a_new_mapped_red_comments_but_does_not_fail_the_job():
    previous = {MAPPED: "slow tests"}
    client = FakeClient([_issue_with(previous)])
    result = _run(client, {**previous, "tests.perf.test_perf_combat::test_b": "slow tests"})
    assert client.comments[0][1].startswith("NEW: ")
    assert result.exit_code == 0 and result.reasons == []


def test_unchanged_set_posts_no_comment_but_refreshes_last_seen():
    previous = {MAPPED: "slow tests"}
    client = FakeClient([_issue_with(previous)])
    result = _run(client, dict(previous))
    assert client.comments == []
    assert len(client.updated) == 1 and "Last seen: run [111]" in client.updated[0][2]
    assert "unchanged" in result.message


def test_fixed_test_yields_a_fixed_comment():
    previous = {MAPPED: "slow tests", "tests.perf.test_perf_combat::test_b": "slow tests"}
    client = FakeClient([_issue_with(previous)])
    _run(client, {MAPPED: "slow tests"})
    assert len(client.comments) == 1
    assert client.comments[0][1].startswith("FIXED: ") and "test_b" in client.comments[0][1]
    assert client.closed == []


def test_empty_set_closes_the_issue():
    client = FakeClient([_issue_with({MAPPED: "slow tests"})])
    result = _run(client, {})
    assert client.closed == [7]
    assert "FIXED" in client.comments[0][1]
    assert result.exit_code == 0


def test_first_run_creates_the_issue_with_the_full_set_and_posts_no_comments():
    client = FakeClient([])
    failing = {f"tests.perf.test_perf_combat::t{i}": "slow tests" for i in range(16)}
    result = _run(client, failing)
    assert client.comments == []
    assert len(client.created) == 1
    title, body = client.created[0]
    assert title == "Slow regression: 16 failing on main"
    assert srr.TRACKER_MARKER in body
    assert srr.parse_state(body)["failing"] == failing
    assert result.exit_code == 0


def test_nothing_failing_and_no_issue_does_nothing():
    client = FakeClient([])
    result = _run(client, {})
    assert client.created == [] and client.comments == [] and client.closed == []
    assert result.exit_code == 0


# ── known-reds mapping ───────────────────────────────────────────────────────────────────────


def test_unmapped_red_is_flagged_unowned_and_mapped_red_names_its_ticket():
    body = _body({MAPPED: "slow tests", "tests.other::test_b": "slow tests"})
    assert "`TCK-PERF`" in body
    line = next(line for line in body.splitlines() if "tests.other::test_b" in line and line.startswith("- ["))
    assert "**UNOWNED**" in line


def test_mapping_that_is_not_failing_is_listed_as_stale_not_an_error():
    body = _body({MAPPED: "slow tests"})
    assert "Stale mappings" in body and "`tests.regression.test_gone*` — `TCK-GONE`" in body


def test_the_real_known_reds_file_is_loadable_and_lints_clean():
    known = srr.load_known_reds(REAL_KNOWN_REDS)
    assert known
    assert srr.lint_known_reds(known) == []


@pytest.mark.parametrize(
    "anchor",
    [
        "urban_political_seed123_1000t_social_economy",
        # urban_political_seed123_1000t_social_economy: known-red entry removed 2026-12-09 (U7, TCK-20261207-SUBJECTS-CHOOSE-FOOD-FROM-THEIR-KNOWN-PLACES,
        # owner #1045 7551489695 / 7554399831): no yaml entry may quietly re-own it; a new red is triaged to a ticket and any entry needs its own owner exemption.
        # frontier_marches_seed42_200t_narrative and frontier_extended_seed42_200t_narrative: moved by the due-goal-pass fix, owned by owner decision #1093 8017110746 (pinned below).
        # urban_political_seed42_1000t_social: owned again by owner decision #1093 7984251615 (R3b, pinned below).
        # The two entries formerly listed here: known-red entries retired 2026-12-12 (rpg-planner's ruling; both passed every nightly that ran them
        # from db574c48b to 6eea61b4c). A new red is triaged to a ticket, like any other.
    ],
)
def test_real_file_has_no_owner_for_a_corpus_anchor_after_the_baseline_v1_reanchor(anchor):
    # TCK-20261014-SIMQ-SINGLE-REANCHOR-ON-BASELINE-V1 retired the family entries and the corpus catch-all: a corpus anchor red again is UNOWNED, unless it is owned as
    # `kind: flaky`. Owner ruling #715 7090968271 (TCK-20261123-FOUR-CORPUS-GRADE-STABILITY-GUARDS-PASS-AND-FAIL-ON-THE-SAME-SHA-GET-FLAKY-ENTRIES): a guard that passes and fails on
    # the same sha is owned as flaky; a broken-kind owner (a standing red) still fails here.
    known = srr.load_known_reds(REAL_KNOWN_REDS)
    owner = srr.owner_of(f"{CORPUS}{anchor}_grade_stability", known)
    assert owner is None or owner["kind"] == "flaky"


# Retired at the combined re-anchor (TCK-20261212-ONE-COMBINED-SIMQ-RE-ANCHOR-OF-ALL-PILLARS-WITH-SURVIVAL, rpg-planner): all eight passed on the re-anchored head.
RETIRED_AT_THE_COMBINED_REANCHOR = (
    "hero_guild_routing_seed42_1000t_cognition",
    "urban_political_selfmodel_probe_seed42_200t_social_world",
    # generated_frontier_3_42_seed123_200t_combat_narrative: moved by the due-goal-pass fix, owned by owner decision #1093 8017110746 (pinned below).
    # frontier_extended_seed123_200t_combat_progression_narrative: moved by the level-up change (#1316), owned by owner decision #1093 8037963020 (pinned below).
    # simq_routing_test_seed42_500t_cognition and _1000t_cognition: red again on main, owned by owner exemption #1093 7897963334 (pinned below).
    # urban_political_seed123_500t_cognition: moved by R3b, owned by owner decision #1093 7984251615 (pinned below).
    "unit_selfmodel_pilot_seed42_1000t_cognition_economy_narrative",
)


@pytest.mark.parametrize("guard", RETIRED_AT_THE_COMBINED_REANCHOR)
def test_real_file_no_longer_owns_a_corpus_guard_retired_at_the_combined_reanchor(guard):
    known = srr.load_known_reds(REAL_KNOWN_REDS)
    assert srr.owner_of(f"{CORPUS}{guard}_grade_stability", known) is None


HELD_V1_KEYS = {
    "test_grade_within_anchor_band": ("hero_guild_routing_seed42_500t", "simq_routing_test_seed42_500t", "urban_political_seed456_500t", "wilderness_survival_seed123_200t",
                                        "generated_frontier_3_42_seed42_200t", "simq_scale_stress_seed42_seed42_200t", "hero_guild_routing_seed123_500t", "simq_routing_test_seed123_500t", "frontier_marches_seed123_200t"),
    "test_grade_within_anchor_band_long_run": ("hero_guild_routing_seed42_1000t", "simq_routing_test_seed42_1000t", "urban_political_seed456_1000t"),
}


@pytest.mark.parametrize("test_name, key", [(t, k) for t, keys in HELD_V1_KEYS.items() for k in keys])
def test_real_file_no_longer_owns_a_held_v1_anchor_band_key(test_name, key):
    # Retired at their 2026-11-29 expiry (TCK-20261123-RETIRE-THE-HELD-ROW-ENTRIES-THAT-OWN-ONLY-SKIPPED-ANCHOR-BAND-TESTS): these tests never run in the slow job.
    known = srr.load_known_reds(REAL_KNOWN_REDS)
    assert srr.owner_of(f"tests.simulation_quality.test_grade_regression::{test_name}[{key}]", known) is None


def test_real_file_no_longer_owns_the_arena_tests_whose_gold_assertions_were_fixed():
    known = srr.load_known_reds(REAL_KNOWN_REDS)
    for test_id in (
        "tests.arena.test_arena_quests::test_arena_quest_progression_paid_by_a_funded_treasury",
        "tests.arena.test_arena_regional_control::test_arena_regional_control",
        "tests.arena.test_arena_regional_control::test_arena_conquest_and_debuff",
    ):
        assert srr.owner_of(test_id, known) is None


@pytest.mark.parametrize("ticks", ["500t", "1000t"])
def test_real_file_owns_the_routing_cognition_guards_only_by_their_owner_exemption(ticks):
    # Owner #1093 7897963334 (2026-12-21) approved a broken-kind entry for these two retired guards, each matched by its exact id.
    known = srr.load_known_reds(REAL_KNOWN_REDS)
    owner = srr.owner_of(f"{CORPUS}simq_routing_test_seed42_{ticks}_cognition_grade_stability", known)
    assert owner is not None and owner["kind"] == "broken" and "7897963334" in owner["note"]
    assert owner["ticket"] == "TCK-20261221-SIMQ-ROUTING-COGNITION-SCORES-FROM-THREE-EVENTS-AND-TURNS-THE-CORPUS-DIVERSITY-SLOW-TEST-RED"
    assert srr.owner_of(f"{CORPUS}simq_routing_test_seed123_{ticks}_cognition_grade_stability", known) is None


@pytest.mark.parametrize("guard", ["urban_political_seed123_500t_cognition", "urban_political_seed42_1000t_social", "frontier_living_world_seed123_200t_combat_narrative"])
def test_real_file_owns_the_guards_moved_by_r3b_only_by_their_exact_owner_approved_entry(guard):
    # Owner #1093 7984251615 (2026-12-23): broken-kind entries until the one SimQ re-pin on main.
    known = srr.load_known_reds(REAL_KNOWN_REDS)
    test_id = f"{CORPUS}{guard}_grade_stability"
    owner = srr.owner_of(test_id, known)
    assert owner is not None and owner["match"] == test_id and owner["kind"] == "broken" and "7984251615" in owner["note"]
    assert owner["ticket"] == "TCK-20261223-SIMQ-PINS-ARE-RE-MEASURED-ONCE-ON-MAIN-AFTER-THE-ITEM-8-LANDING-CHAIN"


@pytest.mark.parametrize("guard", ["urban_political_seed123_1000t_social_economy", "urban_political_seed123_500t_social", "frontier_living_world_seed42_200t_combat_narrative"])
def test_the_r3b_entries_own_no_neighbouring_guard(guard):
    assert srr.owner_of(f"{CORPUS}{guard}_grade_stability", srr.load_known_reds(REAL_KNOWN_REDS)) is None


@pytest.mark.parametrize("test_id", [
    "tests.perf.test_perf_movement::test_perf_movement[5000]",
    "tests.perf.test_perf_passive_scaling::test_perf_passive_scaling[5000]",
    "tests.perf.test_perf_strategic::test_perf_strategic[1000]",
])
def test_real_file_still_owns_each_parked_perf_test_that_fails(test_id):
    owner = srr.owner_of(test_id, srr.load_known_reds(REAL_KNOWN_REDS))
    assert owner is not None and owner["ticket"] == "TCK-20261101-PERF-BENCH-KNOWN-REDS-PARKED-DURING-THE-PAUSE"


@pytest.mark.parametrize("test_id", [
    "tests.perf.test_perf_movement::test_perf_movement[1000]",
    "tests.perf.test_perf_combat::test_perf_combat[500]",
    "tests.arena.test_arena_stress::test_arena_stress_50v50",
])
def test_real_file_no_longer_owns_the_parked_perf_tests_that_pass(test_id):
    assert srr.owner_of(test_id, srr.load_known_reds(REAL_KNOWN_REDS)) is None


@pytest.mark.parametrize("guard", ["generated_frontier_3_42_seed123_200t_combat_narrative", "frontier_extended_seed42_200t_narrative", "frontier_marches_seed42_200t_narrative"])
def test_real_file_owns_the_guards_moved_by_the_due_goal_pass_fix_only_by_their_exact_owner_approved_entry(guard):
    # Owner #1093 8017110746 (2026-12-24): broken-kind entries until the one SimQ re-pin on main.
    known = srr.load_known_reds(REAL_KNOWN_REDS)
    test_id = f"{CORPUS}{guard}_grade_stability"
    owner = srr.owner_of(test_id, known)
    assert owner is not None and owner["match"] == test_id and owner["kind"] == "broken" and "8017110746" in owner["note"]
    assert owner["ticket"] == "TCK-20261223-SIMQ-PINS-ARE-RE-MEASURED-ONCE-ON-MAIN-AFTER-THE-ITEM-8-LANDING-CHAIN"


def test_real_file_owns_the_guard_moved_by_the_level_up_change_only_by_its_exact_owner_approved_entry():
    # Owner #1093 8037963020: a broken-kind entry until the one SimQ re-pin on main. It owns the drift failures only.
    known = srr.load_known_reds(REAL_KNOWN_REDS)
    test_id = f"{CORPUS}frontier_extended_seed123_200t_combat_progression_narrative_grade_stability"
    owner = srr.owner_of(test_id, known)
    assert owner is not None and owner["match"] == test_id and owner["kind"] == "broken" and "8037963020" in owner["note"]
    assert owner["ticket"] == "TCK-20261223-SIMQ-PINS-ARE-RE-MEASURED-ONCE-ON-MAIN-AFTER-THE-ITEM-8-LANDING-CHAIN"
    for header in ("drifted beyond anchor band", "drifted beyond evidence-derived score tolerance"):
        assert srr.owner_of(test_id, known, message=f"w -- {header}: COMBAT") is owner
        for other in ("contract failure", "threshold changed"):
            assert srr.owner_of(test_id, known, message=f"w -- {header}: COMBAT: {other}") is None


@pytest.mark.parametrize("name", ["frontier_living_world_seed42_200t_social_grade_stability", "generated_frontier_3_42_extended_population_stability"])
def test_the_due_goal_pass_entries_own_no_neighbouring_guard(name):
    assert srr.owner_of(f"{CORPUS}{name}", srr.load_known_reds(REAL_KNOWN_REDS)) is None


def test_real_file_has_no_corpus_catch_all_any_more():
    known = srr.load_known_reds(REAL_KNOWN_REDS)
    assert not [e for e in known if e["match"] == "tests.unit.worldassembly.test_corpus_diversity*"]


def test_lint_rejects_a_bracket_because_fnmatch_reads_it_as_a_character_class():
    exact = "tests.perf.test_perf_movement::test_x[5000]"
    assert srr.owner_of(exact, [_entry(exact)]) is None  # why: the exact id does not match itself
    problems = srr.lint_known_reds([_entry(exact)])
    assert any("'[' is a character class" in p for p in problems), problems
    assert srr.lint_known_reds([_entry("tests.perf.test_perf_movement::test_x?5000?")]) == []


def test_lint_rejects_a_catch_all_placed_before_a_narrower_entry():
    entries = [_entry("tests.unit.x*", "TCK-ALL"), _entry("tests.unit.x::test_one", "TCK-ONE")]
    problems = srr.lint_known_reds(entries)
    assert any("tests.unit.x::test_one: shadowed by the earlier entry 'tests.unit.x*'" in p for p in problems), problems
    assert srr.lint_known_reds(list(reversed(entries))) == []


@pytest.mark.parametrize(
    "mutate, expected",
    [
        (lambda e: e.pop("owner"), "missing owner"),
        (lambda e: e.pop("ticket"), "missing ticket"),
        (lambda e: e.update(expires_on="2026-13-40"), "not an ISO date"),
        (lambda e: e.update(added_on="yesterday"), "not an ISO date"),
        (lambda e: e.update(expires_on="2026-09-01", added_on="2026-10-01"), "expires_on is before added_on"),
        (lambda e: e.update(kind="sometimes"), "kind must be one of"),
    ],
)
def test_lint_rejects_a_bad_entry(mutate, expected):
    entry = _entry("tests.x*")
    mutate(entry)
    problems = srr.lint_known_reds([entry])
    assert any(expected in p for p in problems), problems


def test_expired_entry_lists_under_expired_and_its_failing_tests_count_as_red():
    failing = {"tests.old.test_expired::test_a": "slow tests"}
    body = _body(failing)
    assert "### EXPIRED" in body and "tests.old.test_expired::test_a" in body
    client = FakeClient([_issue_with(failing)])
    result = _run(client, failing)
    assert result.exit_code == 1
    assert any("EXPIRED" in r for r in result.reasons)


def test_an_entry_on_its_expiry_date_is_still_in_date():
    known = [_entry("tests.x*", expires=TODAY.isoformat())]
    assert srr.classify({"tests.x::t": "slow tests"}, known, TODAY) == ([], [])


# ── JUnit parsing and carry-over ─────────────────────────────────────────────────────────────


def test_junit_failure_error_and_strict_xpass_are_red_but_skip_xfail_and_pass_are_not(tmp_path):
    _junit(tmp_path / "slow_tests.xml", [
        ("c", "t_fail", "fail"), ("c", "t_error", "error"), ("c", "t_xpass", "xpass"),
        ("c", "t_skip", "skip"), ("c", "t_ok", "pass"),
    ])
    failing, seen, _measured = srr.parse_junit_dir(tmp_path)
    assert sorted(failing) == ["c::t_error", "c::t_fail", "c::t_xpass"]
    assert seen == {"slow tests"}
    assert set(failing.values()) == {"slow tests"}


def test_per_invocation_corpus_files_map_to_one_step(tmp_path):
    _junit(tmp_path / "corpus_1.xml", [("w", "a", "fail")])
    _junit(tmp_path / "corpus_2.xml", [("w", "b", "pass")])
    _junit(tmp_path / "legacy_regression.xml", [("l", "c", "fail")])
    failing, seen, _measured = srr.parse_junit_dir(tmp_path)
    assert failing == {"w::a": "corpus diversity", "l::c": "legacy regression"}
    assert seen == {"corpus diversity", "legacy regression"}


def test_missing_step_carries_its_failures_over_never_closes_the_issue_and_is_red():
    previous = {"tests.perf.test_perf_combat::a": "corpus diversity", "tests.perf.test_perf_combat::b": "slow tests"}
    client = FakeClient([_issue_with(previous)])
    result = _run(client, {}, steps={"slow tests", "legacy regression"})
    assert client.closed == []
    assert _state(client)["failing"] == {"tests.perf.test_perf_combat::a": "corpus diversity"}
    assert "FIXED: `tests.perf.test_perf_combat::b`" in client.comments[0][1]
    assert "corpus diversity" in client.comments[0][1]
    assert result.exit_code == 1 and any("no JUnit result" in r for r in result.reasons)


def test_truncated_junit_file_counts_as_a_missing_step(tmp_path):
    (tmp_path / "slow_tests.xml").write_text("<testsuites><testsuite>", encoding="utf-8")
    failing, seen, _measured = srr.parse_junit_dir(tmp_path)
    assert failing == {} and seen == set()


def test_unreadable_state_block_refreshes_without_comments():
    client = FakeClient([_issue(srr.TRACKER_MARKER + "\nsomeone edited this by hand")])
    _run(client, {MAPPED: "slow tests"})
    assert client.comments == [] and len(client.updated) == 1


def test_expected_node_ids_map_to_junit_ids():
    assert srr.node_to_junit_id("tests/unit/worldassembly/test_corpus_diversity.py::test_a") == (
        "tests.unit.worldassembly.test_corpus_diversity::test_a"
    )
    assert srr.node_to_junit_id("tests/x/test_y.py::TestC::test_f[p-1]") == "tests.x.test_y.TestC::test_f[p-1]"


def test_expected_anchor_without_a_result_is_neither_fixed_nor_dropped(tmp_path):
    """3 expected anchors, 2 XMLs written; the third (red in the issue) has no result this run."""
    mod = "tests/unit/worldassembly/test_corpus_diversity.py"
    (tmp_path / "corpus_expected.txt").write_text("\n".join(f"{mod}::test_{n}" for n in "abc") + "\n", encoding="utf-8")
    cls = "tests.unit.worldassembly.test_corpus_diversity"
    _junit(tmp_path / "corpus_1.xml", [(cls, "test_a", "pass")])
    _junit(tmp_path / "corpus_2.xml", [(cls, "test_b", "fail")])
    failing, seen, measured = srr.parse_junit_dir(tmp_path)
    unmeasured = srr.load_expected_ids(tmp_path) - measured
    assert unmeasured == {f"{cls}::test_c"}

    known = [_entry("tests.unit.worldassembly.test_corpus_diversity*", "TCK-C", kind="flaky")]
    previous = {f"{cls}::test_b": "corpus diversity", f"{cls}::test_c": "corpus diversity"}
    client = FakeClient([_issue(_body(previous, known=known))])
    result = _run(client, failing, known=known, unmeasured=unmeasured)
    assert client.comments == []  # nothing new, nothing FIXED
    assert _state(client)["failing"] == previous  # test_c carried over, not dropped
    assert client.closed == []
    assert result.exit_code == 1 and any("no result" in r for r in result.reasons)


def test_unmeasured_ids_keep_an_otherwise_empty_issue_open():
    previous = {"tests.perf.test_perf_combat::c": "corpus diversity"}
    client = FakeClient([_issue_with(previous)])
    _run(client, {}, unmeasured={"tests.perf.test_perf_combat::c"})
    assert client.closed == [] and _state(client)["failing"] == previous


# ── rank 1: tracker selection ────────────────────────────────────────────────────────────────


def test_a_human_created_labelled_issue_is_ignored():
    human = _issue(_body({MAPPED: "slow tests"}) , user="a-human")
    client = FakeClient([human])
    _run(client, {MAPPED: "slow tests"})
    assert len(client.created) == 1 and client.updated == []  # a new tracker, the human issue untouched


def test_an_issue_without_the_label_is_ignored():
    client = FakeClient([_issue(_body({MAPPED: "slow tests"}), labels=("other",))])
    _run(client, {MAPPED: "slow tests"})
    assert len(client.created) == 1


def test_two_marked_bot_issues_are_an_error():
    client = FakeClient([_issue_with({MAPPED: "slow tests"}, number=1), _issue_with({MAPPED: "slow tests"}, number=2)])
    with pytest.raises(srr.TrackerError, match="#1, #2"):
        _run(client, {MAPPED: "slow tests"})


def test_an_unmarked_bot_issue_is_not_a_tracker():
    # The legacy-adoption path is gone (issue #390 carries the marker since run 37604139091): a bot-created,
    # labelled issue with a state block but no marker is ignored, and a marked tracker is created instead.
    unmarked = _body({MAPPED: "slow tests"}).replace(srr.TRACKER_MARKER + "\n", "")
    assert srr.TRACKER_MARKER not in unmarked and srr.parse_state(unmarked) is not None
    client = FakeClient([_issue(unmarked, number=390)])
    result = _run(client, {MAPPED: "slow tests"})
    assert client.updated == [] and len(client.created) == 1
    assert srr.TRACKER_MARKER in client.created[0][1]
    assert not result.warnings


def test_the_marked_issue_is_chosen_and_an_unmarked_one_beside_it_is_left_alone():
    unmarked = _body({MAPPED: "slow tests"}).replace(srr.TRACKER_MARKER + "\n", "")
    client = FakeClient([_issue(unmarked, number=1), _issue_with({MAPPED: "slow tests"}, number=2)])
    result = _run(client, {MAPPED: "slow tests"})
    assert [u[0] for u in client.updated] == [2] and client.created == []
    assert not result.warnings


# ── rank 3: digest and first_seen ────────────────────────────────────────────────────────────


def test_digest_is_posted_once_per_iso_week():
    previous = {MAPPED: "slow tests"}
    seen = {MAPPED: "2026-10-07T01:00:00+00:00"}
    client = FakeClient([_issue_with(previous, seen)], comments=[])
    _run(client, dict(previous))
    digests = [c for c in client.comments if WEEK_MARKER in c[1]]
    assert len(digests) == 1
    text = digests[0][1]
    assert "TCK-PERF" in text and "perf-owner" in text and "tracked since" in text and MAPPED in text

    again = FakeClient([_issue_with(previous, seen)], comments=[text])
    _run(again, dict(previous))
    assert [c for c in again.comments if "slow-regression-digest" in c[1]] == []


def test_digest_is_posted_again_in_the_next_week():
    previous = {MAPPED: "slow tests"}
    next_monday = dt.datetime(2026, 10, 12, 3, 0, tzinfo=dt.timezone.utc)
    client = FakeClient([_issue_with(previous)], comments=[WEEK_MARKER])
    srr.run_report(client, dict(previous), ALL_STEPS, KNOWN, "o/r", "112", "c" * 40, today=next_monday.date(), now=next_monday)
    assert any(srr.DIGEST_MARKER_FMT.format(week="2026-W42") in c[1] for c in client.comments)


def test_digest_flags_unowned_and_expired_rows():
    failing = {"tests.old.test_expired::t": "slow tests", "tests.other::u": "slow tests"}
    text = srr.render_digest(failing, KNOWN, {}, TODAY, "2026-W41")
    assert "EXPIRED" in text and "UNOWNED" in text


def test_first_seen_is_carried_forward_and_new_ids_get_the_run_time():
    previous = {MAPPED: "slow tests"}
    seen = {MAPPED: "2026-10-01T00:00:00+00:00"}
    client = FakeClient([_issue_with(previous, seen)])
    failing = {**previous, "tests.perf.test_perf_combat::new": "slow tests"}
    _run(client, failing)
    first_seen = _state(client)["first_seen"]
    assert first_seen[MAPPED] == "2026-10-01T00:00:00+00:00"
    assert first_seen["tests.perf.test_perf_combat::new"] == NOW.isoformat()


def test_a_state_without_first_seen_is_seeded_from_the_issues_created_at():
    previous = {MAPPED: "slow tests"}
    old_style = srr.TRACKER_MARKER + "\n```json\n" + '{"failing": {"%s": "slow tests"}}' % MAPPED + "\n```"
    client = FakeClient([_issue(old_style, created_at="2026-10-07T00:25:00+00:00")])
    _run(client, {**previous, "tests.perf.test_perf_combat::new": "slow tests"})
    first_seen = _state(client)["first_seen"]
    assert first_seen[MAPPED] == "2026-10-07T00:25:00+00:00"
    assert first_seen["tests.perf.test_perf_combat::new"] == NOW.isoformat()


# ── rank 4: exit semantics ───────────────────────────────────────────────────────────────────


def test_every_red_mapped_and_in_date_is_a_green_run_even_though_a_step_failed():
    """The job conclusion comes from the reporter: step outcomes are 'failure' (continue-on-error), the verdict is not."""
    failing = {MAPPED: "slow tests", "tests.perf.test_perf_combat::b": "slow tests"}
    client = FakeClient([_issue_with(failing)])
    result = _run(client, dict(failing))
    assert result.exit_code == 0 and result.reasons == []


def test_a_first_appearance_unowned_red_fails_the_run():
    client = FakeClient([])
    result = _run(client, {"tests.brand.new::t": "slow tests"})
    assert client.created and result.exit_code == 1
    assert any("UNOWNED" in r for r in result.reasons)


class RaisingClient(FakeClient):
    def list_issues(self):
        raise subprocess.CalledProcessError(1, ["gh"], stderr="HTTP 403: Resource not accessible by integration")


def _main(tmp_path, factory, extra=()):
    return srr.main(
        ["--junit-dir", str(tmp_path), "--repo", "o/r", "--run-id", "1", "--sha", "a" * 40, *extra],
        client_factory=factory,
    )


def test_a_github_error_is_not_swallowed(tmp_path, capsys):
    _junit(tmp_path / "slow_tests.xml", [("c", "t", "fail")])
    code = _main(tmp_path, lambda repo: RaisingClient())
    out = capsys.readouterr().out
    assert code == 1
    assert out.startswith("::error title=slow_regression_report::") and "HTTP 403" in out


def test_main_reports_an_ambiguous_tracker_as_an_error(tmp_path, capsys):
    _junit(tmp_path / "slow_tests.xml", [("c", "t", "fail")])
    two = FakeClient([_issue_with({"c::t": "slow tests"}, number=1), _issue_with({"c::t": "slow tests"}, number=2)])
    assert _main(tmp_path, lambda repo: two) == 1
    assert "::error title=slow_regression_report::more than one open tracker" in capsys.readouterr().out


def test_main_exits_zero_when_every_step_ran_and_nothing_fails(tmp_path, capsys):
    for name in ("corpus_1", "slow_tests", "legacy_regression"):
        _junit(tmp_path / f"{name}.xml", [("c", "t", "pass")])
    assert _main(tmp_path, lambda repo: FakeClient([])) == 0


def test_main_fails_on_a_lint_problem_in_the_known_reds_file(tmp_path, capsys):
    bad = tmp_path / "known.yaml"
    bad.write_text("known_reds:\n  - match: 'x*'\n    ticket: TCK-1\n", encoding="utf-8")
    _junit(tmp_path / "slow_tests.xml", [("c", "t", "pass")])
    code = _main(tmp_path, lambda repo: FakeClient([]), extra=["--known-reds", str(bad)])
    assert code == 1 and "::error title=slow_known_reds::" in capsys.readouterr().out


@pytest.mark.parametrize(
    "test_id",
    [
        "population_stability[frontier_marches]",
        "population_stability[urban_political]",
        "generated_frontier_3_42_extended_population_stability",
    ],
)
def test_real_file_no_longer_owns_a_population_stability_test(test_id):
    # Retired after expiring on 2026-11-04 (TCK-20261129-SLOW-KNOWN-REDS-RETIRE-THE-THREE-EXPIRED-POPULATION-STABILITY-ENTRIES): a new failure reports as UNOWNED.
    known = srr.load_known_reds(REAL_KNOWN_REDS)
    assert srr.owner_of(f"{CORPUS}{test_id}", known) is None


# --- TCK-20261205-A-SLOW-LANE-RED-ANNOTATION-CARRIES-EVERY-DRIFTED-PILLAR-NOT-A-TRUNCATED-MESSAGE ---
# Run 47387037946's UNOWNED annotation said "6 failing" and named 5: every id is now named, split across annotations if long.

SIX_UNOWNED = {
    "tests.arena.test_arena_quests::test_arena_quest_progression_paid_by_a_funded_treasury": "slow tests",
    "tests.integration.scenarios.test_demographics::test_population_pressure_region_responds_to_real_births": "slow tests",
    "tests.unit.worldassembly.test_corpus_diversity::test_simq_routing_test_seed42_1000t_cognition_grade_stability": "corpus diversity",
    "tests.unit.worldassembly.test_corpus_diversity::test_simq_routing_test_seed42_500t_cognition_grade_stability": "corpus diversity",
    "tests.unit.worldassembly.test_corpus_diversity::test_unit_selfmodel_pilot_seed42_1000t_cognition_economy_narrative_grade_stability": "corpus diversity",
    "tests.unit.worldassembly.test_corpus_diversity::test_urban_political_seed123_500t_cognition_grade_stability": "corpus diversity",
}


def test_an_unowned_reason_names_all_six_tests_not_the_first_five():
    result = _run(FakeClient([]), dict(SIX_UNOWNED))
    assert result.exit_code == 1
    unowned = [r for r in result.reasons if "UNOWNED" in r]
    assert unowned == [r for r in unowned if r.startswith("6 failing test(s) with no known-reds entry (UNOWNED)")]
    named = "".join(unowned)
    for test_id in SIX_UNOWNED:
        assert test_id in named, test_id


def test_named_reasons_split_a_long_list_into_parts_naming_each_id_once():
    ids = [f"tests.t{i}::test_{'x' * 40}" for i in range(12)]
    parts = srr.named_reasons("12 failing test(s) under an EXPIRED entry", ids, max_chars=200)
    assert len(parts) > 1
    assert all(len(p) <= 200 for p in parts)
    assert [p.split(": ", 1)[0] for p in parts] == [f"12 failing test(s) under an EXPIRED entry (part {i}/{len(parts)})" for i in range(1, len(parts) + 1)]
    named = [t for p in parts for t in p.split(": ", 1)[1].split(", ")]
    assert named == ids


def test_named_reasons_keep_one_unsplit_reason_when_it_fits():
    assert srr.named_reasons("2 failing test(s) under an EXPIRED entry", ["a::b", "c::d"]) == ["2 failing test(s) under an EXPIRED entry: a::b, c::d"]


def test_an_expired_reason_names_every_test(tmp_path):
    expired = {f"tests.old.t{i}::test_x": "slow tests" for i in range(7)}
    known = [_entry("tests.old.*", expires="2026-01-01")]
    result = _run(FakeClient([]), dict(expired), known=known)
    named = "".join(r for r in result.reasons if "EXPIRED" in r)
    assert all(test_id in named for test_id in expired)


# ── new unowned reds (TCK-20261208-A-NEW-UNOWNED-SLOW-RED-BECOMES-A-ROUTED-TICKET-DRAFT) ──


def _new_red_blocks(client):
    return [b for _, text in client.comments for b in slow_new_red.parse_blocks(text)]


def _tracked(failing, measured_sha=None, unmeasured=None):
    measured_sha = measured_sha or {step: "c" * 40 for step in ALL_STEPS}
    return _issue(srr.render_body(failing, KNOWN, "o/r", "99", "c" * 40, {}, TODAY, measured_sha, unmeasured))


def test_one_block_for_each_new_unowned_id_and_none_for_owned_or_already_listed_ones():
    old, new, other = (f"tests.perf.test_perf_economy::{n}" for n in ("old", "new", "other"))
    client = FakeClient([_tracked({old: "slow tests"})])
    _run(client, {old: "slow tests", new: "slow tests", other: "legacy regression", MAPPED: "slow tests"},
         messages={new: "assert 1 == 2\n@someone"})
    blocks = _new_red_blocks(client)
    assert [b["test_id"] for b in blocks] == sorted([new, other])
    first = blocks[0]
    assert (first["last_green_sha"], first["first_red_sha"]) == ("c" * 40, "a" * 40)
    assert first["compare_url"] == f"https://github.com/o/r/compare/{'c' * 40}...{'a' * 40}"
    assert first["message"] == ["assert 1 == 2", "@someone"]


def test_a_message_and_its_at_sign_stay_inside_a_code_fence():
    test_id = "tests.perf.test_perf_economy::new"
    client = FakeClient([_tracked({})])
    _run(client, {test_id: "slow tests"}, messages={test_id: "```\n@someone"})
    text = next(t for _, t in client.comments if slow_new_red.MARKER in t)
    outside = re.sub(r"^```json\n.*?\n```$", "", text, flags=re.S | re.M)
    assert "@someone" not in outside and test_id not in outside
    assert [line for line in text.splitlines() if line.startswith("```")] == ["```json", "```"]


@pytest.mark.parametrize("state", [{"unmeasured": True}, {"unmeasured": False}])
def test_last_green_is_unknown_for_an_unmeasured_id_and_for_a_state_without_a_sha(state):
    test_id = "tests.perf.test_perf_economy::new"
    if state["unmeasured"]:
        issue = _tracked({}, unmeasured={test_id})
    else:
        issue = _issue(_body({}))
    client = FakeClient([issue])
    _run(client, {test_id: "slow tests"})
    assert [b["last_green_sha"] for b in _new_red_blocks(client)] == [None]


def test_the_state_keeps_the_sha_of_a_step_that_did_not_run():
    client = FakeClient([_tracked({})])
    _run(client, {}, steps=ALL_STEPS - {"legacy regression"}, unmeasured={"a.b::c"})
    state = _state(client) if client.updated else srr.parse_state(client.created[0][1])
    assert state["measured_sha"]["legacy regression"] == "c" * 40
    assert state["measured_sha"]["slow tests"] == "a" * 40
    assert state["unmeasured"] == ["a.b::c"]


def test_a_new_tracker_takes_last_green_from_the_closed_one():
    test_id = "tests.perf.test_perf_economy::new"
    closed = _tracked({})["body"]
    client = FakeClient([], closed_body=closed)
    _run(client, {test_id: "slow tests"})
    assert [(n, b["last_green_sha"]) for n, t in client.comments for b in slow_new_red.parse_blocks(t)] == [(9, "c" * 40)]


def test_many_blocks_split_into_comments_each_under_the_limit():
    blocks = [slow_new_red.build_block(f"x.y::t{i}", "slow tests", "o/r", "1", "b" * 40, None, "m" * 5000, REPO_ROOT)
              for i in range(60)]
    bodies = slow_new_red.render_comments(blocks, max_chars=20000)
    assert len(bodies) > 1 and all(len(b) <= 20000 for b in bodies)
    assert [b["test_id"] for body in bodies for b in slow_new_red.parse_blocks(body)] == [f"x.y::t{i}" for i in range(60)]
    assert blocks[0]["message"][-1] == "[cut; the rest is in the junit text]"


def test_failure_messages_are_read_from_the_step_files(tmp_path):
    _junit(tmp_path / "slow_tests.xml", [("a.b", "one", "fail"), ("a.b", "two", "pass")])
    assert srr.failure_messages(tmp_path) == {"a.b::one": "boom"}


def test_the_report_says_why_a_listed_test_is_unowned_and_judges_a_carried_red_by_name():
    test_id = "tests.perf.test_perf_combat::test_a"
    known = [{**KNOWN[0], "message_contains": ["drifted"]}]
    client = FakeClient([_issue_with({})])
    result = _run(client, {test_id: "slow tests"}, known=known, messages={test_id: "ZeroDivisionError: `x`"})
    body = client.updated[-1][2]
    assert "**UNOWNED** (listed for `TCK-PERF`" in body and "ZeroDivisionError: 'x'" in body
    assert result.exit_code == 1 and any(test_id in w and "ZeroDivisionError" in w for w in result.warnings)
    owned = FakeClient([_issue_with({})])
    assert _run(owned, {test_id: "slow tests"}, known=known, messages={test_id: "scores drifted"}).exit_code == 0
    carried = FakeClient([_issue_with({test_id: "slow tests"})])
    _run(carried, {}, steps=ALL_STEPS - {"slow tests"}, known=known, messages={})
    assert "**UNOWNED**" not in carried.updated[-1][2]


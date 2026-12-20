"""Behaviour kit (TCK-20261218-A-STANDARD-BEHAVIOUR-KIT-RUNS-BASE-AGAINST-HEAD-IN-ONE-COMMAND-WITH-ONE-REPORT): config, flags, preflight pieces, the pass rule, the parsers and the
rerun rule. The parsers are tested on a fixture cut from a real q94 section-1 output (tests/tools/fixtures/behaviour_kit/q94_section1/README.md)."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from tools.test_architecture.behaviour_kit import cleanup, config, preflight, report, rerun, runner, static_stage
from tools.test_architecture.behaviour_kit.model import FINDINGS, NOT_AUTOMATED, PASS, STOP, StageResult, exit_code

FIX = Path(__file__).parent / "fixtures" / "behaviour_kit" / "q94_section1"
GOOD = "a" * 40


def read(name: str) -> str:
    return (FIX / name).read_text(encoding="utf-8")


# ------------------------------------------------------------------------------------------------------------------------------ config
def test_the_default_config_is_valid_and_holds_rpg_planners_matrix():
    cfg = config.load()
    assert cfg.stages == ("static", "cells", "tests", "simq")
    assert cfg.worlds == ("crowded_frontier", "frontier_living_world", "urban_political")
    assert cfg.seeds == (42, 123, 456) and cfg.ticks == 7200
    assert (cfg.timing.seeds, cfg.timing.ticks, cfg.timing.repeats) == ((42,), 1000, 3)
    assert cfg.anchor_sample == () and re.fullmatch(r"[0-9a-f]{64}", cfg.sha256)


@pytest.mark.parametrize(
    "mutate, message",
    [
        (lambda d: d.update(stages=["static", "nope"]), "unknown stage"),
        (lambda d: d.update(stages=[]), "stages"),
        (lambda d: d.update(version=2), "version"),
        (lambda d: d.update(extra=1), "unknown key"),
        (lambda d: d["cells"].update(ticks=0), "cells.ticks"),
        (lambda d: d["cells"].update(seeds=[42, 42]), "duplicate"),
        (lambda d: d["cells"].update(seeds=["42"]), "cells.seeds"),
        (lambda d: d["cells"].update(worlds=[]), "cells.worlds"),
        (lambda d: d["cells"].pop("timing"), "cells.timing"),
        (lambda d: d["cells"]["timing"].update(repeats=-1), "repeats"),
        (lambda d: d.update(anchor_sample="k0"), "anchor_sample"),
    ],
)
def test_config_validation_names_the_bad_key(mutate, message):
    import yaml

    data = yaml.safe_load(config.DEFAULT_CONFIG.read_text(encoding="utf-8"))
    mutate(data)
    with pytest.raises(config.ConfigError, match=message):
        config.parse(yaml.safe_dump(data))


def test_a_config_that_is_not_a_mapping_is_refused():
    with pytest.raises(config.ConfigError):
        config.parse("- a\n- b\n")


# ------------------------------------------------------------------------------------------------------------------------------ flags
@pytest.mark.parametrize("bad", ["abc1234", "A" * 40, "a" * 39, "a" * 41, "HEAD", "main", ""])
def test_a_short_or_non_hex_sha_is_refused(bad):
    with pytest.raises(preflight.UsageError, match="40-character"):
        preflight.full_sha(bad, "--head")


def test_a_full_sha_is_accepted():
    assert preflight.full_sha(GOOD, "--base") == GOOD


@pytest.mark.parametrize("path", ["/tmp/kit", "/tmp", "/var/tmp/x/y", "relative/dir"])
def test_a_work_root_under_tmp_or_relative_is_refused(path):
    with pytest.raises(preflight.UsageError):
        preflight.check_work_root(Path(path), lambda p: 2)


def test_a_work_root_on_the_root_filesystem_is_refused_and_another_device_is_accepted():
    here = Path(__file__).parent  # exists and is not under /tmp on CI or on the host
    work = here / "nested" / "work"
    with pytest.raises(preflight.UsageError, match="root filesystem"):
        preflight.check_work_root(work, lambda p: 1)
    assert preflight.check_work_root(work, lambda p: 1 if str(p) == "/" else 7) == work


# ------------------------------------------------------------------------------------------------------------------------------ versions
LOCK = '[[package]]\nname = "mypy"\nversion = "2.4.1"\n\n[[package]]\nname = "pytest"\nversion = "9.2.0"\n\n[[package]]\nname = "ruff"\nversion = "0.9.0"\n'


def test_locked_versions_read_the_lock():
    assert preflight.locked_versions(LOCK) == {"mypy": "2.4.1", "pytest": "9.2.0", "ruff": "0.9.0"}


def test_matching_versions_are_no_stop_and_a_mismatch_on_either_side_is():
    ok = {"mypy": "2.4.1", "pytest": "9.2.0"}
    lock = preflight.locked_versions(LOCK)
    assert preflight.version_stops(ok, {"base": lock, "head": lock}) == []
    stops = preflight.version_stops({"mypy": "2.5.0", "pytest": "9.2.0"}, {"base": lock, "head": lock})
    assert len(stops) == 2 and all("mypy 2.5.0 installed but uv.lock" in s for s in stops)
    other = dict(lock, pytest="9.3.0")
    assert any("pytest" in s and "head" in s for s in preflight.version_stops(ok, {"base": lock, "head": other}))


def test_a_tool_missing_from_the_lock_is_a_stop():
    assert preflight.version_stops({"mypy": "2.4.1", "pytest": "9.2.0"}, {"head": {"mypy": "2.4.1"}})


def test_installed_versions_read_the_interpreters_answer_and_a_failure_is_an_error():
    seen = {}

    def ok(argv, cwd):
        seen["argv"] = list(argv)
        return 0, 'noise\n{"mypy": "2.4.1", "pytest": "9.2.0"}\n'

    assert preflight.installed_versions("py", ok)["mypy"] == "2.4.1" and seen["argv"][:3] == ["py", "-I", "-B"]
    with pytest.raises(RuntimeError):
        preflight.installed_versions("py", lambda argv, cwd: (1, "boom"))


def test_the_host_gate_rc_is_passed_through_and_the_script_comes_from_the_caller(tmp_path):
    gate = tmp_path / "gate.sh"
    gate.write_text("rpg_host_gate() { return 9; }\n")
    import subprocess

    def capture(argv, cwd):
        p = subprocess.run(list(argv), capture_output=True, text=True)
        return p.returncode, p.stdout

    assert preflight.host_gate_rc(str(gate), capture) == preflight.HOST_BUSY_RC
    gate.write_text("rpg_host_gate() { return 0; }\n")
    assert preflight.host_gate_rc(str(gate), capture) == 0


def test_no_host_path_is_tracked_in_the_package():
    pkg = Path(runner.__file__).parent
    for f in pkg.iterdir():
        if f.suffix in (".py", ".yaml"):
            text = f.read_text(encoding="utf-8")
            assert "/mnt/" not in text, f.name  # no exemption: a docstring names q94's kit.sh without a host path
            assert "busy_gate.sh" not in text, f.name


def test_the_package_imports_nothing_from_src():
    pkg = Path(runner.__file__).parent
    for f in pkg.glob("*.py"):
        assert not re.search(r"^\s*(from|import)\s+src\b", f.read_text(encoding="utf-8"), re.M), f.name


# ------------------------------------------------------------------------------------------------------------------------------ pass rule
def cmd(label="x", summary=r"^done$", ok=frozenset({0}), execute=None):
    return runner.Command(label, ["true"], Path("."), {}, re.compile(summary), ok, execute)


def run_with(tmp_path, text, rc=0, **kw):
    def process(argv, cwd, env, out, stdin=None):
        if text is not None:
            out.write_text(text)
        else:
            out.write_text("")
        return rc

    return runner.run_command(cmd(**kw), tmp_path, process)


def test_a_non_empty_out_ending_in_its_summary_line_passes(tmp_path):
    assert run_with(tmp_path, "noise\ndone\n\n").passed


def test_an_empty_out_with_rc_zero_is_not_a_pass(tmp_path):
    res = run_with(tmp_path, "", rc=0)
    assert not res.passed and "empty" in res.reason


def test_an_out_without_its_summary_line_with_rc_zero_is_not_a_pass(tmp_path):
    res = run_with(tmp_path, "lots of output\nbut no summary\n", rc=0)
    assert not res.passed and "summary line" in res.reason


def test_a_summary_line_that_is_not_the_last_line_is_not_a_pass(tmp_path):
    assert not run_with(tmp_path, "done\ntrailing noise\n").passed


def test_blank_only_out_is_not_a_pass(tmp_path):
    assert not run_with(tmp_path, "\n\n  \n").passed


def test_a_summary_line_with_a_disallowed_rc_is_not_a_pass_and_an_allowed_rc_is(tmp_path):
    assert not run_with(tmp_path, "done\n", rc=2, ok=frozenset({0, 1})).passed
    assert run_with(tmp_path, "done\n", rc=1, ok=frozenset({0, 1})).passed


def test_a_custom_executor_writes_the_out_itself(tmp_path):
    def execute(c, out):
        out.write_text("done\n")
        return 0

    res = runner.run_command(cmd(execute=execute), tmp_path, lambda *a, **k: 99)
    assert res.passed and res.out == "x.out"


def test_the_clean_env_has_no_inherited_variables_and_writes_no_bytecode(tmp_path, monkeypatch):
    monkeypatch.setenv("SECRET_TOKEN", "x")
    env = runner.clean_env("/venv/bin/python", tmp_path, tmp_path / "cache")
    assert "SECRET_TOKEN" not in env and env["PYTHONDONTWRITEBYTECODE"] == "1" and env["MYPY_CACHE_DIR"] == str(tmp_path / "cache") and env["PATH"].startswith("/venv/bin")


# ------------------------------------------------------------------------------------------------------------------------------ parsers on the q94 fixture
def test_the_health_parser_finds_q94s_four_blocking_new_violations_on_head_and_none_on_base():
    head, base = static_stage.parse_health(read("health_head.out")), static_stage.parse_health(read("health_base.out"))
    assert head.summary.startswith("FAIL: 6 new, 2 worse") and base.summary.startswith("OK: 2 new, 2 worse")
    assert sorted(set(head.blocking) - set(base.blocking)) == [
        "new: src/core/food_taboos.py [ruff F401]",
        "new: src/core/food_taboos.py [ruff I001]",
        "new: src/engine/appraisal.py [ruff I001]",
        "new: src/engine/known_places.py [ruff I001]",
    ]
    assert base.blocking == {} and len(head.report_only) == 4 == len(base.report_only)  # the four report-only duplicate blocks are on both sides


def test_the_health_parser_ignores_improved_and_gone_sections():
    head = static_stage.parse_health(read("health_head.out"))
    assert not any("scorers.py" in k for k in set(head.blocking) | set(head.report_only))


def test_the_ruff_parser_counts_rows_without_line_or_column_and_finds_head_only_rows():
    head, base = static_stage.parse_ruff(read("ruff_head.out")), static_stage.parse_ruff(read("ruff_base.out"))
    assert sum(base.values()) == 6 and sum(head.values()) == 75
    assert sum((head - base).values()) == 69  # q94's ruff_new.rows
    assert "src/content/schema.py: undocumented-public-method: Missing docstring in public method" in base and base["src/content/schema.py: undocumented-public-method: Missing docstring in public method"] == 3


def test_the_ruff_parser_ignores_the_closing_lines():
    assert static_stage.parse_ruff("a.py:1:2: F401 unused\nFound 1 error.\n[*] 1 fixable with the `--fix` option.\n") == {"a.py: F401 unused": 1}


def test_the_summary_patterns_match_the_real_last_lines():
    assert static_stage.HEALTH_SUMMARY.search(read("health_head.out").strip().splitlines()[-1])
    assert static_stage.CONTRACTS_SUMMARY.search(read("contracts.out").strip())
    assert static_stage.MYPY_SUMMARY.match(read("mypy_clean.out").strip())
    assert static_stage.MYPY_SUMMARY.match(read("mypy_with_new.out").strip().splitlines()[-1])
    assert static_stage.RUFF_SUMMARY.match(read("ruff_head.out").strip().splitlines()[-1])


def test_the_contracts_parser_reads_q94s_line():
    assert static_stage.parse_contracts(read("contracts.out")) == (17, 0)
    with pytest.raises(ValueError):
        static_stage.parse_contracts("no counts here")


def test_the_mypy_parser_reads_new_rows_and_none_when_clean():
    assert static_stage.parse_mypy_new(read("mypy_clean.out")) == {}
    rows = static_stage.parse_mypy_new(read("mypy_with_new.out"))
    assert sum(rows.values()) == 3 and all(k.startswith("src/testing/route_family_classifier.py: ") for k in rows)


# ------------------------------------------------------------------------------------------------------------------------------ exit codes and report
def _stage(name="s", status=PASS, findings=(), stops=()):
    return StageResult(name, status, findings=list(findings), stops=list(stops))


def test_exit_code_mapping():
    assert exit_code([_stage()], [], False) == 0
    assert exit_code([_stage(status=FINDINGS, findings=["x"])], [], False) == 1
    assert exit_code([_stage(status=STOP, stops=["y"])], [], False) == 2
    assert exit_code([_stage(findings=["x"], stops=["y"])], [], False) == 2  # a STOP outranks a FINDING
    assert exit_code([_stage()], ["preflight failed"], False) == 2
    assert exit_code([_stage(findings=["x"])], ["p"], True) == 9  # host busy outranks everything
    assert exit_code([StageResult("cells", NOT_AUTOMATED, hand_step="h")], [], False) == 0  # a hand step is not a failure


def test_the_report_schema_and_the_markdown_blocks():
    stages = [_stage("static", FINDINGS, findings=["ruff: a.py: F401"]), StageResult("cells", NOT_AUTOMATED, hand_step="not yet automated: hand step (kit ticket 2)")]
    header = {"base": GOOD, "head": "b" * 40, "config_sha256": "c" * 64, "host_slot_id": "slot-7", "run_id": "kit-1", "tool_versions": {"mypy": "2.4.1"}, "helper_shas": {"uv.lock": "d" * 40}}
    data = report.build(header, stages, [], {"data_runs": ["head/data/runs/r1"], "worktrees": []}, {"needed": False, "reasons": ["none"]}, 1)
    assert set(data) == {"schema", "header", "exit_code", "stages", "findings", "stops", "hand_steps", "cleanup", "rerun"} and data["schema"] == 1
    assert data["findings"] == ["static: ruff: a.py: F401"] and data["hand_steps"] == ["not yet automated: hand step (kit ticket 2)"]
    md = report.render_md(data)
    for needle in (GOOD, "b" * 40, "c" * 64, "slot-7", "mypy 2.4.1", "## Stage: static (FINDINGS)", "## FINDINGS", "## STOP", "## Hand steps", "## Paste into PR body", "head/data/runs/r1", "not yet automated"):
        assert needle in md, needle


def test_a_long_findings_list_is_cut_in_the_markdown_but_whole_in_the_json():
    many = [f"f{i}" for i in range(report.MAX_LISTED + 5)]
    data = report.build({"base": GOOD, "head": GOOD}, [_stage(findings=many)], [], {}, {}, 1)
    assert len(data["findings"]) == len(many) and "and 5 more" in report.render_md(data)


# ------------------------------------------------------------------------------------------------------------------------------ rerun rule
class FakeGit:
    def __init__(self, changed):
        self.changed, self.calls = changed, []

    def __call__(self, argv):
        self.calls.append(list(argv))
        a, b = argv[2], argv[3]
        return "\n".join(self.changed.get((a, b), []))


PREV = {"header": {"base": "1" * 40, "head": "2" * 40}}


def test_a_head_that_changed_src_or_data_needs_a_rerun():
    git = FakeGit({("2" * 40, "3" * 40): ["src/ai/x.py"]})
    out = rerun.advise(PREV, "1" * 40, "3" * 40, git)
    assert out["needed"] and "head changed" in out["reasons"][0]
    assert all(c[-3:] == ["--", "src", "data"] for c in git.calls)


def test_a_head_that_changed_only_docs_tests_or_tools_needs_no_rerun():
    out = rerun.advise(PREV, "1" * 40, "3" * 40, FakeGit({}))
    assert not out["needed"] and out["reasons"] == ["no src/ or data/ change since the last kitted head"]


def test_a_base_that_moved_with_src_commits_needs_a_rerun_and_a_moved_base_without_them_does_not():
    assert rerun.advise(PREV, "4" * 40, "2" * 40, FakeGit({("1" * 40, "4" * 40): ["data/x.yaml"]}))["needed"]
    assert not rerun.advise(PREV, "4" * 40, "2" * 40, FakeGit({}))["needed"]


def test_an_unreadable_previous_report_or_range_is_reported_not_raised():
    assert rerun.advise({}, "1" * 40, "2" * 40, FakeGit({}))["needed"]

    def boom(argv):
        raise RuntimeError("bad object")

    out = rerun.advise(PREV, "1" * 40, "3" * 40, boom)
    assert out["needed"] and "could not compare" in out["reasons"][0]


def test_cleanup_tries_every_worktree_even_after_one_removal_fails(tmp_path):
    """Review 7839728619 blocking 2: a failing `worktree remove` on one side must not leave the other registered."""
    a, b = tmp_path / "base", tmp_path / "head"
    a.mkdir()
    b.mkdir()
    seen = []

    def git(argv):
        seen.append(argv[-1])
        if argv[-1] == str(a):
            raise RuntimeError("remove failed")
        return ""

    removed, errors = cleanup.remove_worktrees(tmp_path, {"base": a, "head": b}, git)
    assert seen == [str(a), str(b)] and removed == [str(b)] and len(errors) == 1 and "base worktree" in errors[0]


def test_a_filter_exit_code_up_to_100_is_the_new_error_count_not_a_failure():
    assert static_stage.FILTER_MAX_RC == 100 and static_stage.INVALID_BASELINE == "invalid baseline"
    assert static_stage.MYPY_RAW_SUMMARY.match("Success: no issues found in 3 source files")
    assert static_stage.MYPY_RAW_SUMMARY.match("Found 2 errors in 1 file (checked 50 source files)")
    assert not static_stage.MYPY_RAW_SUMMARY.match("")


# ----- review item 9: values and contract names
_WORSE = "WORSE than baseline (1):\n  src/a.py:3 [ruff E501] {} > ceiling 2\n"


def _stage_compare(tmp_path, health_base, health_head, contracts_base, contracts_head):
    from tools.test_architecture.behaviour_kit.model import StageResult

    for label, text in (("health_base", health_base), ("health_head", health_head), ("contracts_base", contracts_base), ("contracts_head", contracts_head), ("ruff_base", ""), ("ruff_head", ""), ("mypy_base", ""), ("mypy_head", "")):
        (tmp_path / f"{label}.out").write_text(text, encoding="utf-8")
    ctx = static_stage.Context(tmp_path, "py", "b", "h", {}, tmp_path, None, None, None)
    result = StageResult("static")
    static_stage.StaticStage()._compare(ctx, result)
    return result


def test_a_health_entry_on_both_sides_that_grew_is_a_finding_and_one_that_shrank_is_not(tmp_path):
    grew = _stage_compare(tmp_path, _WORSE.format(3), _WORSE.format(5), "17 kept, 0 broken", "17 kept, 0 broken")
    assert any("grew 3 -> 5" in f for f in grew.findings)
    shrank = _stage_compare(tmp_path, _WORSE.format(5), _WORSE.format(3), "17 kept, 0 broken", "17 kept, 0 broken")
    assert not shrank.findings


def test_contracts_are_compared_by_name_so_one_fixed_and_one_new_break_is_a_finding(tmp_path):
    base = "**Import contracts (blocking):** 16 kept, 1 broken\n- broken: `old contract`\n"
    head = "**Import contracts (blocking):** 16 kept, 1 broken\n- broken: `new contract`\n"
    result = _stage_compare(tmp_path, "", "", base, head)
    assert result.findings == ["import contracts: `new contract` is broken on head and not on base"]


# ----- review nits
def test_dotdot_cannot_hide_a_work_root_or_out_dir_under_tmp():
    from pathlib import Path
    import pytest
    from tools.test_architecture.behaviour_kit import preflight

    with pytest.raises(preflight.UsageError):
        preflight.check_work_root(Path("/mnt/data/x/../../tmp/w"), lambda p: 7)
    with pytest.raises(preflight.UsageError):
        preflight.check_out_dir(Path("/var/tmp/out"))
    with pytest.raises(preflight.UsageError):
        preflight.check_out_dir(Path("/mnt/data/../../tmp/out"))
    assert preflight.check_out_dir(Path("/mnt/data/out")) == Path("/mnt/data/out")


def test_rerun_advice_survives_a_previous_report_that_is_not_an_object():
    from tools.test_architecture.behaviour_kit import rerun

    for bad in ([], {"header": "x"}, {"header": None}):
        assert rerun.advise(bad, "a" * 40, "b" * 40, lambda argv: "")["needed"] is True


# ------------------------------------------------------------------------------------------------------------------------------ complexipy rows (no line number)
Q134 = Path(__file__).parent / "fixtures" / "behaviour_kit" / "q134_health"
ROUTE = "worse: src/engine/pipeline_phases/interactions.py InteractionPhase.route_interaction_intent [complexipy cognitive-complexity]"


def test_a_complexipy_row_without_a_line_is_a_blocking_entry_keyed_by_path_symbol_and_tag():
    head, base = static_stage.parse_health((Q134 / "health_head.out").read_text()), static_stage.parse_health((Q134 / "health_base.out").read_text())
    assert head.blocking == {ROUTE: 32} and base.blocking == {}
    assert head.expected_blocking == 1 == head.parsed_blocking and base.expected_blocking == 0
    assert len(head.report_only) == 4 and len(base.report_only) == 4  # the jscpd rows keep their own shape and stay report-only


def test_a_health_row_with_a_line_and_one_without_parse_the_same_way_apart_from_the_key():
    text = "NEW violations (no baseline row) (2):\n  src/a.py:12 [ruff F401]\n  src/b.py Cls.meth [complexipy cognitive-complexity] 40 > ceiling 28\nFAIL: 2 new, 0 worse, 0 improved, 0 gone, 1 unchanged (0 report-only)\n"
    h = static_stage.parse_health(text)
    assert h.blocking == {"new: src/a.py [ruff F401]": 0, "new: src/b.py Cls.meth [complexipy cognitive-complexity]": 40} and h.expected_blocking == h.parsed_blocking == 2


def _compare_files(tmp_path, head_text, base_text):
    from tools.test_architecture.behaviour_kit.static_stage import StaticStage

    ruff = "All checks passed!\n"
    for name, text in {"ruff_head": ruff, "ruff_base": ruff, "mypy_head": "", "mypy_base": "", "health_head": head_text, "health_base": base_text, "contracts_head": (FIX / "contracts.out").read_text(), "contracts_base": (FIX / "contracts.out").read_text()}.items():
        (tmp_path / f"{name}.out").write_text(text)
    result = StageResult("static")
    ctx = type("C", (), {"out": tmp_path})()
    StaticStage()._compare(ctx, result)
    return result


def test_the_stage_reports_the_complexipy_row_as_a_finding(tmp_path):
    result = _compare_files(tmp_path, (Q134 / "health_head.out").read_text(), (Q134 / "health_base.out").read_text())
    assert result.stops == [] and result.findings == [f"code health: {ROUTE}"]


def test_a_failing_summary_with_fewer_parsed_blocking_rows_is_a_stop(tmp_path):
    head = (Q134 / "health_head.out").read_text().replace("InteractionPhase.route_interaction_intent [complexipy cognitive-complexity] 32 > ceiling 28", "(a row shape the parser cannot read)")
    result = _compare_files(tmp_path, head, (Q134 / "health_base.out").read_text())
    assert len(result.stops) == 1 and "counts 1 blocking entries but 0 were parsed" in result.stops[0] and result.stops[0].startswith("code health head")


# ---- ruff rows compare without their numbers (q147: an improved `compile` 46 -> 45 read as two new rows)
Q147 = Path(__file__).parent / "fixtures" / "behaviour_kit" / "q147_static"


def _ruff_findings(tmp_path, base: str, head: str):
    (tmp_path / "ruff_base.out").write_text(base)
    (tmp_path / "ruff_head.out").write_text(head)
    for label in ("mypy_base", "mypy_head"):
        (tmp_path / f"{label}.out").write_text("Success: no new errors\n")
    result = StageResult("static")
    ctx = type("C", (), {"out": tmp_path})()
    static_stage.StaticStage()._compare_ruff(ctx, result)
    return result


def test_q147s_improved_compile_rows_are_not_findings(tmp_path):
    result = _ruff_findings(tmp_path, (Q147 / "ruff_base.out").read_text(), (Q147 / "ruff_head.out").read_text())
    assert result.findings == []
    assert any("too complex" in n and "was 46" in n for n in result.notes)


def test_a_value_that_rises_on_the_same_row_is_one_finding_naming_both_values(tmp_path):
    base = "a.py:3:1: complex-structure: `f` is too complex (10 > 8)\n"
    head = "a.py:9:1: complex-structure: `f` is too complex (12 > 8)\n"
    assert _ruff_findings(tmp_path, base, head).findings == ["ruff: a.py: complex-structure: `f` is too complex (12 > 8) grew 10 -> 12"]


def test_a_new_row_and_a_higher_row_count_are_still_findings(tmp_path):
    base = "a.py:1:1: F401 unused\n"
    head = "a.py:1:1: F401 unused\na.py:2:1: F401 unused\nb.py:1:1: E1 new\n"
    assert _ruff_findings(tmp_path, base, head).findings == ["ruff: a.py: F401 unused", "ruff: b.py: E1 new"]


def test_two_rows_on_one_key_pair_largest_with_largest(tmp_path):
    base = "a.py:1:1: too-many-branches: Too many branches (20 > 12)\na.py:50:1: too-many-branches: Too many branches (14 > 12)\n"
    head = "a.py:1:1: too-many-branches: Too many branches (19 > 12)\na.py:50:1: too-many-branches: Too many branches (15 > 12)\n"
    assert _ruff_findings(tmp_path, base, head).findings == ["ruff: a.py: too-many-branches: Too many branches (15 > 12) grew 14 -> 15"]

"""The behaviour kit's tests stage: the selector over the real test tree, the config rules, the pytest parsers on a cut of q94's real output, and the stage end to end with a fake process."""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Dict, List

import pytest

from tools.test_architecture.behaviour_kit import config as config_mod
from tools.test_architecture.behaviour_kit import pytest_parse, report, test_selector
from tools.test_architecture.behaviour_kit.model import FINDINGS, PASS, STOP
from tools.test_architecture.behaviour_kit.static_stage import Context
from tools.test_architecture.behaviour_kit.tests_stage import TestsStage

REPO = Path(__file__).resolve().parents[2]
FIX = Path(__file__).parent / "fixtures" / "behaviour_kit" / "q94_section3"
CFG = config_mod.load().tests


def all_test_files() -> List[str]:
    return sorted(p.relative_to(REPO).as_posix() for p in (REPO / "tests").rglob("test_*.py"))


# ------------------------------------------------------------------------------------------------------------------------------ the selector
def test_every_src_package_has_a_domain_entry_and_every_listed_directory_exists():
    packages = {p.name for p in (REPO / "src").iterdir() if p.is_dir() and not p.name.startswith("_")}
    assert packages <= set(CFG.domains), sorted(packages - set(CFG.domains))
    for pkg, dirs in CFG.domains.items():
        for d in dirs:
            assert (REPO / d).is_dir(), f"{pkg}: {d} does not exist"
    for d in (*CFG.always, CFG.integration):
        assert (REPO / d).exists(), d
    for h in CFG.heavy_alone:
        assert (REPO / h).is_file(), h


@pytest.mark.parametrize("pkg", sorted(config_mod.load().tests.domains))
def test_a_touched_package_selects_its_directories_with_a_reason(pkg):
    sel = test_selector.select([f"src/{pkg}/x.py"], CFG, [], lambda p: "")
    for d in CFG.domains[pkg]:
        assert sel.targets[d] == [f"domain of {pkg}"] or f"domain of {pkg}" in sel.targets[d]
    if not CFG.domains[pkg]:
        assert any(f"src/{pkg}" in u for u in sel.uncovered)
    assert set(CFG.always) <= set(sel.targets)


def test_kernel_reached_package_also_selects_the_integration_tree_and_others_do_not():
    assert "kernel-reached engine" in test_selector.select(["src/engine/a.py"], CFG, [], lambda p: "").targets[CFG.integration]
    assert CFG.integration not in test_selector.select(["src/views/a.py"], CFG, [], lambda p: "").targets


def test_an_unknown_package_is_reported_uncovered_not_dropped():
    sel = test_selector.select(["src/brand_new/a.py"], CFG, [], lambda p: "")
    assert sel.uncovered == ["no test directory covers src/brand_new (the package is not in tests.domains)"]


def test_a_changed_test_file_is_selected_alone():
    files = ["tests/unit/views/test_a.py"]
    sel = test_selector.select(["tests/unit/views/test_a.py", "tests/unit/views/helper.py"], CFG, files, lambda p: "")
    assert sel.targets["tests/unit/views/test_a.py"] == ["changed test"]


def test_a_test_that_names_a_changed_module_as_a_whole_word_is_selected_and_a_longer_word_is_not():
    texts = {"tests/misc/test_a.py": "from src.town.market import x\n", "tests/misc/test_b.py": "import market_maker\n", "tests/misc/test_c.py": "data/foo.yaml is read\n"}
    files = sorted(texts)
    sel = test_selector.select(["src/town/market.py", "data/foo.yaml"], CFG, files, texts.__getitem__)
    assert sel.targets["tests/misc/test_a.py"] == ["names src/town/market.py"]
    assert sel.targets["tests/misc/test_c.py"] == ["names data/foo.yaml"]
    assert "tests/misc/test_b.py" not in sel.targets
    assert sel.name_counts == {"src/town/market.py": 1, "data/foo.yaml": 1}


def test_a_named_test_under_a_selected_directory_runs_with_its_directory_and_is_counted():
    files = ["tests/unit/views/test_a.py"]
    sel = test_selector.select(["src/views/v.py"], CFG, files, lambda p: "import src.views.v")
    assert "tests/unit/views/test_a.py" not in sel.targets and sel.covered_by_dir == 1 and sel.name_counts == {"src/views/v.py": 1}


def test_groups_run_directories_one_by_one_then_loose_files_then_the_heavy_file_alone():
    heavy = CFG.heavy_alone[0]
    sel = test_selector.select(["src/views/v.py", "tests/misc/test_x.py"], CFG, ["tests/misc/test_x.py", heavy], lambda p: "")
    out = test_selector.groups(sel, CFG)
    assert out[0][0] == sorted(t for t in sel.targets if not t.endswith(".py"))[0]
    assert ["tests/misc/test_x.py"] in out and [heavy] in out


# ------------------------------------------------------------------------------------------------------------------------------ the config
def _doc(**tests) -> str:
    base = {"version": 1, "stages": ["tests"], "cells": {"worlds": ["w"], "seeds": [1], "ticks": 5, "timing": {"seeds": [1], "ticks": 5, "repeats": 1}}}
    import yaml

    base["tests"] = {"domains": {"a": ["tests/x"]}, **tests}
    return yaml.safe_dump(base)


def test_the_shipped_config_loads():
    assert config_mod.load().tests.red_rerun_cap == 40 and config_mod.load().tests.workers == 1


@pytest.mark.parametrize(
    "tests,needle",
    [
        ({"domains": {"a": []}}, "no test directory and no reason"),
        ({"no_tests": {"a": "why"}}, "needs no reason"),
        ({"workers": 0}, "tests.workers"),
        ({"red_rerun_cap": True}, "tests.red_rerun_cap"),
        ({"marker": " "}, "tests.marker"),
        ({"bogus": 1}, "unknown key"),
        ({"domains": {}}, "tests.domains"),
        ({"always": ["a", "a"]}, "duplicate"),
    ],
)
def test_a_bad_tests_section_is_refused_naming_the_key(tests, needle):
    with pytest.raises(config_mod.ConfigError, match=needle):
        config_mod.parse(_doc(**tests))


# ------------------------------------------------------------------------------------------------------------------------------ the parsers
def test_completeness_on_q94s_real_output_accounts_for_every_item():
    comp = pytest_parse.completeness((FIX / "two_reds.out").read_text())
    assert comp.ok and comp.selected == 1967 and comp.accounted == 1967


def test_red_ids_come_from_status_lines_only_and_are_unique():
    assert pytest_parse.red_ids((FIX / "two_reds.out").read_text()) == [
        "tests/unit/worldassembly/test_corpus_diversity.py::test_simq_routing_test_seed42_1000t_cognition_grade_stability",
        "tests/unit/worldassembly/test_corpus_diversity.py::test_simq_routing_test_seed42_500t_cognition_grade_stability",
    ]
    assert pytest_parse.red_ids("tests/a.py::test_FAILED_word PASSED\nsome FAILED tests/a.py::t\n") == []
    assert pytest_parse.red_ids("ERROR tests/a.py::test_x - boom\n") == ["tests/a.py::test_x"]


@pytest.mark.parametrize(
    "text,ok",
    [
        ("collected 3 items\n=== 3 passed in 1.0s ===\n", True),
        ("collected 3 items\n=== 2 passed in 1.0s ===\n", False),  # an item unaccounted for
        ("collected 3 items\n", False),  # no summary line
        ("collected 3 items\nINTERNALERROR> boom\n=== 3 passed in 1.0s ===\n", False),
        ("=== 3 passed in 1.0s ===\n", False),  # nothing selected is known
        ("collected 5 items / 2 deselected / 3 selected\n=== 3 passed in 1.0s ===\n", True),
    ],
)
def test_completeness_rule(text, ok):
    assert pytest_parse.completeness(text).ok is ok


def test_slow_ids_keep_only_test_id_lines():
    assert pytest_parse.slow_ids("tests/a.py::t1\nnoise\n  tests/b.py::t2[x]\n2 tests collected in 1s\n") == ["tests/a.py::t1", "tests/b.py::t2[x]"]


# ------------------------------------------------------------------------------------------------------------------------------ the stage
class FakePytest:
    """Stands in for pytest by what the command asks: a group run, a collect-only, or a rerun of one id."""

    def __init__(self, reds: Dict[str, int] = (), head_green=(), base_green=(), group_items=3, no_summary=False, internal=False, slow_tree=False, base_missing=(), slow_status="PASSED"):
        self.slow_status = slow_status
        self.slow_tree = slow_tree
        self.base_missing = set(base_missing)
        self.reds = list(reds)
        self.head_green, self.base_green = set(head_green), set(base_green)
        self.group_items, self.no_summary, self.internal = group_items, no_summary, internal
        self.calls: List[List[str]] = []

    def __call__(self, argv, cwd, env, out, stdin=None, timeout=0):
        argv = list(map(str, argv))
        self.calls.append(argv)
        side = Path(cwd).name
        if "--collect-only" in argv:
            tree = self.slow_tree
            out.write_text("collected 5 items / 4 deselected / 1 selected\n\n<Dir head>\n  <Module test_a.py>\n\n1/5 tests collected (4 deselected) in 0.1s\n" if tree else "tests/unit/views/test_a.py::test_slow_one\n\n1/5 tests collected (4 deselected) in 0.1s\n")
            return 0
        if "-n" in argv and argv[argv.index("-n") + 1] == "0":
            test_id = argv[-1]
            if side == "base" and test_id in self.base_missing:  # pytest: the id is not in the file at base
                out.write_text(f"ERROR: not found: {test_id}\n(no match in any of [<Module test_a.py>])\n")
                return 4
            green = test_id in (self.head_green if side == "head" else self.base_green)
            out.write_text(("=== 1 passed in 0.1s ===\n" if green else f"FAILED {test_id}\n=== 1 failed in 0.1s ===\n"))
            return 0 if green else 1
        lines = [f"collected {self.group_items} items"]
        if self.internal:
            lines.append("INTERNALERROR> boom")
        lines += [f"FAILED {r} - assert 0" for r in self.reds]
        if self.slow_status:
            lines.append(f"[gw0] [100%] {self.slow_status} {SLOW} ")
        if not self.no_summary:
            lines.append(f"=== {len(self.reds)} failed, {self.group_items - len(self.reds)} passed in 1.0s ===")
        out.write_text("\n".join(lines) + "\n")
        return 1 if self.reds else 0


def make_ctx(tmp_path, fake, gate: Callable[[], int] = lambda: 0, changed=("src/views/v.py",), cfg_text=None):
    trees = {}
    for side in ("base", "head"):
        t = tmp_path / side
        (t / "tests/unit/views").mkdir(parents=True, exist_ok=True)
        (t / "tests/unit/views/test_a.py").write_text("def test_x(): pass\n")
        (t / "tests/mechanic_scenarios").mkdir(exist_ok=True)
        (t / "tests/mechanic_scenarios/test_m.py").write_text("")
        (t / "tests/architecture").mkdir(exist_ok=True)
        (t / "tests/architecture/test_z.py").write_text("")
        trees[side] = t
    (trees["head"] / "tests/unit/views/test_new.py").write_text("")  # a red test that base does not have
    cfg = config_mod.parse(cfg_text) if cfg_text else config_mod.load()
    cfg = type(cfg)(**{**cfg.__dict__, "tests": type(cfg.tests)(**{**cfg.tests.__dict__, "heavy_alone": (), "always": ("tests/mechanic_scenarios",), "red_rerun_cap": 2})})
    out = tmp_path / "out"
    out.mkdir()
    return Context(REPO, "/venv/bin/python", "b", "h", trees, out, cfg, fake, lambda argv: "\n".join(changed), gate)


RED_A = "tests/unit/views/test_a.py::test_x"
SLOW = "tests/unit/views/test_a.py::test_slow_one"
RED_NEW = "tests/unit/views/test_new.py::test_n"


def test_a_clean_run_passes_and_lists_the_slow_tests_and_removes_its_basetemp(tmp_path):
    fake = FakePytest()
    res = TestsStage().run(make_ctx(tmp_path, fake))
    assert res.status == PASS and res.slow_tests == ["tests/unit/views/test_a.py::test_slow_one"]
    assert any(str(tmp_path / "out" / "pytest_basetemp") == r for r in res.removed) or not (tmp_path / "out/pytest_basetemp").exists()
    assert (tmp_path / "out/slow_tests.txt").read_text() == "tests/unit/views/test_a.py::test_slow_one\n"
    assert any("-n" in c and c[c.index("-n") + 1] == "1" for c in fake.calls)  # the standing host rule
    assert res.selection and any("domain of views" in s for s in res.selection)


def _pr_block(res) -> str:
    text = report.render_md(report.build({}, [res], [], {}, {}, 0))
    return text[text.index("## Paste into PR body"):]


@pytest.mark.parametrize("status, ran, counts", [
    ("PASSED", [SLOW], "collected 1, ran 1\n"),
    ("XFAIL", [SLOW], "collected 1, ran 1\n"),
    ("SKIPPED", [], "collected 1, ran 0, skipped 1\n"),
])
def test_the_report_says_what_ran_from_the_group_output(tmp_path, status, ran, counts):
    res = TestsStage().run(make_ctx(tmp_path, FakePytest(slow_status=status)))
    assert res.status == PASS and res.slow_ran == ran
    assert counts in _pr_block(res)


def test_a_collected_slow_test_with_no_outcome_line_is_a_stop(tmp_path):
    res = TestsStage().run(make_ctx(tmp_path, FakePytest(slow_status=None)))
    assert res.status == STOP and res.slow_ran == []
    assert res.stops == [f"tests: a collected @slow test has no outcome line in its group's .out: {SLOW}"]
    assert "collected 1, ran 0, no outcome line 1\n" in _pr_block(res)


def test_a_stage_that_stopped_before_the_outcomes_does_not_claim_any_test_ran(tmp_path):
    res = TestsStage().run(make_ctx(tmp_path, FakePytest(no_summary=True)))
    assert res.slow_ran is None and "outcomes not read" in _pr_block(res)


def test_outcomes_read_the_real_line_shapes():
    ids = ["tests/a.py::t[x - y]", "tests/a.py::u", "tests/a.py::v", "tests/a.py::w"]
    text = "[gw0] [  0%] XFAIL tests/a.py::t[x - y] \n[gw1] [ 43%] SKIPPED tests/a.py::u \nFAILED tests/a.py::v - assert 0\nnoise PASSED tests/a.py::w\n"
    assert pytest_parse.outcomes(text, ids) == {ids[0]: "XFAIL", ids[1]: "SKIPPED", ids[2]: "FAILED"}


def test_a_red_that_is_green_on_base_is_a_finding_and_a_red_on_both_is_pre_existing(tmp_path):
    fake = FakePytest(reds=[RED_A], base_green={RED_A})
    res = TestsStage().run(make_ctx(tmp_path, fake))
    assert res.status == FINDINGS and res.findings == [f"red on head, green on base: {RED_A}"]
    fake2 = FakePytest(reds=[RED_A])
    (tmp_path / "second").mkdir()
    res2 = TestsStage().run(make_ctx(tmp_path / "second", fake2))
    assert res2.status == PASS and any(n.startswith("pre-existing") for n in res2.notes)


def test_a_red_in_a_new_test_file_and_a_red_that_passes_alone_are_findings(tmp_path):
    res = TestsStage().run(make_ctx(tmp_path, FakePytest(reds=[RED_NEW, RED_A], head_green={RED_A})))
    assert res.status == FINDINGS
    assert f"red on head, a new test (no such file at base): {RED_NEW}" in res.findings
    assert any("green alone on head" in f and RED_A in f for f in res.findings)


def test_a_red_new_test_inside_a_file_that_exists_at_base_is_a_finding_not_a_stop(tmp_path):
    # the base rerun exits 4 (pytest "not found"); that answers "no such test at base", it is not a failed command
    new_in_old_file = "tests/unit/views/test_a.py::test_added_on_head"
    fake = FakePytest(reds=[new_in_old_file], base_missing={new_in_old_file})
    res = TestsStage().run(make_ctx(tmp_path, fake))
    assert res.status == FINDINGS and not res.stops
    assert res.findings == [f"red on head, a new test (no such test at base): {new_in_old_file}"]
    assert any("base_rc=no such test at base" in n for n in res.notes)


def test_rc_4_on_the_head_rerun_is_still_a_stop(tmp_path):
    class HeadNotFound(FakePytest):
        def __call__(self, argv, cwd, env, out, stdin=None, timeout=0):
            if "-n" in argv and argv[list(argv).index("-n") + 1] == "0" and Path(cwd).name == "head":
                out.write_text("ERROR: not found: x\n(no match in any of [])\n")
                return 4
            return super().__call__(argv, cwd, env, out, stdin, timeout)
    res = TestsStage().run(make_ctx(tmp_path, HeadNotFound(reds=[RED_A])))
    assert res.status == STOP


def test_more_reds_than_the_cap_is_a_stop_with_the_rest_listed(tmp_path):
    reds = [f"tests/unit/views/test_a.py::t{i}" for i in range(3)]
    res = TestsStage().run(make_ctx(tmp_path, FakePytest(reds=reds, base_green=set(reds))))
    assert res.status == STOP and any("more than the cap of 2" in s for s in res.stops)
    assert [n for n in res.notes if n.startswith("unclassified red")] == [f"unclassified red: {reds[2]}"]


@pytest.mark.parametrize("kw", [{"no_summary": True}, {"internal": True}])
def test_a_group_that_does_not_account_for_every_test_is_a_stop_not_a_red_list(tmp_path, kw):
    res = TestsStage().run(make_ctx(tmp_path, FakePytest(**kw)))
    assert res.status == STOP and res.stops


def test_a_busy_host_before_a_command_stops_and_nothing_further_runs(tmp_path):
    calls = {"n": 0}

    def gate():
        calls["n"] += 1
        return 9 if calls["n"] >= 2 else 0

    fake = FakePytest()
    res = TestsStage().run(make_ctx(tmp_path, fake, gate))
    assert res.status == STOP and res.host_busy and len(fake.calls) == 1


def test_a_config_without_a_tests_section_is_a_stop(tmp_path):
    ctx = make_ctx(tmp_path, FakePytest())
    ctx = Context(**{**ctx.__dict__, "config": type(ctx.config)(**{**ctx.config.__dict__, "tests": config_mod.EMPTY_TESTS})})
    assert TestsStage().run(ctx).status == STOP


def test_a_slow_collect_listing_that_parses_to_fewer_ids_than_pytest_selected_is_a_stop(tmp_path):
    """q131: `-v` with `-q` printed a tree, 64 selected, 0 ids read, and the report said no slow tests ran."""
    res = TestsStage().run(make_ctx(tmp_path, FakePytest(slow_tree=True)))
    assert res.status == STOP and any("says 1 selected but 0 test ids" in s for s in res.stops)


def test_the_slow_collect_command_is_not_verbose(tmp_path):
    fake = FakePytest()
    TestsStage().run(make_ctx(tmp_path, fake))
    collect = next(c for c in fake.calls if "--collect-only" in c)
    assert "-v" not in collect and "-q" in collect

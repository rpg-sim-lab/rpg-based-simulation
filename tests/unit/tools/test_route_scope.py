"""`impact_report --route rN --format paths`: the local test scope per delivery route."""

import ast
import inspect
import re
from pathlib import Path

import pytest

from tools.test_architecture import impact_report, route_scope

REPO_ROOT = Path(__file__).resolve().parents[3]
PLAIN = "def test_x():\n    assert 1\n"


@pytest.fixture(autouse=True)
def _no_host_config(tmp_path, monkeypatch):
    """No test reads this host's selector config or environment."""
    monkeypatch.delenv(route_scope.SELECTOR_PYTHON_ENV, raising=False)
    monkeypatch.setattr(route_scope, "SELECTOR_CONFIG", tmp_path / "absent.yaml")


def _repo(tmp_path: Path, files: dict) -> Path:
    for rel, text in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return tmp_path


def _tests_in(out: str) -> dict:
    return {m[1]: m[2] for m in re.finditer(r"^test (\S+)  \[([A-Z,]+)\]$", out, re.M)}


@pytest.mark.parametrize("name,text,letter,expected", [
    ("test_a.py", 'P = "docs/x.md"\n' + PLAIN, "R", False),  # a mention alone: see the path-naming tests
    ("test_a.py", "def test_view_is_up_to_date():\n    pass\n", "R", True),
    ("test_a.py", "def test_view_is_current():\n    pass\n", "R", False),
    ("test_mechanism_registry_completeness_check.py", PLAIN, "R", True),
    ("test_a.py", 'P = ROOT / "src"\n' + PLAIN, "S", False),
    ("test_a.py", 'F = list(d.rglob(\n    "*.py"))\n' + PLAIN, "S", True),
    ("test_a.py", 'F = list(d.rglob("*.md"))\n' + PLAIN, "S", False),
    ("test_a.py", "import inspect\nS = inspect.getsource(len)\n" + PLAIN, "S", False),
    ("test_a.py", 'P = "src/engine/kernel.py"\n' + PLAIN, "S", False),
    ("test_a.py", "from src.engine import kernel\n" + PLAIN, "S", False),
    ("test_kernel_golden.py", PLAIN, "G", True),
    ("test_kernel.py", PLAIN, "G", False),
    ("test_a.py", 'D = HERE / "fixtures"\n' + PLAIN, "G", True),
    ("test_a.py", 'D = HERE / "data"\n' + PLAIN, "G", False),
])
def test_content_class_positive_and_negative(name, text, letter, expected):
    assert (letter in route_scope.content_classes(f"tests/unit/{name}", text)) is expected


ARTIFACT = "def test_view_is_up_to_date():\n    pass\n"


def _sample(tmp_path: Path) -> Path:
    return _repo(tmp_path, {
        "src/engine/movement.py": "X = 1\n",
        "tools/thing.py": "Y = 1\n",
        "tests/unit/a/test_imports_movement.py": "from src.engine import movement\n" + PLAIN,
        "tests/unit/a/test_imports_tool.py": "import tools.thing\n" + PLAIN,
        "tests/unit/a/test_unrelated.py": PLAIN,
        "tests/unit/a/test_scan.py": 'F = list(d.rglob("*.py"))\n' + PLAIN,
        "tests/unit/a/test_golden.py": PLAIN,
        "tests/unit/a/test_artifact.py": ARTIFACT,
        "tests/unit/a/test_slow_artifact.py": "import pytest\npytestmark = pytest.mark.slow\n" + ARTIFACT,
        "tests/unit/movement/test_domain.py": PLAIN,
    })


def test_r1_picks_each_set_and_drops_fully_slow_files(tmp_path):
    out = route_scope.render_paths(_sample(tmp_path), ["src/engine/movement.py"], "r1")
    assert _tests_in(out) == {
        "tests/unit/a/test_artifact.py": "R",
        "tests/unit/a/test_golden.py": "G",
        "tests/unit/a/test_imports_movement.py": "I",
        "tests/unit/a/test_scan.py": "S",
    }
    assert "# set S: 1 line(s); src/ or tests/ changed" in out
    assert f"cmd pytest -n 1 {route_scope.NOT_SLOW} {' '.join(sorted(_tests_in(out)))}\n" in out
    for command in (*route_scope.GENERATOR_CHECKS, route_scope.CHANGED_FILE_COMMAND):
        assert f"cmd {command}\n" in out


@pytest.mark.parametrize("changed,mention,letter", [
    ("docs/mechanics/02_combat_laws.md", "docs/mechanics/02_combat_laws.md", "R"),
    ("docs/mechanics/02_combat_laws.md", "docs/mechanics", "R"),
    ("docs/mechanics/02_combat_laws.md", "docs/mechanics/*.md", "R"),
    ("agent-working/tickets/inprogress/TCK-1.md", "agent-working/tickets/inprogress/TCK-1.md", "R"),
    ("docs/mechanics/index.yaml", "docs/mechanics/index", "R"),
    ("tools/delivery/pr_render.py", "tools/delivery", "R"),  # the control for the bookkeeping exclusions below
    ("src/ai/goals/base.py", "src/ai/goals", "S"),
])
def test_naming_a_changed_path_or_a_deep_parent_picks_the_test(tmp_path, changed, mention, letter):
    root = _repo(tmp_path, {"tests/unit/test_doc.py": f'P = "{mention}"\n' + PLAIN, "tests/unit/test_other.py": PLAIN})
    out = route_scope.render_paths(root, [changed], "r1")
    assert _tests_in(out) == {"tests/unit/test_doc.py": letter}
    assert re.search(rf"^# set {letter}: 1 line\(s\); .*; 1 of them by naming a changed path$", out, re.M)


@pytest.mark.parametrize("changed,mention", [
    ("docs/mechanics/02_combat_laws.md", "docs/"),
    ("docs/mechanics/02_combat_laws.md", "docs"),
    ("src/ai/goals/base.py", "src/"),
    ("docs/mechanics/02_combat_laws.md", "docs/mechanics_old"),
    ("docs/mechanics/02_combat_laws.md", "docs/mechanics/03_economic_laws.md"),
    ("docs/mechanics/02_combat_laws.md", "docs/engine"),
])
def test_a_bare_top_level_directory_or_a_sibling_is_not_a_mention(tmp_path, changed, mention):
    root = _repo(tmp_path, {"tests/unit/test_doc.py": f'P = "{mention}"\n' + PLAIN})
    assert _tests_in(route_scope.render_paths(root, [changed], "r1")) == {}


@pytest.mark.parametrize("changed,mention", [
    ("agent-working/agent-monitoring/data/2026-W50/x.tools.jsonl", "agent-working/agent-monitoring"),
    ("agent-working/agent-monitoring/data/2026-W50/x.tools.jsonl", "agent-working/agent-monitoring/data/2026-W50/x.tools.jsonl"),
    ("docs/REGISTRY.yaml", "docs/REGISTRY.yaml"),
    ("docs/REGISTRY.yaml", "docs/REGISTRY"),
    ("agent-working/tickets/inprogress/TCK-1.md", "agent-working/tickets"),
    ("agent-working/tickets/inprogress/TCK-1.md", "agent-working/tickets/inprogress/"),
    ("agent-working/staging_artifacts/TCK-1/plan.md", "agent-working/staging_artifacts"),
    ("agent-working/staging_artifacts/TCK-1/plan.md", "agent-working/staging_artifacts/TCK-1"),
])
def test_bookkeeping_paths_do_not_trigger_naming(tmp_path, changed, mention):
    root = _repo(tmp_path, {"tests/unit/test_doc.py": f'P = "{mention}"\n' + PLAIN})
    assert _tests_in(route_scope.render_paths(root, [changed], "r1")) == {}


def test_set_conditions_follow_the_changed_paths(tmp_path):
    root = _sample(tmp_path)
    tools_only = route_scope.render_paths(root, ["tools/thing.py"], "r1")
    assert _tests_in(tools_only) == {"tests/unit/a/test_artifact.py": "R", "tests/unit/a/test_imports_tool.py": "I"}
    test_only = route_scope.render_paths(root, ["tests/unit/a/test_unrelated.py"], "r1")
    assert _tests_in(test_only) == {"tests/unit/a/test_artifact.py": "R", "tests/unit/a/test_scan.py": "S",
                                    "tests/unit/a/test_unrelated.py": "I"}


def test_r2_adds_the_domain_directories(tmp_path):
    root = _sample(tmp_path)
    r1 = _tests_in(route_scope.render_paths(root, ["src/engine/movement.py"], "r1"))
    r2 = _tests_in(route_scope.render_paths(root, ["src/engine/movement.py"], "r2"))
    assert set(r2) - set(r1) == {"tests/unit/movement/test_domain.py"}
    uncovered = route_scope.render_paths(root, ["src/nowhere/x.py"], "r2")
    assert "note no domain test directory covers src/nowhere/x.py" in uncovered


def test_every_domain_directory_exists_on_the_tree():
    listed = [d for dirs in route_scope.DOMAIN_TEST_DIRS.values() for d in dirs] + [route_scope.SCENARIO_DIR]
    assert [d for d in listed if not (REPO_ROOT / d).is_dir()] == []
    assert set(route_scope.DOMAIN_TEST_DIRS) == set(impact_report.report.DOMAIN_IMPORT_PREFIXES)
    assert (REPO_ROOT / route_scope.SLOW_CORPUS_FILE).is_file()


def test_r0_prints_only_checks_and_validators(tmp_path):
    ticket = "agent-working/tickets/inprogress/TCK-1.md"
    root = _repo(tmp_path, {ticket: "x\n", "docs/a.md": "x\n"})
    out = route_scope.render_paths(root, [ticket, "docs/a.md", "docs/deleted.md"], "r0")
    assert [line[4:] for line in out.splitlines() if line.startswith("cmd ")] == [
        *route_scope.GENERATOR_CHECKS,
        f"python3 tools/validate_frontmatter.py {ticket}",
        f"python3 tools/ticket_field_values.py {ticket}",
        "python3 tools/validate_frontmatter.py docs/a.md",
    ]
    assert not _tests_in(out)


def _kernel_sample(tmp_path: Path) -> Path:
    root = _sample(tmp_path)
    return _repo(root, {
        "tests/mechanic_scenarios/test_scene.py": PLAIN,
        "tests/integration/x/test_flow.py": 'P = "docs/x"\n' + PLAIN,
        "tests/tools/test_t.py": PLAIN,
    })


def test_kernel_reached_src_adds_the_scenario_and_integration_trees_in_r2_and_r3(tmp_path):
    root = _kernel_sample(tmp_path)
    for route in ("r2", "r3"):
        out = route_scope.render_paths(root, ["src/engine/movement.py"], route)
        picked = _tests_in(out)
        assert picked["tests/mechanic_scenarios"] == "K" and picked["tests/integration"] == "K"
        assert "tests/integration/x/test_flow.py" not in picked
        for tree in route_scope.KERNEL_REACHED_TREES:
            assert f"cmd pytest -n 1 {route_scope.NOT_SLOW} {tree}\n" in out
    assert "tests/integration" not in _tests_in(route_scope.render_paths(root, ["src/engine/movement.py"], "r1"))
    assert "tests/integration" not in _tests_in(route_scope.render_paths(root, ["src/core/x.py"], "r2"))


def test_every_trigger_path_exists_on_the_tree():
    # `src/kernel` is in the owner's wording (#1045 7518204695) although no such directory exists today.
    missing = [p for p in route_scope.KERNEL_REACHED_SRC if not (REPO_ROOT / p).is_dir()]
    assert set(missing) <= {"src/kernel/"}


def test_r3_without_a_value_change_has_no_f_lines(tmp_path):
    out = route_scope.render_paths(_kernel_sample(tmp_path), ["src/engine/movement.py"], "r3")
    assert not any("F" in letters for letters in _tests_in(out).values())
    assert "slow or extra_slow" not in out
    assert "\n# r3 = r2 list (+ whole trees and the slow corpus file on a value change)\n" in out


@pytest.mark.parametrize("changed,flag", [(["data/worlds/frontier_marches/world.yaml"], False),
                                          (["src/core/x.py"], True)])
def test_r3_value_change_adds_the_four_trees_and_the_corpus_command(tmp_path, changed, flag):
    out = route_scope.render_paths(_kernel_sample(tmp_path), changed, "r3", value_change=flag)
    picked = _tests_in(out)
    assert {p for p, letters in picked.items() if "F" in letters} == {
        d for d in route_scope.VALUE_CHANGE_TREES if (tmp_path / d).is_dir()}
    assert len(route_scope.VALUE_CHANGE_TREES) == 4
    for tree in ("tests/unit", "tests/integration", "tests/mechanic_scenarios", "tests/tools"):
        assert f"cmd pytest -n 1 {route_scope.NOT_SLOW} {tree}\n" in out
    assert f"cmd {route_scope.slow_corpus_command(changed)}\n" in out
    assert "needs an S9 + host slot" in out


def test_slow_corpus_command_names_the_changed_world():
    command = route_scope.slow_corpus_command(["data/worlds/frontier_marches/world.yaml"])
    assert command == f'pytest -n 1 -m "slow or extra_slow" {route_scope.SLOW_CORPUS_FILE} -k "frontier_marches"'
    assert route_scope.slow_corpus_command(["src/a.py"]).endswith(route_scope.SLOW_CORPUS_FILE)


def test_without_a_selector_venv_nothing_that_needs_it_is_printed_and_the_gap_names_both_ways(tmp_path):
    root = _repo(_sample(tmp_path), {"tests/codebase/test_gate.py": ARTIFACT})
    out = route_scope.render_paths(root, ["src/engine/movement.py"], "r1")
    commands = [line for line in out.splitlines() if line.startswith("cmd ")]
    assert not [c for c in commands if "codebase" in c]
    gap = next(line for line in out.splitlines() if line.startswith("gap selector venv not built"))
    assert "ROUTE_SCOPE_PYTHON" in gap and "~/.config/rpg-sim/route_scope.yaml" in gap
    assert "tests/codebase/test_gate.py" in _tests_in(out)


def test_the_env_variable_wins_over_the_config_file_and_the_file_is_used_without_it(tmp_path, monkeypatch):
    root = _repo(tmp_path, {"env/bin/python": "", "file/bin/python": ""})
    config = tmp_path / "route_scope.yaml"
    config.write_text(f"{route_scope.SELECTOR_CONFIG_KEY}: {root / 'file/bin/python'}\n", encoding="utf-8")
    monkeypatch.setattr(route_scope, "SELECTOR_CONFIG", config)
    assert route_scope.selector_python() == str(root / "file/bin/python")
    monkeypatch.setenv(route_scope.SELECTOR_PYTHON_ENV, str(root / "env/bin/python"))
    assert route_scope.selector_python() == str(root / "env/bin/python")


def test_a_config_file_naming_a_missing_interpreter_prints_the_gap_line(tmp_path, monkeypatch):
    config = tmp_path / "route_scope.yaml"
    config.write_text(f"{route_scope.SELECTOR_CONFIG_KEY}: {tmp_path / 'gone/bin/python'}\n", encoding="utf-8")
    monkeypatch.setattr(route_scope, "SELECTOR_CONFIG", config)
    out = route_scope.render_paths(_sample(tmp_path), ["src/engine/movement.py"], "r1")
    assert f"gap {route_scope.NO_SELECTOR_VENV}\n" in out


def test_no_tracked_selector_file_names_a_host_path():
    folder = Path(route_scope.__file__).parent
    for path in [*folder.glob("*.py"), *folder.glob("*.yaml")]:
        text = path.read_text(encoding="utf-8")
        assert "/mnt/" not in text and "/home/" not in text, path.name


def test_the_selector_uses_only_public_impact_report_names():
    used = {}
    for node in ast.walk(ast.parse(inspect.getsource(route_scope))):
        if isinstance(node, ast.Attribute):
            base = ast.unparse(node.value)
            if base in ("impact", "impact.report"):
                used.setdefault(base, set()).add(node.attr)
    assert used == {"impact": {"module_of", "owners_of", "ImportIndex", "lane_covers", "report"},
                    "impact.report": {"parse_lanes"}}
    parameters = {name: list(inspect.signature(getattr(impact_report, name)).parameters)
                  for name in ("module_of", "owners_of", "ImportIndex", "lane_covers")}
    assert parameters == {"module_of": ["rel_path"], "owners_of": ["module"], "ImportIndex": ["repo_root"],
                          "lane_covers": ["lane", "rel_path"]}
    assert callable(impact_report.ImportIndex.tests_importing)


def test_with_a_selector_venv_gates_and_codebase_tests_run_in_it(tmp_path, monkeypatch):
    root = _repo(_sample(tmp_path), {"tests/codebase/test_gate.py": ARTIFACT, "venv/bin/python": ""})
    python = str(root / "venv/bin/python")
    monkeypatch.setenv(route_scope.SELECTOR_PYTHON_ENV, python)
    out = route_scope.render_paths(root, ["src/engine/movement.py"], "r1")
    prefix = f"cmd PATH={root / 'venv/bin'}:$PATH {python} "
    assert f"{prefix}-m pytest -n 1 {route_scope.NOT_SLOW} tests/codebase/test_gate.py\n" in out
    assert f"{prefix}-m codebase.gates.mypy_gate --summary-out <out-dir>/mypy_gate.summary.md\n" in out
    assert f"{prefix}-m codebase.structure.import_contracts ci\n" in out
    assert route_scope.NO_SELECTOR_VENV not in out


def test_pytest_commands_follow_ci_lanes_and_cover_each_target_once():
    targets = ["tests/codebase/test_a.py", "tests/unit/tools/test_route_scope.py", "tests/integration",
               "tests/nowhere/test_b.py"]
    groups = route_scope.pytest_groups(REPO_ROOT, targets)
    assert sorted(t for _, members in groups for t in members) == sorted(targets)
    names = {members[0]: name for name, members in groups}
    assert names["tests/codebase/test_a.py"] == "tests/codebase"
    assert names["tests/nowhere/test_b.py"] == "tests/nowhere"
    assert "/" in names["tests/unit/tools/test_route_scope.py"] and len(groups) > 1


def test_output_is_deterministic_sorted_untruncated_and_states_the_gaps(tmp_path):
    count = impact_report.MAX_TESTS_LISTED + 5
    root = _repo(tmp_path, {f"tests/unit/test_{i:03}.py": ARTIFACT for i in range(count)})
    out = route_scope.render_paths(root, ["docs/b.md", "tools/a.py"], "r1")
    assert out == route_scope.render_paths(root, ["tools/a.py", "docs/b.md", "tools/a.py"], "r1")
    listed = list(_tests_in(out))
    assert len(listed) == count and listed == sorted(listed)
    assert str(root) not in out
    assert out.startswith("# step 0: merge current origin/main first\n")
    for gap in route_scope.KNOWN_GAPS:
        assert f"gap {gap}\n" in out
    assert "CI never narrows" in impact_report.__doc__


def test_gate_commands_and_marker_are_the_ones_ci_runs():
    workflow = (REPO_ROOT / ".github" / "workflows" / "test.yml").read_text(encoding="utf-8")
    in_ci = [
        re.sub(r' --summary-out "\$GITHUB_STEP_SUMMARY"| --annotate', "", command).replace("/tmp/changed.txt", "<changed-file>")
        for command in re.findall(
            r"run: (python3 -m codebase\.(?:gates\.mypy_gate|health check|structure\.\w+)[^\n]*)", workflow)
    ]
    assert sorted(in_ci) == sorted(route_scope.CI_GATE_COMMANDS)
    assert route_scope.NOT_SLOW in workflow


def test_every_generator_check_script_declares_check():
    for command in route_scope.GENERATOR_CHECKS:
        parts = command.split()
        script = REPO_ROOT / (parts[2].replace(".", "/") + ".py" if parts[1] == "-m" else parts[1])
        source = script.read_text(encoding="utf-8")
        assert '"--check"' in source, command
        # A script that imports `tools.*` without putting the repo root on sys.path runs only with `-m`.
        if re.search(r"^from tools\.|^import tools\.", source, re.M) and "sys.path" not in source:
            assert parts[1] == "-m", command


@pytest.mark.parametrize("argv", [["--route", "r1"], ["--format", "paths"]])
def test_route_and_paths_format_require_each_other(argv):
    with pytest.raises(SystemExit):
        impact_report.main(argv + ["--paths", "docs/a.md"])


def test_main_prints_the_route_scope(tmp_path, capsys):
    argv = ["--repo-root", str(tmp_path), "--route", "r0", "--format", "paths", "--paths", "docs/a.md"]
    assert impact_report.main(argv) == 0
    assert capsys.readouterr().out == route_scope.render_paths(tmp_path, ["docs/a.md"], "r0")

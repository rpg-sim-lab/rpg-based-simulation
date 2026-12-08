"""`impact_report --route rN --format paths`: the local test scope per delivery route."""

import re
from pathlib import Path

import pytest

from tools.test_architecture import impact_report, route_scope

REPO_ROOT = Path(__file__).resolve().parents[3]
PLAIN = "def test_x():\n    assert 1\n"


def _repo(tmp_path: Path, files: dict) -> Path:
    for rel, text in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return tmp_path


def _tests_in(out: str) -> dict:
    return {m[1]: m[2] for m in re.finditer(r"^test (\S+)  \[([A-Z,]+)\]$", out, re.M)}


@pytest.mark.parametrize("name,text,letter,expected", [
    ("test_a.py", 'P = "docs/x.md"\n' + PLAIN, "R", True),
    ("test_a.py", 'P = "documents/x.md"\n' + PLAIN, "R", False),
    ("test_a.py", "def test_view_is_up_to_date():\n    pass\n", "R", True),
    ("test_a.py", "def test_view_is_current():\n    pass\n", "R", False),
    ("test_mechanism_registry_completeness_check.py", PLAIN, "R", True),
    ("test_a.py", 'P = ROOT / "src"\n' + PLAIN, "S", True),
    ("test_a.py", 'P = ROOT / "source"\n' + PLAIN, "S", False),
    ("test_a.py", 'P = here.parent / "src"\n' + PLAIN, "S", True),  # AST join; the regex needs ROOT or REPO*
    ("test_a.py", 'F = list(d.rglob(\n    "*.py"))\n' + PLAIN, "S", True),
    ("test_a.py", 'F = list(d.rglob("*.md"))\n' + PLAIN, "S", False),
    ("test_a.py", "import inspect\nS = inspect.getsource(len)\n" + PLAIN, "S", True),
    ("test_a.py", 'P = "src/engine/kernel.py"\n' + PLAIN, "S", True),
    ("test_a.py", "from src.engine import kernel\n" + PLAIN, "S", False),
    ("test_kernel_golden.py", PLAIN, "G", True),
    ("test_kernel.py", PLAIN, "G", False),
    ("test_a.py", 'D = HERE / "fixtures"\n' + PLAIN, "G", True),
    ("test_a.py", 'D = HERE / "data"\n' + PLAIN, "G", False),
])
def test_content_class_positive_and_negative(name, text, letter, expected):
    assert (letter in route_scope.content_classes(f"tests/unit/{name}", text)) is expected


def _sample(tmp_path: Path) -> Path:
    return _repo(tmp_path, {
        "src/engine/movement.py": "X = 1\n",
        "tools/thing.py": "Y = 1\n",
        "tests/unit/a/test_imports_movement.py": "from src.engine import movement\n" + PLAIN,
        "tests/unit/a/test_imports_tool.py": "import tools.thing\n" + PLAIN,
        "tests/unit/a/test_unrelated.py": PLAIN,
        "tests/unit/a/test_scan.py": 'P = "src/x"\n' + PLAIN,
        "tests/unit/a/test_golden.py": PLAIN,
        "tests/unit/a/test_artifact.py": 'P = "docs/x"\n' + PLAIN,
        "tests/unit/a/test_slow_artifact.py": 'import pytest\npytestmark = pytest.mark.slow\nP = "docs/x"\n' + PLAIN,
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
    assert "# set S: 1 file(s); src/ or tests/ changed" in out
    assert f"cmd pytest -n 1 {route_scope.NOT_SLOW} $(cat <test-list-file>)" in out
    for command in (*route_scope.GENERATOR_CHECKS, route_scope.CHANGED_FILE_COMMAND, *route_scope.CI_GATE_COMMANDS):
        assert f"cmd {command}\n" in out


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


def test_r3_prints_full_path_and_the_slow_corpus_command(tmp_path):
    out = route_scope.render_paths(tmp_path, ["data/worlds/frontier_marches/world.yaml"], "r3")
    assert "full-path:" in out and "needs an S9 + host slot" in out
    assert f'cmd pytest -n 1 -m "slow or extra_slow" {route_scope.SLOW_CORPUS_FILE} -k "frontier_marches"\n' in out
    assert route_scope.slow_corpus_command(["src/a.py"]).endswith(route_scope.SLOW_CORPUS_FILE)


def test_output_is_deterministic_sorted_untruncated_and_states_the_gaps(tmp_path):
    count = impact_report.MAX_TESTS_LISTED + 5
    root = _repo(tmp_path, {f"tests/unit/test_{i:03}.py": 'P = "docs/x"\n' + PLAIN for i in range(count)})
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

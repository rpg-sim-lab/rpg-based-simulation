"""The report-only delivery router (TCK-20261208-DELIVERY-ROUTE-SELECT-REPORT-ONLY).

Triggers are tested on real temporary git repositories. The replay test routes the committed fixture with the stored
parity flag, so the parity parser is NOT exercised on history there; the parser has its own tests here.
"""
from __future__ import annotations

import collections
import copy
import json
import subprocess
from pathlib import Path

import pytest
import yaml

from tools.delivery import pr_render, route_select
from tools.gate_checks import post_close_check

FIXTURE = Path(__file__).parent / "fixtures" / "delivery_route_replay.jsonl"
CONFIG = route_select.load_config()

BASE_FILES = {
    "registries/mechanisms.yaml": "mechanisms:\n  - id: combat\n    implemented_by: [src/engine/bound.py::Bound]\n",
    "docs/parity_ledger/a.yaml": (
        "entries:\n"
        "  - id: AAA-001\n    v2_evidence: 'src/engine/cited.py (`resolve_move`) and src/engine/other.py (`apply_trade`)'\n"
        "  - id: AAA-002\n    v2_evidence: 'src/engine/fileonly.py (whole module)'\n"
        "  - id: AAA-003\n    v2_evidence: 'src/engine/colon.py::Trade.settle'\n"),
    "src/engine/cited.py": "def resolve_move(a):\n    return a\n\n\ndef helper(b):\n    return b\n",
    "src/engine/other.py": "def resolve_move(a):\n    return a\n",
    "src/engine/fileonly.py": "def f():\n    return 1\n",
    "src/engine/colon.py": "class Trade:\n    def settle(self):\n        return 1\n",
    "src/engine/bound.py": "class Bound:\n    x = 1\n",
    "src/engine/plain.py": "def g(x):\n    return x\n",
    "tests/unit/test_plain.py": "def test_g():\n    assert 1\n    assert 2\n",
    "docs/a.md": "a\n",
}


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


def _write(root: Path, files: dict) -> None:
    for name, text in files.items():
        path = root / name
        if text is None:
            path.unlink()
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def _commit(root: Path, files: dict, message: str) -> None:
    _write(root, files)
    _git(root, "add", "-A")
    _git(root, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", message)


@pytest.fixture()
def repo(tmp_path):
    root = tmp_path / "r"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    _commit(root, BASE_FILES, "base")
    _git(root, "checkout", "-q", "-b", "work")
    return root


def _route(repo: Path, files: dict, config: dict | None = None) -> route_select.RouteResult:
    _commit(repo, files, "change")
    return route_select.compute(repo, "main", "HEAD", route_select.Options(config=config))


def _triggers(result, level=None) -> set:
    return {r.trigger for r in result.reasons if level in (None, r.level)}


def _lines(n: int) -> str:
    return "".join(f"X{i} = {i}\n" for i in range(n))


# --------------------------------------------------------------------------- AC1: each trigger


@pytest.mark.parametrize("path, route", [
    ("data/content/a.yaml", "R3"), ("config/a.yaml", "R3"), ("content/a.py", "R3"), ("src/core/state.py", "R3"),
    ("tools/migrations/a.py", "R3"), ("tests/fixtures/a.json", "R3"), ("codebase/baselines/a.jsonl", "R3"),
    (".github/workflows/a.yml", "R2"), ("tools/a.py", "R1"), ("README.md", "R1"),
    ("docs/mechanics/a.md", "R0"), ("docs/engine/a.md", "R0"), ("docs/testing/migration_ci_lanes.md", "R0"),
    ("agent-working/tickets/todos/a.md", "R0"),
])
def test_each_path_trigger_alone(path, route):
    assert route_select.heaviest(route_select.path_and_size_reasons([path], 0, CONFIG)) == route


@pytest.mark.parametrize("paths, src_lines, route", [
    (["src/engine/a.py"], 150, "R1"), (["src/engine/a.py"], 151, "R2"),
    (["src/engine/a.py"], 400, "R2"), (["src/engine/a.py"], 401, "R3"),
    ([f"src/engine/{i}.py" for i in range(5)], 5, "R1"), ([f"src/engine/{i}.py" for i in range(6)], 6, "R2"),
    (["src/engine/a.py", "src/world/b.py"], 2, "R2"), (["src/domains/x/a.py", "src/domains/y/b.py"], 2, "R2"),
    (["src/domains/x/a.py", "src/domains/x/b.py"], 2, "R1"), (["src/api/a.py"], 1, "R2"),
])
def test_size_file_count_and_layer_triggers(paths, src_lines, route):
    assert route_select.heaviest(route_select.path_and_size_reasons(paths, src_lines, CONFIG)) == route


def test_docs_and_ledger_changes_alone_stay_r0_and_monitoring_is_ignored(repo):
    result = _route(repo, {"docs/a.md": "b\n", "docs/parity_ledger/a.yaml": "entries: []\n",
                           "agent-working/agent-monitoring/data/x.jsonl": "{}\n"})
    assert (result.route, result.unknown, result.selector) == ("R0", [], "r0")


def test_the_heaviest_trigger_wins(repo):
    result = _route(repo, {"tools/a.py": "x = 1\n", ".github/workflows/w.yml": "a: 1\n", "data/a.yaml": "a: 1\n"})
    assert result.route == "R3" and {"R1", "R2", "R3"} <= {r.level for r in result.reasons}


def test_src_lines_count_added_plus_deleted(repo):
    _commit(repo, {"src/engine/big.py": _lines(100)}, "grow")
    _git(repo, "branch", "-f", "main", "HEAD")
    result = _route(repo, {"src/engine/big.py": _lines(100).replace("X", "Y")})  # 100 deleted + 100 added
    assert result.route == "R2" and "src lines" in _triggers(result, "R2")


@pytest.mark.parametrize("new_text, route", [
    ("def resolve_move(a):\n    return a + 1\n\n\ndef helper(b):\n    return b\n", "R3"),  # inside the cited symbol
    ("def resolve_move(a):\n    return a\n\n\ndef helper(b):\n    return b + 1\n", "R1"),  # outside it
    ("def helper(b):\n    return b\n", "R3"),                                             # the cited symbol deleted
])
def test_parity_hunk_inside_or_outside_a_cited_symbol(repo, new_text, route):
    result = _route(repo, {"src/engine/cited.py": new_text})
    assert result.route == route and result.unknown == []


def test_a_multi_path_citation_gives_each_path_only_its_own_symbol(repo):
    result = _route(repo, {"src/engine/other.py": "def resolve_move(a):\n    return a + 1\n"})
    assert result.route == "R1"  # resolve_move is cited for cited.py, apply_trade for other.py


def test_a_file_only_citation_is_not_a_trigger(repo):
    assert _route(repo, {"src/engine/fileonly.py": "def f():\n    return 2\n"}).route == "R1"


def _with_level(name: str, level: str) -> dict:
    config = copy.deepcopy(CONFIG)
    config["triggers"][name] = level
    return config


@pytest.mark.parametrize("level, route, shown", [("r3", "R3", "R3"), ("r2", "R2", "R2"), ("info", "R1", route_select.INFO)])
def test_a_double_colon_citation_follows_its_data_level(repo, level, route, shown):
    result = _route(repo, {"src/engine/colon.py": "class Trade:\n    def settle(self):\n        return 2\n"},
                    config=_with_level("parity_symbol_pair", level))
    assert result.route == route and "parity path::symbol pair" in _triggers(result, shown)


def test_the_parser_reads_a_real_ledger_shape():
    text = ("docs/world/modules_contract.md + src/worldmodules/repository.py:1 (WORLD-MOD-004/005) + "
            "src/worldassembly/context.py::CompileContext.register_perspective + src/core/a.py (`Alpha.beta()`)")
    backtick, colon = route_select.evidence_citations(text)
    assert backtick == {"src/core/a.py": {"beta"}}
    assert colon == {"src/worldassembly/context.py": {"register_perspective"}}


@pytest.mark.parametrize("level, route, shown", [("r3", "R3", "R3"), ("r2", "R2", "R2"), ("info", "R1", route_select.INFO)])
def test_the_mechanisms_trigger_follows_its_data_level(repo, level, route, shown):
    result = _route(repo, {"src/engine/bound.py": "class Bound:\n    x = 2\n"}, config=_with_level("mechanisms", level))
    assert result.route == route and _triggers(result, shown) >= {"mechanism implemented_by"}


def test_v2_ships_the_decided_trigger_levels():
    """Owner #1045 7575476399 and 7575481038: a `::` pair is R3, mechanisms and test weakening are R2. Changing one is a
    reviewed data edit that moves the replay shares recorded in TCK-20261208-DELIVERY-ROUTE-FIELDS-AND-CONSISTENCY."""
    assert CONFIG["triggers"] == {"parity_symbol_pair": "r3", "mechanisms": "r2", "test_weakening": "r2"}


@pytest.mark.parametrize("text, weakened", [
    ("def test_g():\n    assert 1\n", True),                                                 # an assert removed
    ("def helper():\n    assert 1\n    assert 2\n", True),                                    # the test removed
    ("import pytest\n\n\n@pytest.mark.skip\ndef test_g():\n    assert 1\n    assert 2\n", True),
    ("import pytest\n\n\ndef test_g():\n    pytest.xfail('x')\n    assert 1\n    assert 2\n", True),
    ("def test_g():\n    assert 3\n    assert 4\n", False),                                   # edited, same count
    ("def check():\n    assert 2\n\n\ndef test_g():\n    assert 1\n    check()\n", False),     # moved into a helper
    (None, True),                                                                             # the file deleted
])
def test_test_weakening(repo, text, weakened):
    result = _route(repo, {"tests/unit/test_plain.py": text})
    assert ("test weakening" in _triggers(result, "R2")) is weakened and result.unknown == []


@pytest.mark.parametrize("level, route, shown", [("r3", "R3", "R3"), ("r2", "R2", "R2"), ("info", "R1", route_select.INFO)])
def test_the_weakening_trigger_follows_its_data_level(repo, level, route, shown):
    result = _route(repo, {"tests/unit/test_plain.py": None}, config=_with_level("test_weakening", level))
    assert result.route == route and _triggers(result, shown) >= {"test weakening"}


@pytest.mark.parametrize("added, route", [("def public():\n    pass\n", "R2"), ("def _private():\n    pass\n", "R1")])
def test_a_new_public_src_symbol_is_r2(repo, added, route):
    assert _route(repo, {"src/engine/plain.py": BASE_FILES["src/engine/plain.py"] + "\n\n" + added}).route == route


def test_a_renamed_src_file_is_compared_with_its_old_path(repo):
    result = _route(repo, {"src/engine/plain.py": None, "src/engine/moved.py": BASE_FILES["src/engine/plain.py"]})
    assert result.route == "R1" and result.unknown == []


def test_an_unreadable_trigger_is_unknown_and_the_route_a_lower_bound(repo):
    result = _route(repo, {"registries/mechanisms.yaml": ": : :\n", "tools/a.py": "x = 1\n"})
    assert result.label == "at least R1" and result.unknown[0].startswith("mechanisms:")


# --------------------------------------------------------------------------- AC2: the replay fixture


def test_the_replay_fixture_shares():
    """Variant B's replay said R0 17.0, R1 52.3, R2 11.9, R3 18.7. This router gives the shares below: the replay also
    counted docs files named *migration* as R3 (16 PRs) and top-level *.md as R0 (5 PRs). Changing a pin is an owner ask."""
    rows = [json.loads(line) for line in FIXTURE.read_text(encoding="utf-8").splitlines()]
    counts = collections.Counter(
        "R3" if r["y"] else route_select.heaviest(route_select.path_and_size_reasons(r["p"], r["s"], CONFIG))
        for r in rows)
    assert len(rows) == 923
    for route, share in {"R0": 16.5, "R1": 53.6, "R2": 12.9, "R3": 17.0}.items():
        assert abs(100 * counts[route] / len(rows) - share) <= 1.0, (route, counts)


# --------------------------------------------------------------------------- AC3: module-path patterns


def test_a_bare_stem_mention_is_not_a_hit_and_the_three_forms_are(repo):
    _commit(repo, {
        "tests/unit/test_word.py": "# legality is only a word here\nlegality = 1\n",
        "tests/unit/test_dotted.py": "import src.engine.legality\n",
        "tests/unit/test_from.py": "from src.engine import legality\n",
        "tests/unit/test_paren.py": "from src.engine import (\n    other,\n    legality,\n)\n",
        "tests/unit/test_path.py": "P = 'src/engine/legality.py'\n",
        "tests/unit/test_neighbour.py": "from src.engine import other\nimport src.engine.legality_extra\nlegality = 1\n",
    }, "tests")
    _git(repo, "branch", "-f", "main", "HEAD")
    result = _route(repo, {"src/engine/legality.py": "x = 1\n"})
    assert [item["module"] for item in result.grep] == ["src.engine.legality"]
    assert sorted(result.grep[0]["hits"]) == [
        f"tests/unit/test_{n}.py" for n in ("dotted", "from", "paren", "path")]


# --------------------------------------------------------------------------- AC4: the anti-quick-fix checks

DONE_TICKET = "agent-working/tickets/done/TCK-20261208-X.md"
CHANGED_SRC = {"src/engine/plain.py": "def g(x):\n    return x + 1\n"}


def _ticket(approach: str) -> str:
    return f"---\nphase: done\n---\n\n# T\n\n## Approach\n{approach}\n\n## Revert Path\nr\n"


@pytest.mark.parametrize("approach, state", [("Covers: every caller of g.", "met"), ("Fix it.\nCovers:", "not met")])
def test_covers_line(repo, approach, state):
    result = _route(repo, {**CHANGED_SRC, DONE_TICKET: _ticket(approach)})
    assert result.checks["covers"].startswith(state)


def test_covers_is_not_applicable_without_a_closing_ticket(repo):
    assert _route(repo, CHANGED_SRC).checks["covers"].startswith("not applicable")


@pytest.mark.parametrize("body, test_state, inputs_state", [
    (None, "not met", "not met (no new"),
    ("def test_g():\n    assert g(1)\n    assert g(1)\n", "met", "not met (one input)"),
    ("def test_g():\n    assert g(1)\n    assert g(2)\n", "met", "met"),
    ("import pytest\n\n\n@pytest.mark.parametrize('v', [1])\ndef test_g(v):\n    assert g(v)\n    assert v\n",
     "met", "not met (one input)"),
    ("import pytest\n\n\n@pytest.mark.parametrize('v', [1, 2])\ndef test_g(v):\n    assert g(v)\n    assert v\n",
     "met", "met"),
    ("import pytest\n\n\n@pytest.mark.parametrize('v', CASES)\ndef test_g(v):\n    assert g(v)\n    assert v\n",
     "met", "not met (cases not literal)"),
])
def test_the_test_and_inputs_checks(repo, body, test_state, inputs_state):
    files = dict(CHANGED_SRC) if body is None else {**CHANGED_SRC, "tests/unit/test_plain.py": body}
    checks = _route(repo, files).checks
    assert checks["test"].startswith(test_state) and checks["inputs"].startswith(inputs_state)


def test_checks_are_not_applicable_on_r0_and_inputs_without_a_changed_function(repo):
    assert set(_route(repo, {"docs/a.md": "z\n"}).checks.values()) == {"not applicable (R0)"}
    assert _route(repo, {"tools/a.yaml": "a: 1\n"}).checks["inputs"].startswith("not applicable")


# --------------------------------------------------------------------------- CLI and the data file


def test_cli_json_and_expect_exit_codes(repo, monkeypatch, capsys):
    _commit(repo, {"data/a.yaml": "a: 1\n"}, "change")
    args = ["--root", str(repo), "--base", "main"]
    assert route_select.main([*args, "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["route"] == "R3"
    assert route_select.main([*args, "--expect", "R2"]) == 3
    assert route_select.main([*args, "--expect", "R3"]) == 0


def test_cli_unreadable_base_is_unknown_and_exit_0(repo, capsys):
    assert route_select.main(["--root", str(repo), "--base", "no-such-ref"]) == 0
    assert capsys.readouterr().out.startswith("route: unknown")


def test_a_data_file_missing_a_key_raises(tmp_path):
    data = copy.deepcopy(CONFIG)
    del data["triggers"]["mechanisms"]
    path = tmp_path / "r.yaml"
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    with pytest.raises(ValueError, match="mechanisms"):
        route_select.load_config(path)


def test_a_trigger_level_outside_r3_r2_info_raises(tmp_path):
    path = tmp_path / "r.yaml"
    path.write_text(yaml.safe_dump(_with_level("test_weakening", "r4")), encoding="utf-8")
    with pytest.raises(ValueError, match="test_weakening"):
        route_select.load_config(path)


# --------------------------------------------------------------------------- AC5: the two hooks


def test_pr_render_route_line(repo):
    _commit(repo, {"data/a.yaml": "a: 1\n"}, "change")
    line = pr_render.delivery_route_line(base_ref="main", root=repo)
    assert line == "Route: R3 (script: path data/a.yaml; non-doc change data/a.yaml)"


def test_pr_render_route_line_reads_the_tools_own_repo_from_any_cwd(tmp_path, monkeypatch):
    seen = []

    def recording(cmd, timeout=30):
        seen.append(cmd)
        raise AssertionError("stop at the first git call")

    monkeypatch.chdir(tmp_path)
    pr_render.delivery_route_line(recording)
    assert seen[0][:3] == ["git", "-C", str(Path(pr_render.__file__).resolve().parents[2])]


def test_pr_render_route_line_never_raises():
    def broken(cmd, timeout=30):
        raise AssertionError("no git here")
    assert pr_render.delivery_route_line(broken) == "Route: unknown (AssertionError)"


def test_the_route_line_is_in_the_ticketless_body():
    body = pr_render.render_ticketless_body("t", "w", [], pr_render.load_template(), [], route_line="Route: R0 (x)")
    assert "Route: R0 (x)" in body.split("## Tickets")[1].split("## Review notes")[0]


def _context(repo: Path, **over) -> post_close_check.Context:
    values = dict(root=repo, event="pull_request", changed=["data/a.yaml"], base_done=set(), needs=None,
                  workflow_text=None, base_sha="main", head_sha="HEAD")
    values.update(over)
    return post_close_check.Context(**values)


def test_the_close_check_route_line_is_info_only(repo):
    _commit(repo, {"data/a.yaml": "a: 1\n"}, "change")
    line = post_close_check.route_report_line(_context(repo))
    assert line.state == "info" and line.detail.startswith("Route: R3")


def test_a_failing_router_is_unknown_and_the_check_still_exits_0(repo, monkeypatch, capsys):
    def boom(*args, **kwargs):
        raise RuntimeError("x")
    monkeypatch.setattr(route_select, "compute", boom)
    line = post_close_check.route_report_line(_context(repo))
    assert line.state.startswith("unknown") and line.state != post_close_check.FLAG
    monkeypatch.setattr(post_close_check, "context_from_env", lambda root, env: _context(repo))
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    assert post_close_check.main(["ci", "--root", str(repo)]) == 0
    assert "route" in capsys.readouterr().out

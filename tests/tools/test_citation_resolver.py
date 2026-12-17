"""TCK-20261116-DOC-CITATION-RESOLVER-REPORT-ONLY: the report-only citation resolver.

Order is binding: the fixture controls come first (document controls, then the comment controls), then the grammar.
Every test builds a fixture repo under tmp_path; nothing reads the real tree (the real-tree controls live in the
recorded baseline step, never in a test that can turn a PR red).
"""
from __future__ import annotations

import json
import sys
import textwrap
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from tools.gate_checks import citation_resolver as cr  # noqa: E402

CODE = textwrap.dedent('''
    """Module docstring."""
    from dataclasses import dataclass
    import enum


    LIMIT = 3


    def decorator(fn):
        return fn


    @decorator
    def decorated():
        return 1


    def outer():
        def inner():
            return 2
        return inner


    class Phase:
        def run(self):
            return 1

        class Nested:
            pass


    @dataclass
    class Rec:
        field: int = 0
        other: str = ""


    class Color(enum.Enum):
        RED = 1


    async def waiter():
        return 1
''')


def make(tmp_path: Path, files: dict, ignored=()) -> cr.Repo:
    for rel, text in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return cr.Repo.from_walk(tmp_path, ignored)


def run_docs(tmp_path, doc_text, files=None, doc="docs/engine/x.md"):
    repo = make(tmp_path, {"src/a.py": CODE, doc: doc_text, **(files or {})})
    verdicts, unreadable = cr.collect(repo, "docs")
    return [(v.citation.raw, v.status) for v in verdicts], unreadable, repo


def comments(tmp_path, source, files=None):
    repo = make(tmp_path, {"src/a.py": CODE, "src/b.py": source, **(files or {})})
    verdicts, _ = cr.collect(repo, "comments")
    return {v.citation.raw: v.status for v in verdicts if v.citation.doc == "src/b.py"}


# ---------------------------------------------------------------- scope 1 controls (first, binding)


def test_positive_control_removed_symbol_is_flagged(tmp_path):
    got, _, _ = run_docs(tmp_path, "The rule lives in `src/a.py::Gone`.\n")
    assert got == [("src/a.py::Gone", cr.DEAD_SYMBOL)]


def test_negative_control_nested_decorated_and_dataclass_field_are_not_flagged(tmp_path):
    cited = ["src/a.py::inner", "src/a.py::outer.inner", "src/a.py::decorated", "src/a.py::Rec.field",
             "src/a.py::Rec", "src/a.py::field"]
    got, _, _ = run_docs(tmp_path, "\n".join(f"See `{c}`." for c in cited) + "\n")
    assert [s for _, s in got] == [cr.RESOLVED] * len(cited)


# ---------------------------------------------------------------- scope 5 controls (first among comment tests)


def test_comment_positive_control_removed_path_is_flagged(tmp_path):
    got = comments(tmp_path, "# see src/gone.py for the old rule\nx = 1\n")
    assert got == {"src/gone.py": cr.DEAD_PATH}


def test_comment_negative_control_existing_file_and_nested_function_not_flagged(tmp_path):
    got = comments(tmp_path, "# see src/a.py::inner and src/a.py\nx = 1\n")
    assert got == {"src/a.py::inner": cr.RESOLVED, "src/a.py": cr.RESOLVED}


# ---------------------------------------------------------------- comment mode


def test_comment_docstring_pointer_and_non_docstring_string(tmp_path):
    src = '"""Module note: tools/x_missing.py."""\nTEXT = "src/not_a_comment.py"\n\n\ndef f():\n    """Uses src/a.py::waiter."""\n'
    got = comments(tmp_path, src)
    assert got == {"tools/x_missing.py": cr.DEAD_PATH, "src/a.py::waiter": cr.RESOLVED}


def test_comment_placeholder_and_glob_and_bare_word_are_not_citations(tmp_path):
    got = comments(tmp_path, "# src/<name>.py and src/*.py and src/engine and docs\nx = 1\n")
    assert got == {}


def test_comment_file_that_does_not_parse_is_listed_once_and_the_run_continues(tmp_path):
    repo = make(tmp_path, {"src/a.py": CODE, "src/b.py": "def broken(:\n", "src/c.py": "# src/gone.py\n"})
    verdicts, unreadable = cr.collect(repo, "comments")
    assert unreadable == ["src/b.py"]
    assert [v.status for v in verdicts] == [cr.DEAD_PATH]


# ---------------------------------------------------------------- grammar, one per row


def test_path_file_directory_and_dead_with_nearest_parent(tmp_path):
    got, _, repo = run_docs(tmp_path, "`src/a.py` `src/` `src/gone/x.py` `docs/engine/`\n")
    assert [s for _, s in got] == [cr.RESOLVED, cr.RESOLVED, cr.DEAD_PATH, cr.RESOLVED]
    assert repo.nearest_parent("src/gone/x.py") == "src/"


def test_methods_nested_class_enum_member_constant_async(tmp_path):
    cited = ["Phase.run", "Phase.Nested", "Color.RED", "LIMIT", "waiter", "Phase.missing", "Other.run"]
    got, _, _ = run_docs(tmp_path, "\n".join(f"`src/a.py::{c}`" for c in cited) + "\n")
    assert [s for _, s in got] == [cr.RESOLVED] * 5 + [cr.DEAD_SYMBOL] * 2


def test_qualified_name_needs_the_real_nesting(tmp_path):
    got, _, _ = run_docs(tmp_path, "`src/a.py::Rec.inner` `src/a.py::outer.field`\n")
    assert [s for _, s in got] == [cr.DEAD_SYMBOL, cr.DEAD_SYMBOL]


def test_symbol_only_re_exported_reads_dead_with_the_reason(tmp_path):
    files = {"src/pkg/__init__.py": "from src.a import Phase\n"}
    repo = make(tmp_path, {"src/a.py": CODE, "docs/engine/x.md": "`src/pkg/__init__.py::Phase`\n", **files})
    (v,), _ = cr.collect(repo, "docs")
    assert v.status == cr.DEAD_SYMBOL and "not defined in this file" in v.detail


def test_symbol_under_type_checking_and_try_counts(tmp_path):
    src = "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    class Hidden:\n        pass\ntry:\n    def guarded():\n        pass\nexcept ImportError:\n    pass\n"
    got, _, _ = run_docs(tmp_path, "`src/t.py::Hidden` `src/t.py::guarded`\n", {"src/t.py": src})
    assert [s for _, s in got] == [cr.RESOLVED, cr.RESOLVED]


def test_non_python_symbol_is_path_only(tmp_path):
    got, _, _ = run_docs(tmp_path, "`frontend/app.js::render` `frontend/gone.js::render`\n", {"frontend/app.js": "x"})
    assert [s for _, s in got] == [cr.UNCHECKED, cr.DEAD_PATH]


def test_line_numbers_are_never_checked(tmp_path):
    got, _, _ = run_docs(tmp_path, "`src/a.py:73-74` `src/a.py:99999` `src/a.py::decorated:80` `src/a.py::Gone:80`\n")
    assert [s for _, s in got] == [cr.RESOLVED, cr.RESOLVED, cr.RESOLVED, cr.DEAD_SYMBOL]


def test_dotted_module_symbol(tmp_path):
    files = {"src/core/__init__.py": "", "src/core/reg.py": "class ItemRegistry:\n    pass\n"}
    got, _, _ = run_docs(tmp_path, "`src.core.reg.ItemRegistry` `src.core.reg.Gone` `src.core.reg` `src.nope.Mod`\n", files)
    assert [s for _, s in got] == [cr.RESOLVED, cr.DEAD_SYMBOL, cr.RESOLVED, cr.DEAD_PATH]


def test_flags_with_a_path_and_alone(tmp_path):
    cli = "import argparse\np = argparse.ArgumentParser()\np.add_argument('--seed')\np.add_argument('-w', '--workers')\n"
    got, _, _ = run_docs(tmp_path, "`tools/cli.py --seed` `tools/cli.py --missing` `--workers` `--absent-everywhere`\n",
                         {"tools/cli.py": cli})
    assert [s for _, s in got] == [cr.RESOLVED, cr.DEAD_SYMBOL, cr.RESOLVED, cr.DEAD_SYMBOL]


def test_pytest_ids_class_method_and_param(tmp_path):
    t = "class TestA:\n    def test_b(self):\n        pass\n\n\ndef test_free():\n    pass\n"
    cited = ["tests/test_a.py::TestA::test_b", "tests/test_a.py::TestA::test_b[param-1]", "tests/test_a.py::TestA::test_gone",
             "tests/test_a.py::TestGone::test_b", "tests/test_a.py::test_free"]
    got, _, _ = run_docs(tmp_path, "\n".join(f"`{c}`" for c in cited) + "\n", {"tests/test_a.py": t})
    assert [s for _, s in got] == [cr.RESOLVED, cr.RESOLVED, cr.DEAD_SYMBOL, cr.DEAD_SYMBOL, cr.RESOLVED]


def test_bare_fragment_attaches_to_the_path_before_it_or_is_no_path(tmp_path):
    t = "class TestA:\n    def test_b(self):\n        pass\n"
    got, _, _ = run_docs(tmp_path, "`tests/test_a.py` then `::TestA::test_b` and `::TestA::test_gone`\n\n`::TestX::test_y` alone\n",
                         {"tests/test_a.py": t})
    assert [s for _, s in got] == [cr.RESOLVED, cr.RESOLVED, cr.DEAD_SYMBOL, cr.NO_PATH]


def test_path_followed_by_a_parenthesised_symbol_is_one_citation(tmp_path):
    got, _, _ = run_docs(tmp_path, "`src/a.py` (`outer`) and `src/a.py` (`Gone`) and `src/a.py` (not `Gone` here)\n")
    assert [s for _, s in got] == [cr.RESOLVED, cr.DEAD_SYMBOL, cr.RESOLVED]


def test_glob_placeholder_fence_and_link_are_not_read(tmp_path):
    text = "`src/*.py` `src/<x>.py` `docs/{a}/b.md` `src/...`\n```\n`src/gone.py`\n```\n[`label`](src/gone.py)\n"
    got, _, _ = run_docs(tmp_path, text)
    assert [s for _, s in got if s != cr.SKIPPED] == []
    assert [s for _, s in got] == [cr.SKIPPED] * 4


def test_double_backtick_span_is_read(tmp_path):
    got, _, _ = run_docs(tmp_path, "``src/gone.py``\n")
    assert got == [("src/gone.py", cr.DEAD_PATH)]


def test_ordinary_code_and_prose_spans_are_not_citations(tmp_path):
    got, _, _ = run_docs(tmp_path, "`x = 1` `True` `WorldState` `def f()` `a/b.py` `README.md`\n")
    assert got == []


# ---------------------------------------------------------------- generated / untracked class


def test_ignored_paths_are_generated_not_dead(tmp_path):
    got, _, _ = run_docs(tmp_path, "`agent-working/agent-monitoring/data/2026-W51/runs.jsonl` `src/zzz.db` `src/built/o.py` `src/gone.py`\n")
    assert [s for _, s in got] == [cr.GENERATED, cr.GENERATED, cr.DEAD_PATH, cr.DEAD_PATH]


def test_gitignore_hook_marks_generated(tmp_path):
    repo = make(tmp_path, {"src/a.py": CODE, "docs/engine/x.md": "`src/built/out.py` `src/gone.py`\n"},
                ignored_globs := ("src/built/*",))
    assert ignored_globs
    verdicts, _ = cr.collect(repo, "docs")
    assert [v.status for v in verdicts] == [cr.GENERATED, cr.DEAD_PATH]


def test_dead_path_never_also_reports_a_symbol(tmp_path):
    got, _, _ = run_docs(tmp_path, "`src/gone.py::Phase`\n")
    assert got == [("src/gone.py::Phase", cr.DEAD_PATH)]


# ---------------------------------------------------------------- yaml ledger, doc set


def test_parity_ledger_yaml_strings_and_test_path_field(tmp_path):
    ledger = ("- id: P-1\n  v2_evidence: '`src/a.py` (`outer`), `src/gone.py` (`x`)'\n  test_path: tests/gone/test_x.py\n"
              "- id: P-2\n  v2_evidence: '`src/a.py::Gone`'\n")
    repo = make(tmp_path, {"src/a.py": CODE, "docs/parity_ledger/s.yaml": ledger})
    verdicts, _ = cr.collect(repo, "docs")
    assert [(v.citation.where, v.status) for v in verdicts] == [("P-1", cr.RESOLVED), ("P-1", cr.DEAD_PATH), ("P-2", cr.DEAD_SYMBOL)]


def test_doc_set_covers_only_the_authoritative_set(tmp_path):
    files = {p: "x\n" for p in ["docs/engine/a.md", "docs/mechanics/b.md", "docs/world_rules/c/d.md", "docs/guidelines/intentional_divergences.md",
                                "docs/parity_ledger/e.yaml", "docs/plans/f.md", "docs/engine/archive/g.md", "docs/archive/h.md", "docs/engine/i.txt"]}
    repo = make(tmp_path, files)
    assert cr.doc_set(repo) == ["docs/engine/a.md", "docs/guidelines/intentional_divergences.md",
                                "docs/mechanics/b.md", "docs/parity_ledger/e.yaml", "docs/world_rules/c/d.md"]


# ---------------------------------------------------------------- report


DOC = "`src/a.py::Gone` `src/gone.py` `agent-working/agent-monitoring/data/o.jsonl` `src/a.py::Phase` `src/*.py`\n"


def test_report_counts_add_up_and_second_run_is_byte_identical(tmp_path):
    repo = make(tmp_path, {"src/a.py": CODE, "docs/engine/x.md": DOC, "docs/mechanics/y.md": "`src/gone.py`\n"})
    v1, u1 = cr.collect(repo, "docs")
    t = cr.tally(v1)
    assert t["by_doc"]["docs/engine/x.md"]["citations"] == 5 and t["by_doc"]["docs/engine/x.md"][cr.DEAD_PATH] == 1
    assert t["by_area"]["engine"][cr.DEAD_SYMBOL] == 1 and t["by_area"]["mechanics"][cr.DEAD_PATH] == 1
    text = cr.render(v1, u1, "docs", "abc")
    assert text == cr.render(*cr.collect(repo, "docs"), "docs", "abc")
    assert text.startswith("citation resolver  head abc  mode docs  (report-only: exit 0)")
    assert "DEAD_PATH" in text and "GENERATED" in text and "DEAD_SYMBOL" in text and "-- total" in text


def test_report_is_independent_of_file_order(tmp_path):
    repo = make(tmp_path, {"src/a.py": CODE, "docs/engine/x.md": DOC, "docs/engine/w.md": "`src/gone.py`\n"})
    v, u = cr.collect(repo, "docs")
    assert cr.render(v, u, "docs", "h") == cr.render(list(reversed(v)), u, "docs", "h")


def test_json_output_and_exit_code_zero_with_findings(tmp_path, monkeypatch, capsys):
    make(tmp_path, {"src/a.py": CODE, "docs/engine/x.md": DOC})
    monkeypatch.setattr(cr.Repo, "from_git", classmethod(lambda cls, root: cr.Repo.from_walk(root)))
    assert cr.main(["docs", "--root", str(tmp_path), "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["docs"]["by_doc"]["docs/engine/x.md"]["DEAD_PATH"] == 1


def test_a_crash_prints_one_error_line_and_still_exits_zero(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cr.Repo, "from_git", classmethod(lambda cls, root: cr.Repo.from_walk(root)))
    monkeypatch.setattr(cr, "collect", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom")))
    assert cr.main(["docs", "--root", str(tmp_path)]) == 0
    assert "ERROR: citation resolver stopped: RuntimeError: boom" in capsys.readouterr().err


def test_unreadable_document_is_listed_and_the_rest_continues(tmp_path):
    repo = make(tmp_path, {"src/a.py": CODE, "docs/parity_ledger/bad.yaml": "a: [unclosed\n", "docs/engine/x.md": "`src/gone.py`\n"})
    verdicts, unreadable = cr.collect(repo, "docs")
    assert unreadable == ["docs/parity_ledger/bad.yaml"] and [v.status for v in verdicts] == [cr.DEAD_PATH]


def test_ci_mode_writes_the_step_summary(tmp_path, monkeypatch):
    make(tmp_path, {"src/a.py": CODE, "docs/engine/x.md": DOC})
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    monkeypatch.setattr(cr.Repo, "from_git", classmethod(lambda cls, root: cr.Repo.from_walk(root)))
    assert cr.main(["ci", "--root", str(tmp_path)]) == 0
    assert "citation resolver" in summary.read_text()


# ---------------------------------------------------------------- baseline helpers


def test_designer_mode_counts_match_a_hand_count(tmp_path):
    md = "`src/a.py` `src/gone.py:12` `src/*.py` `docs/engine/` `tools/x` `not/a/root.py` `README.md`\n"
    repo = make(tmp_path, {"src/a.py": CODE, "docs/engine/x.md": md, "docs/archive/old.md": "`src/gone.py`\n"})
    assert cr.designer_counts(repo) == {"engine": [4, 2]}


def test_real_control_helper_reports_where_a_name_is_defined(tmp_path):
    repo = make(tmp_path, {"src/a.py": CODE, "src/b.py": "def process_active_contracts():\n    pass\n"})
    out = cr.real_controls(repo, cr.SymbolIndex(repo))
    assert out["defined_in"]["process_active_contracts"] == ["src/b.py"] and out["defined_in"]["WorldState"] == []
    assert out["knowledge_gateway_mcp_dead"] is True

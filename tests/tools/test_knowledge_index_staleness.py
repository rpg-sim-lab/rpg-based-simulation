"""Tests for TCK-20261006-KNOWLEDGE-INDEX-STALE-WARNING: a search says when its worktree's index is stale."""
from __future__ import annotations

import importlib.util
import json
import os
import sqlite3
import sys
import types
from argparse import Namespace
from pathlib import Path

import pytest

from tools.agent_working_paths import KNOWLEDGE_INDEX, STORED_ARTIFACTS, TICKETS

# The real embedding builds load the sentence-transformers model and need about 4.7-4.9 GB of virtual address space (peak RSS
# stays near 1.4-1.6 GB), more than the medium budget's 4 GB RLIMIT_AS (TCK-20261111-KNOWLEDGE-INDEX-BUILD-MEMORY-BOUNDED).
pytestmark = pytest.mark.resource_budget_large

_REPO_ROOT = Path(__file__).parent.parent.parent


def _load(name: str, path: Path) -> types.ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod  # a dataclass in the module resolves its own module through sys.modules
    spec.loader.exec_module(mod)
    return mod


_ks = _load("knowledge_search_staleness_under_test", _REPO_ROOT / "tools" / "knowledge_search.py")


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture()
def corpus(tmp_path, monkeypatch):
    """A built index over a tiny corpus, built the way a real build is: corpus root "." as cwd."""
    root = tmp_path / "wt"
    _write(root / TICKETS / "done" / "TCK-20260101-A.md", "# TCK-20260101-A\n\n## Request Summary\nFix the thing.\n\n## Scope\nx\n")
    _write(root / STORED_ARTIFACTS / "TCK-20260101-A" / "investigation.md", "Findings about the thing.")
    _write(root / TICKETS / "working_log.csv", "timestamp,ticket_id,title,status,summary,artifacts_path\n2026-01-01,TCK-20260101-A,T,DONE,S,none\n")
    _write(root / "docs" / "mechanics" / "one.md", "# One\n\nBody of one.\n")
    _write(root / "docs" / "archive" / "old.md", "# Old\n\nNever indexed.\n")
    monkeypatch.chdir(root)
    db = root / "index" / "knowledge.db"
    db.parent.mkdir()
    db.touch()
    _ks._write_manifest(_ks._collect_corpus(Path(".")), db)
    return root, db


def _bump(path: Path) -> None:
    stat = path.stat()
    os.utime(path, (stat.st_atime + 100, stat.st_mtime + 100))


def test_a_current_index_has_no_staleness(corpus):
    root, db = corpus
    assert _ks.index_staleness(db, root) is None
    assert _ks.stale_warning(None) is None


def test_the_stat_walk_covers_exactly_what_the_build_indexed(corpus):
    root, _ = corpus
    built = {d["path"] for d in _ks._collect_corpus(Path("."))}
    assert set(_ks._corpus_source_paths(root)) == built


def test_a_touched_file_counts_as_one_changed(corpus):
    root, db = corpus
    _bump(root / "docs" / "mechanics" / "one.md")
    assert _ks.index_staleness(db, root) == {"changed": 1, "new": 0, "removed": 0}
    assert "1 changed, 0 new, 0 removed" in _ks.stale_warning(_ks.index_staleness(db, root))
    assert "make knowledge-index-update" in _ks.stale_warning(_ks.index_staleness(db, root))


def test_an_added_and_a_removed_file_are_counted_apart(corpus):
    root, db = corpus
    _write(root / "docs" / "mechanics" / "two.md", "# Two\n\nBody.\n")
    (root / "docs" / "mechanics" / "one.md").unlink()
    assert _ks.index_staleness(db, root) == {"changed": 0, "new": 1, "removed": 1}


def test_an_excluded_docs_subtree_never_counts(corpus):
    root, db = corpus
    _write(root / "docs" / "archive" / "more.md", "# More\n\nStill never indexed.\n")
    assert _ks.index_staleness(db, root) is None


@pytest.mark.parametrize("manifest", [None, "{not json", json.dumps({"version": 1}), json.dumps(["x"])])
def test_a_missing_or_unreadable_manifest_is_unknown_and_never_raises(corpus, manifest):
    root, db = corpus
    manifest_path = db.parent / "manifest.json"
    manifest_path.unlink()
    if manifest is not None:
        manifest_path.write_text(manifest)
    stale = _ks.index_staleness(db, root)
    assert stale == {"unknown": True} and "staleness unknown" in _ks.stale_warning(stale)


def _query(root, db):
    """Run the CLI query. The warning is printed before any model work, so a lean environment without the embedding
    packages (the search itself then fails on import) still shows it. The same holds where the packages ARE installed: the fixture's
    db is an empty file, so the search then fails on the missing `knowledge_vec` table, after the warning was printed
    (TCK-20261111-KNOWLEDGE-INDEX-BUILD-MEMORY-BOUNDED: that failure is not a build that died, it is this fixture)."""
    try:
        _ks.cmd_query(Namespace(db_path=str(db), corpus_root=str(root), query="thing", top_k=1, mode="keyword"))
    except (ImportError, sqlite3.OperationalError):
        pass


def test_cli_query_prints_one_stale_line_and_still_runs(corpus, capsys):
    root, db = corpus
    _bump(root / "docs" / "mechanics" / "one.md")
    _query(root, db)
    err = capsys.readouterr().err
    assert err.count("knowledge index is stale: 1 changed") == 1


def test_cli_query_is_silent_on_a_current_index(corpus, capsys):
    root, db = corpus
    _query(root, db)
    assert "stale" not in capsys.readouterr().err


def _mcp(monkeypatch, db, root, results):
    mod = _load("search_mcp_staleness_under_test", _REPO_ROOT / "tools" / "search_mcp.py")
    stub = types.SimpleNamespace(index_staleness=lambda p: _ks.index_staleness(p, root),
                                 not_indexed_note=lambda p, checkout: None)
    monkeypatch.setattr(mod, "_ks", stub)
    monkeypatch.setattr(mod, "_DB_PATH", db)
    monkeypatch.setattr(mod, "_search", lambda *a, **k: results)
    return mod


def test_mcp_returns_results_plus_stale_when_the_index_is_behind(corpus, monkeypatch):
    root, db = corpus
    _bump(root / "docs" / "mechanics" / "one.md")
    out = _mcp(monkeypatch, db, root, [{"doc_id": "d"}])._run_search("q", with_staleness=True)
    assert out == {"results": [{"doc_id": "d"}], "stale": {"changed": 1, "new": 0, "removed": 0}}


def test_mcp_returns_the_bare_list_when_current_and_without_the_flag(corpus, monkeypatch):
    root, db = corpus
    mod = _mcp(monkeypatch, db, root, [{"doc_id": "d"}])
    assert mod._run_search("q", with_staleness=True) == [{"doc_id": "d"}]
    _bump(root / "docs" / "mechanics" / "one.md")
    assert mod._run_search("q") == [{"doc_id": "d"}]


def test_mcp_never_wraps_an_error(corpus, monkeypatch):
    root, db = corpus
    err = {"error": "index not found", "action": "run make knowledge-index"}
    assert _mcp(monkeypatch, db, root, err)._run_search("q", with_staleness=True) == err


def _checkout(root: Path) -> None:
    _write(root / TICKETS / "done" / "TCK-20260101-A.md", "# TCK-20260101-A\n\n## Request Summary\nFix the thing.\n\n## Scope\nx\n")
    _write(root / "docs" / "mechanics" / "one.md", "# One\n\nBody of one.\n")


@pytest.fixture()
def two_checkouts(tmp_path, monkeypatch):
    """A main checkout holding the built index at the real layout, and a worktree with the same files at other mtimes."""
    main, wt = tmp_path / "main", tmp_path / "wt"
    _checkout(main)
    _checkout(wt)
    for f in wt.rglob("*.md"):
        _bump(f)
    db = main / KNOWLEDGE_INDEX / "knowledge.db"
    db.parent.mkdir(parents=True)
    db.touch()
    monkeypatch.chdir(main)
    _ks._write_manifest(_ks._collect_corpus(Path(".")), db)
    monkeypatch.setattr(_ks, "_REPO_ROOT_STR", str(wt))
    return main, wt, db


def test_worktree_reading_the_main_index_is_not_stale(two_checkouts):
    _, _, db = two_checkouts
    assert _ks.index_staleness(db) is None


def test_a_change_in_the_indexed_checkout_is_reported_once(two_checkouts):
    main, _, db = two_checkouts
    _bump(main / "docs" / "mechanics" / "one.md")
    assert _ks.index_staleness(db) == {"changed": 1, "new": 0, "removed": 0}


def test_root_is_derived_from_db_path_not_repo_root(two_checkouts):
    main, wt, db = two_checkouts
    assert _ks.index_staleness(db) is None
    assert _ks.index_staleness(db, wt) == {"changed": 2, "new": 0, "removed": 0}


def test_non_standard_db_layout_falls_back_to_repo_root(corpus, monkeypatch):
    root, db = corpus
    monkeypatch.setattr(_ks, "_REPO_ROOT_STR", str(root))
    assert _ks.index_staleness(db) is None
    _bump(root / "docs" / "mechanics" / "one.md")
    assert _ks.index_staleness(db) == {"changed": 1, "new": 0, "removed": 0}
    assert _ks.index_staleness(Path("knowledge.db")) == {"unknown": True}


def test_own_index_opt_in_compares_against_the_worktree(two_checkouts):
    _, wt, _ = two_checkouts
    own = wt / KNOWLEDGE_INDEX / "knowledge.db"
    own.parent.mkdir(parents=True)
    own.touch()
    os.chdir(wt)
    _ks._write_manifest(_ks._collect_corpus(Path(".")), own)
    assert _ks.index_staleness(own) is None
    _bump(wt / "docs" / "mechanics" / "one.md")
    assert _ks.index_staleness(own) == {"changed": 1, "new": 0, "removed": 0}


def test_cli_query_and_mcp_agree(two_checkouts, capsys, monkeypatch):
    main, _, db = two_checkouts
    mod = _load("search_mcp_staleness_agree", _REPO_ROOT / "tools" / "search_mcp.py")
    monkeypatch.setattr(mod, "_ks", _ks)
    monkeypatch.setattr(mod, "_TOOLS_DIR", main / "tools")  # the server of the checkout that owns the index
    monkeypatch.setattr(mod, "_DB_PATH", db)
    monkeypatch.setattr(mod, "_search", lambda *a, **k: [{"doc_id": "d"}])

    def cli_err() -> str:
        try:
            _ks.cmd_query(Namespace(db_path=str(db), corpus_root=None, query="thing", top_k=1, mode="keyword"))
        except (ImportError, sqlite3.OperationalError):
            pass
        return capsys.readouterr().err

    assert "stale" not in cli_err()
    assert mod._run_search("q", with_staleness=True) == [{"doc_id": "d"}]
    _bump(main / "docs" / "mechanics" / "one.md")
    assert "knowledge index is stale: 1 changed" in cli_err()
    assert mod._run_search("q", with_staleness=True)["stale"] == {"changed": 1, "new": 0, "removed": 0}


def test_a_checkout_that_does_not_own_the_index_says_its_branch_is_not_indexed(two_checkouts, monkeypatch):
    main, wt, db = two_checkouts
    with sqlite3.connect(db) as con:  # search_health counts the chunks
        con.execute("CREATE TABLE knowledge_docs (doc_id TEXT)")
    mod = _load("search_mcp_not_indexed", _REPO_ROOT / "tools" / "search_mcp.py")
    monkeypatch.setattr(mod, "_ks", _ks)
    monkeypatch.setattr(mod, "_DB_PATH", db)
    monkeypatch.setattr(mod, "_search", lambda *a, **k: [{"doc_id": "d"}])
    monkeypatch.setattr(mod, "_TOOLS_DIR", wt / "tools")

    out = mod._run_search("q", with_staleness=True)
    assert out == {"results": [{"doc_id": "d"}], "not_indexed": _ks.not_indexed_note(db, wt)}
    assert str(main) in out["not_indexed"]
    assert mod._run_search("q") == [{"doc_id": "d"}]
    assert mod._run_health()["not_indexed"] == out["not_indexed"]

    _bump(main / "docs" / "mechanics" / "one.md")
    both = mod._run_search("q", with_staleness=True)
    assert both["stale"]["changed"] == 1 and both["not_indexed"] == out["not_indexed"]
    assert _ks.not_indexed_note(db, main) is None

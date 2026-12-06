"""Tests for tools/registry_cache.py (TCK-20261206-DOCS-REGISTRY-STOPS-CONFLICTING-BETWEEN-PRS, Phase 1a).

Every test that needs a registry builds a tiny git repo under tmp_path and points the loader at it with `root=`; the
real `generate_registry` runs against it, wrapped by a call counter. Nothing here reads or writes the live repo's
registry or cache.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
import yaml

_TOOLS_DIR = Path(__file__).resolve().parent.parent.parent / "tools"
_REPO_ROOT = _TOOLS_DIR.parent
for _p in (str(_TOOLS_DIR), str(_REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import registry_cache as rc  # noqa: E402

DOC_FM = "---\nstatus: active\nlayer: ai\nauthority: P1\naudience: agent\ntags: []\n---\n\n# {title}\n"
TICKET_FM = (
    "---\nstatus: active\nlayer: ai\nauthority: P1\naudience: agent\nticket_id: {tid}\nphase: open\ndate: 2026-12-06\n"
    "tags: []\n---\n\n# {tid}\n\n## Title\n{title}\n\n## Tier\nstandard\n"
)


def _git(root: Path, *args: str) -> str:
    out = subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", str(root), *args],
        check=True, capture_output=True, text=True,
    )
    return out.stdout


def _write_doc(root: Path, rel: str, title: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(DOC_FM.format(title=title), encoding="utf-8")
    return path


def _write_ticket(root: Path, rel: str, tid: str, title: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(TICKET_FM.format(tid=tid, title=title), encoding="utf-8")
    return path


@pytest.fixture()
def repo(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q")
    _write_doc(root, "docs/a.md", "Doc A")
    _write_ticket(root, "agent-working/tickets/todos/TCK-1.md", "TCK-1", "First ticket")
    _git(root, "add", "-A")
    return root


@pytest.fixture()
def counter(monkeypatch):
    """Counts real generator runs through the loader's seam."""
    calls = {"n": 0}
    real = rc._run_generator

    def counting(root, output):
        calls["n"] += 1
        return real(root, output)

    monkeypatch.setattr(rc, "_run_generator", counting)
    return calls


def _titles(entries):
    return {e.get("ticket_id") or e["path"]: e.get("title") for e in entries}


def _cache_dir(root: Path) -> Path:
    return Path(_git(root, "rev-parse", "--absolute-git-dir").strip()) / "registry-cache"


def _cache_files(root: Path):
    return sorted(p.name for p in _cache_dir(root).glob("*"))


# ---------------------------------------------------------------------------
# AC2: missing, stale, fresh, failure, plus the unstaged-edit case
# ---------------------------------------------------------------------------

def test_t1_missing_cache_regenerates_once_and_writes_the_fingerprint_named_file(repo, counter):
    assert not _cache_dir(repo).exists()
    entries = rc.registry_entries(repo)
    assert counter["n"] == 1
    assert _titles(entries)["TCK-1"] == "First ticket"
    assert _cache_files(repo) == [f"{rc.fingerprint(repo)}.yaml"]


def test_t2_stale_after_a_staged_change_regenerates_and_serves_the_new_content(repo, counter):
    rc.registry_entries(repo)
    fp1 = rc.fingerprint(repo)
    _write_ticket(repo, "agent-working/tickets/todos/TCK-1.md", "TCK-1", "Renamed ticket")
    _git(repo, "add", "-A")
    assert rc.fingerprint(repo) != fp1
    entries = rc.registry_entries(repo)
    assert counter["n"] == 2
    assert _titles(entries)["TCK-1"] == "Renamed ticket"


def test_t2_adding_and_removing_a_tracked_doc_moves_the_fingerprint(repo, counter):
    fp0 = rc.fingerprint(repo)
    _write_doc(repo, "docs/b.md", "Doc B")
    _git(repo, "add", "-A")
    fp1 = rc.fingerprint(repo)
    assert fp1 != fp0
    assert "docs/b.md" in _titles(rc.registry_entries(repo))
    _git(repo, "rm", "-q", "-f", "docs/b.md")
    assert rc.fingerprint(repo) != fp1
    assert "docs/b.md" not in _titles(rc.registry_entries(repo))


def test_t3_fresh_cache_is_served_without_regenerating(repo, counter):
    rc.registry_entries(repo)
    cache_file = _cache_dir(repo) / f"{rc.fingerprint(repo)}.yaml"
    mtime = cache_file.stat().st_mtime_ns
    rc.registry_entries(repo)
    rc.registry_entries(repo)
    assert counter["n"] == 1
    assert cache_file.stat().st_mtime_ns == mtime


def test_t4_generator_failure_raises_a_clear_error_and_never_returns_an_empty_registry(repo, monkeypatch):
    rc.registry_entries(repo)
    before = _cache_files(repo)
    _write_ticket(repo, "agent-working/tickets/todos/TCK-1.md", "TCK-1", "Edited so the cache is stale")
    _git(repo, "add", "-A")

    monkeypatch.setattr(rc, "_run_generator", lambda root, output: (1, "ERROR: 1 doc file(s) missing frontmatter\n  docs/x.md\n"))
    with pytest.raises(rc.RegistryUnavailable, match="exited 1.*missing frontmatter"):
        rc.registry_entries(repo)

    def boom(root, output):
        raise OSError("disk full")

    monkeypatch.setattr(rc, "_run_generator", boom)
    with pytest.raises(rc.RegistryUnavailable, match="OSError: disk full"):
        rc.registry_entries(repo)
    # no half-written file, no tmp file, the older good copy untouched
    assert _cache_files(repo) == before


def test_t5_an_unstaged_edit_changes_the_fingerprint_and_the_served_content(repo, counter):
    rc.registry_entries(repo)
    fp_clean = rc.fingerprint(repo)
    index_before = _git(repo, "ls-files", "-s", "-z")
    # edit the tracked ticket WITHOUT staging it
    _write_ticket(repo, "agent-working/tickets/todos/TCK-1.md", "TCK-1", "Edited but not staged")
    # control: the index is byte-identical, so a fingerprint built from `ls-files -s` alone would not move
    assert _git(repo, "ls-files", "-s", "-z") == index_before
    assert rc.fingerprint(repo) != fp_clean
    assert _titles(rc.registry_entries(repo))["TCK-1"] == "Edited but not staged"
    assert counter["n"] == 2


def test_t5_an_unstaged_deletion_and_an_untracked_file(repo):
    fp0 = rc.fingerprint(repo)
    # untracked: the generator drops it, so the fingerprint must not move and it must not appear
    _write_ticket(repo, "agent-working/tickets/todos/TCK-2.md", "TCK-2", "Untracked")
    assert rc.fingerprint(repo) == fp0
    assert "TCK-2" not in _titles(rc.registry_entries(repo))
    # unstaged deletion of a tracked ticket
    (repo / "agent-working/tickets/todos/TCK-1.md").unlink()
    assert rc.fingerprint(repo) != fp0
    assert "TCK-1" not in _titles(rc.registry_entries(repo))


# ---------------------------------------------------------------------------
# No .git, explicit path, worktree location
# ---------------------------------------------------------------------------

def test_t6_no_git_regenerates_ignores_a_committed_registry_and_writes_no_cache(tmp_path, capsys, monkeypatch):
    plain = tmp_path / "plain"
    plain.mkdir()
    _write_doc(plain, "docs/a.md", "Doc A")
    _write_ticket(plain, "agent-working/tickets/todos/TCK-1.md", "TCK-1", "First ticket")
    # a registry that looks valid but is wrong: it must never be trusted
    (plain / "docs" / "REGISTRY.yaml").write_text("- type: doc\n  path: docs/bogus.md\n", encoding="utf-8")
    rc._UNTRACKED_COPIES.clear()
    assert rc.fingerprint(plain) is None
    entries = rc.registry_entries(plain)
    assert "docs/bogus.md" not in _titles(entries)
    assert _titles(entries)["TCK-1"] == "First ticket"
    assert "is not a git checkout; regenerating, no cache" in capsys.readouterr().err
    assert not list(plain.rglob("registry-cache"))
    # in-process memo: a second read in the same process does not regenerate
    calls = {"n": 0}
    real = rc._run_generator
    monkeypatch.setattr(rc, "_run_generator", lambda r, o: (calls.__setitem__("n", calls["n"] + 1), real(r, o))[1])
    rc.registry_entries(plain)
    assert calls["n"] == 0


def test_t9_an_explicit_path_is_read_as_it_is_and_never_regenerated(repo, counter, tmp_path):
    stale = tmp_path / "stale.yaml"
    stale.write_text("- type: doc\n  path: docs/old.md\n", encoding="utf-8")
    entries = rc.registry_entries(repo, path=stale)
    assert [e["path"] for e in entries] == ["docs/old.md"]
    assert counter["n"] == 0
    with pytest.raises(FileNotFoundError):
        rc.registry_entries(repo, path=tmp_path / "missing.yaml")


def test_t8_the_cache_sits_in_the_worktrees_own_git_dir_and_is_invisible_to_git(repo):
    _git(repo, "commit", "-q", "-m", "init")
    wt = repo.parent / "wt"
    _git(repo, "worktree", "add", "-q", str(wt), "-b", "other")
    rc.registry_entries(wt)
    cache_dir = _cache_dir(wt)
    assert "worktrees" in cache_dir.parts and cache_dir.name == "registry-cache"
    assert cache_dir.is_dir() and not (_cache_dir(repo)).exists()
    assert _git(wt, "status", "--porcelain") == ""


def test_t11_git_is_called_with_no_optional_locks(repo, monkeypatch):
    seen = []
    real = subprocess.run

    def spy(argv, *a, **kw):
        seen.append(list(argv))
        return real(argv, *a, **kw)

    monkeypatch.setattr(rc.subprocess, "run", spy)
    rc.fingerprint(repo)
    git_calls = [a for a in seen if a and a[0] == "git"]
    assert git_calls and all("--no-optional-locks" in a for a in git_calls)


# ---------------------------------------------------------------------------
# Atomic write, miss-after-prune, prune
# ---------------------------------------------------------------------------

def test_t7_two_concurrent_regenerations_leave_one_complete_file_and_readers_never_see_a_partial_one(repo, monkeypatch):
    real = rc._run_generator
    barrier = threading.Barrier(2, timeout=30)

    def slow(root, output):
        barrier.wait()  # both threads are inside the generator at the same time
        return real(root, output)

    monkeypatch.setattr(rc, "_run_generator", slow)
    results, errors = [], []

    def work():
        try:
            results.append(rc.registry_entries(repo))
        except Exception as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=work) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(60)
    assert not errors
    assert len(results) == 2 and results[0] == results[1] and _titles(results[0])["TCK-1"] == "First ticket"
    assert _cache_files(repo) == [f"{rc.fingerprint(repo)}.yaml"]  # no .tmp. files left
    assert isinstance(yaml.safe_load((_cache_dir(repo) / _cache_files(repo)[0]).read_text()), list)


def test_t7e_the_target_file_does_not_exist_while_the_generator_is_still_writing(repo, monkeypatch):
    """The write goes to a tmp file and is moved into place: a reader that looks for `<fp>.yaml` mid-write finds nothing."""
    real = rc._run_generator
    fp = rc.fingerprint(repo)
    target = _cache_dir(repo) / f"{fp}.yaml"
    seen = {}

    def partial_then_finish(root, output):
        Path(output).write_text("- type: doc\n  path: docs/half", encoding="utf-8")  # half a file, as a crash would leave
        seen["target_exists_mid_write"] = target.exists()
        seen["tmp_in_cache_dir"] = Path(output).parent == target.parent and ".yaml.tmp." in Path(output).name
        return real(root, output)

    monkeypatch.setattr(rc, "_run_generator", partial_then_finish)
    rc.registry_entries(repo)
    assert seen == {"target_exists_mid_write": False, "tmp_in_cache_dir": True}
    assert target.exists()


def test_t7b_a_file_pruned_between_resolve_and_open_is_a_cache_miss_not_an_error(repo, monkeypatch):
    entries = rc.registry_entries(repo)
    real_ensure = rc.ensure_registry
    state = {"n": 0}

    def ensure_then_vanish(root=None):
        path = real_ensure(root)
        state["n"] += 1
        if state["n"] == 1:
            path.unlink()  # a prune in another process removed it after we resolved it
        return path

    monkeypatch.setattr(rc, "ensure_registry", ensure_then_vanish)
    again = rc.registry_entries(repo)
    assert again == entries and state["n"] == 2


def test_t7b_two_vanishes_in_a_row_raise_registry_unavailable(repo, monkeypatch):
    rc.registry_entries(repo)
    real_ensure = rc.ensure_registry

    def always_vanish(root=None):
        path = real_ensure(root)
        path.unlink()
        return path

    monkeypatch.setattr(rc, "ensure_registry", always_vanish)
    with pytest.raises(rc.RegistryUnavailable, match="vanished twice"):
        rc.registry_entries(repo)


def test_t7c_an_already_open_file_stays_readable_after_the_prune_unlinks_it(repo):
    rc.registry_entries(repo)
    path = _cache_dir(repo) / _cache_files(repo)[0]
    with open(path, encoding="utf-8") as handle:
        path.unlink()
        assert isinstance(yaml.safe_load(handle.read()), list)


def test_t7d_prune_keeps_the_current_file_and_the_newest_other_and_removes_old_tmp_files(tmp_path):
    cache = tmp_path / "registry-cache"
    cache.mkdir()
    names = [f"{c}" * 64 + ".yaml" for c in "abcd"]
    now = time.time()
    for i, name in enumerate(names):  # a is oldest, d newest
        p = cache / name
        p.write_text("[]\n")
        os.utime(p, (now - 1000 + i * 10, now - 1000 + i * 10))
    current = cache / ("e" * 64 + ".yaml")
    current.write_text("[]\n")
    os.utime(current, (now - 5000, now - 5000))  # the CURRENT file is the oldest of all: it must still survive
    old_tmp = cache / ("f" * 64 + ".yaml.tmp.xyz")
    old_tmp.write_text("x")
    os.utime(old_tmp, (now - 4000, now - 4000))
    fresh_tmp = cache / ("f" * 64 + ".yaml.tmp.abc")
    fresh_tmp.write_text("x")
    foreign = cache / "notes.txt"
    foreign.write_text("keep me")
    rc._prune(cache, keep=current)
    left = sorted(p.name for p in cache.iterdir())
    assert current.name in left
    assert names[3] in left                        # the newest other survives (N = 2 counts the current one)
    assert not any(n in left for n in names[:3])  # the rest are gone
    assert old_tmp.name not in left and fresh_tmp.name in left and foreign.name in left


def test_t10_three_fingerprints_leave_only_two_files(repo):
    for title in ("one", "two", "three"):
        _write_ticket(repo, "agent-working/tickets/todos/TCK-1.md", "TCK-1", title)
        _git(repo, "add", "-A")
        rc.registry_entries(repo)
        time.sleep(0.01)
    files = _cache_files(repo)
    assert len(files) == rc.KEEP_FILES == 2
    assert f"{rc.fingerprint(repo)}.yaml" in files


# ---------------------------------------------------------------------------
# T14: every fingerprint input class moves the fingerprint; registries/*.jsonl does not and changes no output
# ---------------------------------------------------------------------------

# Written out here, not read from `rc._CODE_FILES`: the closure is traced from the generator's imports, and a mutant
# that drops a name from the module's own tuple must still be tested for that file.
_GENERATOR_CLOSURE = (
    "generate_registry.py", "validate_frontmatter.py", "agent_working_paths.py", "tag_registry.py", "layer_registry.py",
)


@pytest.mark.parametrize("code_file", _GENERATOR_CLOSURE)
def test_t14_each_code_file_in_the_generators_import_closure_moves_the_fingerprint(repo, tmp_path, monkeypatch, code_file):
    code = tmp_path / "code"
    code.mkdir()
    for name in _GENERATOR_CLOSURE:
        shutil.copy(_TOOLS_DIR / name, code / name)
    monkeypatch.setattr(rc, "_CODE_DIR", code)
    before = rc.fingerprint(repo)
    with (code / code_file).open("a", encoding="utf-8") as fh:
        fh.write("\n# changed\n")
    assert rc.fingerprint(repo) != before


def test_t14_the_pyyaml_version_is_part_of_the_key(repo, monkeypatch):
    before = rc.fingerprint(repo)
    monkeypatch.setattr(yaml, "__version__", "0.0.0-test")
    assert rc.fingerprint(repo) != before


def test_t14_registries_jsonl_changes_neither_the_fingerprint_nor_the_generated_output(repo):
    first = rc.registry_entries(repo)
    fp = rc.fingerprint(repo)
    reg = repo / "registries"
    reg.mkdir()
    (reg / "tag_registry.jsonl").write_text('{"tag": "brand-new-tag", "category": "subsystem-topic"}\n', encoding="utf-8")
    (reg / "layer_registry.jsonl").write_text('{"layer": "brand-new-layer"}\n', encoding="utf-8")
    _git(repo, "add", "-A")
    assert rc.fingerprint(repo) == fp
    assert rc.registry_entries(repo) == first


# ---------------------------------------------------------------------------
# T12/T13: the readers
# ---------------------------------------------------------------------------

def test_t12_registry_query_without_registry_uses_the_loader_and_an_explicit_path_is_read_as_is(monkeypatch, tmp_path, capsys):
    import registry_query as rq

    monkeypatch.setattr(rq, "registry_entries", lambda: [{"path": "docs/x.md", "layer": "ai", "tags": []}])
    assert rq.main(["--layers", "ai"]) == 0
    assert "docs/x.md" in capsys.readouterr().out
    explicit = tmp_path / "r.yaml"
    explicit.write_text("- path: docs/y.md\n  layer: ai\n  tags: []\n", encoding="utf-8")
    assert rq.main(["--layers", "ai", "--registry", str(explicit)]) == 0
    assert "docs/y.md" in capsys.readouterr().out
    assert rq.main(["--layers", "ai", "--registry", str(tmp_path / "nope.yaml")]) == 1


def test_t13_registry_query_exits_1_with_the_reason_when_the_registry_is_unavailable(monkeypatch, capsys):
    import registry_query as rq

    def fail():
        raise rq.RegistryUnavailable("generate_registry exited 1")

    monkeypatch.setattr(rq, "registry_entries", fail)
    assert rq.main(["--layers", "ai"]) == 1
    assert "registry unavailable: generate_registry exited 1" in capsys.readouterr().err


def test_t13_premise_check_reports_not_run_with_a_distinct_exit_and_no_empty_valid_result(monkeypatch, capsys):
    sys.path.insert(0, str(_TOOLS_DIR / "gate_checks"))
    import premise_staleness_check as psc

    def fail(root=None, path=None):
        raise psc.RegistryUnavailable("generate_registry exited 1: missing frontmatter")

    monkeypatch.setattr(psc, "registry_entries", fail)
    for argv in ([], ["--touched-paths", "src/x.py"]):
        rc_ = psc.main(argv)
        out = capsys.readouterr()
        assert rc_ == psc.NOT_RUN_EXIT == 3 and rc_ != 0
        assert "registry unavailable: generate_registry exited 1: missing frontmatter" in out.err
        assert '"status": "NOT RUN"' in out.out and '"PASS"' not in out.out
    with pytest.raises(psc.RegistryUnavailable):
        psc.load_open_ticket_entries()  # the library function raises; it does not return []
    assert psc.load_open_ticket_entries(Path("/nonexistent/registry.yaml")) == []  # an injected path keeps its old contract


def test_t12_hybrid_retrieval_default_index_follows_the_cache_file_and_never_returns_an_empty_index_for_a_vanished_file(monkeypatch, tmp_path):
    import hybrid_retrieval as hr

    one = tmp_path / ("1" * 64 + ".yaml")
    one.write_text(yaml.safe_dump([{"path": "docs/a.md", "authority": "P1"}]), encoding="utf-8")
    two = tmp_path / ("2" * 64 + ".yaml")
    two.write_text(yaml.safe_dump([{"path": "docs/b.md", "authority": "P0"}]), encoding="utf-8")
    hr._load_registry_index_cached.cache_clear()
    monkeypatch.setattr(rc, "ensure_registry", lambda root=None: one)
    assert set(hr.load_default_registry_index()) == {"docs/a.md"}
    monkeypatch.setattr(rc, "ensure_registry", lambda root=None: two)  # the fingerprint moved: a new file name
    assert set(hr.load_default_registry_index()) == {"docs/b.md"}
    gone = tmp_path / ("3" * 64 + ".yaml")
    monkeypatch.setattr(rc, "ensure_registry", lambda root=None: gone)
    with pytest.raises(rc.RegistryUnavailable, match="vanished twice"):
        hr.load_default_registry_index()


# ---------------------------------------------------------------------------
# Review F1: one module under both import names. F2: a damaged cache file is RegistryUnavailable, not a YAMLError.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("first, second", [
    ("tools.registry_cache", "registry_cache"),
    ("registry_cache", "tools.registry_cache"),
])
def test_f1_both_import_names_resolve_to_one_module_in_either_order(first, second):
    code = (
        "import importlib, sys\n"
        f"sys.path[:0] = [{str(_TOOLS_DIR)!r}, {str(_REPO_ROOT)!r}]\n"
        f"a = importlib.import_module({first!r})\n"
        f"b = importlib.import_module({second!r})\n"
        "assert a is b, (a, b)\n"
        "assert a.RegistryUnavailable is b.RegistryUnavailable\n"
        "assert a._UNTRACKED_COPIES is b._UNTRACKED_COPIES\n"
        "import registry_cache, tools\n"
        "import tools.registry_cache\n"
        "assert registry_cache.RegistryUnavailable is tools.registry_cache.RegistryUnavailable\n"
        "print('one module')\n"
    )
    out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, cwd=str(_REPO_ROOT))
    assert out.returncode == 0 and "one module" in out.stdout, out.stderr


def test_f1_a_reader_importing_each_name_catches_the_same_exception_class():
    code = (
        "import sys\n"
        f"sys.path[:0] = [{str(_TOOLS_DIR)!r}, {str(_REPO_ROOT)!r}, {str(_TOOLS_DIR / 'gate_checks')!r}]\n"
        "import tools.registry_cache\n"             # the second import name, loaded first on purpose
        "import premise_staleness_check as psc\n"   # imports registry_cache
        "import registry_query as rq\n"             # imports registry_cache
        "assert psc.RegistryUnavailable is rq.RegistryUnavailable is tools.registry_cache.RegistryUnavailable\n"
        "print('same class')\n"
    )
    out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, cwd=str(_REPO_ROOT))
    assert out.returncode == 0 and "same class" in out.stdout, out.stderr


def test_f2_a_damaged_cache_file_is_dropped_and_regenerated(repo, counter):
    rc.registry_entries(repo)
    cache_file = _cache_dir(repo) / f"{rc.fingerprint(repo)}.yaml"
    cache_file.write_text("a: [unclosed\n  - : :\n", encoding="utf-8")
    entries = rc.registry_entries(repo)
    assert _titles(entries)["TCK-1"] == "First ticket"
    assert counter["n"] == 2 and yaml.safe_load(cache_file.read_text(encoding="utf-8")) == entries


def test_f2_a_generator_that_keeps_writing_invalid_yaml_raises_registry_unavailable_naming_the_file(repo, monkeypatch):
    def garbage(root, output):
        Path(output).write_text("a: [unclosed\n  - : :\n", encoding="utf-8")
        return 0, ""

    monkeypatch.setattr(rc, "_run_generator", garbage)
    with pytest.raises(rc.RegistryUnavailable, match=r"registry cache file .*\.yaml is not valid YAML"):
        rc.registry_entries(repo)


def test_f2_hybrid_default_index_raises_registry_unavailable_for_invalid_yaml(monkeypatch, tmp_path):
    import hybrid_retrieval as hr

    bad = tmp_path / ("4" * 64 + ".yaml")
    bad.write_text("a: [unclosed\n  - : :\n", encoding="utf-8")
    hr._load_registry_index_cached.cache_clear()
    monkeypatch.setattr(rc, "ensure_registry", lambda root=None: bad)
    with pytest.raises(rc.RegistryUnavailable, match="is not valid YAML"):
        hr.load_default_registry_index()

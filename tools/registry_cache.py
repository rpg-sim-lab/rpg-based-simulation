"""
tools/registry_cache.py -- one shared loader for the generated docs registry (TCK-20261206-DOCS-REGISTRY-STOPS-CONFLICTING-BETWEEN-PRS, Phase 1a).

`docs/REGISTRY.yaml` is a generated file that PRs commit, and GitHub's server-side merge never runs the local
regen driver, so each merge leaves every queued PR CONFLICTING on it. Phase 1a changes no committed behaviour: the
file stays tracked and the explicit writers (`make docs-registry`, `generate_registry.py`, the closure tool,
done_checker `--regenerate-registry`, the post-merge and post-commit hooks) still write it. This module is the
READ side: query-only readers load the registry through it, so Phase 2 can untrack the file without touching them.

Contract
--------
- `registry_entries(root=None, path=None)`: the registry entries. `path` given (a test seam, `--registry X`):
  that file is read as it is, nothing is regenerated. `path` None: a managed cache copy, regenerated when stale.
- `ensure_registry(root=None)`: the path of a fresh cache copy.
- `fingerprint(root)`: a sha256 hex digest of everything `generate_registry` output depends on, or None when
  `root` is not a git top level.
- `RegistryUnavailable`: raised for ANY generation failure. A reader never receives an empty list that looks valid.

Why the fingerprint is what it is
---------------------------------
`generate_registry` keeps an entry only when its path is in `git ls-files` (tracked or staged), but it reads the
file text from the WORKING TREE. `git ls-files -s` alone (index blob ids) would therefore miss an edited but
unstaged ticket. The fingerprint covers (1) the generator's import closure, (2) the tracked-or-staged path set and
index blob ids of the `*.md` sources, and (3) the working-tree bytes of every source file that differs from the
index, plus a marker for each one deleted in the working tree. Untracked files are left out because the generator
drops them too. `registries/*.jsonl` bytes are left out on purpose: `extract_frontmatter` does not read them
(`tools/validate_frontmatter.py` l.77-117 uses only `_FM_PATTERN` and `_LIST_VALUE_PATTERN`).
Git is called with `--no-optional-locks` so a read-only reader never takes `index.lock` against a committing seat.

Where the cache lives, and how it is written
--------------------------------------------
`<git rev-parse --absolute-git-dir>/registry-cache/<fingerprint>.yaml`: per worktree, outside the working tree
(so no `.gitignore` edit and nothing for `git status` to show). The file NAME is the fingerprint, so "fresh" means
"the file for the current fingerprint exists" and there is no sidecar that could tear against the file when two
regenerations overlap. A write goes to a unique `<fingerprint>.yaml.tmp.*` file in the same directory, then
`os.replace`. The generator is deterministic, so two concurrent writers produce identical bytes.

Pruning (a self-managed cache, not a data delete)
-------------------------------------------------
After a successful write the newest `KEEP_FILES` (2) files are kept: the current fingerprint's file, which is never
pruned, plus the newest other by mtime. Only files named `<64 hex>.yaml` and `<64 hex>.yaml.tmp.*` older than
`STALE_TMP_SECONDS` in this directory are ever removed. A reader that already opened a pruned file still reads it
(POSIX unlink). A reader that resolved the path but had not yet opened it gets `FileNotFoundError`, which is a cache
MISS: it recomputes and retries once, then raises `RegistryUnavailable`. It is never an error and never `[]`.

No `.git`
---------
A `git archive` export, a tarball or a scratch tree has no way to prove a committed registry fresh, so the file in
it is never trusted: the registry is regenerated once per process into a private temp directory (removed at exit),
and one line goes to stderr.
"""

from __future__ import annotations

import atexit
import contextlib
import hashlib
import importlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

# One module under two import names. Readers import it as `registry_cache` (tools/ on sys.path) or as
# `tools.registry_cache` (repo root on sys.path); without this, a process importing both would hold two copies, with two
# `RegistryUnavailable` classes (an `except` for one would miss the other) and two no-git memos. Whichever name loads
# first, the other name resolves to the same module object (the import system returns `sys.modules[name]` after exec).
_ALIASES = ("registry_cache", "tools.registry_cache")
_loaded = next((sys.modules[a] for a in _ALIASES if a in sys.modules and sys.modules[a] is not sys.modules.get(__name__)), None)
if _loaded is not None:
    sys.modules[__name__] = _loaded
else:
    for _alias in _ALIASES:
        sys.modules.setdefault(_alias, sys.modules[__name__])

_TOOLS_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _TOOLS_DIR.parent
for _p in (str(_TOOLS_DIR), str(_REPO_ROOT)):
    if _p not in sys.path:
        sys.path.append(_p)
with contextlib.suppress(Exception):  # so `import tools; tools.registry_cache` also works when it loaded as `registry_cache`
    setattr(importlib.import_module("tools"), "registry_cache", sys.modules[__name__])

FORMAT_TAG = "registry-cache-v1"
KEEP_FILES = 2
STALE_TMP_SECONDS = 600
_GIT_TIMEOUT_SECONDS = 60
_GENERATE_TIMEOUT_SECONDS = 300

# Directory the generator's code is read from. A module attribute so tests can point it at a temp copy.
_CODE_DIR = _TOOLS_DIR
# The generator's import closure (traced from the files): generate_registry -> validate_frontmatter
# (-> tag_registry, layer_registry) and tools.agent_working_paths.
_CODE_FILES = (
    "generate_registry.py",
    "validate_frontmatter.py",
    "agent_working_paths.py",
    "tag_registry.py",
    "layer_registry.py",
)

_CACHE_NAME = re.compile(r"^[0-9a-f]{64}\.yaml$")
_TMP_NAME = re.compile(r"^[0-9a-f]{64}\.yaml\.tmp\..+$")


class RegistryUnavailable(RuntimeError):
    """The registry could not be loaded or generated. Never degrade this into an empty list."""


# ---------------------------------------------------------------------------
# git helpers
# ---------------------------------------------------------------------------

def _git(root: Path, *args: str) -> bytes:
    argv = ["git", "--no-optional-locks", "-C", str(root), *args]
    try:
        out = subprocess.run(argv, capture_output=True, timeout=_GIT_TIMEOUT_SECONDS)
    except (OSError, subprocess.SubprocessError) as exc:
        raise RegistryUnavailable(f"git {' '.join(args)} could not run: {exc}") from exc
    if out.returncode != 0:
        raise RegistryUnavailable(f"git {' '.join(args)} exited {out.returncode}: {out.stderr.decode(errors='replace').strip()}")
    return out.stdout


def _is_git_top_level(root: Path) -> bool:
    try:
        top = subprocess.run(
            ["git", "--no-optional-locks", "-C", str(root), "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, timeout=_GIT_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return top.returncode == 0 and Path(top.stdout.strip()).resolve() == Path(root).resolve()


def _roots() -> tuple[str, str, str]:
    from tools.agent_working_paths import STORED_ARTIFACTS, TICKETS, posix  # noqa: PLC0415

    return "docs", posix(TICKETS), posix(STORED_ARTIFACTS)


def _is_source(path: str, roots: tuple[str, str, str], skip_doc_dirs: frozenset | set) -> bool:
    """True for a path the generator can read: `*.md` under docs/ (outside its skip list), tickets/ or stored_artifacts/."""
    if not path.endswith(".md"):
        return False
    docs, tickets, stored = roots
    if path.startswith(docs + "/"):
        parts = path[len(docs) + 1:].split("/")
        return not (parts and parts[0] in skip_doc_dirs)
    return path.startswith(tickets + "/") or path.startswith(stored + "/")


# ---------------------------------------------------------------------------
# Fingerprint
# ---------------------------------------------------------------------------

def fingerprint(root: Path | str | None = None) -> str | None:
    """Digest of every input `generate_registry` output depends on, or None when `root` is not a git top level."""
    root = Path(root) if root is not None else _REPO_ROOT
    if not _is_git_top_level(root):
        return None
    import yaml  # noqa: PLC0415

    h = hashlib.sha256()

    def feed(tag: bytes, *parts: bytes) -> None:
        h.update(tag)
        for part in parts:
            h.update(len(part).to_bytes(8, "big"))
            h.update(part)

    feed(b"F", FORMAT_TAG.encode(), yaml.__version__.encode())
    for name in _CODE_FILES:
        feed(b"C", name.encode(), (_CODE_DIR / name).read_bytes())

    import generate_registry  # noqa: PLC0415

    roots = _roots()
    skip = generate_registry._SKIP_DOC_SUBDIRS
    pathspec = ["--", *roots]
    staged = _git(root, "ls-files", "-s", "-z", *pathspec)
    for record in staged.split(b"\0"):
        if not record:
            continue
        meta, _, path = record.partition(b"\t")
        if _is_source(path.decode("utf-8", "surrogateescape"), roots, skip):
            feed(b"S", meta, path)

    changed = set(_git(root, "ls-files", "-m", "-z", *pathspec).split(b"\0"))
    changed |= set(_git(root, "ls-files", "-d", "-z", *pathspec).split(b"\0"))
    for raw in sorted(p for p in changed if p):
        rel = raw.decode("utf-8", "surrogateescape")
        if not _is_source(rel, roots, skip):
            continue
        target = root / rel
        try:
            feed(b"M", raw, target.read_bytes())
        except OSError:
            feed(b"D", raw)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# Generation
# ---------------------------------------------------------------------------

def _run_generator(root: Path, output: Path) -> tuple[int, str]:
    """Run the generator as a child process. Returns (exit code, stderr). A seam for tests.

    A child process, not an in-process call: `generate_registry` prints to stdout/stderr, and redirecting those is
    process-global, which is not safe when two threads of one long-lived reader (the MCP search server) regenerate at
    once. The child also never touches this process's imports."""
    out = subprocess.run(
        [sys.executable, str(_CODE_DIR / "generate_registry.py"), "--root", str(root), "--output", str(output)],
        capture_output=True, text=True, timeout=_GENERATE_TIMEOUT_SECONDS,
    )
    return out.returncode, out.stderr


def _regenerate(root: Path, cache_dir: Path, fp: str) -> Path:
    target = cache_dir / f"{fp}.yaml"
    cache_dir.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f"{fp}.yaml.tmp.", dir=cache_dir)
    os.close(fd)
    tmp = Path(tmp_name)
    try:
        try:
            code, err = _run_generator(root, tmp)
        except Exception as exc:  # noqa: BLE001 - every failure must surface as RegistryUnavailable
            raise RegistryUnavailable(f"generate_registry raised {type(exc).__name__}: {exc}") from exc
        if code != 0:
            tail = " | ".join(line for line in err.strip().splitlines()[-3:])
            raise RegistryUnavailable(f"generate_registry exited {code}" + (f": {tail}" if tail else ""))
        os.replace(tmp, target)
    finally:
        with contextlib.suppress(FileNotFoundError):
            tmp.unlink()
    _prune(cache_dir, keep=target)
    return target


def _prune(cache_dir: Path, keep: Path) -> None:
    """Remove this module's own old cache files. Never the `keep` file, never any other name."""
    try:
        entries = list(cache_dir.iterdir())
    except OSError:
        return
    others = []
    for path in entries:
        if path == keep:
            continue
        try:
            mtime = path.stat().st_mtime
        except OSError:
            continue
        if _CACHE_NAME.match(path.name):
            others.append((mtime, path))
        elif _TMP_NAME.match(path.name) and time.time() - mtime > STALE_TMP_SECONDS:
            with contextlib.suppress(OSError):
                path.unlink()
    others.sort(key=lambda item: item[0], reverse=True)
    for _, path in others[max(KEEP_FILES - 1, 0):]:
        with contextlib.suppress(OSError):
            path.unlink()


_UNTRACKED_COPIES: dict[str, Path] = {}


def _regenerate_without_git(root: Path) -> Path:
    key = str(root.resolve())
    cached = _UNTRACKED_COPIES.get(key)
    if cached is not None and cached.exists():
        return cached
    print(f"registry_cache: {root} is not a git checkout; regenerating, no cache", file=sys.stderr)
    workdir = Path(tempfile.mkdtemp(prefix="registry_cache_"))
    atexit.register(shutil.rmtree, workdir, True)
    target = workdir / "REGISTRY.yaml"
    try:
        code, err = _run_generator(root, target)
    except Exception as exc:  # noqa: BLE001
        raise RegistryUnavailable(f"generate_registry raised {type(exc).__name__}: {exc}") from exc
    if code != 0:
        tail = " | ".join(line for line in err.strip().splitlines()[-3:])
        raise RegistryUnavailable(f"generate_registry exited {code}" + (f": {tail}" if tail else ""))
    _UNTRACKED_COPIES[key] = target
    return target


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def ensure_registry(root: Path | str | None = None) -> Path:
    """Path of a registry copy that is fresh for `root`'s current inputs, regenerating it if needed."""
    root = Path(root) if root is not None else _REPO_ROOT
    fp = fingerprint(root)
    if fp is None:
        return _regenerate_without_git(root)
    cache_dir = Path(_git(root, "rev-parse", "--absolute-git-dir").decode().strip()) / "registry-cache"
    target = cache_dir / f"{fp}.yaml"
    if target.exists():
        return target
    return _regenerate(root, cache_dir, fp)


def registry_entries(root: Path | str | None = None, path: Path | str | None = None) -> list[dict]:
    """The registry entries. See the module docstring for the `path` seam and the failure contract."""
    import yaml  # noqa: PLC0415

    if path is not None:
        return yaml.safe_load(Path(path).read_text(encoding="utf-8")) or []
    last: Exception | None = None
    cache_file: Path | None = None
    for _attempt in range(2):
        cache_file = ensure_registry(root)
        try:
            text = cache_file.read_text(encoding="utf-8")
        except FileNotFoundError as exc:  # pruned between resolve and open: a cache miss, retry once
            last = exc
            continue
        try:
            entries = yaml.safe_load(text)
        except yaml.YAMLError as exc:  # a damaged copy of OUR OWN cache file: drop it, the next pass regenerates it
            last = exc
            with contextlib.suppress(OSError):
                cache_file.unlink()
            continue
        if entries is None:
            entries = []
        if not isinstance(entries, list):
            raise RegistryUnavailable(f"{cache_file} does not hold a list of entries")
        return entries
    if isinstance(last, FileNotFoundError):
        raise RegistryUnavailable(f"registry cache file vanished twice while reading: {last}")
    raise RegistryUnavailable(f"registry cache file {cache_file} is not valid YAML (twice): {last}")

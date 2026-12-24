"""Host store for the hook-written monitoring kinds (TCK-20261220-MONITORING-ROWS-OUT-OF-GIT).

The store is `<git-common-dir>/agent-monitoring/data/<week>/<batch>.<kind>.jsonl`: the same names as the git
shards, outside every work tree, shared by all worktrees of one clone. Only the kinds in `MOVED_KINDS` go there;
runs, events, gate verdicts, the working log and closures stay in git because CI and the close checks read
committed files. `writer.py` asks `targets()` where a row goes, so no writer names the store itself.

`MODE`: `shards` writes git only, `both` writes git and the mirror under `data/`, `store` writes only
`<git-common-dir>/agent-monitoring/only/<week>/<kind>.jsonl`. Rows under `only/` exist nowhere else: readers take
them through `monitoring_shard_paths.read_paths()` and `monitoring_store_export.py` copies them into git as
`data/<week>/<host-id>@store.<kind>.jsonl`. The mirror is never read by a reader. `store` has been the mode since
TCK-20261223-MONITORING-STORE-FLIP-TO-STORE-ONLY; a cloud session's clone still writes git shards.
"""
from __future__ import annotations

import os
import re
import secrets
import socket
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[2]))  # the hooks run a script from tools/agent-monitoring
from tools.agent_working_paths import AGENT_MONITORING  # noqa: E402

MODE = "store"
MODES = ("shards", "both", "store")
MOVED_KINDS = ("tools", "manual_actions", "context_over", "precompact", "reset_boundary", "role_boundary",
               "governing_edits")
STORE_DIRNAME = AGENT_MONITORING.name
ONLY_DIRNAME = "only"
HOST_ID_NAME = "host-id"
EXPORT_MARK = "@store."  # `@` so no branch name, sanitized, can produce an export's file name
_DATA_PARTS = (*AGENT_MONITORING.parts, "data")


def common_git_dir(checkout: Path) -> Path | None:
    """The git common directory of `checkout`, read from its files (a hook runs on every tool call: no subprocess)."""
    git = checkout / ".git"
    if git.is_dir():
        return git
    try:
        text = git.read_text(encoding="utf-8").strip()
        if not text.startswith("gitdir: "):
            return None
        gitdir = Path(text[len("gitdir: "):])
        gitdir = gitdir if gitdir.is_absolute() else checkout / gitdir
        return (gitdir / (gitdir / "commondir").read_text(encoding="utf-8").strip()).resolve()
    except OSError:
        return None


def store_data_dir(checkout: Path) -> Path | None:
    """The store's `data` directory for the clone `checkout` belongs to; None outside a repository."""
    common = common_git_dir(checkout)
    return None if common is None else common / STORE_DIRNAME / "data"


def only_dir(checkout: Path) -> Path | None:
    """The rows written in `store` mode: `<git-common-dir>/agent-monitoring/only`; None outside a repository."""
    common = common_git_dir(checkout)
    return None if common is None else common / STORE_DIRNAME / ONLY_DIRNAME


def host_id(checkout: Path, create: bool = False) -> str | None:
    """This clone's name in export file names, `<hostname>-<6 hex>`, kept beside the store so a re-clone gets a new
    one. None when there is none yet and `create` is off."""
    common = common_git_dir(checkout)
    if common is None:
        return None
    path = common / STORE_DIRNAME / HOST_ID_NAME
    if create and not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        host = re.sub(r"[^A-Za-z0-9_-]+", "-", socket.gethostname()) or "host"
        try:
            fd = os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
        except FileExistsError:
            pass
        else:
            try:
                os.write(fd, f"{host}-{secrets.token_hex(3)}\n".encode())
            finally:
                os.close(fd)
    try:
        return path.read_text(encoding="utf-8").strip() or None
    except OSError:
        return None


def is_store_export(path: Path) -> bool:
    """A committed copy of the store's rows: a week close neither folds it nor counts it as a leftover shard."""
    return EXPORT_MARK in path.name


def clone_ends_with_session() -> bool:
    """A cloud session's clone is thrown away with it, so its store would be lost: it keeps writing git shards."""
    return os.environ.get("CLAUDE_CODE_REMOTE") == "true"


def moved_kind(target: Path) -> str | None:
    """The kind of a per-batch shard of a moved kind; None for a canonical weekly file or a kind that stays."""
    parts = target.name.split(".")
    if len(parts) >= 3 and parts[-1] == "jsonl" and parts[-2] in MOVED_KINDS:
        return parts[-2]
    return None


def store_target(target: Path) -> Path | None:
    """The store file for a git shard path `<checkout>/agent-working/agent-monitoring/data/<week>/<name>`, else None."""
    if moved_kind(target) is None:
        return None
    absolute = target.resolve()
    if len(absolute.parents) < 5 or absolute.parents[1].parts[-3:] != _DATA_PARTS:
        return None
    base = store_data_dir(absolute.parents[4])
    return None if base is None else base / absolute.parent.name / absolute.name


def targets(target: Path) -> tuple[Path, Path | None]:
    """(the file a row is written to, the store file that also gets it or None). Never raises."""
    try:
        if MODE == "shards":
            return target, None
        store = store_target(target)
        if store is None:
            return target, None
        if MODE != "store":
            return target, store
        if clone_ends_with_session():
            return target, None
        return store.parents[2] / ONLY_DIRNAME / store.parent.name / f"{moved_kind(target)}.jsonl", None
    except Exception:  # noqa: BLE001 - the git row is written whatever happens here
        return target, None

"""Host store for the hook-written monitoring kinds (TCK-20261220-MONITORING-ROWS-OUT-OF-GIT).

The store is `<git-common-dir>/agent-monitoring/data/<week>/<batch>.<kind>.jsonl`: the same names as the git
shards, outside every work tree, shared by all worktrees of one clone. Only the kinds in `MOVED_KINDS` go there;
runs, events, gate verdicts, the working log and closures stay in git because CI and the close checks read
committed files. `writer.py` asks `targets()` where a row goes, so no writer names the store itself.

`MODE`: `shards` writes git only, `both` writes git and the store (readers still read git only), `store` writes
the store only. Do not set `store` before TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD: until then
nothing reads or folds the store.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[2]))  # the hooks run a script from tools/agent-monitoring
from tools.agent_working_paths import AGENT_MONITORING  # noqa: E402

MODE = "both"
MODES = ("shards", "both", "store")
MOVED_KINDS = ("tools", "manual_actions", "context_over", "precompact", "reset_boundary", "role_boundary",
               "governing_edits")
STORE_DIRNAME = AGENT_MONITORING.name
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
        return (store, None) if MODE == "store" else (target, store)
    except Exception:  # noqa: BLE001 - the git row is written whatever happens here
        return target, None

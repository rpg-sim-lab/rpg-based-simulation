"""Pins for a reviewed cells job: the sha256 of each spy file and of every module its patch targets live in. Stdlib only.

``behaviour_kit job`` renders the pins at job time (spy files from the kit's tree, target modules from the ``head`` commit) and carries them in ``cells.pins``, ``params.json`` and
the params sha; the cells stage compares them with the trees before any cell runs, so a reviewed job runs what was reviewed. A target module that differs between base and
head is expected in a behaviour PR (a note, never a pin failure): pins compare against the one tree they were rendered from. Pins are never silently off: a patch spy without a
pin is a STOP, a reader spy without one is a note.
"""
from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

Reader = Callable[[str], Optional[bytes]]  # a path relative to a tree -> its bytes, or None when absent


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_reader(tree: Path) -> Reader:
    return lambda rel: (tree / rel).read_bytes() if (tree / rel).is_file() else None


def git_reader(repo: Path, sha: str) -> Reader:
    """Files of one commit, read through git (the job renders on the kit's checkout, which is not the commit under test)."""
    def read(rel: str) -> Optional[bytes]:
        proc = subprocess.run(["git", "-C", str(repo), "show", f"{sha}:{rel}"], capture_output=True, check=False)
        return proc.stdout if proc.returncode == 0 else None
    return read


def resolve_rel(read: Reader, dotted: str) -> str:
    """The file holding a dotted ``pkg.mod.func`` / ``pkg.mod.Class.method`` target: the longest module prefix that is a ``.py`` file or a package ``__init__.py``."""
    parts = dotted.split(".")
    for cut in range(len(parts) - 1, 0, -1):
        base = "/".join(parts[:cut])
        for candidate in (f"{base}.py", f"{base}/__init__.py"):
            if read(candidate) is not None:
                return candidate
    raise LookupError(f"{dotted}: no module file")


def resolve_target(tree: Path, dotted: str) -> Path:
    try:
        return tree / resolve_rel(tree_reader(tree), dotted)
    except LookupError as exc:
        raise LookupError(f"{exc} under {tree}") from exc


def pin_with(read: Reader, spy_file: Path, patch_targets: Sequence[str]) -> Dict[str, Any]:
    """``{"spy_file": sha, "modules": {path relative to the tree: sha}}``; a target that does not resolve is recorded with the sha ``missing``."""
    modules: Dict[str, str] = {}
    for target in patch_targets:
        try:
            rel = resolve_rel(read, target)
            data = read(rel)
            modules[rel] = hashlib.sha256(data or b"").hexdigest()
        except LookupError:
            modules[f"unresolved:{target}"] = "missing"
    return {"spy_file": sha256_file(spy_file), "modules": modules}


def pin_for(tree: Path, spy_file: Path, patch_targets: Sequence[str]) -> Dict[str, Any]:
    return pin_with(tree_reader(tree), spy_file, patch_targets)


def compare(pins: Mapping[str, Mapping[str, Any]], tree: Path, spies: Mapping[str, Path], targets: Mapping[str, Sequence[str]]) -> Tuple[List[str], List[str]]:
    """``(stops, notes)``. A spy file or target module that differs from its pin, or a patch spy with no pin, is a STOP; a reader spy with no pin is a note."""
    stops: List[str] = []
    notes: List[str] = []
    for name in sorted(spies):
        pin = pins.get(name)
        if pin is None:
            (stops if targets.get(name) else notes).append(f"pins: spy {name} has no pin in the job config" + (" (a patch spy must be pinned)" if targets.get(name) else " (a reader spy; not pinned)"))
            continue
        if sha256_file(spies[name]) != pin.get("spy_file"):
            stops.append(f"pins: spy file of {name} differs from its pin (the job was reviewed against another file)")
        now = pin_for(tree, spies[name], targets.get(name, ()))["modules"]
        pinned = dict(pin.get("modules", {}))
        for module, sha in sorted(pinned.items()):
            if now.get(module) != sha:
                stops.append(f"pins: {name}: target module {module} is {now.get(module, 'absent')[:12]}, pinned {str(sha)[:12]}")
        for module in sorted(set(now) - set(pinned)):
            stops.append(f"pins: {name}: target module {module} is not in the pin")
    return stops, notes

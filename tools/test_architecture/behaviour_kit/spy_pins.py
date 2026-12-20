"""Pins for a reviewed cells job: the sha256 of each spy file and of every module its patch targets live in. Stdlib only.

The job params carry the pins rendered at job time; the cells stage compares them with the tree before any cell runs, so a reviewed job runs what was reviewed. A target
module that differs between base and head is expected in a behaviour PR (a note, never a pin failure): pins compare against the one tree they were rendered from.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Dict, List, Mapping, Sequence


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve_target(tree: Path, dotted: str) -> Path:
    """The file holding a dotted ``pkg.mod.func`` / ``pkg.mod.Class.method`` target: the longest module prefix that is a ``.py`` file or a package ``__init__.py``."""
    parts = dotted.split(".")
    for cut in range(len(parts) - 1, 0, -1):
        base = tree.joinpath(*parts[:cut])
        for candidate in (base.with_suffix(".py"), base / "__init__.py"):
            if candidate.is_file():
                return candidate
    raise LookupError(f"{dotted}: no module file under {tree}")


def pin_for(tree: Path, spy_file: Path, patch_targets: Sequence[str]) -> Dict[str, Any]:
    """``{"spy_file": sha, "modules": {path relative to tree: sha}}``; a target that does not resolve is recorded with the sha ``missing``."""
    modules: Dict[str, str] = {}
    for target in patch_targets:
        try:
            path = resolve_target(tree, target)
            modules[path.relative_to(tree).as_posix()] = sha256_file(path)
        except LookupError:
            modules[f"unresolved:{target}"] = "missing"
    return {"spy_file": sha256_file(spy_file), "modules": modules}


def compare(pins: Mapping[str, Mapping[str, Any]], tree: Path, spies: Mapping[str, Path], targets: Mapping[str, Sequence[str]]) -> List[str]:
    """STOP lines for every pinned spy whose spy file or target module differs from its pin, or is missing. A spy with no pin is itself a STOP when pins exist."""
    stops: List[str] = []
    if not pins:
        return stops
    for name in sorted(spies):
        pin = pins.get(name)
        if pin is None:
            stops.append(f"pins: spy {name} has no pin in the job params")
            continue
        if sha256_file(spies[name]) != pin.get("spy_file"):
            stops.append(f"pins: spy file of {name} differs from its pin (the job was reviewed against another file)")
        now = pin_for(tree, spies[name], targets.get(name, ()))["modules"]
        for module, sha in sorted(dict(pin.get("modules", {})).items()):
            if now.get(module) != sha:
                stops.append(f"pins: {name}: target module {module} is {now.get(module, 'absent')[:12]}, pinned {str(sha)[:12]}")
        for module in sorted(set(now) - set(dict(pin.get("modules", {})))):
            stops.append(f"pins: {name}: target module {module} is not in the pin")
    return stops

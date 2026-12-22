"""Which tests the tests stage runs for one change (``git diff --name-only base head``). Pure: it reads file names and, through ``read``, the text of test files.

A target is a test directory or a test file; each carries the reasons it was picked, so the selection is deterministic and can be diffed line by line:
``changed test`` (a test file in the diff), ``domain of <pkg>`` (a touched ``src/`` package's test directories, @slow included), ``kernel-reached <pkg>``
(the integration tree), ``always`` and ``names <module>`` (a test file that names a changed module as a whole word). Why this is not an ``--include-slow``
mode of ``route_scope``: that module serves a delivery route, excludes slow tests by design and maps five domains; changing it would change what its other callers pin.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Sequence, Set

from tools.test_architecture.behaviour_kit.config import TestsConfig

REASON_ORDER = ("changed test", "domain of", "kernel-reached", "always", "names")
DATA_PREFIXES = ("data/", "config/", "registries/")


@dataclass
class Selection:
    targets: Dict[str, List[str]] = field(default_factory=dict)  # target -> sorted reasons
    uncovered: List[str] = field(default_factory=list)  # changed src packages with no test directory ("no test directory covers src/x")
    name_counts: Dict[str, int] = field(default_factory=dict)  # changed module -> how many test files name it (over-selection is visible)
    covered_by_dir: int = 0  # files that name a changed module but sit under an already selected directory

    def lines(self) -> List[str]:
        return [f"{t} <- {', '.join(self.targets[t])}" for t in sorted(self.targets)]


def is_test_file(path: str) -> bool:
    return path.startswith("tests/") and path.endswith(".py") and Path(path).name.startswith("test_")


def changed_packages(changed: Iterable[str]) -> List[str]:
    return sorted({p.split("/")[1] for p in changed if p.startswith("src/") and p.count("/") >= 2})


def name_patterns(changed: Iterable[str], generic: Iterable[str] = ()) -> Dict[str, "re.Pattern[str]"]:
    """Changed path -> a regex for text that names it as a whole word: the dotted module path, the path or the file stem (unless it is a generic stem) for a ``.py`` file under ``src/`` or ``tools/``,
    the path or the file name for a data, config or registry file. A stem inside a longer word does not match."""
    out: Dict[str, "re.Pattern[str]"] = {}
    for path in changed:
        names: Set[str] = set()
        if path.endswith(".py") and path.startswith(("src/", "tools/")):
            module = path[:-3].replace("/", ".")
            if module.endswith(".__init__"):
                module = module[: -len(".__init__")]
            stem = Path(path).stem
            names |= {module, path}
            if stem != "__init__" and stem not in set(generic):
                names.add(stem)
        elif path.startswith(DATA_PREFIXES):
            names |= {path, Path(path).name}
        if names:
            out[path] = re.compile(r"(?<![\w.-])(?:" + "|".join(re.escape(n) for n in sorted(names)) + r")(?![\w-])")
    return out


def select(changed: Sequence[str], cfg: TestsConfig, test_files: Sequence[str], read: Callable[[str], str]) -> Selection:
    """``test_files`` is every ``tests/**/test_*.py`` of the head tree; ``read`` returns a test file's text."""
    sel = Selection()
    reasons: Dict[str, Set[str]] = {}

    def add(target: str, why: str) -> None:
        reasons.setdefault(target, set()).add(why)

    for path in sorted(changed):
        if is_test_file(path) and path in set(test_files):
            add(path, "changed test")
    for pkg in changed_packages(changed):
        dirs = cfg.domains.get(pkg)
        if dirs is None:
            sel.uncovered.append(f"no test directory covers src/{pkg} (the package is not in tests.domains)")
            continue
        if not dirs:
            sel.uncovered.append(f"no test directory covers src/{pkg}: {cfg.no_tests.get(pkg, 'no reason given')}")
        for d in dirs:
            add(d, f"domain of {pkg}")
        if pkg in cfg.kernel_reached and cfg.integration:
            add(cfg.integration, f"kernel-reached {pkg}")
    for d in cfg.always:
        add(d, "always")
    dirs_selected = [t for t in reasons if not t.endswith(".py")]
    patterns = name_patterns(changed, cfg.generic_stems)
    for path in sorted(test_files):
        text = None
        for module, pattern in sorted(patterns.items()):
            if text is None:
                text = read(path)
            if pattern.search(text):
                sel.name_counts[module] = sel.name_counts.get(module, 0) + 1
                if any(path.startswith(d.rstrip("/") + "/") for d in dirs_selected):
                    sel.covered_by_dir += 1
                else:
                    add(path, f"names {module}")
    sel.targets = {t: sorted(r, key=lambda x: (REASON_ORDER.index(next(k for k in REASON_ORDER if x.startswith(k))), x)) for t, r in reasons.items()}
    return sel


def groups(sel: Selection, cfg: TestsConfig) -> List[List[str]]:
    """The pytest groups, in a fixed order: each directory on its own, then the test files together; a heavy file runs alone.
    A file that is already under a selected directory is dropped (it runs with its directory), except a heavy file, which runs apart."""
    dirs = sorted(t for t in sel.targets if not t.endswith(".py"))
    files = sorted(t for t in sel.targets if t.endswith(".py"))
    out: List[List[str]] = [[d] for d in dirs]
    loose = [f for f in files if f not in cfg.heavy_alone and not any(f.startswith(d.rstrip("/") + "/") for d in dirs)]
    if loose:
        out.append(loose)
    out += [[h] for h in cfg.heavy_alone if h in sel.targets or any(h.startswith(d.rstrip("/") + "/") for d in dirs)]
    if cfg.roots:
        out = [g for g in out if any(t == r or t.startswith(r.rstrip("/") + "/") for t in g for r in cfg.roots)]
    return out

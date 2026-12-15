"""A pytest plugin (``-p capture_plugin``) that records what the corpus guards compute, without editing a test.

The guards compare live pillars with their anchors in two places, both looked up at call time: ``_snap_failure`` (the grade band and the status check, per trial and pillar) in the test
module, and ``_within_score_tolerance`` (the score check) in ``tests.simulation_quality.test_grade_regression``. This plugin wraps both before each test runs and appends one JSON line per
call to ``$CGF_CAPTURE``. The wrappers return the real function's result unchanged and re-raise nothing of their own. A call that cannot be recorded is itself recorded as an ``error`` line.
"""
from __future__ import annotations

import inspect
import json
import os
import sys
from typing import Any, Callable, Dict

_FIELDS = ("grade", "normalized_score", "status", "min_events", "event_count", "raw_score")


def _write(rec: Dict[str, Any]) -> None:
    path = os.environ.get("CGF_CAPTURE")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, sort_keys=True, default=repr) + "\n")


def live_dict(snap: Any) -> Dict[str, Any]:
    """A hub pillar snapshot (dict or object) as plain values."""
    get = (lambda k: snap.get(k)) if isinstance(snap, dict) else (lambda k: getattr(snap, k, None))
    return {k: get(k) for k in _FIELDS if get(k) is not None}


def wrap_snap_failure(real: Callable[..., Any]) -> Callable[..., Any]:
    """Wrap the guard module's ``_snap_failure`` so each call is recorded; the result is returned unchanged."""
    def snap_failure(label: str, target: dict, snap: Any, band: int = 1) -> Any:
        result = real(label, target, snap, band)
        try:
            _write({"kind": "band", "label": label, "anchor": {k: target.get(k) for k in ("status", "grade", "score", "min_events", "abs_floor")}, "live": live_dict(snap), "band": band, "failure": result})
        except Exception as exc:  # noqa: BLE001 -- recording must never change the test's verdict
            _write({"kind": "error", "where": "snap_failure", "label": label, "error": repr(exc)})
        return result

    snap_failure.__cgf__ = True  # type: ignore[attr-defined]
    return snap_failure


def wrap_score(real: Callable[..., Any]) -> Callable[..., Any]:
    """Wrap ``_within_score_tolerance`` the same way, recording its actual, anchor, floor, relative band and verdict."""
    sig = inspect.signature(real)

    def within(*args: Any, **kwargs: Any) -> Any:
        result = real(*args, **kwargs)
        try:
            bound = sig.bind(*args, **kwargs)
            bound.apply_defaults()
            a = dict(bound.arguments)
            _write({"kind": "score", "actual": a.get("actual_score"), "anchor": a.get("anchor_score"), "abs_floor": a.get("abs_floor"), "rel_pct": a.get("rel_pct"), "ok": bool(result)})
        except Exception as exc:  # noqa: BLE001
            _write({"kind": "error", "where": "within_score", "error": repr(exc)})
        return result

    within.__cgf__ = True  # type: ignore[attr-defined]
    return within


def install(module: Any, grade_regression: Any) -> None:
    """Wrap the two functions once per process (a wrapped one is left alone)."""
    if not getattr(module._snap_failure, "__cgf__", False):
        module._snap_failure = wrap_snap_failure(module._snap_failure)
    if not getattr(grade_regression._within_score_tolerance, "__cgf__", False):
        grade_regression._within_score_tolerance = wrap_score(grade_regression._within_score_tolerance)


def src_origins(modules: Any, tree: str) -> Dict[str, Any]:
    """Where every imported ``src`` / ``src.*`` module came from: ``{"entries": [(module, path)], "foreign": [(module, path)]}``; foreign = outside ``tree``.

    A regular package gives its ``__file__``; a namespace package (most ``src.*`` subpackages have no ``__init__.py``) gives each ``__path__`` entry. A module the editable install's finder
    loaded from the main checkout shows up here as foreign.
    """
    entries = []
    for name, mod in sorted(modules.items()):
        if name != "src" and not name.startswith("src."):
            continue
        spec = getattr(mod, "__spec__", None)
        paths = [p for p in (getattr(mod, "__file__", None), getattr(spec, "origin", None)) if p and p != "namespace"]
        paths += [str(p) for p in getattr(mod, "__path__", [])]
        entries += [(name, os.path.realpath(p)) for p in dict.fromkeys(paths)]
    root = os.path.realpath(tree)
    foreign = [(n, p) for n, p in entries if p != root and not p.startswith(root + os.sep)]
    return {"entries": entries, "foreign": foreign}


def pytest_sessionfinish(session: Any, exitstatus: Any) -> None:
    """Record the source origins of this process (the control that the archive's tree, and no other, was imported)."""
    tree = os.environ.get("CGF_TREE")
    if tree:
        found = src_origins(sys.modules, tree)
        _write({"kind": "src_origins", "tree": tree, "modules": len(found["entries"]), "foreign": found["foreign"]})


def pytest_sessionstart(session: Any) -> None:
    """Record that the plugin loaded (a cell without this line never had the capture)."""
    _write({"kind": "plugin_loaded"})


def pytest_runtest_setup(item: Any) -> None:
    """Install the wrappers on the test's own module before the test body runs."""
    import tests.simulation_quality.test_grade_regression as gr  # noqa: PLC0415 -- the tree's module, importable once the tree is on sys.path

    install(item.module, gr)
    _write({"kind": "installed", "test": item.name})

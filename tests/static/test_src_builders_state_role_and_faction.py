"""Every body built in ``src/`` states its role and faction (item 8 stage 8a0, ruling B).

A body builder reaches the ``IdentityComponent`` default (role 0 = HERO, faction 0 = HERO_GUILD) unless the
build states both.  The scan is per function: a function that starts a body with ``V2EntityBuilder(...)`` or
``species_builder(...)``, makes an ``IdentityComponent(...)`` or an ``EntityState(...)`` without ``identity=``, must also state ``role`` and ``faction`` in an
``.identity(...)`` / ``IdentityComponent(...)`` call, or inject an existing identity with ``.replace_identity(...)``.
The allowlist is empty and stays empty; the default values themselves go with the fixture sweep ticket.
"""
from __future__ import annotations

import ast
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "src"
ALLOWLIST: frozenset[str] = frozenset()

_STARTS = {"V2EntityBuilder", "species_builder"}
# The file that defines the default itself (``V2EntityBuilder.__init__`` starts from ``IdentityComponent()``); not a use of it.
_DEFINITION_SITE = "src/core/builder.py"


def _call_name(node: ast.Call) -> str:
    fn = node.func
    if isinstance(fn, ast.Name):
        return fn.id
    if isinstance(fn, ast.Attribute):
        return fn.attr
    return ""


def _scopes(tree: ast.Module):
    """The module body outside any function, then each function and each class body (nested ones count with their own scope)."""
    yield "<module>", tree
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            yield node.name, node
        elif isinstance(node, ast.ClassDef):
            yield f"<class {node.name}>", node


def _own_calls(scope: ast.AST):
    """The calls of `scope`, without descending into nested functions or classes."""
    stack = list(ast.iter_child_nodes(scope))
    while stack:
        node = stack.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        if isinstance(node, ast.Call):
            yield node
        stack.extend(ast.iter_child_nodes(node))


def _states_both(call: ast.Call) -> bool:
    keys = {kw.arg for kw in call.keywords}
    return {"role", "faction"} <= keys


def _returned_builder_calls(scope: ast.AST) -> set[int]:
    """Ids of the start calls of a factory that returns the unfinished builder (no ``.build()``) to a caller, which this scan checks."""
    handed_on: set[int] = set()
    for node in ast.walk(scope):
        if isinstance(node, ast.Return) and node.value is not None:
            chain = [n for n in ast.walk(node.value) if isinstance(n, ast.Call)]
            if not any(_call_name(c) == "build" for c in chain):
                handed_on.update(id(c) for c in chain if _call_name(c) in _STARTS)
    return handed_on


def _is_function(scope: ast.AST) -> bool:
    return isinstance(scope, (ast.FunctionDef, ast.AsyncFunctionDef))


def unstated_scopes(tree: ast.Module) -> list[tuple[str, int]]:
    """``(function name, line)`` of each scope with more bodies started than identities stated.

    A start is ``V2EntityBuilder(...)`` or ``species_builder(...)``; it is covered by one ``.identity(role=..., faction=...)`` or
    ``.replace_identity(...)`` in the same function.  A direct ``IdentityComponent(...)`` must state both keys itself, and an
    ``EntityState(...)`` must pass ``identity=`` (else it builds the default).  A factory that returns an unbuilt builder is
    only accepted when its own name is in ``_STARTS``, so that its callers are scanned as starts."""
    found: list[tuple[str, int]] = []
    for name, scope in _scopes(tree):
        calls = list(_own_calls(scope))
        handed_on = _returned_builder_calls(scope) if _is_function(scope) else set()
        if handed_on and name not in _STARTS:
            found.append((name, min(c.lineno for c in calls if id(c) in handed_on)))
        starts = [c for c in calls if _call_name(c) in _STARTS and id(c) not in handed_on]
        stated = [c for c in calls if (_call_name(c) == "identity" and _states_both(c)) or _call_name(c) == "replace_identity"]
        if len(stated) < len(starts):
            found.append((name, starts[len(stated)].lineno))
        for c in calls:
            if _call_name(c) == "IdentityComponent" and not _states_both(c):
                found.append((name, c.lineno))
            if _call_name(c) == "EntityState" and "identity" not in {kw.arg for kw in c.keywords}:
                found.append((name, c.lineno))
    return found


def _scan(root: Path = SRC) -> list[str]:
    out: list[str] = []
    for path in sorted(root.rglob("*.py")):
        rel = path.relative_to(root.parent).as_posix()
        if rel == _DEFINITION_SITE:
            continue
        for name, line in unstated_scopes(ast.parse(path.read_text(encoding="utf-8"))):
            key = f"{rel}::{name}"
            if key not in ALLOWLIST:
                out.append(f"{key} (line {line})")
    return out


def test_no_src_builder_relies_on_the_identity_default():
    assert _scan() == []


def test_the_allowlist_stays_empty():
    assert ALLOWLIST == frozenset()


def test_the_scan_flags_a_builder_that_states_neither():
    tree = ast.parse("def f():\n    return V2EntityBuilder(1).kind('x').build()\n")
    assert unstated_scopes(tree) == [("f", 2)]


def test_the_scan_flags_a_builder_that_states_only_a_role():
    tree = ast.parse("def f():\n    return V2EntityBuilder(1).identity(role=1).build()\n")
    assert unstated_scopes(tree) == [("f", 2)]


def test_the_scan_accepts_a_stated_pair_and_an_injected_identity():
    stated = ast.parse("def f():\n    return V2EntityBuilder(1).identity(role=1, faction=2).build()\n")
    copied = ast.parse("def f(i):\n    return V2EntityBuilder(1).replace_identity(i).build()\n")
    assert unstated_scopes(stated) == [] and unstated_scopes(copied) == []


def _flags(source: str) -> list[tuple[str, int]]:
    return unstated_scopes(ast.parse(source))


def test_the_scan_flags_a_factory_that_returns_an_unbuilt_builder_outside_the_starts():
    src = "def make_body(i):\n    return V2EntityBuilder(i).kind('x')\n\n\ndef use():\n    return make_body(3).build()\n"
    assert _flags(src) == [("make_body", 2)]


def test_the_scan_accepts_a_factory_named_in_the_starts():
    assert _flags("def species_builder(i):\n    return V2EntityBuilder(i).kind('x')\n") == []


def test_the_scan_flags_an_entity_state_without_identity():
    assert _flags("def f():\n    return EntityState(entity_id=1)\n") == [("f", 2)]
    assert _flags("def f(i):\n    return EntityState(entity_id=1, identity=i)\n") == []


def test_the_scan_flags_a_builder_in_a_class_body_outside_any_method():
    src = "class C:\n    body = V2EntityBuilder(1).kind('x').build()\n"
    assert _flags(src) == [("<class C>", 2)]
    ok = "class C:\n    body = V2EntityBuilder(1).identity(role=1, faction=2).build()\n"
    assert _flags(ok) == []


def test_the_scan_reports_a_bad_module_written_to_disk(tmp_path):
    bad = tmp_path / "bad.py"
    bad.write_text("def make_body(i):\n    return V2EntityBuilder(i)\n", encoding="utf-8")
    assert _scan(tmp_path) == [f"{tmp_path.name}/bad.py::make_body (line 2)"]

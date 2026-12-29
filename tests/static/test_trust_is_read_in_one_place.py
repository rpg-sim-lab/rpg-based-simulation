"""Trust is read in one place (``src/core/trust.py``), so no reader keeps a default of its own.

Every read of ``trust_history`` or ``relationship_scores`` in ``src`` is reported, by attribute or by ``getattr``, unless it sits in a function that copies or walks
the whole record (the closed list below) or is the argument of ``stored_trust``. A list entry whose function no longer reads the record fails too.
The list also holds the two functions that build a creature card from the records; ``trust.py`` reads the card, so a stranger's value is still decided there.

Limits: a default written around ``known_ids`` is not seen (``trust_in(e, x) if x in known_ids(e) else 0.5``), nor one inside a listed function."""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
OWNER = "src/core/trust.py"
NAMES = {"trust_history", "relationship_scores"}
ACCESSOR = "stored_trust"

WHOLE_RECORD = {
    ("src/core/creature_cards.py", "card_of"),
    ("src/core/creature_cards.py", "cards_of"),
    ("src/systems/social_systems/relationships.py", "RelationshipService.process_update"),
    ("src/core/canonical_strata.py", "social_canonical_dict"),
    ("src/api/presenters/state_presenter.py", "StatePresenter.present_entity"),
    ("src/domains/campaigns/social_memory.py", "SocialMemoryRecord.to_dict"),
    ("src/domains/campaigns/social_memory.py", "SocialMemoryDecay.apply_decay"),
    ("src/domains/campaigns/social_memory.py", "SocialMemoryExporter.export"),
    ("src/domains/campaigns/social_memory.py", "SocialMemoryImporter.apply"),
    ("src/domains/campaigns/plan_revision.py", "PlanRevisionService.detect_and_revise"),
    ("src/systems/social_systems/consequence_events.py", "evaluate_social_consequence"),
}


class _Reads(ast.NodeVisitor):
    def __init__(self) -> None:
        self.scope: list[str] = []
        self.found: list[tuple[str, int]] = []
        self.allowed: set[ast.AST] = set()

    def _enter(self, node) -> None:
        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()

    visit_ClassDef = visit_FunctionDef = visit_AsyncFunctionDef = _enter

    def _record(self, node) -> None:
        self.found.append((".".join(self.scope), node.lineno))

    def visit_Call(self, node: ast.Call) -> None:
        name = getattr(node.func, "id", getattr(node.func, "attr", None))
        if name == ACCESSOR and node.args:
            self.allowed.add(node.args[0])
        if name == "getattr" and len(node.args) > 1 and isinstance(node.args[1], ast.Constant) and node.args[1].value in NAMES:
            self._record(node)
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        if node.attr in NAMES and isinstance(node.ctx, ast.Load) and node not in self.allowed:
            self._record(node)
        self.generic_visit(node)


def _reads(source: str) -> list[tuple[str, int]]:
    """The ``(function, line)`` of every read of a trust record that is not handed to the accessor."""
    visitor = _Reads()
    visitor.visit(ast.parse(source))
    return visitor.found


def _src_reads() -> list[tuple[str, str, int]]:
    out = []
    for path in sorted((ROOT / "src").rglob("*.py")):
        rel = path.relative_to(ROOT).as_posix()
        if rel != OWNER:
            out.extend((rel, function, line) for function, line in _reads(path.read_text(encoding="utf-8")))
    return out


def test_no_reader_reads_trust_on_its_own():
    stray = [f"{rel}:{line}" for rel, function, line in _src_reads() if (rel, function) not in WHOLE_RECORD]
    assert not stray, f"ask src/core/trust.py instead of reading the record: {stray}"


def test_every_listed_function_still_reads_the_record():
    used = {(rel, function) for rel, function, _ in _src_reads()}
    assert not WHOLE_RECORD - used, f"remove from the list: {sorted(WHOLE_RECORD - used)}"


@pytest.mark.parametrize("body", [
    "return e.social.trust_history.get(x, 0.5)",
    'return getattr(e.social, "trust_history", {}).get(x, 0.0)',
    "for k, v in e.social.trust_history.items():\n        pass",
    "scores = rec.relationship_scores\n    return scores.get(x, 0.0)",
    "return dict(e.social.trust_history).get(x, 0.5)",
    "return {k: v for k, v in e.social.trust_history.items() if v > 0.7}",
])
def test_a_read_of_its_own_is_reported(body):
    assert [function for function, _ in _reads(f"def reader(e, rec, x):\n    {body}\n")] == ["reader"]


def test_the_accessor_argument_is_not_reported():
    assert _reads("def reader(rec, x):\n    return stored_trust(rec.relationship_scores, x)\n") == []


def test_a_read_is_named_by_its_class_and_function():
    source = "class RelationshipService:\n    def process_update(social):\n        return dict(social.trust_history)\n"
    assert [function for function, _ in _reads(source)] == ["RelationshipService.process_update"]

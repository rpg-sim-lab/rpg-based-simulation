"""What a body holds about another creature is read in one place (``src/core/creature_cards.py``), so no reader keeps a default of its own or walks a record.

Three rules over ``src``:

1. A read of one of the old records, or of ``relationship_scores``, is reported, by attribute or by ``getattr``, unless it sits in a function on the closed list below or
   is the argument of ``stored_trust``.
2. A read of ``cards`` on a social record (``x.social.cards``, ``social.cards``, or ``getattr``) is reported outside its closed list.
3. A call of ``cards_of``, which walks every card, is reported outside its closed list.

A list entry whose function no longer does what it is listed for fails too.

Limits: a default written around ``known_ids`` is not seen (``trust_in(e, x) if x in known_ids(e) else 0.5``), nor one inside a listed function. ``vars``, ``asdict``,
``attrgetter`` and a social record bound to another name are not seen."""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
NAMES = {
    "trust_history", "relationship_scores", "familiarity_history", "grudge_history", "combat_loss_counts", "bonds", "nemesis_ids",
    "rejection_count",
}
ACCESSOR = "stored_trust"

WHOLE_RECORD = {
    ("src/core/creature_cards.py", "card_of"),
    ("src/core/creature_cards.py", "cards_of"),
    ("src/core/trust.py", "known_ids"),
    ("src/systems/social_systems/relationships.py", "RelationshipService.process_update"),
    ("src/systems/social_systems/memory.py", "SocialMemoryService.check_nemesis_promotion"),
    ("src/core/canonical_strata.py", "social_canonical_dict"),
    ("src/domains/campaigns/social_memory.py", "SocialMemoryRecord.to_dict"),
    ("src/domains/campaigns/social_memory.py", "SocialMemoryDecay.apply_decay"),
    ("src/domains/campaigns/social_memory.py", "SocialMemoryImporter.apply"),
    ("src/domains/campaigns/plan_revision.py", "PlanRevisionService.detect_and_revise"),
    ("src/systems/social_systems/consequence_events.py", "evaluate_social_consequence"),
}

CARDS_STORE: set[tuple[str, str]] = set()

WALKS_EVERY_CARD = {
    ("src/engine/combat.py", "CombatResolutionSystem._get_tactical_multipliers"),
    ("src/systems/lifecycle_systems/lifecycle.py", "LifecycleSystem._select_default_heir"),
    ("src/replay/fingerprint.py", "StateFingerprinter.get_fingerprint"),
}


class _Reads(ast.NodeVisitor):
    def __init__(self) -> None:
        self.scope: list[str] = []
        self.records: list[tuple[str, int]] = []
        self.cards: list[tuple[str, int]] = []
        self.walks: list[tuple[str, int]] = []
        self.allowed: set[ast.AST] = set()

    def _enter(self, node) -> None:
        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()

    visit_ClassDef = visit_FunctionDef = visit_AsyncFunctionDef = _enter

    def _record(self, found: list, node) -> None:
        found.append((".".join(self.scope), node.lineno))

    def visit_Call(self, node: ast.Call) -> None:
        name = getattr(node.func, "id", getattr(node.func, "attr", None))
        if name == ACCESSOR and node.args:
            self.allowed.add(node.args[0])
        if name == "cards_of":
            self._record(self.walks, node)
        if name == "getattr" and len(node.args) > 1 and isinstance(node.args[1], ast.Constant):
            if node.args[1].value in NAMES:
                self._record(self.records, node)
            if node.args[1].value == "cards" and _is_social(node.args[0]):
                self._record(self.cards, node)
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        if isinstance(node.ctx, ast.Load):
            if node.attr in NAMES and node not in self.allowed:
                self._record(self.records, node)
            if node.attr == "cards" and _is_social(node.value):
                self._record(self.cards, node)
        self.generic_visit(node)


def _is_social(node: ast.expr) -> bool:
    return getattr(node, "id", getattr(node, "attr", None)) == "social"


def _scan(source: str) -> _Reads:
    visitor = _Reads()
    visitor.visit(ast.parse(source))
    return visitor


def _in_src(kind: str) -> list[tuple[str, str, int]]:
    out: list[tuple[str, str, int]] = []
    for path in sorted((ROOT / "src").rglob("*.py")):
        rel = path.relative_to(ROOT).as_posix()
        out.extend((rel, function, line) for function, line in getattr(_scan(path.read_text(encoding="utf-8")), kind))
    return out


RULES = [("records", WHOLE_RECORD), ("cards", CARDS_STORE), ("walks", WALKS_EVERY_CARD)]


@pytest.mark.parametrize("kind,allowed", RULES, ids=[kind for kind, _ in RULES])
def test_no_reader_reads_on_its_own(kind, allowed):
    stray = [f"{rel}:{line}" for rel, function, line in _in_src(kind) if (rel, function) not in allowed]
    assert not stray, f"ask src/core/creature_cards.py or src/core/trust.py instead: {stray}"


@pytest.mark.parametrize("kind,allowed", RULES, ids=[kind for kind, _ in RULES])
def test_every_listed_function_still_reads(kind, allowed):
    used = {(rel, function) for rel, function, _ in _in_src(kind)}
    assert not allowed - used, f"remove from the list: {sorted(allowed - used)}"


@pytest.mark.parametrize("body", [
    "return e.social.trust_history.get(x, 0.5)",
    'return getattr(e.social, "trust_history", {}).get(x, 0.0)',
    "for k, v in e.social.trust_history.items():\n        pass",
    "scores = rec.relationship_scores\n    return scores.get(x, 0.0)",
    "return dict(e.social.trust_history).get(x, 0.5)",
    "return {k: v for k, v in e.social.trust_history.items() if v > 0.7}",
    "return e.social.familiarity_history.get(x, 0.0)",
    "return e.social.grudge_history.get(x, 0.0)",
    "return e.social.combat_loss_counts.get(x, 0)",
    "return e.social.bonds.get(x)",
    "return x in e.social.nemesis_ids",
    'return getattr(e.social, "rejection_count", {})',
])
def test_a_read_of_a_record_is_reported(body):
    assert [function for function, _ in _scan(f"def reader(e, rec, x):\n    {body}\n").records] == ["reader"]


def test_the_accessor_argument_is_not_reported():
    assert _scan("def reader(rec, x):\n    return stored_trust(rec.relationship_scores, x)\n").records == []


@pytest.mark.parametrize("body", [
    "return e.social.cards.get(x)",
    "return social.cards[x]",
    'return getattr(e.social, "cards", {})',
])
def test_a_read_of_the_card_store_is_reported(body):
    assert [function for function, _ in _scan(f"def reader(e, social, x):\n    {body}\n").cards] == ["reader"]


def test_cards_of_another_thing_is_not_reported():
    assert _scan("def reader(deck):\n    return deck.cards\n").cards == []


def test_a_walk_over_every_card_is_reported_and_one_card_is_not():
    assert [function for function, _ in _scan("def reader(s):\n    return list(cards_of(s))\n").walks] == ["reader"]
    assert _scan("def reader(s, x):\n    return card_of(s, x)\n").walks == []


def test_a_read_is_named_by_its_class_and_function():
    source = "class RelationshipService:\n    def process_update(social):\n        return dict(social.trust_history)\n"
    assert [function for function, _ in _scan(source).records] == ["RelationshipService.process_update"]

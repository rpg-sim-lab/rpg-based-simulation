"""What a body holds about another creature is read in one place (``src/core/creature_cards.py``), so no reader keeps a default of its own or walks the store.

Three rules over ``src``:

1. A read of one of the seven record names the cards replace, or of ``relationship_scores``, and a keyword of one of the seven, is reported (by attribute, ``getattr`` or
   keyword of a call that writes a social record) unless it sits in a function on the closed list below. ``relationship_scores`` is the campaign record's own.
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
REMOVED_NAMES = {"trust_history", "familiarity_history", "grudge_history", "combat_loss_counts", "bonds", "nemesis_ids", "rejection_count"}
NAMES = REMOVED_NAMES | {"relationship_scores"}
# The calls a social record is written with: a keyword of a removed name is reported on these only, so another record's own ``rejection_count`` is not.
SOCIAL_WRITERS = {"replace", "dc_replace", "dataclass_replace", "social", "SocialComponent"}

WHOLE_RECORD = {
    ("src/domains/campaigns/social_memory.py", "SocialMemoryRecord.to_dict"),
    ("src/domains/campaigns/social_memory.py", "SocialMemoryDecay.apply_decay"),
    ("src/domains/campaigns/social_memory.py", "SocialMemoryImporter.apply"),
    ("src/domains/campaigns/orchestrator.py", "CampaignOrchestrator._advance_grief_urgencies"),
    ("src/domains/campaigns/plan_revision.py", "PlanRevisionService.detect_and_revise"),
    ("src/systems/social_systems/consequence_events.py", "evaluate_social_consequence"),
}

CARDS_STORE = {
    ("src/core/creature_cards.py", "card_of"),
    ("src/core/creature_cards.py", "cards_of"),
    ("src/core/canonical_strata.py", "social_canonical_dict"),
    ("src/core/builder.py", "V2EntityBuilder.birth_record"),
    ("src/systems/social_systems/relationships.py", "_TouchedCards.put"),
    ("src/systems/social_systems/relationships.py", "_TouchedCards.store"),
}

WALKS_EVERY_CARD = {
    ("src/core/trust.py", "known_ids"),
    ("src/systems/social_systems/memory.py", "SocialMemoryService.check_nemesis_promotion"),
    ("src/engine/combat.py", "CombatResolutionSystem._get_tactical_multipliers"),
    ("src/systems/lifecycle_systems/lifecycle.py", "LifecycleSystem._select_default_heir"),
    ("src/replay/fingerprint.py", "StateFingerprinter.get_fingerprint"),
    ("src/core/creature_cards.py", "people_to_ask"),  # whom a body could ask: its own cards, never the registry of the world (TCK-20270102-A-QUESTION-NOBODY-CAN-ANSWER-FILLS-A-BODYS-PLACES)
}


class _Reads(ast.NodeVisitor):
    def __init__(self) -> None:
        self.scope: list[str] = []
        self.records: list[tuple[str, int]] = []
        self.cards: list[tuple[str, int]] = []
        self.walks: list[tuple[str, int]] = []

    def _enter(self, node) -> None:
        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()

    visit_ClassDef = visit_FunctionDef = visit_AsyncFunctionDef = _enter

    def _record(self, found: list, node) -> None:
        found.append((".".join(self.scope), node.lineno))

    def visit_Call(self, node: ast.Call) -> None:
        name = getattr(node.func, "id", getattr(node.func, "attr", None))
        for keyword in node.keywords:
            if name in SOCIAL_WRITERS and keyword.arg in REMOVED_NAMES:
                self._record(self.records, keyword.value)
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
            if node.attr in NAMES:
                self._record(self.records, node)
            if node.attr == "cards" and _is_social(node.value):
                self._record(self.cards, node)
        self.generic_visit(node)


def _is_social(node: ast.expr) -> bool:
    return getattr(node, "id", getattr(node, "attr", None)) in ("social", "_social")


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


def test_a_keyword_of_a_removed_record_is_reported_and_the_campaign_records_is_not():
    assert [function for function, _ in _scan("def writer(s):\n    return replace(s, bonds={})\n").records] == ["writer"]
    assert _scan("def writer(rec):\n    return replace(rec, relationship_scores={})\n").records == []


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
    source = "class SocialMemoryImporter:\n    def apply(rec):\n        return dict(rec.relationship_scores)\n"
    assert [function for function, _ in _scan(source).records] == ["SocialMemoryImporter.apply"]

"""Nobody decides by a birth rank: the code that reads a body's gift is a closed list, each with its reason (TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND)."""
from __future__ import annotations

import ast
from pathlib import Path
from typing import Set

import pytest

pytestmark = [pytest.mark.domain("progression"), pytest.mark.level("unit")]

FIELDS = {"birth_gift", "father_gift", "birth_rank"}
RULES = {"extra_points", "potential", "own_gift", "child_gift", "gift_from_family", "trait_shares"}

GIFT_READERS = {
    "src/content_semantics/birth_talent.py": "the rule: sets the field once",
    "src/core/state.py": "the body's record and its canonical form",
    "src/core/pregnancy.py": "the pregnancy's record and its canonical form",
    "src/world/births.py": "hands the parents' ranks to the child",
    "src/engine/level_up_choice.py": "the one effect: more points at a level",
    "src/engine/checkpoint_fields.py": "saves",
    "src/engine/apply.py": "the stat calculation: a trait's share",
    "src/domains/campaigns/orchestrator.py": "carries a survivor's rank to the next campaign",
    "src/domains/campaigns/state.py": "the survivor's record",
    "src/domains/campaigns/survivor_rebuild.py": "gives the survivor its own rank back",
    "src/observability/lifecycle_payloads.py": "the birth event, for people who watch",
    "src/observability/review_record_rows.py": "the review record, for people who watch",
}
RULE_CALLERS = {
    "src/world/births.py": "makes a child",
    "src/entities/archetype_factory.py": "makes a body",
    "src/worldassembly/entity_spawner.py": "makes a body",
    "src/worldbuilding/compiler.py": "makes a body",
    "src/systems/world_systems/generator.py": "makes a body",
    "src/domains/campaigns/runner.py": "makes a body",
    "src/engine/level_up_choice.py": "the one effect: more points at a level",
    "src/observability/review_record_rows.py": "the review record, for people who watch",
    "src/engine/apply.py": "the stat calculation: a trait's share",
    "src/domains/campaigns/survivor_rebuild.py": "the stat calculation of a rebuilt survivor: a trait's share",
}


def _reads_the_gift(tree: ast.AST) -> bool:
    """An attribute read, or the field's name as a text (``getattr``, a field rule)."""
    return any((isinstance(n, ast.Attribute) and n.attr in FIELDS) or (isinstance(n, ast.Constant) and n.value in FIELDS) for n in ast.walk(tree))


def _imports_the_rule(tree: ast.AST) -> bool:
    """A function that gives or weighs a rank, by name, or the whole module."""
    return any(
        (isinstance(n, ast.ImportFrom) and (("birth_talent" in {a.name for a in n.names}) or ((n.module or "").endswith("birth_talent") and RULES & {a.name for a in n.names})))
        or (isinstance(n, ast.Import) and any(a.name.endswith("birth_talent") for a in n.names))
        for n in ast.walk(tree))


def _files_where(test) -> Set[str]:
    return {p.as_posix() for p in Path("src").rglob("*.py") if test(ast.parse(p.read_text(encoding="utf-8")))}


@pytest.mark.parametrize(("test", "allowed"), [(_reads_the_gift, GIFT_READERS), (_imports_the_rule, RULE_CALLERS)])
def test_only_the_listed_files_read_a_birth_rank(test, allowed):
    found = _files_where(test)
    assert found == set(allowed), (
        f"new {sorted(found - set(allowed))}, gone {sorted(set(allowed) - found)}. A creature never knows its own or another's rank: a decision reads "
        "what a body can do, not what it was born with. Add a file only if it stores, hands on or shows the rank."
    )

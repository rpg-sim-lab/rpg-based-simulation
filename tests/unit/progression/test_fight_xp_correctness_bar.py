"""AC 3 (rpg-planner ruling 4): no combat XP grant reads a role, an occupation, a faction or a kind name.

An AST scan of src/progression/combat_xp.py and src/engine/pipeline_phases/fight_record.py, with a mutant control (a copy with `EntityRole.HERO` inserted)
that the scan must flag, so the scan is shown to bite. Levelling step 2, TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES.
"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest
import yaml

SCANNED = ("src/progression/combat_xp.py", "src/engine/pipeline_phases/fight_record.py")
FORBIDDEN_NAMES = {"EntityRole", "Faction", "Occupation"}
FORBIDDEN_ATTRS = {"role", "occupation", "legacy_role", "faction", "faction_id", "tactical_role"}
ROLE_WORDS = {"hero", "monster", "merchant", "guard", "bandit", "npc", "villager"}


def _species_ids() -> set:
    data = yaml.safe_load(Path("data/content/living/species.yaml").read_text())
    rows = data.get("species", data) if isinstance(data, dict) else data
    if isinstance(rows, dict):
        return {str(k).lower() for k in rows}
    return {str(r.get("id", "")).lower() for r in rows if isinstance(r, dict)}


def violations(source: str, names: set) -> list:
    """Every role/name read in ``source``: a forbidden name or attribute, a `.kind` compared with a literal, or a string literal naming a species or role."""
    found = []
    tree = ast.parse(source)
    docstrings = {id(n.body[0].value) for n in ast.walk(tree)
                  if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)) and n.body
                  and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id in FORBIDDEN_NAMES:
            found.append(f"name {node.id} at {node.lineno}")
        elif isinstance(node, ast.Attribute) and node.attr in FORBIDDEN_ATTRS:
            found.append(f"attribute .{node.attr} at {node.lineno}")
        elif isinstance(node, ast.alias) and node.name.split(".")[-1] in FORBIDDEN_NAMES:
            found.append(f"import {node.name}")
        elif isinstance(node, ast.Compare):
            sides = [node.left, *node.comparators]
            if any(isinstance(x, ast.Attribute) and x.attr == "kind" for x in sides) and any(isinstance(x, ast.Constant) for x in sides):
                found.append(f".kind compared with a literal at {node.lineno}")
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings and node.value.lower() in names:
            found.append(f"literal {node.value!r} at {node.lineno}")
    return found


@pytest.fixture(scope="module")
def names():
    ids = _species_ids()
    assert {"human", "goblin", "orc"} <= ids, "the species list did not load; the literal check would not bite"
    return ids | ROLE_WORDS


@pytest.mark.parametrize("path", SCANNED)
def test_no_grant_module_reads_a_role_or_a_kind_name(path, names):
    assert violations(Path(path).read_text(), names) == []


@pytest.mark.parametrize("mutation", [
    "\nfrom src.core.enums import EntityRole\n_X = EntityRole.HERO\n",
    "\ndef _y(e):\n    return e.identity.role\n",
    "\ndef _y(e):\n    return e.kind == 'orc'\n",
    "\n_Z = 'goblin'\n",
    "\n_Z = 'hero'\n",
])
def test_the_scan_flags_a_mutant(mutation, names):
    source = Path(SCANNED[0]).read_text() + mutation
    assert violations(source, names), f"the scan missed: {mutation!r}"

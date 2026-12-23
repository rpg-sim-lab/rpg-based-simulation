"""Every "can I win?" read goes through the one power seam (judge_power), plan R1-R6 of
TCK-20261122-EVERY-CAN-I-WIN-JUDGEMENT-GOES-THROUGH-ONE-POWER-SEAM.

An empty allow-list: outside the two seam modules (domains/combat_engagement/power.py and
engine/power_judgement.py), no decision module imports or calls the raw power readers, and none
compares one body's raw combat stats. The old per-site reads (the self-estimate's own power, the
believed-danger comparison in targeting, the weapon term) are gone; a new one fails here.
"""

from __future__ import annotations

import ast
from dataclasses import fields
from pathlib import Path

from src.domains.combat_engagement.schema import SelfCombatEstimate

ROOT = Path(__file__).resolve().parents[3]
SEAM_MODULES = {
    "src/domains/combat_engagement/power.py",
    "src/engine/power_judgement.py",
}
# The module that DEFINES believed_danger_rank is the only other place its name may appear.
DEFINES = {"src/cognition/common_knowledge.py"}
RAW_READERS = {"true_power", "apparent_power", "believed_danger_rank"}
RAW_STATS = {"atk", "def_stat"}

DECISION_DIRS = [
    "src/cognition",
    "src/strategy",
    "src/ai",
    "src/domains/combat_engagement",
]
DECISION_ENGINE_FILES = [
    "src/engine/tactical.py",
    "src/engine/candidate_selector.py",
    "src/engine/engagement_candidates.py",
    "src/engine/engagement_hold.py",
    "src/engine/appraisal.py",
    "src/engine/hostility.py",
    "src/engine/body_verdicts.py",
    "src/engine/perceived_neighbours.py",
    "src/engine/legality.py",
    "src/engine/military_conflict.py",
    "src/engine/faction_decision.py",
    "src/engine/felt_swing.py",
    "src/engine/capability.py",
]


def _decision_modules() -> list[str]:
    found = {
        str(p.relative_to(ROOT))
        for d in DECISION_DIRS
        if (ROOT / d).is_dir()
        for p in (ROOT / d).rglob("*.py")
    }
    found.update(f for f in DECISION_ENGINE_FILES if (ROOT / f).is_file())
    found.update(
        str(p.relative_to(ROOT)) for p in (ROOT / "src/engine").glob("tactical*.py")
    )
    return sorted(found - SEAM_MODULES)


def _violations(rel: str) -> list[str]:
    tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
    out: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            out += [
                f"{rel}:{node.lineno} imports {a.name}"
                for a in node.names
                if a.name in RAW_READERS
            ]
        elif isinstance(node, ast.Call):
            f = node.func
            name = (
                f.id
                if isinstance(f, ast.Name)
                else f.attr
                if isinstance(f, ast.Attribute)
                else ""
            )
            if name in RAW_READERS and rel not in DEFINES:
                out.append(f"{rel}:{node.lineno} calls {name}")
        elif isinstance(node, ast.Attribute) and node.attr in RAW_STATS:
            inner = node.value
            if isinstance(inner, ast.Attribute) and inner.attr == "combat":
                out.append(f"{rel}:{node.lineno} reads .combat.{node.attr}")
    return out


def test_the_scan_covers_the_decision_modules():
    modules = _decision_modules()
    assert "src/engine/tactical.py" in modules
    assert "src/domains/combat_engagement/service.py" in modules
    assert "src/cognition/common_knowledge.py" in modules
    assert not SEAM_MODULES & set(modules)


def test_no_decision_module_reads_raw_power_outside_the_seam():
    found = [v for rel in _decision_modules() for v in _violations(rel)]
    assert found == [], "raw power reads outside the seam:\n" + "\n".join(found)


def test_the_self_estimate_carries_no_power_number():
    assert "estimated_power" not in {f.name for f in fields(SelfCombatEstimate)}

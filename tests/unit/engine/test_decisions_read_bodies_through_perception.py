"""P1 (PERC-02b): a decision reads another body only through ``perceived_neighbours`` (TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION).

Static (AST, no simulation). In the decision files, any call to ``get_neighbor_view`` or ``nearby_entities`` and any use of ``<state>.entities`` is a read of another body
unless the file is in ``ALLOWED`` with its reason and item (A1-A10, K-rows of agent-working/staging_artifacts/<ticket>/investigation.md). The allowlist is the audit record:
a new decision-path read has to be listed here with a reason, or move to the query. Allowlisting is per FILE until the first run prints the per-function findings
(``UNLISTED`` shows file:function for each); tighten an entry to ``functions=`` then.
"""
from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, FrozenSet, List, Optional, Tuple

import pytest

ROOT = Path(__file__).resolve().parents[3]

# The decision files (a directory entry means every .py under it).
DECISION_PATHS: Tuple[str, ...] = (
    "src/engine/tactical.py", "src/engine/tactical_threat.py", "src/engine/tactical_objective.py", "src/engine/tactical_avoid.py",
    "src/engine/tactical_hold.py", "src/engine/tactical_rest.py", "src/engine/tactical_destinations.py",
    "src/engine/appraisal.py", "src/engine/body_verdicts.py", "src/engine/observed_acts.py", "src/engine/power_judgement.py", "src/engine/engagement_candidates.py", "src/engine/hostility.py", "src/engine/cognition.py", "src/engine/work_wake.py",
    "src/engine/domain/cognition.py", "src/engine/positioning.py",
    "src/engine/decision",
    "src/ai/goals", "src/ai/coming_of_age.py",
    "src/systems/strategic_systems", "src/systems/world_systems/intake.py",
    "src/domains/combat_engagement/phase.py", "src/strategy/role_model_phase.py",
    "src/domains/cooperation/providers.py", "src/domains/cooperation/phase.py", "src/domains/cooperation/services.py",
    "src/observability/run_ledger.py",
)
QUERY_CALLS = frozenset({"get_neighbor_view", "nearby_entities"})
THE_QUERY_FILE = "src/engine/perceived_neighbours.py"  # the one place that may call the radius view (it is the query)


@dataclass(frozen=True)
class Allowed:
    item: str  # A1-A10 / K-row of the investigation
    reason: str
    functions: Optional[FrozenSet[str]] = None  # None = every function in the file


ALLOWED: Dict[str, Allowed] = {
    "src/engine/tactical.py": Allowed("A10", "group leader and allies are told, not seen (the group channel; limits line: Item 5); the held-target check is followed by `perceives`; the objective position is guarded by tactical_objective._held_target_unperceived"),
    "src/engine/tactical_objective.py": Allowed("D20", "reads the held target only to ask `perceives` about it"),
    "src/engine/hostility.py": Allowed("A5", "is_feeding_kill: after-the-fact accounting of a typed kill"),
    "src/engine/decision/strike_candidates.py": Allowed("A10", "the victim is named by a report the body holds (told, not seen); only whose side the victim is on is read, never where it is or how it fares", functions=frozenset({"may_start_on"})),
    "src/engine/tactical_rest.py": Allowed("A7", "the kind of a carcass's original body: a place read (Item 4)"),
    # 2026-12-07, owner yes #1045 7487299303: the opening_steps A7 entry is gone: scavenging reads the carcass key, not the original body (the allowlist only shrinks).
    "src/ai/goals/social_contract_scorer.py": Allowed("A10", "a contract's source is known by the contract (told)"),
    "src/ai/goals/adventure_scorer.py": Allowed("K5", "whole-world nearest non-monster anchor: Item 4, TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY"),
    "src/ai/goals/occupation_change_scorer.py": Allowed("K5", "whole-world role census: Item 4, TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY"),
    "src/ai/coming_of_age.py": Allowed("K5", "whole-world role census and parent lookup: Item 4, TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY"),
    "src/entities_placeholder": Allowed("-", "unused"),
    "src/systems/strategic_systems/intelligence.py": Allowed("A8", "own-entity passes over candidate ids (`state.entities[e_id]` is the subject, not another body)"),
    "src/systems/strategic_systems/belief.py": Allowed("A8", "own-entity pass"),
    "src/systems/strategic_systems/work_queue.py": Allowed("A8", "own-entity scheduling pass"),
    "src/systems/strategic_systems/blocker_lifecycle.py": Allowed("A8", "own-entity pass"),
    "src/systems/strategic_systems/redirection.py": Allowed("A8", "own-entity pass"),
    "src/systems/strategic_systems/entity_target_objective.py": Allowed("D21", "reads the held target only to ask `perceives` about it"),
    "src/domains/combat_engagement/phase.py": Allowed("D22/K4", "DEFERRED K-row (designer ruling b): the risk-belief scan sits below the engine layer; follow-up TCK-20261127-PASS-PERCEIVED-NEIGHBOURS-INTO-THE-DOMAIN-PHASES (D22 first); witnesses stay (K4, limits line)"),
    "src/strategy/role_model_phase.py": Allowed("D24", "DEFERRED K-row (designer ruling b): below the engine layer; follow-up TCK-20261127-PASS-PERCEIVED-NEIGHBOURS-INTO-THE-DOMAIN-PHASES"),
    "src/domains/cooperation/providers.py": Allowed("D25", "DEFERRED K-row (designer ruling b): trust memory path plus a cell-grid radius; follow-up TCK-20261127-PASS-PERCEIVED-NEIGHBOURS-INTO-THE-DOMAIN-PHASES"),
    "src/domains/cooperation/phase.py": Allowed("D25", "DEFERRED K-row, as providers.py; follow-up TCK-20261127-PASS-PERCEIVED-NEIGHBOURS-INTO-THE-DOMAIN-PHASES"),
    "src/domains/cooperation/services.py": Allowed("D25", "DEFERRED K-row, as providers.py; follow-up TCK-20261127-PASS-PERCEIVED-NEIGHBOURS-INTO-THE-DOMAIN-PHASES"),
    "src/observability/run_ledger.py": Allowed("A9", "tallies over every body for the report; the perception sample goes through perceived_hostiles"),
}
del ALLOWED["src/entities_placeholder"]


def _files() -> List[Path]:
    out: List[Path] = []
    for rel in DECISION_PATHS:
        p = ROOT / rel
        out.extend(sorted(p.rglob("*.py")) if p.is_dir() else [p])
    return out


def _enclosing_names(tree: ast.AST) -> Dict[int, str]:
    """Map each node id to the dotted name of its enclosing function (module level = '<module>')."""
    names: Dict[int, str] = {}

    def walk(node: ast.AST, scope: str) -> None:
        for child in ast.iter_child_nodes(node):
            s = scope
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                s = child.name if scope == "<module>" else f"{scope}.{child.name}"
            names[id(child)] = s
            walk(child, s)

    walk(tree, "<module>")
    return names


def findings(path: Path) -> List[Tuple[str, int, str]]:
    """(function, line, what) for each radius-view call and each ``.entities`` use in ``path``."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    where = _enclosing_names(tree)
    found: List[Tuple[str, int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            f = node.func
            name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
            if name in QUERY_CALLS:
                found.append((where.get(id(node), "<module>"), node.lineno, name))
        elif isinstance(node, ast.Attribute) and node.attr == "entities" and isinstance(node.ctx, ast.Load):
            found.append((where.get(id(node), "<module>"), node.lineno, ".entities"))
    return found


def _unlisted() -> List[str]:
    out: List[str] = []
    for path in _files():
        rel = path.relative_to(ROOT).as_posix()
        if rel == THE_QUERY_FILE:
            continue
        allowed = ALLOWED.get(rel)
        for func, line, what in findings(path):
            if allowed is not None and (allowed.functions is None or func in allowed.functions):
                continue
            out.append(f"{rel}:{line} {func} {what}")
    return out


def test_p1_no_decision_path_reads_another_body_outside_the_allowlist():
    unlisted = _unlisted()
    assert not unlisted, "decision reads of another body that bypass perceived_neighbours (P1):\n" + "\n".join(unlisted)


def test_every_allowlist_entry_has_a_reason_an_item_and_a_real_file():
    for rel, entry in ALLOWED.items():
        assert entry.reason.strip() and entry.item.strip(), rel
        assert (ROOT / rel).is_file(), f"allowlisted file is gone: {rel}"


def test_every_allowlist_entry_still_has_a_finding():
    """A stale entry (the read moved to the query) must be removed: the allowlist only shrinks."""
    stale = [rel for rel in ALLOWED if not findings(ROOT / rel)]
    assert not stale, f"allowlisted files with no remaining read: {stale}"


def test_the_checker_catches_a_planted_read(tmp_path):
    planted = tmp_path / "planted.py"
    planted.write_text("def decide(state, me):\n    return SimulationDomainLogic.get_neighbor_view(state, me, radius=10.0)\n\ndef census(state):\n    return [e for e in state.entities.values()]\n")
    got = {(f, w) for f, _, w in findings(planted)}
    assert got == {("decide", "get_neighbor_view"), ("census", ".entities")}


DEFERRED_FOLLOW_UP = "TCK-20261127-PASS-PERCEIVED-NEIGHBOURS-INTO-THE-DOMAIN-PHASES"


def test_the_deferred_domain_phase_rows_are_named_and_cite_their_follow_up():
    """P1 is reported as "0 unlisted, 3 deferred (D22, D24, D25; <follow-up>)": the deferred rows are exactly these, each citing the follow-up."""
    deferred = {rel: e for rel, e in ALLOWED.items() if e.reason.startswith("DEFERRED")}
    assert {e.item.split("/")[0] for e in deferred.values()} == {"D22", "D24", "D25"}
    assert all(DEFERRED_FOLLOW_UP in e.reason for e in deferred.values())

"""P4 (PERC-02b): a "coming for me" verdict reads no other body's task, target or movement mode (static AST), and `coming_for` is exactly "closed the distance" or "hit within the window" (unit).

TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION, divergence 2.211.
"""
from __future__ import annotations

import ast
from dataclasses import replace
from pathlib import Path

import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.engine.tactical_threat import ATTACKED_RECENTLY_WINDOW_TICKS, closed_the_distance, coming_for

ROOT = Path(__file__).resolve().parents[3]
FORBIDDEN = {"task", "movement_mode"}

# (file, function) -> the names that MAY have `.task` / `.movement_mode` read (the subject's own intent), everything else is another body's.
OBSERVABLE_ONLY = {
    ("src/engine/observed_acts.py", "coming_for"): set(),
    ("src/engine/observed_acts.py", "closed_the_distance"): set(),
    ("src/engine/tactical_threat.py", "hostile_acts_on"): set(),
    ("src/engine/tactical_threat.py", "_hit_acts_on"): set(),
    ("src/engine/observed_acts.py", "attacked_me_recently"): set(),
    ("src/engine/decision/threat_reading.py", "read_threats"): set(),
    ("src/engine/decision/threat_reading.py", "_facts"): set(),
    ("src/engine/decision/threat_reading.py", "_is_closing"): set(),
    ("src/engine/tactical_threat.py", "need_yields"): set(),
    ("src/engine/appraisal.py", "appraise"): set(),
    ("src/engine/body_verdicts.py", "is_engaged"): {"entity"},  # the subject's own task is its own intent
    ("src/engine/hostility.py", "recently_fought"): set(),
}


def _function(path: str, name: str) -> ast.FunctionDef:
    tree = ast.parse((ROOT / path).read_text(encoding="utf-8"))
    return next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name)


@pytest.mark.parametrize("key", sorted(OBSERVABLE_ONLY))
def test_p4_static_no_other_bodys_task_or_mode_is_read(key):
    path, name = key
    allowed_owners = OBSERVABLE_ONLY[key]
    bad = []
    for node in ast.walk(_function(path, name)):
        if isinstance(node, ast.Attribute) and node.attr in FORBIDDEN:
            owner = node.value.id if isinstance(node.value, ast.Name) else None
            if owner not in allowed_owners:
                bad.append(f"{path}:{node.lineno} {name} reads .{node.attr} of {owner}")
    assert not bad, bad


def test_p4_static_the_checker_catches_a_planted_task_read():
    tree = ast.parse("def coming_for(other, entity):\n    return other.task.payload.get('target_id') == entity.id\n")
    assert any(isinstance(n, ast.Attribute) and n.attr == "task" for n in ast.walk(tree))


def _body(eid, pos, last=None, moved=None):
    """A monster at ``pos``; ``last`` is where its last step began. A step is dated: ``moved`` is its ``last_moved_tick``, by default the tick before the 10 these tests read at (closing is an act only while recent)."""
    body = (V2EntityBuilder(eid).kind("monster").location(*pos).identity(faction=Faction.MONSTER_HORDE)
            .combat(hp=100, max_hp=100, alive=True, readiness=100.0).navigation(last_position=last).lifecycle(active=True).build())
    stamp = (9 if moved is None else moved) if last is not None else moved
    return replace(body, navigation=replace(body.navigation, last_moved_tick=stamp)) if stamp is not None else body


def _struck(entity, attacker_id, tick):
    return replace(entity, combat=replace(entity.combat, last_hit_tick=tick, last_hit_attackers=(attacker_id,)))


ME = _body(1, (0.0, 0.0))


def test_a_step_that_closed_the_distance_is_coming_for_me():
    assert coming_for(_body(2, (3.0, 0.0), last=(4.0, 0.0)), ME, 10)
    assert closed_the_distance(_body(2, (3.0, 0.0), last=(4.0, 0.0)), ME, 10)


def test_a_step_away_or_no_step_is_not():
    assert not coming_for(_body(2, (3.0, 0.0), last=(2.0, 0.0)), ME, 10)
    assert not coming_for(_body(2, (3.0, 0.0)), ME, 10)


def test_a_hit_within_the_window_is_coming_for_me_and_an_older_one_is_not():
    other = _body(2, (3.0, 0.0))
    assert coming_for(other, _struck(ME, 2, 10 - ATTACKED_RECENTLY_WINDOW_TICKS), 10)
    assert not coming_for(other, _struck(ME, 2, 10 - ATTACKED_RECENTLY_WINDOW_TICKS - 1), 10)
    assert not coming_for(other, _struck(ME, 99, 10), 10)  # a hit by another body
    assert not coming_for(other, _struck(ME, 2, 10), None)  # no tick: neither half reads


def test_a_still_targeter_is_not_coming_for_me():
    other = replace(_body(2, (1.0, 0.0)), task=replace(_body(2, (1.0, 0.0)).task, payload={"target_id": 1}))
    assert not coming_for(other, ME, 10)


def test_no_tick_reads_no_closing_even_on_a_body_that_just_closed():
    closer = _body(2, (3.0, 0.0), last=(4.0, 0.0))
    assert coming_for(closer, ME, 10)
    assert not coming_for(closer, ME, None)
    assert not closed_the_distance(closer, ME, None)

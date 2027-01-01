"""Level and XP in the cause record through the real kernel (TCK-20261225-THE-RECORDS-SHOW-EACH-BODYS-LEVEL-AND-WHERE-ITS-XP-CAME-FROM).

One scene in audit_mode, run with the record off and on: a compiled human kills a goblin and passes its level threshold; a second goblin and a well-rested second
human each close an open fight. The state hash is equal, and the rows hold what the state holds after the tick.
"""
from __future__ import annotations

import json
import shutil
from dataclasses import replace
from pathlib import Path

import pytest

from src.core.fight import FightOpponent, FightRecord
from src.config.profiles import PROD_SMALL
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG
from src.engine.executor import LocalSequentialExecutor
from tests.helpers import xp_refill_scenes as X
from tests.helpers.kernel_pinning import PinnedNormalGovernor

pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("blows_land_at_once")]  # the kill must fall on the scene's first tick

GONE = 999_999  # an opponent that is not in the state, so the fight closes on the first tick


def _scene():
    state, hid, gid = X.compiled_scene(armed=True, goblin_hp=1, points=X.xp_for_a_level_minus(2))
    world = X.S.world()
    used = {hid, gid}
    goblin = next(e for e in sorted(world.entities.values(), key=lambda e: e.id) if e.kind == "goblin" and e.id not in used)
    human = next(e for e in sorted(world.entities.values(), key=lambda e: e.id) if e.kind == "human" and e.id not in used)

    def fought(body, rested_until):
        record = FightRecord(opponents=(FightOpponent(opponent_id=GONE, level=3, band=None, dealt=5, taken=5),), started_tick=1, last_blow_tick=1,
                             own_level=body.identity.evolution_level, own_band=None)
        return replace(body, combat=replace(body.combat, fight_record=record), biological=replace(body.biological, well_rested_until=rested_until),
                       task=replace(body.task, work_kind="IDLE", payload={}))

    goblin, human = fought(goblin, -1), fought(human, 100)
    return replace(state, entities={**state.entities, goblin.id: goblin, human.id: human}), hid, gid, goblin.id, human.id


def _run(run_id, record_dir, monkeypatch):
    if record_dir is None:
        monkeypatch.delenv("OBS_CAUSE_RECORD_DIR", raising=False)
    else:
        monkeypatch.setenv("OBS_CAUSE_RECORD_DIR", str(record_dir))
    state, *ids = _scene()
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(X.S.SEED), run_id=run_id,
                    governor=PinnedNormalGovernor(), executor=LocalSequentialExecutor(),
                    flags={"audit_mode": True, "no_frame_pacing": True, "no_replay": True})
    hashes, states = [], {}
    try:
        for _ in range(3):
            kernel.tick_once()
            hashes.append(CanonicalStateHasher.get_hash(kernel.state))
            states[kernel.state.tick] = kernel.state
        return hashes, states, ids
    finally:
        kernel.shutdown()
        shutil.rmtree(Path("data") / "runs" / run_id, ignore_errors=True)


def test_xp_and_level_rows_hold_the_state_after_the_tick_and_change_no_hash(tmp_path, monkeypatch):
    off, _, _ = _run("xp_record_off", None, monkeypatch)
    on, states, (hid, gid, goblin_id, rested_id) = _run("xp_record_on", tmp_path, monkeypatch)
    assert on == off
    (path,) = tmp_path.glob("cause_record_*.jsonl")
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert rows[-1]["errors"] == 0 and rows[-1]["dropped"] == 0
    bodies = {r["eid"]: r for r in rows if r["type"] == "body"}
    assert bodies[hid]["level"] >= 1 and bodies[gid]["level"] == 1
    every = [r for r in rows if r["type"] == "xp"]
    xp = {}  # the first row of each body: the killer's fight closes a tick later and gives it a second one
    for r in every:
        xp.setdefault(r["eid"], r)
    assert {hid, goblin_id, rested_id} <= set(xp)
    assert [c["source"] for c in xp[hid]["credits"]] == ["kill"] and xp[hid]["credits"][0]["opponents"][0]["eid"] == gid
    assert [c["source"] for c in xp[goblin_id]["credits"]] == ["fight"] and xp[goblin_id]["credits"][0]["opponents"][0]["level"] == 3
    assert xp[rested_id]["rested"] and xp[rested_id]["applied"] == int(xp[rested_id]["raw"] * 1.5)
    assert all(r["unexplained"] == 0 and r["dropped_at_cap"] == 0 for r in every), every
    (level,) = [r for r in rows if r["type"] == "level" and r["eid"] == hid]
    human = states[level["tick"]].entities[hid]
    assert (level["level"], level["xp"], level["attack"], level["strength"]) == (human.identity.evolution_level, human.identity.evolution_points, human.combat.atk,
                                                                                 human.attributes.strength)
    assert level["level"] == 2 and level["species"] == "human"
    attack = next(r for r in rows if r["type"] == "attack" and r["victim"]["eid"] == gid)
    assert attack["attacker"]["level"] == 2 and attack["victim"]["level"] == 1

"""The review record's rows, marks, loss rule, size cap and switch (TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE)."""
from __future__ import annotations

import contextlib
import json
import os
import threading
import time
from dataclasses import replace
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

import pytest

import src.core.registries  # noqa: F401  (seeds the item registry from content)
from src.cli import entry
from src.content.repository import CatalogRepository
from src.core.birth_gift import BirthGift
from src.core.builder import V2EntityBuilder
from src.core.death_cause import DeathCause, DeathRecord
from src.core.enums import EntityRole, Faction
from src.core.governance import RuntimeMode
from src.core.spawn_source import SpawnKind, SpawnSource
from src.core.state import (
    AuthoritativeState,
    EntityState,
    StatusEffectState,
    WoundState,
)
from src.core.strategic import ObjectiveKind, ObjectiveState, ProjectKind, ProjectState
from src.core.updates import CombatUpdate, EntityUpdate, StateUpdate
from src.engine import behavior_consumers
from src.observability import review_record
from src.observability.config import ObservabilityConfig
from src.observability.event_recorder import EventRecorder
from src.observability.reporting.artifact_repository import RunArtifactRepository
from src.observability.review_record import ReviewRecord, ReviewSettings, load_review_settings
from src.observability.review_record_rows import body_facts, body_fields, goal_of, number, terrain_runs

SETTINGS = ReviewSettings(keyframe_every_ticks=100, size_cap_mb=200)
FIXTURE = Path(__file__).resolve().parents[2] / "fixtures" / "review_record" / "frontier_living_world_42.jsonl"
SWITCH_KEYS = ("OBS_REVIEW_RECORD", "SIM_OBS_REVIEW_RECORD", "RPG_OBS_REVIEW_RECORD")


@pytest.fixture(scope="module", autouse=True)
def _consumers() -> Iterator[None]:
    repo = CatalogRepository("data/content")
    repo.load_all()
    behavior_consumers.configure_behavior_consumers(repo)
    yield
    behavior_consumers.reset_behavior_consumers()


def _body(eid: int, species: str = "human", pos=(10.0, 10.0), parents=(None, None)) -> EntityState:
    body = (V2EntityBuilder(eid).kind(species).location(*pos)
            .identity(role=EntityRole.MONSTER, faction=Faction.MONSTER_HORDE, properties={"species_id": species, "faction_id": "town_council"})
            .combat(hp=100, max_hp=100, attack_range=1, readiness=100.0, alive=True).lifecycle(active=True).build())
    return replace(body, lifecycle=replace(body.lifecycle, parent_a_entity_id=parents[0], parent_b_entity_id=parents[1]))


def _moved(body: EntityState, pos) -> EntityState:
    return replace(body, navigation=replace(body.navigation, position=pos))


def _dead(body: EntityState, cause: DeathCause, attacker: Optional[int] = None, hazard_kind: Optional[str] = None, tick: int = 11) -> EntityState:
    record = DeathRecord(cause=cause, tick=tick, last_attacker_id=attacker, hazard_kind=hazard_kind)
    return replace(body, combat=replace(body.combat, alive=False, hp=0), lifecycle=replace(body.lifecycle, death_record=record))


def _state(tick: int, bodies: List[EntityState], mode: RuntimeMode = RuntimeMode.NORMAL) -> AuthoritativeState:
    return AuthoritativeState(tick=tick, seed=42, entities={e.id: e for e in bodies}, current_mode=mode)


class _Run:
    def __init__(self, tmp_path, settings: ReviewSettings = SETTINGS) -> None:
        self.record = ReviewRecord(str(tmp_path), "r1", settings)

    def tick(self, prior, current, update=None) -> "_Run":
        self.record.observe(prior, current, update or StateUpdate())
        return self

    def close(self) -> List[Dict[str, Any]]:
        self.record.close()
        return _read(self.record.file.path)


def _read(path: str) -> List[Dict[str, Any]]:
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()]


def _marks(rows: List[Dict[str, Any]], kind: str) -> List[Dict[str, Any]]:
    return [r for r in rows if r["type"] == "mark" and r["kind"] == kind]


def _at(rows: List[Dict[str, Any]], tick: int) -> Dict[str, Any]:
    return next(r for r in rows if r["type"] in ("tick", "key") and r["t"] == tick)


def test_the_first_rows_are_the_header_a_body_row_each_and_a_key_from_the_prior_state(tmp_path):
    a, b = _body(1), _body(2, "wolf", pos=(3.0, 4.5))
    rows = _Run(tmp_path).tick(_state(0, [a, b]), _state(1, [_moved(a, (11.0, 10.0)), b])).close()
    assert [r["type"] for r in rows] == ["header", "body", "body", "key", "tick", "footer"]
    assert [r["seq"] for r in rows] == list(range(6))
    assert rows[0]["schema"] == 1 and rows[0]["run_id"] == "r1" and rows[0]["seed"] == 42 and rows[0]["keyframe_every"] == 100
    assert rows[3]["t"] == 0 and rows[3]["mode"] == "NORMAL" and rows[3]["bodies"]["2"]["position"] == [3, 4.5]
    assert rows[4] == {"type": "tick", "t": 1, "seq": 4, "bodies": {"1": {"position": [11, 10]}}}  # only what changed; no mode while it holds
    assert rows[-1]["reason"] == "shutdown" and rows[-1]["dropped"] == 0 and rows[-1]["rows_written"] == 5


def test_a_tick_with_no_change_still_has_a_row_and_a_key_comes_every_n_ticks(tmp_path):
    a = _body(1)
    run = _Run(tmp_path, ReviewSettings(keyframe_every_ticks=3, size_cap_mb=200))
    for t in range(5):
        run.tick(_state(t, [a]), _state(t + 1, [a]))
    rows = run.close()
    assert [(r["type"], r["t"]) for r in rows if r["type"] in ("tick", "key")] == [("key", 0), ("tick", 1), ("tick", 2), ("key", 3), ("tick", 4), ("tick", 5)]
    assert _at(rows, 1)["bodies"] == {}


def test_a_mode_change_is_written_on_the_tick_it_changes(tmp_path):
    a = _body(1)
    rows = (_Run(tmp_path).tick(_state(0, [a]), _state(1, [a], RuntimeMode.SURVIVAL)).tick(_state(1, [a], RuntimeMode.SURVIVAL), _state(2, [a], RuntimeMode.SURVIVAL))
            .close())
    assert _at(rows, 1)["mode"] == "SURVIVAL" and "mode" not in _at(rows, 2)


def test_arrivals_carry_their_declared_source_and_an_add_with_none_is_unknown(tmp_path):
    mother, father = _body(1), _body(2)
    born, arrived, unsourced = _body(3, parents=(1, 2)), _body(4, "goblin"), _body(5, "wolf")
    update = StateUpdate(entity_spawn_sources={3: SpawnSource(SpawnKind.BIRTH, parent_ids=(1, 2)),
                                               4: SpawnSource(SpawnKind.AUTHORED_ARRIVAL, rule_kind="camp", rule_id="goblin_camp_1")})
    rows = _Run(tmp_path).tick(_state(10, [mother, father]), _state(11, [mother, father, born, arrived, unsourced]), update).close()
    assert {m["body"]: m["how"] for m in _marks(rows, "arrival")} == {
        3: {"kind": "BIRTH", "parents": [1, 2]}, 4: {"kind": "AUTHORED_ARRIVAL", "rule_kind": "camp", "rule_id": "goblin_camp_1"}, 5: "unknown"}
    body_rows = {r["id"]: r for r in rows if r["type"] == "body"}
    assert body_rows[3]["parents"] == [1, 2] and body_rows[4]["kind"] == "goblin" and body_rows[5]["parents"] == []
    assert set(_at(rows, 11)["bodies"]) == {"3", "4", "5"}  # an arrival's full fields are its first change


@pytest.mark.parametrize(("species", "rank", "potential"), [("human", "common", 100), ("human", "gifted", 117), ("troll", "common", 125), ("human", None, 100)])
def test_a_body_row_names_the_birth_rank_and_the_potential(species, rank, potential):
    """By hand: a common human 100, a gifted one 100 + round(100 x 2 / 12) = 117, a common troll round(100 x 15 / 12) = 125. No gift reads as common."""
    body = _body(1, species)
    body = replace(body, lifecycle=replace(body.lifecycle, birth_gift=BirthGift(rank) if rank else None))
    row = body_facts(body)
    assert (row["talent"], row["potential"]) == (rank, potential)


def test_a_body_row_names_the_birth_traits_and_adds_their_scores_to_the_potential():
    body = _body(1, "human")
    born = replace(body, lifecycle=replace(body.lifecycle, birth_gift=BirthGift("gifted", ("strong_arms",))))
    assert (body_facts(born)["traits"], body_facts(born)["potential"]) == (["strong_arms"], 123)
    assert body_facts(body)["traits"] == []


def test_a_risen_arrival_names_its_corpse_and_the_body_it_was(tmp_path):
    update = StateUpdate(entity_spawn_sources={2: SpawnSource(SpawnKind.RISEN, source_corpse_id=900, original_entity_id=7)})
    rows = _Run(tmp_path).tick(_state(10, [_body(1)]), _state(11, [_body(1), _body(2, "undead")]), update).close()
    assert _marks(rows, "arrival")[0]["how"] == {"kind": "RISEN", "source_corpse": 900, "original_body": 7}


def test_a_hazard_death_a_hunger_death_and_a_kill_each_give_one_mark_with_the_cause_or_the_killer(tmp_path):
    burnt, starved, slain, killer = _body(1), _body(2), _body(3, "goblin"), _body(4, "wolf")
    prior = _state(10, [burnt, starved, slain, killer])
    current = _state(11, [_dead(burnt, DeathCause.HAZARD, hazard_kind="lava"), _dead(starved, DeathCause.STARVATION), _dead(slain, DeathCause.COMBAT, attacker=4),
                          killer])
    later = _state(12, list(current.entities.values()))
    update = StateUpdate(entity_updates={3: EntityUpdate(entity_id=3, combat=CombatUpdate(attacker_id=4, hp_delta=-100, outcome_kind="KILL"))})
    rows = _Run(tmp_path).tick(prior, current, update).tick(current, later).close()
    deaths = {m["body"]: m for m in _marks(rows, "death")}
    assert sorted(deaths) == [1, 2, 3]
    assert (deaths[1]["cause"], deaths[1]["hazard_kind"]) == ("HAZARD", "lava")
    assert deaths[2]["cause"] == "STARVATION"
    assert (deaths[3]["cause"], deaths[3]["killer"], deaths[3]["last_attacker"]) == ("COMBAT", 4, 4)
    assert [(m["attacker"], m["victim"], m["outcome"], m["damage"]) for m in _marks(rows, "fight")] == [(4, 3, "kill", 100)]
    fell = _at(rows, 11)["bodies"]
    for eid in ("1", "2", "3"):
        assert fell[eid] == {"alive": False, "hp": 0}  # where it fell is the position the key holds; it did not move
    assert _at(rows, 12)["bodies"] == {}  # no field rows after the death tick


def test_a_body_dying_on_a_key_tick_is_in_that_key_and_not_in_the_next(tmp_path):
    a, b = _body(1), _body(2)
    run = _Run(tmp_path, ReviewSettings(keyframe_every_ticks=2, size_cap_mb=200))
    dead_b = _dead(b, DeathCause.STARVATION, tick=2)
    rows = run.tick(_state(0, [a, b]), _state(1, [a, b])).tick(_state(1, [a, b]), _state(2, [a, dead_b])).tick(_state(2, [a, dead_b]), _state(3, [a, dead_b])) \
        .tick(_state(3, [a, dead_b]), _state(4, [a, dead_b])).close()
    assert _at(rows, 2)["bodies"]["2"]["alive"] is False
    assert set(_at(rows, 4)["bodies"]) == {"1"}  # a body missing from a key is gone


def test_a_body_removed_alive_gets_one_gone_mark_and_no_later_rows(tmp_path):
    a, b, corpse = _body(1), _body(2), _dead(_body(3), DeathCause.COMBAT, tick=5)
    rows = _Run(tmp_path).tick(_state(10, [a, b, corpse]), _state(11, [a])).tick(_state(11, [a]), _state(12, [a])).close()
    assert [(m["body"], m["t"]) for m in _marks(rows, "gone")] == [(2, 11)]  # the body that was already dead is not "gone"
    assert not _marks(rows, "death")
    assert all("2" not in r["bodies"] for r in rows if r["type"] == "tick")


def test_a_full_queue_gives_a_count_a_seq_hole_and_a_full_key_next_and_refused_body_rows_come_again(tmp_path, monkeypatch):
    monkeypatch.setattr(review_record, "QUEUE_SIZE", 1)
    bodies = [_body(1), _body(2, species="wolf"), _body(3), _body(4, species="wolf"), _body(5)]
    run = _Run(tmp_path)
    file = run.record.file
    file._worker.stop()  # a stalled writer: the queue holds one row a tick, the writer catches up between ticks
    prior = _state(0, bodies)
    for tick in range(1, 8):
        current = _state(tick, [_moved(b, (10.0 + tick, 10.0)) for b in bodies])
        run.tick(prior, current)
        for row in file.queue.drain():
            file._write(row)
        prior = current
    rows = run.close()
    # the header, then one refused body row a tick until each body has its row (with its kind), then the full key no longer refused
    assert [r["type"] for r in rows] == ["header"] + ["body"] * 5 + ["key", "footer"]
    assert [(r["id"], r["kind"], r["t"]) for r in rows[1:6]] == [(1, "human", 2), (2, "wolf", 3), (3, "human", 4), (4, "wolf", 5), (5, "human", 6)]
    key = rows[6]
    assert key["t"] == 7 and set(key["bodies"]) == {"1", "2", "3", "4", "5"}
    seqs = [r["seq"] for r in rows[:-1]]
    assert seqs[1] - seqs[0] > 1  # the hole a reader finds
    footer = rows[-1]
    assert footer["dropped"] == seqs[-1] + 1 - len(seqs) and footer["keys_forced"] == 6 and footer["errors"] == 0


def test_an_error_while_observing_gives_a_count_a_hole_and_a_full_key_next(tmp_path, monkeypatch):
    a = _body(1)
    run = _Run(tmp_path).tick(_state(0, [a]), _state(1, [a]))
    real = review_record.body_fields
    monkeypatch.setattr(review_record, "body_fields", lambda entity: (_ for _ in ()).throw(RuntimeError("boom")))
    run.tick(_state(1, [a]), _state(2, [a]))
    monkeypatch.setattr(review_record, "body_fields", real)
    run.tick(_state(2, [a]), _state(3, [_moved(a, (13.0, 10.0))]))
    rows = run.close()
    per_tick = [(r["type"], r["t"]) for r in rows if r["type"] in ("tick", "key")]
    assert per_tick == [("key", 0), ("tick", 1), ("key", 3)]  # tick 2 is missing: the hole
    seqs = [r["seq"] for r in rows]
    assert seqs[-2] - seqs[-3] == 2  # and its seq is missing too
    assert rows[-1]["errors"] == 1 and rows[-1]["keys_forced"] == 1 and rows[-1]["dropped"] == 0


def _wait_for(predicate, timeout: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.01)
    return False


def test_at_the_size_cap_the_footer_says_so_is_the_last_whole_line_and_nothing_follows(tmp_path, monkeypatch):
    monkeypatch.setattr(review_record, "BYTES_PER_MB", 200)  # a cap of 200 bytes: the header passes it
    a = _body(1)
    run = _Run(tmp_path, ReviewSettings(keyframe_every_ticks=100, size_cap_mb=1))
    run.tick(_state(0, [a]), _state(1, [a]))
    assert _wait_for(lambda: run.record.file.stopped)
    run.tick(_state(1, [a]), _state(2, [_moved(a, (11.0, 10.0))]))
    run.tick(_state(2, [a]), _state(3, [_moved(a, (12.0, 10.0))]))
    text = Path(run.record.file.path).read_text(encoding="utf-8")
    run.record.close()  # the shutdown close after the cap changes nothing
    assert Path(run.record.file.path).read_text(encoding="utf-8") == text and text.endswith("\n")
    rows = _read(run.record.file.path)
    footer = rows[-1]
    assert footer["type"] == "footer" and footer["reason"] == "size_cap" and footer["t"] == 1
    assert all(r["t"] <= 1 for r in rows[:-1])
    assert footer["rows_written"] + footer["dropped"] == footer["rows_enqueued"]


@pytest.mark.parametrize("text", ["", "keyframe_every_ticks: 0\nsize_cap_mb: 2\n", "keyframe_every_ticks: 10\nsize_cap_mb: -1\n", "keyframe_every_ticks: true\nsize_cap_mb: 2\n",
                                  "keyframe_every_ticks: 10\n"])
def test_a_bad_settings_file_raises(tmp_path, text):
    path = tmp_path / "s.yaml"
    path.write_text(text)
    with pytest.raises(ValueError):
        load_review_settings(path)


def test_the_shipped_settings_load():
    assert load_review_settings() == ReviewSettings(keyframe_every_ticks=100, size_cap_mb=200)


def test_switched_off_there_is_no_record_and_no_thread_and_on_it_needs_its_settings_and_a_folder(tmp_path, monkeypatch):
    for key in SWITCH_KEYS:
        monkeypatch.delenv(key, raising=False)
    before = set(threading.enumerate())
    assert ReviewRecord.open_for("r", str(tmp_path)) is None
    assert set(threading.enumerate()) == before and list(tmp_path.iterdir()) == []
    monkeypatch.setenv("RPG_OBS_REVIEW_RECORD", "on")
    with pytest.raises(ValueError):
        ReviewRecord.open_for("r", None)
    monkeypatch.setattr(review_record, "SETTINGS_FILE", tmp_path / "missing.yaml")
    with pytest.raises(OSError):
        ReviewRecord.open_for("r", str(tmp_path))
    assert set(threading.enumerate()) == before


@pytest.mark.parametrize("key, value, on", [("OBS_REVIEW_RECORD", "1", True), ("SIM_OBS_REVIEW_RECORD", "true", True), ("RPG_OBS_REVIEW_RECORD", "ON", True),
                                            ("OBS_REVIEW_RECORD", "0", False), ("OBS_REVIEW_RECORD", "off", False), ("OBS_REVIEW_RECORD", " ", False)])
def test_the_switch_reads_the_env_with_its_prefixes(monkeypatch, key, value, on):
    for name in SWITCH_KEYS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv(key, value)
    assert ObservabilityConfig.review_record_enabled() is on


@pytest.mark.parametrize("command", ["cli", "serve"])
@pytest.mark.parametrize("before", [None, "0"])
@pytest.mark.parametrize("fails", [False, True])
def test_the_review_record_flag_is_on_while_the_command_runs_and_as_before_afterwards(monkeypatch, command, before, fails):
    for name in SWITCH_KEYS:
        monkeypatch.setenv(name, "x")  # registers the clean-up even when the name was unset
        monkeypatch.delenv(name)
    if before is not None:
        monkeypatch.setenv("OBS_REVIEW_RECORD", before)
    seen = []

    def run(args):
        seen.append(ObservabilityConfig.review_record_enabled())
        if fails:
            raise RuntimeError("the run failed")

    monkeypatch.setattr(entry, f"_run_{command}", run)
    for flags, on in (([], False), (["--review-record"], True)):
        monkeypatch.setattr("sys.argv", ["src", command, *flags])
        with pytest.raises(RuntimeError) if fails else contextlib.nullcontext():
            entry.main()
        assert seen[-1] is on
        assert os.environ.get("OBS_REVIEW_RECORD") == before


def test_the_run_folder_names_the_file():
    repo = RunArtifactRepository("data/runs")
    assert repo.resolve_path("run_x", "review_record").endswith("run_x/review_record.jsonl")


def test_the_goal_is_the_current_projects_kind_and_its_active_objective_with_the_target_body():
    objective = ObjectiveState(id="o", kind=ObjectiveKind.REACH_LOCATION, target_entity_id=9)
    other = ObjectiveState(id="x", kind=ObjectiveKind.ACQUIRE_ITEM)
    project = ProjectState(id="p", kind=ProjectKind.QUEST, objectives=[other, objective])
    body = _body(1)
    assert goal_of(body) is None
    body = replace(body, strategic=replace(body.strategic, projects={"p": project}, current_project_id="p", current_objective_id="o"))
    assert goal_of(body) == {"project_kind": "quest", "objective_kind": "reach_location", "target_body": 9}
    stale = replace(body, strategic=replace(body.strategic, current_objective_id="gone"))
    assert goal_of(stale) == {"project_kind": "quest", "objective_kind": None, "target_body": None}
    assert body_fields(body)["goal"] == goal_of(body)


def test_whole_floats_are_written_as_integers_and_terrain_runs_cover_every_tile_row_major():
    assert (number(3.0), number(3.5), number(7), number(True)) == (3, 3.5, 7, True)
    terrain = {(0, 0): "plain", (1, 0): "plain", (2, 0): "forest", (0, 1): "forest", (2, 1): "plain"}
    runs = terrain_runs(terrain)
    assert runs == {"width": 3, "height": 2, "names": ["forest", "plain"], "runs": [1, 2, 0, 2, -1, 1, 1, 1]}
    assert sum(runs["runs"][1::2]) == 6


def test_the_committed_fixture_is_a_whole_record_a_reader_can_play():
    """tests/fixtures/review_record/frontier_living_world_42.jsonl: frontier_living_world seed 42, 40 ticks of the pinned kernel, mode OFF, keys every 20
    ticks, a wolf pregnancy staged due at tick 0 (the real-kernel test's staging); for the reader tickets."""
    rows = _read(str(FIXTURE))
    assert rows[0]["type"] == "header" and rows[-1]["type"] == "footer" and rows[-1]["reason"] == "shutdown" and rows[-1]["dropped"] == 0
    assert [r["seq"] for r in rows] == list(range(len(rows)))
    assert [r["t"] for r in rows if r["type"] in ("tick", "key")] == list(range(41))
    assert [r["t"] for r in rows if r["type"] == "key"] == [0, 20, 40]
    assert {r["kind"] for r in rows if r["type"] == "mark"} >= {"arrival", "death", "fight"}
    assert rows[0]["world"]["terrain"]["names"] and rows[0]["world"]["buildings"]


def test_a_failed_flush_makes_the_next_row_a_key_and_the_footer_counts_it(tmp_path, monkeypatch):
    bodies = [_body(1), _body(2, species="wolf")]
    run = _Run(tmp_path).tick(_state(0, bodies), _state(1, bodies))
    file = run.record.file
    monkeypatch.setattr(file, "flush_failures", 1)  # what the drain worker counts when the disk refuses a flush
    run.tick(_state(1, bodies), _state(2, bodies))
    file.flush_failures = 1
    run.tick(_state(2, bodies), _state(3, bodies))
    rows = run.close()
    assert _at(rows, 2)["type"] == "key" and set(_at(rows, 2)["bodies"]) == {"1", "2"}
    assert _at(rows, 3)["type"] == "tick"  # once per new failure, not on every tick after it
    assert rows[-1]["flush_failures"] == 1 and rows[-1]["keys_forced"] == 1


def test_when_the_review_record_refuses_to_start_the_cause_record_opened_before_it_is_closed(tmp_path, monkeypatch):
    causes_dir = tmp_path / "causes"
    monkeypatch.setenv("OBS_CAUSE_RECORD_DIR", str(causes_dir))
    monkeypatch.setenv("OBS_REVIEW_RECORD", "1")
    before = set(threading.enumerate())
    with pytest.raises(ValueError, match="no folder"):
        EventRecorder.for_run("r_refused", run_dir=None)
    assert set(threading.enumerate()) == before  # no drain thread left
    (cause_file,) = causes_dir.iterdir()
    assert _read(str(cause_file))[-1]["type"] == "footer"


def test_out_of_breath_is_written_when_it_starts_and_ends_and_repeated_in_a_key(tmp_path):
    fresh = _body(1)
    spent = replace(fresh, combat=replace(fresh.combat, status_effects=(StatusEffectState(kind="out_of_breath", source="stamina_points"),)))
    run = _Run(tmp_path, ReviewSettings(keyframe_every_ticks=3, size_cap_mb=200))
    for tick, (before, after) in enumerate(((fresh, spent), (spent, spent), (spent, spent), (spent, fresh))):
        run.tick(_state(tick, [before]), _state(tick + 1, [after]))
    rows = run.close()
    assert _at(rows, 0)["bodies"]["1"]["out_of_breath"] is False
    assert _at(rows, 1)["bodies"] == {"1": {"out_of_breath": True}} and _at(rows, 2)["bodies"] == {}
    assert _at(rows, 3)["type"] == "key" and _at(rows, 3)["bodies"]["1"]["out_of_breath"] is True
    assert _at(rows, 4)["bodies"] == {"1": {"out_of_breath": False}}


def test_the_wound_kinds_are_written_sorted_and_not_again_while_only_the_healing_moves(tmp_path):
    fresh = _body(1)
    cut = WoundState(id="w1", kind="cut", severity=0.3, tick_inflicted=0)
    bruise = WoundState(id="w2", kind="bruise", severity=0.3, tick_inflicted=0)
    hurt = replace(fresh, combat=replace(fresh.combat, wounds=(cut, bruise)))
    healing = replace(fresh, combat=replace(fresh.combat, wounds=(replace(cut, healed_ticks=9), bruise)))
    rows = _Run(tmp_path).tick(_state(0, [fresh]), _state(1, [hurt])).tick(_state(1, [hurt]), _state(2, [healing])).close()
    assert _at(rows, 0)["bodies"]["1"]["wounds"] == []
    assert _at(rows, 1)["bodies"] == {"1": {"wounds": ["bruise", "cut"]}}
    assert _at(rows, 2)["bodies"] == {}


def test_the_header_names_every_faction_and_a_body_carries_its_own_written_again_only_when_it_changes(tmp_path):
    scout, stray = _body(1), _body(2)
    stray = replace(stray, identity=replace(stray.identity, properties={"species_id": "human"}))
    turned = replace(scout, identity=replace(scout.identity, properties={**scout.identity.properties, "faction_id": "goblin_warband"}))
    rows = _Run(tmp_path).tick(_state(0, [scout, stray]), _state(1, [scout, stray])).tick(_state(1, [scout, stray]), _state(2, [turned, stray])).close()
    assert rows[0]["schema"] == 1 and rows[0]["peoples"]["town_council"] == "Town Council"
    key = _at(rows, 0)["bodies"]
    assert key["1"]["faction_id"] == "town_council" and key["2"]["faction_id"] is None
    assert _at(rows, 1)["bodies"] == {} and _at(rows, 2)["bodies"] == {"1": {"faction_id": "goblin_warband"}}

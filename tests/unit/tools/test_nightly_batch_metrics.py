"""TCK-20261222-A-NIGHTLY-BATCH-RUN-ON-GITHUB: the per-cell numbers, the person rule, the shared death tally and one real short run."""
from __future__ import annotations

import json
import shutil
from collections import Counter
from types import SimpleNamespace

import pytest

from src.core.models.quests import QuestState
from src.engine.checkpoint import CanonicalStateHasher
from tools.rpg_measure import cause_record_reader as reader
from tools.test_architecture import cause_tally, nightly_batch_activity as activity, nightly_batch_land_towns as land_towns, nightly_batch_metrics as metrics
from tools.test_architecture import nightly_batch_repeat as repeat

PERSONS = {"human": True, "wolf": False}


def _body(eid, species, tick=1):
    return {"type": "body", "tick": tick, "eid": eid, "species": species, "culture": "c"}


def _death(eid, species, tick, killer=None, cause="COMBAT"):
    side = None if killer is None else {"eid": killer[0], "species": killer[1], "culture": "c"}
    return {"type": "death", "tick": tick, "eid": eid, "cause": cause, "killer": side, "species": species, "culture": "c"}


def _record(*rows, **footer):
    return reader.Record({}, list(rows), {"tick": 100, "unknown_deaths": 0, **footer})


def test_person_days_run_from_first_appearance_to_death_to_the_tick_and_removed_is_not_a_death():
    record = _record(
        _body(1, "human"), _body(2, "human", tick=30), _body(3, "human"), _body(4, "wolf"),
        _death(2, "human", 70, killer=(1, "human")), _death(3, "human", 40, cause="REMOVED"), _death(4, "wolf", 20, killer=(1, "human")),
    )
    cell = metrics.cell_from_record(record, 100, PERSONS)
    assert cell["person_ticks"] == 100 + 40 + 40
    assert cell["people_deaths"] == 1 and cell["removed"] == 1
    assert cell["species"]["human"] == {"at_start": 2, "alive_end": 1, "body_ticks": 180}
    assert cell["species"]["wolf"] == {"at_start": 1, "alive_end": 0, "body_ticks": 20}
    assert cell["person_pairs"] == [["human/c", "human/c", 1, "COMBAT", 70]]  # the wolf is no person


def test_townspeople_leave_bandits_out_and_count_later_arrivals_at_the_end():
    def body(eid, culture, tick=1, species="human"):
        return {**_body(eid, species, tick), "culture": culture}

    bodies = [body(1, "town"), body(2, "town"), body(3, "bandit_company"), body(4, "bandit_company"), body(5, "town", tick=900), body(6, "town", species="wolf")]
    deaths = [_death(1, "human", 2400), _death(3, "human", 2401), _death(4, "human", 2400), _death(2, "human", 50, cause="REMOVED")]
    assert cause_tally.townspeople(bodies, deaths, 2400) == {"start": 2, "end": 1, "day1_deaths": 1, "start_bandits_alive_day1": 1}


def test_the_death_total_equals_the_readers_and_a_difference_is_named():
    record = _record(_body(1, "human"), _death(1, "human", 5, cause="STARVATION"))
    table = metrics.cell_from_record(record, 100, PERSONS)["deaths"]
    assert sum(row[3] for row in table) == reader.deaths(record)["total"] == 1
    assert not cause_tally.table_problems(table, reader.deaths(record))
    assert any("total" in line for line in cause_tally.table_problems([], reader.deaths(record)))


def test_only_a_person_eating_or_looting_food_from_a_persons_body_is_counted():
    meal = lambda eid, dead: {"type": "meal", "tick": 2, "eid": eid, "ate": [{"way": "CORPSE_FOOD", "dead_eid": dead}]}  # noqa: E731
    record = _record(_body(1, "human"), _body(2, "human"), _body(3, "wolf"), meal(1, 2), meal(1, 3), meal(3, 2),
                     {"type": "loot", "tick": 3, "eid": 1, "dead_eid": 2, "food": ["bread"]}, {"type": "loot", "tick": 3, "eid": 1, "dead_eid": 2, "food": []})
    cell = metrics.cell_from_record(record, 100, PERSONS)
    assert (cell["person_ate_person"], cell["person_looted_person_food"]) == (1, 1)


def test_an_unknown_death_or_an_unknown_species_is_not_measured():
    with pytest.raises(metrics.NotMeasured, match="unknown"):
        metrics.cell_from_record(_record(_body(1, "human"), unknown_deaths=2), 100, PERSONS)
    with pytest.raises(metrics.NotMeasured, match="not in the content"):
        metrics.cell_from_record(_record(_body(1, "gryphon")), 100, PERSONS)


def test_the_person_rule_equals_is_person_for_every_species_in_the_content(monkeypatch):
    from src.ai.goals.kind_group import is_person
    from src.engine import serves

    persons = metrics.person_species()
    assert persons["human"] and not persons["wolf"]
    monkeypatch.setattr(serves, "species_of", lambda entity: entity.species)
    assert {name: bool(is_person(SimpleNamespace(species=name))) for name in persons} == persons


def test_a_run_with_no_record_directory_or_no_file_is_not_measured(tmp_path, monkeypatch):
    monkeypatch.delenv("OBS_CAUSE_RECORD_DIR", raising=False)
    with pytest.raises(metrics.NotMeasured, match="OBS_CAUSE_RECORD_DIR"):
        metrics._record_path(tmp_path / "run")
    monkeypatch.setenv("OBS_CAUSE_RECORD_DIR", str(tmp_path))
    with pytest.raises(metrics.NotMeasured, match="wrote no cause record"):
        metrics._record_path(tmp_path / "run")


def test_hard_law_rows_are_counted_and_observability_off_is_refused(tmp_path, monkeypatch):
    from src.observability.config import ObservabilityConfig, ObservabilityMode

    row = {"tick": 3, "law_id": "LAW-X", "entity_id": 9, "severity": "ERROR"}
    (tmp_path / metrics.VIOLATIONS_FILE).write_text("".join(json.dumps({**row, "tick": t}) + "\n" for t in (3, 4)))
    assert metrics.hard_law(tmp_path) == [["LAW-X", "ERROR", 2, 3, 9]]
    assert metrics.hard_law(tmp_path / "none") == []
    monkeypatch.setattr(ObservabilityConfig, "get_mode", classmethod(lambda cls: ObservabilityMode.OFF))
    with pytest.raises(metrics.NotMeasured, match="OFF"):
        metrics.hard_law(tmp_path)


class _LiveCount:
    """Living ticks per goal and tiles walked, read from the live state; it shares only the settings' name-to-row list with the summary."""

    def __init__(self, state):
        self.settings = activity.load_settings()
        self.row_of = {name: row for row, names in self.settings.rows.items() for name in names}
        self.at = {eid: tuple(e.navigation.position) for eid, e in state.entities.items() if e.combat.alive}
        self.ticks, self.tiles = Counter(), Counter()
        self.held_at_start = set(self._quests(state))
        self.quests_seen, self.quests_taken = set(), set()

    @staticmethod
    def _quests(state):
        return {(eid, pid): pid == e.strategic.current_project_id
                for eid, e in state.entities.items() for pid, project in e.strategic.projects.items() if isinstance(project, QuestState)}

    def _row(self, entity):
        strategic = entity.strategic
        project = strategic.projects.get(strategic.current_project_id) if strategic.current_project_id is not None else None
        if project is None:
            return self.settings.no_goal_row
        objective = next((o for o in project.objectives if o.id == strategic.current_objective_id), None)
        kind = str(getattr(project.kind, "value", project.kind))
        if kind in self.settings.generic_project_kinds and objective is not None:
            kind = str(getattr(objective.kind, "value", objective.kind))
        return self.row_of.get(kind, self.settings.other_row)

    def tick(self, state):
        for quest, is_current in self._quests(state).items():
            self.quests_seen.add(quest)
            if is_current:
                self.quests_taken.add(quest)
        for eid, entity in state.entities.items():
            now = tuple(entity.navigation.position)
            # The step taken on the tick a body dies was walked, so it counts, as in the record.
            if eid in self.at:
                self.tiles[entity.kind] += int(abs(now[0] - self.at[eid][0]) + abs(now[1] - self.at[eid][1]))
            if entity.combat.alive:
                self.ticks[(entity.kind, self._row(entity))] += 1
                self.at[eid] = now
            else:
                self.at.pop(eid, None)

    def assert_equals(self, summed):
        assert {(species, row): n for species, rows in summed["ticks"].items() for row, n in rows.items()} == dict(self.ticks)
        assert {species: sum(tiles for _, tiles, _ in bodies) for species, bodies in summed["bodies"].items()} == {
            species: self.tiles[species] for species in summed["bodies"]}
        assert len({row for _, row in self.ticks}) > 2, "the slice of ticks has too few goals to show anything"


SHORT_RUN_TICKS = 300  # long enough for a first quest to be taken, finished and paid


def test_a_real_short_run_is_read_and_a_planted_hard_law_break_shows_in_its_cell(tmp_path, monkeypatch):
    from src.observability.hard_law_monitor import HardLawMonitor, HardLawViolation
    from tools.test_architecture.rpg_gate_run import RunArtifacts, build_kernel

    planted = []

    def check(state, dirty_set=None):
        if planted:
            return []
        planted.append(True)
        return [HardLawViolation(law_id="LAW-PLANTED", entity_id=1, severity="ERROR", message="planted")]

    monkeypatch.setenv("OBS_CAUSE_RECORD_DIR", str(tmp_path))
    monkeypatch.setenv("OBS_REVIEW_RECORD", "1")
    monkeypatch.setattr(HardLawMonitor, "check", staticmethod(check))
    run_id = f"test-nightly-batch-{tmp_path.name}"
    run_dir = metrics.Path("data") / "runs" / run_id
    try:
        kernel = build_kernel("crowded_frontier", 42, run_id)
        try:
            live = _LiveCount(kernel.state)
            for _ in range(SHORT_RUN_TICKS):
                kernel.tick_once()
                live.tick(kernel.state)
        finally:
            kernel.shutdown()
        record_rows = [json.loads(line) for line in (run_dir / "review_record.jsonl").read_text(encoding="utf-8").splitlines()]
        live.assert_equals(activity.of_rows(record_rows))  # what each body did, counted a second way from the live state at every tick
        hash_before = CanonicalStateHasher.get_hash(kernel.state)
        (cell,) = metrics.compute(RunArtifacts("crowded_frontier", 42, SHORT_RUN_TICKS, "sha", kernel.state, run_dir, (42,)))
        events = [json.loads(line) for line in (run_dir / "simulation_events.jsonl").read_text(encoding="utf-8").splitlines()]
        paid = {(e["entity_id"], e["payload"]["source_id"]) for e in events if e["event_type"] == "quest_reward_dispensed"}
        bodies = repeat.initial_bodies("crowded_frontier", 42)
        repeat.walk(run_dir, bodies, SHORT_RUN_TICKS)
        # the land and towns values carried from the same replay are the final ones, and a replay that lost a place is refused
        records = list(land_towns.iter_updates(run_dir))
        start = land_towns.initial_land("crowded_frontier", 42)
        assert any(update.get("nodes_add") for _tick, update in records)
        with pytest.raises(land_towns.ReplayError, match="places"):
            land_towns.measure(start, [(tick, {**update, "nodes_add": []}) for tick, update in records],
                               land_towns.land_of(kernel.state), SHORT_RUN_TICKS, land_towns.settings())
        # the walk rebuilt from the replay must agree with the run's own final state
        rebuilt = {eid: (b.position, b.mode, b.work_kind, b.payload.get("reason")) for eid, b in bodies.items() if b.active and b.alive}
        final = {eid: (tuple(e.navigation.position), e.navigation.movement_mode, e.task.work_kind, e.task.payload.get("reason"))
                 for eid, e in kernel.state.entities.items() if e.lifecycle.active and e.combat.alive}
        assert rebuilt == final
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)  # exactly this test's run, by id
    assert cell["hard_law"] and cell["hard_law"][0][:3] == ["LAW-PLANTED", "ERROR", 1]
    assert "not_read" not in cell["land_towns"] and 0 <= cell["land_towns"]["livable_land"] <= 100
    assert cell["species"] and cell["person_ticks"] > 0 and len(cell["final_hash"]) == 64
    assert "not_read" not in cell["hard_rules"] and set(cell["hard_rules"]) == {"V1", "V2", "V6", "V8"}
    assert "not_read" not in cell["repeated_moves"] and "not_read" not in cell["state_digests"] and "terrain" in cell["state_digests"]
    assert not live.held_at_start and live.quests_taken and paid, "the run has too few quests to show anything"
    assert cell["quests"] == {"created": len(live.quests_seen), "taken": len(live.quests_taken), "finished": len(paid)}
    assert cell["final_hash"] == hash_before


def test_two_causes_for_one_pair_make_two_rows_with_their_first_ticks():
    record = _record(
        *(_body(eid, "human") for eid in (1, 2, 3, 4)),
        _death(2, "human", 60, killer=(1, "human")), _death(3, "human", 50, killer=(1, "human")),
        _death(4, "human", 40, killer=(1, "human"), cause="BLEED"),
    )
    assert metrics.cell_from_record(record, 100, PERSONS)["person_pairs"] == [
        ["human/c", "human/c", 1, "BLEED", 40], ["human/c", "human/c", 2, "COMBAT", 50]]

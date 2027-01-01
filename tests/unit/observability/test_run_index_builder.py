import os
import pytest
from src.observability.sweeper import RunSetManifest, ScenarioSweepConfig, ScenarioSweeper
from src.observability.config import ObservabilityMode
from src.observability.reporting.run_set_repository import RunSetArtifactRepository
from src.observability.reporting.sweep_index import build_sweep_index
from src.observability.world_farm_io import RunDirectoryInUseError
from tests.named_run_dirs import remove_named_run_dirs  # noqa: F401

# Run ids this module's tests name, removed by name after each test (see tests/named_run_dirs.py).
RUN_ID_PREFIXES = {
    "test_index_builder_with_missing_and_failed_runs": ('test_resilient_sweep',),
    "test_calling_the_builder_again_on_an_untouched_sweep_changes_nothing": ('test_resilient_rebuild',),
    "test_the_sweep_logs_a_failing_index_build_and_returns": ('test_resilient_failing_index',),
}
pytestmark = pytest.mark.usefixtures("remove_named_run_dirs")


def test_index_builder_with_missing_and_failed_runs(tmp_path):
    output_dir = str(tmp_path / "run_sets")
    sweep_id = "test_resilient_sweep"
    
    # We will construct a minimal sweep configuration
    config = ScenarioSweepConfig(
        sweep_id=sweep_id,
        scenario_name="idle",
        scenario_type="sandbox",
        seeds=[1, 2],
        ticks=5,
        observability_mode=ObservabilityMode.LIGHT,
        output_dir=output_dir
    )

    # Let's run a sweep. We know "idle" will complete successfully, but we want to assert
    # that if we manually delete run_report.json or manipulate directories, the index builder
    # fallback paths handle it gracefully.
    
    # 1. Run sweep to generate valid directories
    manifest = ScenarioSweeper.run_sweep(config)
    assert manifest.status == "COMPLETED"

    # Verify run index was generated
    repo = RunSetArtifactRepository(base_dir=output_dir)
    records = repo.read_run_index(sweep_id)
    assert len(records) == 2
    assert records[0].health_score >= 90.0  # Success fallback (allows light warning variance under slow virtualized CPU execution)

    # 2. Let's delete a run's manifest and report files to simulate corruption
    sweep_dir = os.path.join(output_dir, sweep_id)
    run_dir_1 = os.path.join(sweep_dir, "runs", "run_test_resilient_sweep_seed_1")
    manifest_file = os.path.join(run_dir_1, "run_manifest.json")
    report_file = os.path.join(run_dir_1, "run_report.json")
    
    if os.path.exists(manifest_file):
        os.remove(manifest_file)
    if os.path.exists(report_file):
        os.remove(report_file)

    # World farm: a sweep id that is in use belongs to that sweep, so running the same sweep again is refused and
    # nothing is regenerated or deleted. (This step used to re-run the same sweep id to recreate the files; that is
    # exactly the reuse the refusal forbids.) The index already written must still read cleanly with run 1's
    # manifest and report gone, and the refused re-run must leave the corrupted run dir as it was.
    with pytest.raises(RunDirectoryInUseError):
        ScenarioSweeper.run_sweep(config)
    assert not os.path.exists(manifest_file)
    assert not os.path.exists(report_file)

    records2 = repo.read_run_index(sweep_id)
    assert len(records2) == 2
    assert records2[0].run_id == "run_test_resilient_sweep_seed_1"

    # 3. The builder alone, on the sweep dir as it now is.
    build_sweep_index(_manifest_on_disk(sweep_dir), output_dir)

    rebuilt = repo.read_run_index(sweep_id)
    assert [r.run_id for r in rebuilt] == [r.run_id for r in records]
    assert (rebuilt[0].status, rebuilt[0].health_score, rebuilt[0].ticks_completed) == ("FAILED", 0.0, 5)
    assert rebuilt[1] == records[1]
    assert repo.read_sweep_summary(sweep_id).failed_runs == 1


def _manifest_on_disk(sweep_dir: str) -> RunSetManifest:
    with open(os.path.join(sweep_dir, "run_set_manifest.json"), encoding="utf-8") as f:
        return RunSetManifest.model_validate_json(f.read())


def _index_bytes(sweep_dir: str) -> list:
    contents = []
    for name in ("run_index.jsonl", "sweep_summary.json"):
        with open(os.path.join(sweep_dir, name), "rb") as f:
            contents.append(f.read())
    return contents


def test_calling_the_builder_again_on_an_untouched_sweep_changes_nothing(tmp_path):
    output_dir = str(tmp_path / "run_sets")
    sweep_id = "test_resilient_rebuild"
    ScenarioSweeper.run_sweep(ScenarioSweepConfig(
        sweep_id=sweep_id, scenario_name="idle", scenario_type="sandbox", seeds=[1, 2], ticks=5,
        observability_mode=ObservabilityMode.LIGHT, output_dir=output_dir))
    sweep_dir = os.path.join(output_dir, sweep_id)
    written = _index_bytes(sweep_dir)

    build_sweep_index(_manifest_on_disk(sweep_dir), output_dir)

    assert _index_bytes(sweep_dir) == written


def _hand_made_sweep(tmp_path, files: dict) -> RunSetManifest:
    """A one-run sweep dir holding `files` (name to text), and its manifest. No engine run."""
    run_dir = tmp_path / "hand_made" / "runs" / "run_1"
    run_dir.mkdir(parents=True)
    for name, text in files.items():
        (run_dir / name).write_text(text, encoding="utf-8")
    return RunSetManifest(sweep_id="hand_made", scenario_name="idle", scenario_type="sandbox",
                          started_at="2027-01-01T00:00:00+00:00", run_ids=["run_1"], seed_by_run_id={"run_1": 1},
                          ticks_requested=9)


def _built(tmp_path, files: dict):
    build_sweep_index(_hand_made_sweep(tmp_path, files), str(tmp_path))
    repo = RunSetArtifactRepository(base_dir=str(tmp_path))
    return repo.read_run_index("hand_made")[0], repo.read_sweep_summary("hand_made")


COMPLETED = '{"status": "COMPLETED", "ticks_completed": 7}'


@pytest.mark.parametrize("files,expected", [
    pytest.param({"run_manifest.json": "{", "run_report.json": '{"health_score": 70.0}'},
                 ("FAILED", 9, 70.0), id="manifest-not-json"),
    pytest.param({"run_manifest.json": COMPLETED}, ("COMPLETED", 7, 100.0), id="report-missing"),
    pytest.param({"run_manifest.json": COMPLETED, "run_report.json": "{"}, ("COMPLETED", 7, 0.0), id="report-not-json"),
    pytest.param({"run_manifest.json": COMPLETED, "run_report.json": "{}"}, ("COMPLETED", 7, 100.0), id="report-empty"),
])
def test_the_record_of_a_damaged_run(tmp_path, files, expected):
    record, _ = _built(tmp_path, files)

    assert (record.status, record.ticks_completed, record.health_score) == expected
    assert (record.critical_count, record.warning_count, record.hard_law_violation_count) == (0, 0, 0)


@pytest.mark.parametrize("anomalies,counts", [
    ('[{"rule_id": "A"}, 5, {"rule_id": "B"}]', {"A": 1}),
    ("null", {}),
    pytest.param("[" * 100000, {}, id="too-deeply-nested"),
])
def test_a_broken_anomalies_file_keeps_what_was_read_before_the_bad_element(tmp_path, anomalies, counts):
    _, summary = _built(tmp_path, {"run_manifest.json": COMPLETED, "anomalies.json": anomalies})

    assert summary.most_common_anomaly_rule_ids == counts


def test_a_run_id_named_twice_gets_two_records(tmp_path):
    manifest = _hand_made_sweep(tmp_path, {"run_manifest.json": COMPLETED}).model_copy(update={"run_ids": ["run_1", "run_1"]})

    build_sweep_index(manifest, str(tmp_path))

    repo = RunSetArtifactRepository(base_dir=str(tmp_path))
    assert [r.run_id for r in repo.read_run_index("hand_made")] == ["run_1", "run_1"]
    assert repo.read_sweep_summary("hand_made").total_runs == 2


def test_an_explicit_null_health_score_writes_no_index(tmp_path):
    manifest = _hand_made_sweep(tmp_path, {"run_report.json": '{"health_score": null}'})

    with pytest.raises(ValueError):
        build_sweep_index(manifest, str(tmp_path))

    assert not (tmp_path / "hand_made" / "run_index.jsonl").exists()


def test_the_sweep_logs_a_failing_index_build_and_returns(tmp_path, monkeypatch, caplog):
    def fail(manifest, base_dir):
        raise ValueError("health_score is null")

    monkeypatch.setattr("src.observability.reporting.sweep_index.build_sweep_index", fail)
    result = ScenarioSweeper.run_sweep(ScenarioSweepConfig(
        sweep_id="test_resilient_failing_index", scenario_name="idle", scenario_type="sandbox", seeds=[1], ticks=5,
        observability_mode=ObservabilityMode.LIGHT, output_dir=str(tmp_path)))

    assert result.status == "COMPLETED"
    assert "Failed to generate sweep index and summary" in caplog.text

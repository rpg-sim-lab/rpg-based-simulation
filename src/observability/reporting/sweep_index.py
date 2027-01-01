"""Builds a sweep's run index and summary from the files its runs left in the sweep directory."""
from __future__ import annotations

import json
import logging
import os
from typing import Any, Dict, List

from src.observability.reporting.run_set_repository import (
    RunIndexRecord,
    RunSetArtifactRepository,
    SweepSummary,
)
from src.observability.sweeper import RunSetManifest

logger = logging.getLogger(__name__)

_DONE_STATUSES = ("COMPLETED", "ANALYZED")
# A file that is broken or holds the wrong shape: a list where a dict is expected, null, an unhashable rule_id.
_BAD_FILE_ERRORS = (OSError, ValueError, AttributeError, TypeError, RecursionError)


def build_sweep_index(manifest: RunSetManifest, base_dir: str) -> None:
    """Write `run_index.jsonl` and `sweep_summary.json` of the sweep `manifest` names, under `base_dir`."""
    sweep_dir = os.path.abspath(os.path.join(base_dir, manifest.sweep_id))
    # A list, not a dict: a manifest can name a run id twice (the same seed given twice), and each gets its record.
    runs = [(run_id, os.path.join(sweep_dir, "runs", run_id)) for run_id in manifest.run_ids]
    records = [_run_record(manifest, run_id, run_dir) for run_id, run_dir in runs]

    repository = RunSetArtifactRepository(base_dir=base_dir)
    repository.write_run_index(manifest.sweep_id, records)
    repository.write_sweep_summary(manifest.sweep_id, _summary(manifest, records, _anomaly_counts([run_dir for _, run_dir in runs])))


def _run_record(manifest: RunSetManifest, run_id: str, run_dir: str) -> RunIndexRecord:
    """One run's index record. A missing report and an unreadable one give a finished run different health scores."""
    manifest_file = os.path.join(run_dir, "run_manifest.json")
    report_file = os.path.join(run_dir, "run_report.json")

    ticks_completed: Any = manifest.ticks_requested
    status: Any = "FAILED"
    health_score: Any = 0.0
    critical_count: Any = 0
    warning_count: Any = 0
    hard_law_violation_count: Any = 0

    if os.path.exists(manifest_file):
        try:
            with open(manifest_file, "r", encoding="utf-8") as f:
                m_data = json.load(f)
                ticks_completed = m_data.get("ticks_completed", manifest.ticks_requested)
                status = m_data.get("status", "FAILED")
        except _BAD_FILE_ERRORS as e:
            logger.warning("sweep index: %s not fully read: %s", manifest_file, e)

    if os.path.exists(report_file):
        try:
            with open(report_file, "r", encoding="utf-8") as f:
                r_data = json.load(f)
                health_score = r_data.get("health_score", 100.0)
                critical_count = r_data.get("critical_count", 0)
                warning_count = r_data.get("warning_count", 0)
                hard_law_violation_count = r_data.get("hard_law_violation_count", 0)
        except _BAD_FILE_ERRORS as e:
            logger.warning("sweep index: %s not fully read: %s", report_file, e)
    elif status in _DONE_STATUSES:
        health_score = 100.0

    return RunIndexRecord(
        sweep_id=manifest.sweep_id,
        run_id=run_id,
        seed=manifest.seed_by_run_id[run_id],
        scenario_name=manifest.scenario_name,
        scenario_type=manifest.scenario_type,
        status=status,
        ticks_completed=ticks_completed,
        health_score=health_score,
        critical_count=critical_count,
        warning_count=warning_count,
        hard_law_violation_count=hard_law_violation_count,
        artifact_path=run_dir,
    )


def _anomaly_counts(run_dirs: List[str]) -> Dict[str, int]:
    """Anomalies per rule id. A broken file keeps the counts read before the bad element."""
    counts: Dict[str, int] = {}
    for run_dir in run_dirs:
        anomalies_file = os.path.join(run_dir, "anomalies.json")
        if not os.path.exists(anomalies_file):
            continue
        try:
            with open(anomalies_file, "r", encoding="utf-8") as f:
                for anomaly in json.load(f):
                    rule_id = anomaly.get("rule_id")
                    if rule_id:
                        counts[rule_id] = counts.get(rule_id, 0) + 1
        except _BAD_FILE_ERRORS as e:
            logger.warning("sweep index: %s not fully read: %s", anomalies_file, e)
    return counts


def _summary(manifest: RunSetManifest, records: List[RunIndexRecord], anomaly_counts: Dict[str, int]) -> SweepSummary:
    """The sweep's totals, and its best and worst run by (finished, health score, ticks completed)."""

    def rank(record: RunIndexRecord) -> tuple:
        return (record.status in _DONE_STATUSES, record.health_score, record.ticks_completed)

    total = len(records)
    return SweepSummary(
        sweep_id=manifest.sweep_id,
        scenario_name=manifest.scenario_name,
        scenario_type=manifest.scenario_type,
        total_runs=total,
        completed_runs=sum(1 for r in records if r.status in _DONE_STATUSES),
        failed_runs=sum(1 for r in records if r.status == "FAILED"),
        average_health_score=sum(r.health_score for r in records) / total if total > 0 else 0.0,
        critical_run_count=sum(1 for r in records if r.health_score < 60.0 or r.status == "FAILED"),
        warning_run_count=sum(1 for r in records if 60.0 <= r.health_score < 90.0),
        worst_run_id=sorted(records, key=rank)[0].run_id if records else None,
        best_run_id=sorted(records, key=rank, reverse=True)[0].run_id if records else None,
        most_common_anomaly_rule_ids=anomaly_counts,
    )

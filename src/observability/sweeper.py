# Compliance IDs: OBS-031, OBS-032, OBS-033, OBS-034
from __future__ import annotations

import os
import time
import logging
import shutil
import uuid
import inspect
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field, field_validator

from src.observability.config import ObservabilityConfig, ObservabilityMode
from src.observability.world_farm_io import claim_run_dir, ensure_run_dir_free
from src.observability.reporting.artifact_repository import RunArtifactRepository, RunManifest
from src.config.profiles import RuntimeProfile
from src.config.loader import ConfigLoader
from src.perf.scenarios import SCENARIO_BUILDERS
from src.platform.rng import DeterministicRNG
from src.engine.kernel import Kernel
from src.observability.standard_run_observers import STANDARD_RUN_OBSERVERS

logger = logging.getLogger(__name__)


def build_seeded_kernel(profile: RuntimeProfile, state: Any, rng: DeterministicRNG, run_id: str) -> Kernel:
    """The kernel of one seeded run, with the observers of a normal run."""
    return Kernel(profile=profile, state=state, rng=rng, run_id=run_id, run_observers=STANDARD_RUN_OBSERVERS)


class ScenarioSweepConfig(BaseModel):
    """Configuration structure defining scenario execution parameters across seeds."""
    sweep_id: Optional[str] = None
    scenario_name: str
    scenario_type: str
    seeds: List[int]
    ticks: int
    observability_mode: ObservabilityMode
    profile_name: str = "cli_default"
    max_parallel_runs: int = Field(default=1, ge=1)
    stop_on_first_critical: bool = False
    output_dir: str = "data/run_sets"

    @field_validator("observability_mode", mode="before")
    @classmethod
    def parse_observability_mode(cls, v: Any) -> Any:
        if isinstance(v, str):
            normalized = v.strip().lower()
            mapping = {
                "none": "OFF",
                "off": "OFF",
                "light": "LIGHT",
                "production": "LIGHT",
                "full": "DEBUG",
                "debug": "DEBUG",
                "cert": "CERTIFICATION",
                "certification": "CERTIFICATION",
                "long_run": "LONG_RUN",
                "longrun": "LONG_RUN"
            }
            mapped = mapping.get(normalized)
            if mapped:
                return ObservabilityMode(mapped)
        return v

    @field_validator("seeds")
    @classmethod
    def validate_seeds(cls, v: List[int]) -> List[int]:
        if not v:
            raise ValueError("seeds list cannot be empty")
        return v

    @field_validator("ticks")
    @classmethod
    def validate_ticks(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("ticks must be positive")
        return v


class ScenarioRunSpec(BaseModel):
    """Metadata detailing the parameter mapping of a single run spec in the matrix."""
    run_id: str
    seed: int
    ticks: int
    scenario_name: str
    scenario_type: str


class RunSetManifest(BaseModel):
    """Structured report index documenting execution results across a completed scenario sweep."""
    sweep_id: str
    scenario_name: str
    scenario_type: str
    started_at: str
    ended_at: Optional[str] = None
    status: str = "CREATED"  # CREATED, RUNNING, COMPLETED, FAILED, PARTIAL
    run_ids: List[str] = Field(default_factory=list)
    seed_by_run_id: Dict[str, int] = Field(default_factory=dict)
    ticks_requested: int
    completed_count: int = 0
    failed_count: int = 0
    artifact_schema_version: str = "run_set_v1"
    failures: Dict[str, str] = Field(default_factory=dict)


class ScenarioSweeper:
    """Sequential engine sweeper executing parameterized simulation matrices."""

    @staticmethod
    def _open_sweep_dir(config: ScenarioSweepConfig, sweep_id: str, sweep_dir: str) -> None:
        """World farm: refuse a sweep id in use (its sweep dir or a per-seed run dir), never reuse or delete, then create the dir.

        Everything is checked before anything is created.
        """
        ensure_run_dir_free(sweep_dir, label=f"sweep directory for sweep '{sweep_id}'")
        for seed in config.seeds:
            ensure_run_dir_free(
                os.path.abspath(os.path.join("data/runs", f"run_{sweep_id}_seed_{seed}")), label=f"run directory for sweep '{sweep_id}'"
            )
        os.makedirs(sweep_dir)

    @classmethod
    def run_sweep(cls, config: ScenarioSweepConfig) -> RunSetManifest:
        # 1. Setup sweep directory
        sweep_id = config.sweep_id
        if not sweep_id:
            sweep_id = f"sweep_{int(time.time())}_{uuid.uuid4().hex[:6]}"
            config = config.model_copy(update={"sweep_id": sweep_id})

        sweep_dir = os.path.abspath(os.path.join(config.output_dir, sweep_id))
        cls._open_sweep_dir(config, sweep_id, sweep_dir)

        # Write active configuration
        with open(os.path.join(sweep_dir, "sweep_config.json"), "w", encoding="utf-8") as f:
            f.write(config.model_dump_json(indent=2))

        started_at = datetime.now(timezone.utc).isoformat()

        # 2. Build Run Matrix
        run_specs: List[ScenarioRunSpec] = []
        for seed in config.seeds:
            run_id = f"run_{sweep_id}_seed_{seed}"
            run_specs.append(ScenarioRunSpec(
                run_id=run_id,
                seed=seed,
                ticks=config.ticks,
                scenario_name=config.scenario_name,
                scenario_type=config.scenario_type
            ))

        manifest = RunSetManifest(
            sweep_id=sweep_id,
            scenario_name=config.scenario_name,
            scenario_type=config.scenario_type,
            started_at=started_at,
            status="RUNNING",
            run_ids=[spec.run_id for spec in run_specs],
            seed_by_run_id={spec.run_id: spec.seed for spec in run_specs},
            ticks_requested=config.ticks
        )

        manifest_path = os.path.join(sweep_dir, "run_set_manifest.json")
        cls._write_manifest(manifest, manifest_path)

        # 3. Setup programmatic override mode
        original_mode = ObservabilityConfig.get_mode()
        ObservabilityConfig.set_override_mode(config.observability_mode)

        try:
            completed_count = 0
            failed_count = 0
            failures = {}

            # Execute run specifications sequentially
            for spec in run_specs:
                logger.info(f"Executing run {spec.run_id} (Seed: {spec.seed}, Ticks: {spec.ticks})")
                
                if spec.scenario_name not in SCENARIO_BUILDERS:
                    err_msg = f"Unknown scenario name: {spec.scenario_name}"
                    logger.error(err_msg)
                    failed_count += 1
                    failures[spec.run_id] = err_msg
                    manifest = manifest.model_copy(update={
                        "failed_count": failed_count,
                        "failures": failures
                    })
                    cls._write_manifest(manifest, manifest_path)
                    if config.stop_on_first_critical:
                        break
                    continue

                run_success = False
                temp_run_dir = os.path.abspath(os.path.join("data/runs", spec.run_id))
                claim_run_dir(temp_run_dir, label=f"run directory for sweep '{sweep_id}'")
                
                try:
                    builder = SCENARIO_BUILDERS[spec.scenario_name]
                    sig = inspect.signature(builder)
                    kwargs = {"seed": spec.seed}
                    if "entity_count" in sig.parameters:
                        kwargs["entity_count"] = 10
                    elif "team_a_count" in sig.parameters:
                        kwargs["team_a_count"] = 5
                        kwargs["team_b_count"] = 5

                    initial_state = builder(**kwargs)

                    profile = ConfigLoader.load_profile(
                        profile_name=config.profile_name,
                        cli_overrides={
                            "name": config.profile_name
                        }
                    )

                    rng = DeterministicRNG(spec.seed)
                    kernel = build_seeded_kernel(profile, initial_state, rng, spec.run_id)

                    try:
                        for _ in range(spec.ticks):
                            kernel.tick_once()
                        run_success = True
                    finally:
                        kernel.shutdown()

                except Exception as e:
                    err_msg = f"Simulation error on seed {spec.seed}: {str(e)}"
                    logger.exception(err_msg)
                    failures[spec.run_id] = err_msg
                    
                    try:
                        repo = RunArtifactRepository()
                        if os.path.exists(os.path.join("data/runs", spec.run_id, "run_manifest.json")):
                            repo.update_manifest(spec.run_id, status="FAILED", failure_reason=str(e))
                    except Exception:
                        pass

                # Run post-simulation analysis pipeline to generate run_report.json, anomalies.json, etc.
                try:
                    from src.observability.anomaly.pipeline import AnalysisPipeline
                    pipeline = AnalysisPipeline()
                    pipeline.run(spec.run_id, allow_partial=True)
                except Exception as ap_err:
                    logger.error(f"Failed running AnalysisPipeline for run {spec.run_id}: {ap_err}")

                # Copy run artifacts to the localized sweep runs folder and keep under data/runs
                target_run_dir = os.path.join(sweep_dir, "runs", spec.run_id)
                os.makedirs(os.path.dirname(target_run_dir), exist_ok=True)
                
                if os.path.exists(temp_run_dir):
                    shutil.copytree(temp_run_dir, target_run_dir)  # the sweep dir is new (refused above), so never overwrites

                if run_success:
                    completed_count += 1
                else:
                    failed_count += 1

                # Progressively write back manifest to satisfy atomic durability
                manifest = manifest.model_copy(update={
                    "completed_count": completed_count,
                    "failed_count": failed_count,
                    "failures": failures
                })
                cls._write_manifest(manifest, manifest_path)

                if not run_success and config.stop_on_first_critical:
                    logger.warning("Critical run failure and stop_on_first_critical enabled. Terminating sweep.")
                    break

            # 4. Finalize run set manifest
            ended_at = datetime.now(timezone.utc).isoformat()
            
            if failed_count == 0:
                status = "COMPLETED"
            elif completed_count == 0:
                status = "FAILED"
            else:
                status = "PARTIAL"

            manifest = manifest.model_copy(update={
                "ended_at": ended_at,
                "status": status
            })
            cls._write_manifest(manifest, manifest_path)

            # 5. Build Run Index and Sweep Summary (Milestone 16)
            try:
                # Imported here: run_set_repository imports this module.
                from src.observability.reporting.sweep_index import build_sweep_index
                build_sweep_index(manifest, config.output_dir)
            except Exception as e:
                logger.error(f"Failed to generate sweep index and summary: {e}", exc_info=True)

            return manifest

        finally:
            ObservabilityConfig.set_override_mode(original_mode)

    @classmethod
    def _write_manifest(cls, manifest: RunSetManifest, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            f.write(manifest.model_dump_json(indent=2))

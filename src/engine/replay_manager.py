from __future__ import annotations

import dataclasses
import json
import time
from pathlib import Path
from typing import List, Dict, Any, Optional, TYPE_CHECKING

from src.certification.artifact_budget import get_default_registry
from src.config.optimization_profiles import SubsystemBudget, SubsystemPressureReport, DEFAULT_REPLAY_BUDGET
from src.core.diagnostic import TraceEvent
from src.engine.replay_buffer import ReplayBuffer
from src.engine.replay_sink import ReplaySink
from src.core.replay_modes import ReplayMode

from concurrent.futures import ThreadPoolExecutor
import logging
import threading
if TYPE_CHECKING:
    from src.engine.policy import GovernorPolicy

logger = logging.getLogger(__name__)


class ReplayManager:
    """
    Orchestrator for streaming replay and bounded persistence.
    M6 Law: Replay management is non-blocking and respects resource bounds.
    """

    def __init__(
        self,
        run_dir: Path,
        profile_name: str,
        buffer_capacity_kb: int = 1024,
        chunk_tick_limit: int = 100,
        replay_mode: ReplayMode = ReplayMode.DEBUG_WINDOWED,
        rotation_threshold: float = 0.9,
        max_pending_flushes: int = 2,
        signal_contract: Optional[Dict[str, str]] = None,
        audit_mode: Optional[bool] = None,
        signals_zeroed: Optional[bool] = None,
    ):
        self._run_dir = run_dir
        self._profile_name = profile_name

        # M6 Law: Mode-specific retention policy
        from src.core.retention import OverflowPolicy
        policy = OverflowPolicy.EVICT_OLDEST
        if replay_mode == ReplayMode.FORENSIC_SHORT_RUN:
            policy = OverflowPolicy.TRUNCATE_NEWEST

        self._buffer = ReplayBuffer(buffer_capacity_kb, policy)
        self._sink = ReplaySink(run_dir)

        self._chunk_tick_limit = chunk_tick_limit
        self._rotation_threshold = rotation_threshold
        self._current_chunk_id = 0
        self._chunk_start_tick = 0
        # Manifest tick labels are the tick that ran (the REFINED_UPDATE tick), one less than the tick on_tick_end receives.
        # _chunk_start_tick above keeps the post-advance label that drives rotation, so the rotation points (and chunk bytes) do not move.
        self._chunk_first_ran_tick: Optional[int] = None
        self._last_ran_tick: Optional[int] = None
        self._update_kept_this_tick = False
        self._missing_ranges: List[List[int]] = []
        self._unwritten_chunks: List[Dict[str, Any]] = []

        self._manifest: Dict[str, Any] = {
            "profile": profile_name,
            "mode": str(replay_mode),
            "start_time": time.time(),
            "chunks": [],
            "status": "IN_PROGRESS"
        }
        if signal_contract is not None:
            self._manifest["signal_contract"] = signal_contract
        if audit_mode is not None:
            self._manifest["audit_mode"] = audit_mode
        if signals_zeroed is not None:
            self._manifest["signals_zeroed"] = signals_zeroed

        # M7 Law: Replay IO MUST NOT block the kernel heart-beat.
        # Background executor for non-blocking persistence.
        self._executor = ThreadPoolExecutor(max_workers=1)
        self._manifest_lock = threading.Lock()
        # Advisory only — plain int, no lock needed; slight race is acceptable
        # for pressure signal.  Incremented inside _execute_persistence() on
        # success only; read lock-free by pressure_report().
        self._chunks_persisted: int = 0

        # Backpressure tracking (INFRA-198): _inflight_count is protected by
        # _inflight_lock because it is decremented from the executor callback
        # thread. max_pending_flushes is sourced from SubsystemBudget if passed.
        self._max_pending_flushes: int = max_pending_flushes
        self._inflight_count: int = 0
        self._inflight_lock = threading.Lock()
        self._threshold_warning_logged: bool = False
        # Rolling average chunk size for bytes_pending_estimate (exponential MA, α=0.1).
        self._avg_chunk_size_bytes: float = 0.0

    def emit(self, event: TraceEvent, policy: GovernorPolicy) -> None:
        """
        Emit an event for capture.
        M6 Law: Respect richness policy and non-blocking staging.
        """
        if not policy.replay_allowed:
            return

        # Filtering based on richness
        if policy.replay_richness == "MINIMAL":
            # Only allow Entity Actions or Auth Periodic (simplified check)
            if event.system not in ("KERNEL", "ENTITY"):
                return

        if not policy.allow_subsystem_traces:
            if event.system not in ("KERNEL", "ENTITY"):
                return

        # Explicit non-blocking record
        kept = self._buffer.record(event)
        if kept and event.event_type == "REFINED_UPDATE":
            self._update_kept_this_tick = True

    def on_tick_end(self, current_tick: int) -> None:
        """
        Check for deterministic or pressure-based chunk rotation.
        Also notes the tick that ran when its REFINED_UPDATE was not kept, so the manifest can name the missing ticks.
        """
        self._note_tick_ran(current_tick - 1)

        # 1. Time/Tick based rotation
        ticks_in_chunk = current_tick - self._chunk_start_tick
        if ticks_in_chunk >= self._chunk_tick_limit:
            self._rotate_chunk(current_tick)
            return

        # 2. Saturation based early rotation (M6 Law)
        stats = self.get_stats()
        if stats["buffer_utilization"] >= self._rotation_threshold:
            self._rotate_chunk(current_tick)

    def _note_tick_ran(self, ran_tick: int) -> None:
        """Records `ran_tick` as the latest tick that ran, and as missing when its REFINED_UPDATE was not kept."""
        if self._chunk_first_ran_tick is None:
            self._chunk_first_ran_tick = ran_tick
        self._last_ran_tick = ran_tick
        if not self._update_kept_this_tick:
            if self._missing_ranges and self._missing_ranges[-1][1] == ran_tick - 1:
                self._missing_ranges[-1][1] = ran_tick
            else:
                self._missing_ranges.append([ran_tick, ran_tick])
        self._update_kept_this_tick = False

    def _ran_tick_span(self) -> tuple[int, int]:
        """The current chunk's first and last tick that ran."""
        first = self._chunk_first_ran_tick if self._chunk_first_ran_tick is not None else 0
        last = self._last_ran_tick if self._last_ran_tick is not None else first
        return first, last

    def finalize(self, timeout_s: float = 5.0) -> LifecycleOutcome:
        """
        Finalize the run and write the manifest.
        M7 Law: Bounded non-authoritative flush budget.
        Pre-emptive timeout enforcement: Skip flush if near budget.
        """
        from src.core.lifecycle import LifecycleOutcome
        start_finalize = time.perf_counter()

        # Shutdown background executor and WAIT for pending flushes
        # M7 Law: Bounded non-authoritative flush budget.
        # Note: ThreadPoolExecutor.shutdown does not support timeout in standard Python.
        self._executor.shutdown(wait=True)

        outcome = LifecycleOutcome.SUCCESS
        try:
            # M7 Law: Establish a safety margin for the manifest write itself.
            manifest_safety_margin = 0.5  # 500ms

            # Step 1: Pre-emptive budget check for the final rotation
            elapsed = time.perf_counter() - start_finalize
            remaining = timeout_s - elapsed

            if remaining > manifest_safety_margin + 0.1:
                # We have enough budget to attempt a final rotation
                # Note: This one can be synchronous as the kernel is shutting down
                self._rotate_chunk(self._chunk_start_tick, async_write=False, final=True)
                self._manifest["status"] = "COMPLETED"
            else:
                logger.warning("Replay finalize: Skipping final rotation due to insufficient budget (Remaining: %.3fs)", remaining)
                self._record_skipped_final_rotation()
                self._manifest["status"] = "SKIPPED_TIMEOUT"
                outcome = LifecycleOutcome.SKIPPED

            # Step 2: Final post-fact check
            if time.perf_counter() - start_finalize > timeout_s:
                self._manifest["status"] = "TIMEOUT"
                outcome = LifecycleOutcome.TIMEOUT

        except Exception as e:
            logger.error("Replay finalize failed: %s", e)
            self._manifest["status"] = "FAILED"
            outcome = LifecycleOutcome.FAILED

        self._manifest["end_time"] = time.time()
        stats = self.get_stats()
        self._manifest["metrics"] = {
            "bytes_written": self._sink.metrics.bytes_written,
            "chunks_persisted": self._sink.metrics.chunks_persisted,
            "dropped_events": stats["dropped_events_count"],
            "evicted_events": stats["evicted_events_count"],
        }
        self._manifest["ticks_without_replay"] = {
            "ranges": [list(r) for r in self._missing_ranges],
            "total": sum(last - first + 1 for first, last in self._missing_ranges),
        }
        with self._manifest_lock:
            self._manifest["unwritten_chunks"] = [dict(c) for c in self._unwritten_chunks]

        # M7 Law: Atomic Manifest Update (Write then Rename)
        with self._manifest_lock:
            self._sink.write_manifest(self._manifest)
        return outcome

    def _record_skipped_final_rotation(self) -> None:
        """Lists the events left in the buffer as an unwritten chunk when the final rotation is skipped."""
        count = self._buffer.item_count
        if count == 0:
            return
        first, last = self._ran_tick_span()
        with self._manifest_lock:
            self._unwritten_chunks.append({
                "id": self._current_chunk_id, "start_tick": first, "end_tick": last, "event_count": count, "cause": "final_rotation_skipped",
            })

    def _rotate_chunk(self, end_tick: int, async_write: bool = True, final: bool = False) -> None:
        """Move staged events from buffer to a durable chunk. `end_tick` is the post-advance tick that drives rotation; the manifest gets
        the ticks that ran (the final chunk ends at the last tick that ran)."""
        events = self._buffer.extract_chunk()
        if not events:
            return
        first_ran, last_ran = self._ran_tick_span()
        if not final:
            last_ran = end_tick - 1

        if async_write:
            # Submit to background thread to satisfy M7 "Non-blocking" Law
            # M6 Law: Capture metadata snapshot to prevent race with next tick
            with self._inflight_lock:
                # Backpressure check (INFRA-198): log once per threshold crossing.
                # ReplayManager does NOT drop or switch to sync — the Governor decides.
                if self._inflight_count >= self._max_pending_flushes:
                    if not self._threshold_warning_logged:
                        logger.warning(
                            "ReplayManager: inflight=%d >= max_pending_flushes=%d — "
                            "replay backpressure detected; Governor should degrade richness.",
                            self._inflight_count,
                            self._max_pending_flushes,
                        )
                        self._threshold_warning_logged = True
                else:
                    self._threshold_warning_logged = False
                self._inflight_count += 1

            future = self._executor.submit(
                self._execute_persistence,
                self._current_chunk_id,
                first_ran,
                last_ran,
                events
            )
            future.add_done_callback(lambda _f: self._on_persist_done())
        else:
            # Synchronous path for shutdown or small-scale tests
            self._execute_persistence(
                self._current_chunk_id,
                first_ran,
                last_ran,
                events
            )

        self._current_chunk_id += 1
        self._chunk_start_tick = end_tick + 1
        self._chunk_first_ran_tick = last_ran + 1

    def _on_persist_done(self) -> None:
        """Callback invoked by the executor thread when a persistence future completes."""
        with self._inflight_lock:
            self._inflight_count = max(0, self._inflight_count - 1)

    def _execute_persistence(
        self,
        chunk_id: int,
        start_tick: int,
        end_tick: int,
        events: List[TraceEvent]
    ) -> None:
        """Authoritative persistence handler (runs in background thread)."""
        try:
            success = self._sink.persist_chunk(chunk_id, events)  # catches its own write errors and returns False
            if not success:
                with self._manifest_lock:
                    self._unwritten_chunks.append({
                        "id": chunk_id, "start_tick": start_tick, "end_tick": end_tick, "event_count": len(events), "cause": "write_failed",
                    })

            if success:
                with self._manifest_lock:
                    self._manifest["chunks"].append({
                        "id": chunk_id,
                        "start_tick": start_tick,
                        "end_tick": end_tick,
                        "event_count": len(events)
                    })
                    # Atomic manifest write
                    self._sink.write_manifest(self._manifest)
                # Advisory only — plain int, no lock needed (see __init__ comment).
                self._chunks_persisted += 1

            # Update rolling average chunk size for bytes_pending_estimate.
            try:
                def _to_dict(e):
                    if isinstance(e, dict):
                        return e
                    if dataclasses.is_dataclass(e) and not isinstance(e, type):
                        return dataclasses.asdict(e)
                    if hasattr(e, '__dict__'):
                        return e.__dict__
                    return str(e)
                chunk_bytes = len(json.dumps([_to_dict(e) for e in events], default=str).encode())
                self._avg_chunk_size_bytes = (
                    self._avg_chunk_size_bytes * 0.9 + chunk_bytes * 0.1
                    if self._avg_chunk_size_bytes > 0 else float(chunk_bytes)
                )

                # INFRA-193: Budget check reuses the byte count computed above instead of
                # re-serializing the chunk a second time (M6/M7 Law — no redundant work).
                _bcheck = get_default_registry().check("replay_chunk", chunk_bytes)
                if _bcheck.action in ("warn", "reject"):
                    logger.warning(
                        "ReplayManager: budget %s for replay_chunk — size=%.2f MB reason=%s",
                        _bcheck.action,
                        chunk_bytes / 1048576,
                        _bcheck.reason,
                    )
            except Exception:
                pass
        except Exception as e:
            # M6 Law: Non-authoritative fallback. Failure must not stall.
            logger.error("Background persistence failed: %s", e)

    @property
    def metrics(self):
        return self._sink.metrics

    def replay_metrics(self) -> dict:
        """Return current replay subsystem metrics (INFRA-198).

        Returns:
            pending_flushes: current inflight async persist tasks
            chunks_persisted: total chunks successfully written to disk
            bytes_pending_estimate: approximate bytes in flight (rolling avg × pending)
        """
        with self._inflight_lock:
            inflight = self._inflight_count
        avg = self._avg_chunk_size_bytes
        return {
            "pending_flushes": inflight,
            "chunks_persisted": self._chunks_persisted,
            "bytes_pending_estimate": int(avg * inflight),
        }

    def pressure_report(self, budget: SubsystemBudget | None = None) -> SubsystemPressureReport:
        """
        Return an advisory pressure snapshot for the replay subsystem (INFRA-198).

        Non-blocking and read-only.  Uses _inflight_count (lock-protected accurate
        count) against max_pending_flushes as the primary pressure signal.

        degradation_action is a string description consumed by the Governor;
        ReplayManager does not execute it.
        """
        with self._inflight_lock:
            inflight = self._inflight_count
        if budget is None:
            max_f = DEFAULT_REPLAY_BUDGET.max_inflight_chunks
        elif budget.max_inflight_chunks is not None:
            max_f = budget.max_inflight_chunks
        else:
            max_f = None
        if not max_f or max_f <= 0:
            return SubsystemPressureReport(
                subsystem="replay",
                current_usage=float(inflight),
                budget=None,
                pressure_state="OK",
                degradation_action=None,
            )
        pct = inflight / max_f
        if pct <= 0.8:
            state, action = "OK", None
        elif pct < 1.0:
            state, action = "WARN", "reduce_replay_richness"
        else:
            state, action = "DEGRADED", "disable_replay_capture"
        return SubsystemPressureReport(
            subsystem="replay",
            current_usage=float(inflight),
            budget=float(max_f),
            pressure_state=state,
            degradation_action=action,
        )

    def get_stats(self) -> Dict[str, Any]:
        """
        Produce a read-only snapshot of replay statistics.
        M7 Law: This is the authoritative way for observability to read pressure.
        """
        buffer_stats = self._buffer.get_stats()

        return {
            "backlog_kb": buffer_stats["backlog_kb"],
            "buffer_utilization": (
                buffer_stats["backlog_kb"] / buffer_stats["capacity_kb"]
                if buffer_stats["capacity_kb"] > 0 else 0.0
            ),
            "dropped_events_count": buffer_stats["dropped_events_count"],
            "evicted_events_count": buffer_stats["evicted_events_count"],
            "total_bytes_written": self._sink.metrics.bytes_written
        }

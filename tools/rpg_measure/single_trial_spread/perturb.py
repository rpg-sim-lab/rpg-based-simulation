"""The runtime-only perturbation (rpg-planner ruling B2): compile at the anchor seed, then set the state's seed and the kernel RNG to ``anchor + k``.

``install(anchor, end_state_path)`` patches two things in the CALLING process (the per-run child), nothing on disk:

* ``tools.calibrate_simq._load_world_state(name, seed)`` compiles at ``anchor`` whatever ``seed`` it is asked for, then returns ``dataclasses.replace(state, seed=seed)``.
  ``calibrate_simq._run_engine`` builds ``DeterministicRNG(seed)`` from the same ``seed`` (the CLI ``--seed anchor+k``), before the Kernel is built.
* ``Kernel.shutdown`` first writes ``{end_state_hash, masked_end_state_hash, fingerprint_hash, coverage, tick, entities}`` to ``end_state_path``, once: ``end_state_hash`` is ``canon.state_hash`` (seed excluded), ``fingerprint_hash``
  the engine's own hash with the seed normalised to the anchor, ``coverage`` the leaf/opaque counts of the dump. ``calibrate_simq._run_engine`` calls ``kernel.shutdown()`` unconditionally.
"""
from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any, Callable, Sequence, Tuple

import canon


def perturbed_state(compiled: Any, anchor: int, k: int) -> Any:
    """The compiled state with only its top-level ``seed`` set to ``anchor + k``."""
    return dataclasses.replace(compiled, seed=anchor + k)


def make_load_world_state(original: Callable[[str, int], Tuple[Any, Any]], anchor: int) -> Callable[[str, int], Tuple[Any, Any]]:
    def _load_world_state(name: str, seed: int) -> Tuple[Any, Any]:
        state, report = original(name, anchor)
        if state is None:
            raise RuntimeError(f"world {name!r} did not compile at anchor seed {anchor}; refusing the generic fallback scenario")
        return perturbed_state(state, anchor, seed - anchor), report

    return _load_world_state


def install(anchor: int, end_state_path: Path, mask: Sequence[str] = ()) -> None:
    import tools.calibrate_simq as calibrate  # noqa: PLC0415
    from src.engine.kernel import Kernel  # noqa: PLC0415

    calibrate._load_world_state = make_load_world_state(calibrate._load_world_state, anchor)
    original_shutdown = Kernel.shutdown
    written = []

    def shutdown(self, *args: Any, **kwargs: Any):
        if not written:
            state = getattr(self, "_state", None)
            record = {
                "end_state_hash": canon.state_hash(state), "fingerprint_hash": canon.engine_hash(state, anchor), "coverage": canon.coverage(state),
                "masked_end_state_hash": canon.state_hash(state, mask=mask),
                "tick": getattr(state, "tick", None), "entities": len(getattr(state, "entities", {}) or {}),
            }
            Path(end_state_path).write_text(json.dumps(record), encoding="utf-8")
            written.append(True)
        return original_shutdown(self, *args, **kwargs)

    Kernel.shutdown = shutdown

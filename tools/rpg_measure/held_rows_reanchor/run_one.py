"""One (key, k) run in its own process: install the runtime-only perturbation, then run ``tools.calibrate_simq.main`` with the flags ``simq_audit_rows`` uses and the seed ``anchor + k``.

Run with the frozen tree as cwd: ``python run_one.py --key KEY --k K --out DIR``. k = 0 is the plain anchor run (the perturbation is the identity). Its stdout carries calibrate's
``JSONL at: data/runs/<id>`` line. On exit it writes ``src_origins.json`` into ``--out``: every ``src`` / ``src.*`` module path outside the tree (a foreign import makes the cell VOID: the
interpreter's editable finder can map ``src`` to another checkout).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, List

sys.path.insert(0, os.getcwd())  # the tree's tools/ and src/ (the kit directory stays on sys.path for the sibling modules)

import perturb  # noqa: E402


def foreign_origins(tree: Path, modules: Any = None) -> List[str]:
    """Paths of every ``src`` / ``src.*`` module (``__file__``, ``__spec__.origin``, namespace ``__path__``) that lie outside ``tree``."""
    root = str(tree.resolve())
    bad: List[str] = []
    for name, module in list((modules if modules is not None else sys.modules).items()):
        if name != "src" and not name.startswith("src."):
            continue
        paths = [getattr(module, "__file__", None), getattr(getattr(module, "__spec__", None), "origin", None), *list(getattr(module, "__path__", None) or [])]
        bad += [f"{name}: {p}" for p in paths if p and p != "built-in" and not str(Path(p).resolve()).startswith(root)]
    return sorted(set(bad))


def main(argv: Any = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--key", required=True)
    parser.add_argument("--k", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    from tools.evaluate_simq import _parse_run_key, _resolve_world_name  # noqa: PLC0415
    from tools.calibrate_simq import _load_profile_campaign_episodes  # noqa: PLC0415

    profile, anchor, ticks = _parse_run_key(args.key)
    world = _resolve_world_name(profile)
    if _load_profile_campaign_episodes(profile) > 0:
        raise ValueError(f"profile {profile!r} is campaign-mode; the kit perturbs only the single-run path")
    args.out.mkdir(parents=True, exist_ok=True)
    perturb.install(anchor, args.out / "end_state.json")
    import tools.calibrate_simq as calibrate  # noqa: PLC0415

    sys.argv = ["calibrate_simq", "--name", world, "--profile", profile, "--seed", str(anchor + args.k), "--ticks", str(ticks), "--output", str(args.out), "--audit-mode"]
    try:
        calibrate.main()
    finally:
        (args.out / "src_origins.json").write_text(json.dumps(foreign_origins(Path(os.getcwd()))), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

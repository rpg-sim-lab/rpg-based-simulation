"""One (key, k) run in its own process: install the perturbation, then run ``tools.calibrate_simq.main`` with the same flags ``simq_audit_rows`` uses (+ the seed ``anchor+k``).

Run from the scratch tree as cwd: ``python <kit>/run_one.py --key KEY --k K --out DIR --mask FILE``. Its stdout carries calibrate's ``JSONL at: data/runs/<id>`` line.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.getcwd())  # the tree's tools/ and src/ (the kit directory stays first on sys.path for the sibling modules)

import keys  # noqa: E402
import perturb  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--key", required=True)
    parser.add_argument("--k", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--mask", type=Path, required=True, help="JSON list of the state paths the negative control recorded for this key")
    args = parser.parse_args(argv)
    profile, anchor, ticks, world = keys.resolve(args.key)
    keys.assert_not_campaign(profile)
    args.out.mkdir(parents=True, exist_ok=True)
    perturb.install(anchor, args.out / "end_state.json", json.loads(args.mask.read_text(encoding="utf-8")))
    import tools.calibrate_simq as calibrate  # noqa: PLC0415

    sys.argv = ["calibrate_simq", "--name", world, "--profile", profile, "--seed", str(anchor + args.k), "--ticks", str(ticks), "--output", str(args.out), "--audit-mode"]
    calibrate.main()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

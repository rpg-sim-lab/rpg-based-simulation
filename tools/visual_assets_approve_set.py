"""One command for the owner: adopt a draft set and make the release that carries it (`docs/assets/store_contract.md`, "The simple picture process").

`python -m tools.visual_assets_approve_set <set_id> --seen "<where the owner approved the look>"`

It only runs the store's own commands in order and stops at the first failure: `draft verify`, `adopt-set` (which still shows its notice and wants the set id typed in a terminal), `build` of the
set's sources, `release`, `verify`. It adds no way around a gate. Run again after an interruption, it skips a set that is already adopted and goes on with the build and the release.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys

from visual_assets.store import config, records

OWN_WORK = "Own pixels drawn in this repo with its Aseprite tools; no outside art copied or traced (docs/assets/icon_style_guide.md)"
CATALOG_ID = "pilot"


def adopted_entries(set_id: str) -> list[dict]:
    """The entries of every set adoption of `set_id`; empty when the set is not adopted."""
    found = []
    for path in sorted((config.CATALOG_ROOT / "provenance" / "set-adoptions").glob("sa-*.json")):
        record = json.loads(path.read_text())
        if record["set_id"] == set_id:
            found += record["entries"]
    return found


def released_slots() -> set[tuple[str, str | None]]:
    candidates = sorted((config.CATALOG_ROOT / "manifests" / "candidates" / CATALOG_ID).glob("rc-*.json"))
    return {(e["visual_key"], e.get("detail")) for e in json.loads(candidates[-1].read_text())["entries"]} if candidates else set()


def store(*args: str) -> None:
    """Run one store command on this terminal; `CalledProcessError` when it refuses."""
    subprocess.run([sys.executable, "-m", "visual_assets.store", *args], check=True)


def approve(set_id: str, seen: str, approver: str, licence_evidence: str) -> None:
    store("draft", "verify", set_id)
    if not adopted_entries(set_id):
        store("adopt-set", set_id, "--approver", approver, "--approver-role", "owner", "--licence", "CLEARED", "--licence-evidence", licence_evidence, "--review-evidence", seen)
    entries = adopted_entries(set_id)
    for source in sorted({records.load_adoption(e["adoption_id"]).source_asset_id for e in entries}):
        store("build", source)
    if {(e["visual_key"], e.get("detail")) for e in entries} <= released_slots():
        print(f"{set_id} is already in the newest release; nothing to release")
    else:
        store("release", "--catalog-id", CATALOG_ID)
    store("verify")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tools.visual_assets_approve_set", description=__doc__.splitlines()[0])
    parser.add_argument("set_id")
    parser.add_argument("--seen", required=True, help="where the owner approved the look, for example an owner log entry")
    parser.add_argument("--approver", default="nhan")
    parser.add_argument("--licence-evidence", default=OWN_WORK)
    args = parser.parse_args(argv)
    try:
        approve(args.set_id, args.seen, args.approver, args.licence_evidence)
    except subprocess.CalledProcessError as error:
        print(f"stopped: {' '.join(error.cmd[3:5])} did not succeed; nothing after it ran", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

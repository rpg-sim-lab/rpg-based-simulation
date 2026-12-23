"""Read the cell jsons of the 8d count kit (stdlib only): blind spies and spy errors first, then the spy's summary lines.

``python town_council_kit_read.py <cells dir> <spies dir> [--twins]``. ``--twins`` compares each arm's spy cell with its ``plain_<arm>.json`` twin. Exit 1 on a
blind spy, a spy error or a twin mismatch.
"""
import importlib.util
import json
import sys
from pathlib import Path


def main(argv):
    cells_dir, spies_dir = Path(argv[0]), Path(argv[1])
    spec = importlib.util.spec_from_file_location("_kit_summary", spies_dir / "town_council_counts_summary.py")
    summary = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(summary)
    records, bad = {}, []
    for path in sorted(cells_dir.glob("cells_*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        spy = doc["spies"]["town_council_counts"]
        records[path.stem] = spy["records"]
        print(f"{path.stem}: final_hash {doc['final_hash']} spy calls {sum(spy['calls'].values())} errors {spy['errors']} blind {len(doc['blind'])}")
        if spy["errors"] or doc["blind"]:
            bad.append(f"{path.stem}: {spy['error_texts']} {doc['blind']}")
        if "--twins" in argv:
            arm = path.stem.split("_")[1]
            plain = json.loads((cells_dir / f"plain_{arm}.json").read_text(encoding="utf-8"))
            same = plain["final_hash"] == doc["final_hash"] and plain["spies"]["state_hash"]["records"] == doc["spies"]["state_hash"]["records"]
            print(f"twin {arm}: spy on {doc['final_hash']} spy off {plain['final_hash']} {'EQUAL' if same else 'DIFFERENT'}")
            if not same:
                bad.append(f"twin {arm} differs")
    print("\n".join(summary.summarise(records)))
    print("BAD: " + "; ".join(bad) if bad else "clean: no blind spy, no spy error")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

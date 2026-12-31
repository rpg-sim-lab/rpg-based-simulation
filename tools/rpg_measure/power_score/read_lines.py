"""Fit the printed lines of the parts and print the page, then the data as one ``DATA`` line. Arguments: the files of printed lines."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from tools.rpg_measure.power_score.fit import fit  # noqa: E402
from tools.rpg_measure.power_score.page import page, read_lines  # noqa: E402


def main(paths: list[str]) -> None:
    """Print the page and the data for the lines in ``paths``."""
    lines = [line for path in paths for line in Path(path).read_text(encoding="utf-8").splitlines()]
    result = fit(*read_lines(lines))
    print(page(result))
    print(f"DATA {json.dumps(result)}")


if __name__ == "__main__":
    main(sys.argv[1:])

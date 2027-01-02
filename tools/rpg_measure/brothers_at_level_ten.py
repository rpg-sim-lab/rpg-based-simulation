"""Prints the finish line of born with a trait (TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR): the five pairs, the fifty, and the two fights. Reads only; writes no file."""
from __future__ import annotations

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tests.helpers import brother_growth, brother_pairs  # noqa: E402  (the scene's own code, so the numbers and the test cannot differ)


def main() -> None:
    """Runs everything, then prints it with the table last but for the fights."""
    logging.disable(logging.CRITICAL)  # the kernel's budget warnings would bury the table
    fifty = brother_growth.count_apart(brother_pairs.SHARE_SEEDS)
    fights = brother_growth.fights()
    print("\n".join(brother_growth.table(tuple(brother_growth.finish_pairs()))))
    print("five pairs apart (as grown, placing alone):", brother_growth.count_apart(brother_pairs.FINISH_SEEDS))
    print("fifty pairs apart (as grown, placing alone):", fifty)
    print("\n".join(fights), flush=True)


if __name__ == "__main__":
    main()

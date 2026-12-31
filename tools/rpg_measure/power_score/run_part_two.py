"""The second half of the pairs, as FIGHT and SHEET lines. No arguments."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from tools.rpg_measure.power_score.arena import print_part  # noqa: E402

if __name__ == "__main__":
    print_part(2)

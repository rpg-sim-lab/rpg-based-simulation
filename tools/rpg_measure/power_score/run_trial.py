"""Twenty trial fights and the time all of them would take. No arguments."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from tools.rpg_measure.power_score.arena import print_trial  # noqa: E402

if __name__ == "__main__":
    print_trial()

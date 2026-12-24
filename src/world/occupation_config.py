# src/world/occupation_config.py
"""Each job's headcount target per area is declared on its role (``data/content/social/roles.yaml``, ``job.density``)."""

# Floor so every active region has at least one open slot per job, even a small region -- mirrors
# spawn.py's `target_count = max(2, target_count)` monster-density floor pattern (spawn.py:76),
# using 1 instead of 2 since civilian roles are intentionally sparser than monster density.
MIN_OCCUPATION_SLOTS = 1

"""Floor pass for hero_guild_routing: tools.rpg_measure.paired with WORLDS narrowed to the one world (paired has no world flag).

Run from a tree that holds tools/rpg_measure/paired.py:
  PYTHONHASHSEED=0 PYTHONPATH=. python hero_guild_routing_paired.py --base <sha> --new <sha> --jobs 1 --self-check seed42 --repo . --out <dir> --verdict-json <file>
"""
import sys

from tools.rpg_measure import paired

paired.WORLDS = ("hero_guild_routing",)
sys.exit(paired.main())

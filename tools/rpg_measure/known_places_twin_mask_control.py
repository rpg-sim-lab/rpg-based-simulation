"""Control 4 of the known-places twin kit (v4): mask 2 and the expected-difference rule on a SYNTHETIC newborn, with no simulation. NOT RUN by its author. Standard library only.

Usage: python3 -I known_places_twin_mask_control.py <the plain FIX arm's out.json>   (its canonical data sit beside it as <out>.canonical.json.gz)
Why: the 300-tick stage 1 has no births, so mask 2 and the expected set are unexercised there. The first real exercise is stage 2 on frontier_living_world, 5000 ticks (the slice 0 note's 7 late spiders).
Steps, on a deep copy of the arm's real canonical data (the real entity shape):
  1. clone a t0 entity's canonical dict under a new id that is NOT in the t0 set, give it navigation.home_position [1.0, 2.0] and a known_places value;
  2. mask 1 removes the synthetic's known_places and leaves its home_position; mask 2 nulls its home_position (and nulls none on a t0 id);
  3. the expected-set rule accepts `/entities/<synthetic>/navigation/home_position`; it REJECTS the same key on a t0 id, and rejects a spatial `home_base` path.
Exit 0 when every assertion holds, 1 with the failing one named.
"""
import copy
import gzip
import importlib.util
import json
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location("masks", Path(__file__).with_name("known_places_twin_masks.py"))
masks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(masks)
doc = json.load(open(sys.argv[1]))
data = json.load(gzip.open(sys.argv[1] + ".canonical.json.gz", "rt"))
t0 = set(int(i) for i in doc["t0_entity_ids"])
raw = {}
try:
    donor_id = str(sorted(t0)[0])
    synth_id = str(max(t0) + 1000)
    synth = copy.deepcopy(data["entities"][donor_id])
    synth["navigation"]["home_position"] = [1.0, 2.0]
    spatial = synth["cognition"]["memory"]["spatial"]
    spatial[masks.MASK_KEY] = [{"place_id": "building:1"}]
    raw = copy.deepcopy(data)
    raw["entities"][synth_id] = synth
    t0_home_before = {i: e["navigation"].get("home_position") for i, e in raw["entities"].items() if int(i) in t0}
    shapes = []
    m1 = masks.mask(raw, [], shapes)
    assert masks.MASK_KEY not in m1["entities"][synth_id]["cognition"]["memory"]["spatial"], "mask 1 did not remove the synthetic's known_places"
    assert m1["entities"][synth_id]["navigation"]["home_position"] == [1.0, 2.0], "mask 1 touched home_position"
    m2 = copy.deepcopy(m1)
    n = masks.mask2(m2, t0)
    assert m2["entities"][synth_id]["navigation"]["home_position"] is None and n >= 1, "mask 2 did not null the synthetic's home_position"
    assert {i: e["navigation"].get("home_position") for i, e in m2["entities"].items() if int(i) in t0} == t0_home_before, "mask 2 changed a t0 entity"
    assert masks.in_expected_set(f"/entities/{synth_id}/navigation/home_position", t0), "the expected set rejected the newborn's home_position"
    assert not masks.in_expected_set(f"/entities/{donor_id}/navigation/home_position", t0), "the expected set ACCEPTED a t0 entity's home_position"
    assert not masks.in_expected_set(f"/entities/{synth_id}/cognition/memory/spatial/home_base", t0), "the expected set accepted a home_base path"
except AssertionError as exc:
    print(f"control 4 FAIL: {exc}")
    sys.exit(1)
print(f"control 4 PASS: synthetic newborn {synth_id} (cloned from t0 entity {donor_id}): mask 1 removed known_places only, mask 2 nulled {n} home_position value(s), the expected set accepts the newborn's path and rejects a t0 id's and home_base")

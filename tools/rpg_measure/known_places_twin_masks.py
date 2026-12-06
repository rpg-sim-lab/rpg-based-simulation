"""The twin kit's masks and the pre-registered expected-difference rule, in one standard-library module (v4), shared by the arm, the summary and control 4. NOT RUN by its author.

MASK 1: every dict key named `known_places` removed (the reported mask). MASK 2: mask 1's data with `home_position` set to None under every entity whose id is NOT in the t0 set.
EXPECTED SET (pre-registered by rpg-planner): the path `/entities/<id>/navigation/home_position` of an id NOT in the t0 set. Nothing else.
"""
import re

MASK_KEY = "known_places"
EXPECTED_PATH = re.compile(r"^/entities/(\d+)/navigation/home_position$")


def mask(data, path, shapes):
    """A copy of ``data`` without any dict key named MASK_KEY; records the path shape of every removal."""
    if isinstance(data, dict):
        out = {}
        for k, v in data.items():
            if k == MASK_KEY:
                shapes.append(re.sub(r"\d+", "*", "/".join(path + [k])))
                continue
            out[k] = mask(v, path + [str(k)], shapes)
        return out
    if isinstance(data, list):
        return [mask(v, path + ["[]"], shapes) for v in data]
    return data


def mask2(data, t0_ids):
    """In place: `home_position` -> None under every entity whose id is not in ``t0_ids``. Returns the number of values nulled."""
    n = 0
    for eid, ent in data.get("entities", {}).items():
        if int(eid) in t0_ids:
            continue
        stack = [ent]
        while stack:
            d = stack.pop()
            if isinstance(d, dict):
                if "home_position" in d:
                    d["home_position"] = None
                    n += 1
                stack.extend(d.values())
            elif isinstance(d, list):
                stack.extend(d)
    return n


def in_expected_set(path, t0_ids):
    """True when ``path`` is a newborn's (id not in the t0 set) navigation home_position."""
    m = EXPECTED_PATH.match(path)
    return bool(m) and int(m.group(1)) not in set(int(i) for i in t0_ids)

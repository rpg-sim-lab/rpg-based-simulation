"""Base vs head-without-the-hit-wake vs head, per world and species, pooled over the seeds present, twice: the sheet-comparison days (3 and 4) and the whole run. Then the standing hunger rows per
species and day. Also, report only, the length of each sleep a body at hunger 95+ had. v2: starvation deaths per 100 living body-days, the bodies and sleep ticks behind every window share, the human
deaths on day 0, the villages where humans are wiped out, and the sheet days pooled over the three worlds. v3: the killer and place of each day-0 human death, and per species the share of living body-ticks near the town on day 0 hours 00-08. Usage: python -I -B day_night_table_v1.py <run dir> <seed> [<seed> ...]
Cells: <run dir>/cells_<arm>/<arm>_<world>_s<seed>_spy.json (hunger kit) and .dn.json. An arm with no cells is left out. Exit 18 if any present cell is invalid."""
import cmath
import json
import math
import os
import statistics
import sys
from collections import Counter

WORLDS = ("crowded_frontier", "frontier_living_world", "urban_political")  # v5: crowded_frontier at 12,000 ticks (days 0-4), the other two at 19,200 (days 0-7)
LONG_WORLDS = WORLDS[1:]
ARMS = ("base", "head")
LONG = {3, 4, 5, 6, 7}  # v4: 19,200 ticks are days 0-7
WINDOWS = (("SHEET DAYS 3-4", {3, 4}), ("DAYS 3-7", LONG), ("DAYS 5-7", {5, 6, 7}), ("DAYS 0-2", {0, 1, 2}), ("WHOLE RUN", None))
# rpg-designer: an even spread puts 42% of sleep in the 10-hour window; pass is at least 60% per kind over days 3-4; 50-65% means run longer (19,200 ticks) before calling it
PASS_SHARE, UNSURE = 60.0, (50.0, 65.0)
run_dir, seeds = sys.argv[1], [int(s) for s in sys.argv[2:]]
bad = []


def spread_hours(starts):
    if len(starts) < 2:
        return None
    r = abs(sum(cmath.exp(2j * math.pi * t / 2400) for t in starts)) / len(starts)
    return round(math.sqrt(max(0.0, -2 * math.log(max(r, 1e-9)))) * 24 / (2 * math.pi), 1)


def load(world, arm):
    cells = []
    for seed in seeds:
        stem = f"{run_dir}/cells_{arm}/{arm}_{world}_s{seed}_spy.json"
        if not os.path.exists(stem + ".dn.json"):
            continue
        d, x = json.load(open(stem)), json.load(open(stem + ".dn.json"))
        bars = d["bars"]
        if not (d["match"] is True and not d["exceptions"] and bars["accounting_closes"] and bars["crosscheck_agrees"] and bars["observed_ticks"] == d["ticks"] and x["errors"] == 0):
            bad.append(f"{arm}/{world}/s{seed}")
        cells.append((d, {**x, "seed": seed}))
    return cells


def sleep_block(cells, days):
    total, hours, spreads, split = {}, {}, {}, {}
    for _d, x in cells:
        bodies = {}  # one body over the window's days: fed, or starving if ever at hunger 95+ on any of them
        for key, (sp, sleep, in_window, starving) in x["body_days"].items():
            eid, day = key.split("/")
            if days is None or int(day) in days:
                b = bodies.setdefault(eid, [sp, 0, 0, False])
                b[1] += sleep
                b[2] += in_window
                b[3] = b[3] or starving
        for sp, sleep, in_window, starving in bodies.values():
            g = split.setdefault(sp, Counter())
            tag = "starving" if starving else "fed"
            g[f"{tag}_bodies"] += 1
            g[f"{tag}_sleep"] += sleep
            g[f"{tag}_in"] += in_window
        for key, row in x["per_day"].items():
            sp, day = key.split("/")
            if days is not None and int(day) not in days:
                continue
            t = total.setdefault(sp, Counter())
            for k, v in row.items():
                t[k] = max(t[k], v) if k == "longest_sleep" else t[k] + v
        for key, row in x["collapse_hours"].items():
            sp, day = key.split("/")
            if days is None or int(day) in days:
                hours.setdefault(sp, Counter()).update(row)
        per_day = {}
        for key, (_length, tod, sp) in x["main_sleeps"].items():
            day = int(key.split("/")[1])
            if days is None or day in days:
                per_day.setdefault((sp, day), []).append(tod)
        for (sp, _day), starts in per_day.items():
            if (s := spread_hours(starts)) is not None:
                spreads.setdefault(sp, []).append(s)
    for sp, t in sorted(total.items()):
        if not t["body_ticks"]:
            continue
        sleep = t["sleep_ticks"]
        died = sum(v for k, v in t.items() if k.startswith("died_asleep_"))
        sorted_spread = sorted(spreads.get(sp, []))
        g = split.get(sp, Counter())
        share = 100 * t["sleep_ticks_in_window"] / sleep if sleep else 0.0
        fed_share = 100 * g["fed_in"] / g["fed_sleep"] if g["fed_sleep"] else None
        starving_share = 100 * g["starving_in"] / g["starving_sleep"] if g["starving_sleep"] else None
        fed_text = "none" if fed_share is None else f"{fed_share:.1f}% over {g['fed_sleep']} sleep ticks"
        starving_text = "none" if starving_share is None else f"{starving_share:.1f}% over {g['starving_sleep']} sleep ticks"
        verdict = "" if days not in ({3, 4}, LONG) or not sleep else f" [{'PASS' if share >= PASS_SHARE else 'below 60%'}]"
        print(f"      {sp}: asleep {100 * sleep / t['body_ticks']:.0f}% of the time, {share:.1f}% of it in the window over {sleep} sleep ticks of {g['fed_bodies'] + g['starving_bodies']} bodies (fed bodies {fed_text}, {g['fed_bodies']} of them; starving {starving_text}, {g['starving_bodies']}){verdict}; longest {t['longest_sleep']}; "
              f"bedtime spread h (median day) {sorted_spread[len(sorted_spread) // 2] if sorted_spread else None}; collapses {t['collapses']} (after a hit wake {t['collapses_after_hit']}) by hour {dict(sorted(hours.get(sp, {}).items(), key=lambda kv: int(kv[0])))}; "
              f"died asleep {died} ({1000 * died / sleep if sleep else 0:.3f}/1000 sleep ticks) {dict((k[12:], v) for k, v in sorted(t.items()) if k.startswith('died_asleep_'))}; work 22-04h {t['work_ticks_22_04']}; "
              f"time by project " + ", ".join(f"{k[8:]} {100 * v / t['body_ticks']:.0f}%" for k, v in sorted(t.items(), key=lambda kv: -kv[1]) if k.startswith("project_"))
              + (f"; hunts {t['hunts']}, without a meal {t['hunts_without_a_meal']}" if sp == "wolf" else ""))


def deaths_line(cells):
    deaths, starved = Counter(), Counter()
    for d, _x in cells:
        for g in d["report"]["groups"]:
            deaths.update(g["deaths_by_cause"])
            starved[g["species"]] += g["starvation_deaths"]
    return f"deaths by cause {dict(sorted(deaths.items()))}; starvation deaths {dict((k, v) for k, v in sorted(starved.items()) if v)}"


def starvation_rate_lines(by_arm):
    rows = {}
    for arm, cells in by_arm.items():
        for d, x in cells:
            for g in d["report"]["groups"]:
                rows.setdefault(g["species"], {}).setdefault(arm, [0, 0])[0] += g["starvation_deaths"]
            for key, row in x["per_day"].items():
                rows.setdefault(key.split("/")[0], {}).setdefault(arm, [0, 0])[1] += row.get("body_ticks", 0)
    print("   starvation deaths / living body-days = rate per 100 body-days:")
    for species in sorted(rows):
        parts = []
        for arm in by_arm:
            r = rows[species].get(arm)
            if r is None or not r[1]:
                parts.append(f"{arm} absent" if r is None or not r[0] else f"{arm} {r[0]} / 0 body-days")
            else:
                parts.append(f"{arm} {r[0]} / {r[1] / 2400:.1f} = {100 * r[0] / (r[1] / 2400):.2f}")
        print(f"      {species}: " + " -> ".join(parts))


def day0_lines(by_arm):
    print("   human deaths on day 0 (report only; asleep and project are from the last living tick):")
    for arm, cells in by_arm.items():
        for _d, x in cells:
            rows = [r for r in x["human_deaths"] if r["day"] == 0]
            living = x["humans_living_by_day"]
            end0, end = living.get("0"), living[max(living, key=int)] if living else None
            print(f"      {arm} s{x['seed']}: {len(rows)} dead; humans living at the end of day 0 {end0}, at the end of the run {end}; "
                  f"killer {dict(Counter(r['killer'] for r in rows))}; cause {dict(Counter(r['cause'] for r in rows))}; asleep {sum(r['asleep'] for r in rows)}; project {dict(Counter(r['project'] for r in rows))}")
            for r in sorted(rows, key=lambda r: r["tick"]):
                print(f"         tick {r['tick']} hour {r['hour']:02d} {r['cause']} by {r['killer']} {'asleep' if r['asleep'] else 'awake'} project {r['project']}; victim {r['faction']} at {r['pos']}, {r['to_town']} from town_center"
                      + ("" if "killer_pos" not in r else f"; killer {r['killer_faction']} #{r['killer_eid']} project {r['killer_project']} at {r['killer_pos']}, {r['killer_to_town']} from town_center, {r['killer_to_spawn_centroid']} from its spawn region {r['killer_spawn_region']} centroid"
                         + ("" if r["killer_target"] is None else f", target {r['killer_target']} ({r['killer_target_to_town']} from town_center)")))


def near_town_lines(by_arm):
    print("   share of living body-ticks near the town, day 0 hours 00-08 (within 10 tiles of town_center | inside a town region):")
    for arm, cells in by_arm.items():
        for _d, x in cells:
            rows = x["near_town_day0_early"]
            parts = [f"{sp} " + (f"{100 * r['within_10'] / r['body_ticks']:.1f}% | {100 * r['in_town_region'] / r['body_ticks']:.1f}% of {r['body_ticks']}" if (r := rows.get(sp)) and r.get("body_ticks") else "none") for sp in ("orc", "goblin", "human")]
            print(f"      {arm} s{x['seed']} town_center {x['town_center']}: " + "; ".join(parts))


def wiped_out_lines(villages):
    print("===== villages (world x seed) where humans are wiped out")
    for arm in ARMS:
        rows = [(w, x) for w, a, x in villages if a == arm and x["humans_living_by_day"] and max(x["humans_living_by_day"].values()) + len(x["human_deaths"]) > 0]
        for label, pick in (("by the end of day 0", lambda x: x["humans_living_by_day"].get("0")), ("by the end of the run", lambda x: x["humans_living_by_day"][max(x["humans_living_by_day"], key=int)])):
            out = [f"{w}/s{x['seed']}" for w, x in rows if pick(x) == 0]
            print(f"   {arm} {label}: {len(out)} of {len(rows)} {out}")


def starving_sleeps_lines(cells):
    lengths, open_at_end = {}, Counter()
    for _d, x in cells:
        for sp, row in x["starving_sleeps"].items():
            lengths.setdefault(sp, []).extend(row)
        open_at_end.update(x["starving_sleeps_open_at_end"])
    print("   sleeps with the body at hunger 95+ (whole run, report only): " + ("none" if not lengths and not open_at_end else ""))
    for sp in sorted(set(lengths) | set(open_at_end)):
        row = lengths.get(sp, [])
        text = f"count {len(row)}, median {statistics.median(row):.0f} ticks, under 20 ticks {100 * sum(n < 20 for n in row) / len(row):.0f}%" if row else "count 0"
        print(f"      {sp}: {text}; still open at the end {open_at_end[sp]}")


def hunger_rows(by_arm):
    rows = {}
    for arm, cells in by_arm.items():
        for d, _x in cells:
            for r in d["report"]["days"]:
                t = rows.setdefault((r["day"], r["species"]), {}).setdefault(arm, Counter())
                for k in ("start_living", "starvation_deaths", "other_deaths", "crossings", "weakened_body_days"):
                    t[k] += r[k]
    print("   hunger rows per day and species (living at start | starvation / other deaths | crossings of the line | weakened body-days), by arm:")
    for key in sorted(rows):
        cells = []
        for arm in by_arm:
            r = rows[key].get(arm)
            cells.append(f"{arm} " + ("absent" if r is None else f"{r['start_living']} {r['starvation_deaths']}/{r['other_deaths']} x{r['crossings']} w{r['weakened_body_days']:.2f}"))
        print(f"      day {key[0]} {key[1]}: " + " -> ".join(cells))


pooled, villages, pooled_long = {}, [], {}
for world in WORLDS:
    by_arm = {arm: cells for arm in ARMS if (cells := load(world, arm))}
    print(f"===== {world} seeds {seeds}; cells " + ", ".join(f"{a} {len(c)}" for a, c in by_arm.items()))
    kinds = sorted({k for cells in by_arm.values() for _d, x in cells for k in x["kinds_seen"]})
    print(f"   kind labels seen: {kinds}")
    for arm, cells in by_arm.items():
        print(f"-- {arm}: {deaths_line(cells)}")
        starving_sleeps_lines(cells)
        for title, days in WINDOWS:
            print(f"   {title}")
            sleep_block(cells, days)
    hunger_rows(by_arm)
    starvation_rate_lines(by_arm)
    day0_lines(by_arm)
    near_town_lines(by_arm)
    for arm, cells in by_arm.items():
        pooled.setdefault(arm, []).extend(cells)
        if world in LONG_WORLDS:
            pooled_long.setdefault(arm, []).extend(cells)
        villages.extend((world, arm, x) for _d, x in cells)
for title, days, pool in (("ALL THREE WORLDS, SHEET DAYS 3-4", {3, 4}, pooled), ("THE TWO LONG WORLDS, DAYS 3-7", LONG, pooled_long), ("THE TWO LONG WORLDS, DAYS 5-7", {5, 6, 7}, pooled_long)):
    print(f"===== POOLED, {title}")
    for arm, cells in pool.items():
        print(f"-- {arm}")
        sleep_block(cells, days)
wiped_out_lines(villages)
print("INVALID cells: " + (", ".join(bad) or "none"))
sys.exit(18 if bad else 0)

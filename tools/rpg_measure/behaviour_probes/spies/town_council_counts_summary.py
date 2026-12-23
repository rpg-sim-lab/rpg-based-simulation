"""Summary lines of the ``town_council_counts`` spy (stdlib only). It prints numbers for the stop rule and decides nothing."""
from collections import Counter

COIN_PLACES = "bodies (alive or dead), buildings, corpses, ground items (purses), home storage, treasuries"
BANDS = ((5, "<=5"), (10, "6-10"), (10**9, ">10"))


def _band(distance):
    if distance is None:
        return "no target"
    return next(label for limit, label in BANDS if distance <= limit)


def _cell_lines(label, rec):
    coin, t0 = rec["coin"], rec["t0"]
    pairs = {}
    for fight in rec["fights"]:
        row = pairs.setdefault(fight["pair"], {"fights": 0, "first": Counter(), "strike_distance": Counter(), "target_distance": Counter()})
        row["fights"] += 1
        row["first"][fight["first"]] += 1
        row["strike_distance"][_band(fight["distance"])] += 1
        row["target_distance"][_band(fight["target_distance"])] += 1
    lines = [
        f"{label}: ticks {rec['ticks_seen']}; bodies at t0 {dict(sorted(t0['classes'].items()))}; region owners at t0 {t0['region_owners']}",
        f"{label}: coin t0 total {t0['total_coin']} by place {t0['coin']}; treasuries {t0['treasuries']}; coin item stacks {t0['coin_item_stacks']}",
        f"{label}: coin end total {coin['end_total']}; mints {coin['mints']}; residual ticks {coin['residual_ticks']} sum {coin['residual_sum']}; "
        f"between-apply gaps {coin['gap_ticks']} sum {coin['gap_sum']}; first residuals {coin['examples']}",
        f"{label}: faction_hero_guild_gold after t0 {rec['old_key']}",
    ]
    for pair, row in sorted(pairs.items()):
        lines.append(f"{label}: fights {pair} {row['fights']}; first striker {dict(sorted(row['first'].items()))}; "
                     f"distance at first strike {dict(row['strike_distance'])}; distance when targeted {dict(row['target_distance'])}")
    lines += [
        f"{label}: strikes [all, hits, kills] {dict(sorted(rec['strikes'].items()))}; rejected {rec['rejected_strikes']}",
        f"{label}: deaths victim|kind|cause|killer {dict(sorted(rec['deaths'].items()))}",
        f"{label}: orc intents {dict(sorted(rec['orc_intents'].items()))}; serves() orc x owned building {dict(sorted(rec['orc_serves'].items()))}",
        f"{label}: region owner changes {rec['region_changes']}; SOVEREIGNTY_SHIFT {rec['sovereignty']}",
        f"{label}: people hunger [samples, pressing>=57, starving>=95] {dict(sorted(rec['hunger'].items()))}; adds {dict(sorted(rec['adds'].items()))}",
    ]
    return lines


def _lizard_numbers(records):
    first = Counter()
    deaths = Counter()
    for rec in records:
        for fight in rec["fights"]:
            a, b = fight["pair"].split("|")
            if "lizardfolk" in (a, b) and {a, b} & {"town", "trio"}:
                first[fight["first"]] += 1
        for key, n in rec["deaths"].items():
            victim, _kind, _cause, killer = key.split("|")
            if victim in ("town", "trio"):
                deaths["all causes"] += n
                if killer == "lizardfolk":
                    deaths["by lizardfolk"] += n
    return first, deaths


def summarise(cells):
    lines = [f"coin places summed: {COIN_PLACES}"]
    for label in sorted(cells):
        lines += _cell_lines(label, cells[label])
    worlds = sorted({label.split("_", 2)[2].rsplit("_s", 1)[0] for label in cells if label.startswith("cells_")})
    for world in worlds:
        for side in ("base", "head"):
            records = [r for label, r in cells.items() if label.startswith(f"cells_{side}_{world}_s")]
            if not records:
                continue
            first, deaths = _lizard_numbers(records)
            started = first["town"] + first["trio"]
            residual = sum(r["coin"]["residual_sum"] for r in records)
            lines.append(f"STOP-RULE NUMBERS {world} {side} ({len(records)} cells): town/trio-lizardfolk fights {sum(first.values())}, started by town or trio "
                         f"{started}, by lizardfolk {first['lizardfolk']}, mutual {first['mutual']}; town and trio deaths {deaths['all causes']}, of them by "
                         f"lizardfolk {deaths['by lizardfolk']}; coin residual sum {residual}")
    return lines

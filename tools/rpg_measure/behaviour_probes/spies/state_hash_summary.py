"""Summary lines of the ``state_hash`` spy (stdlib only)."""


def summarise(cells):
    lines = []
    for label in sorted(cells):
        rec = cells[label]
        hashes = rec.get("hashes", [])
        last = hashes[-1] if hashes else None
        lines.append(f"state_hash {label}: {len(hashes)} hashes every {rec.get('every')} ticks, last " + (f"tick {last[0]} {str(last[1])[:16]}" if last else "none"))
    return lines

"""Summary lines of the ``guild_join_counts`` spy (stdlib only)."""


def summarise(cells):
    lines = []
    for label in sorted(cells):
        rec = cells[label]
        bodies = rec.get("bodies", [])
        ends = [e for b in bodies for e in b["destination_given_up"]]
        lines.append(
            f"guild_join_counts {label}: eligible {len(bodies)}, joined {sum(1 for b in bodies if b['joins'])}, "
            f"join give-ups {sum(len(b['giveups']) for b in bodies)}, DESTINATION_GIVEN_UP ends {len(ends)} "
            f"(guild_join {sum(1 for _, kind in ends if kind == 'guild_join')}), "
            f"visits {sum(b['visits_before'] for b in bodies)} before / {sum(b['visits_after'] for b in bodies)} after, "
            f"refused joins {sum(len(b['capacity_refused_joins']) for b in bodies)}, calls {rec.get('target_calls')}"
        )
        for b in bodies:
            lines.append(
                f"  {label} body {b['eid']} {b['guild']}: joins {b['joins']}, give-ups {len(b['giveups'])}, ends {b['destination_given_up']}, "
                f"visits {b['visits_before']}/{b['visits_after']}, per 1000 {b['per_1000_before']}/{b['per_1000_after']}, "
                f"last alive {b['last_alive_tick']}, refused {len(b['capacity_refused_joins'])}, hall distance if never joined {b['final_hall_distance_if_never_joined']}"
            )
    return lines

"""Which price row a model id takes, for the daily report and the token report. The one price table is
`prices_usd_per_mtok` in `daily_report_rules.json`."""
from __future__ import annotations


def price_of(model: str, rows: list[dict]) -> dict | None:
    """The first row with a `match` string inside the model id, so a dated id takes its model's row."""
    for price in rows:
        match = price["match"]
        if any(part in model for part in ([match] if isinstance(match, str) else match)):
            return price
    return None

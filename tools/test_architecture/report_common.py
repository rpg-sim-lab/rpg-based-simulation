"""What the nightly batch counts and the daily report sections share. No ``src`` import."""
from __future__ import annotations


def day_of(tick: int, ticks_per_day: int) -> int:
    """The simulated day of ``tick``, from 1; tick 0 counts with day 1."""
    return (max(tick, 1) - 1) // ticks_per_day + 1


def left_out_line(left_out: int, runs: int) -> str:
    """The line of a section that says how many of the batch's runs it could not use."""
    return f"Left out, because these numbers could not be read: {left_out} of {runs} runs."

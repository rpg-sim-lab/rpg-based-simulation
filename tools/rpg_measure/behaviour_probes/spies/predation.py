"""Kills of one cell by (attacker species, victim species, relation), taken where every kill is committed: the apply path.

A kill is a body that gets its death record with cause COMBAT or DEFEAT. ``relation`` and ``feeding`` are the engine's own answers for the killer and the victim in the
kill-time (prior) state; ``feeding`` is what ``is_feeding_kill`` says. This counts real kills, not ``relation()`` evaluations, so it does not reproduce a table that
counted evaluations (lane B's q94 section D). A patch spy because the cause record has no relation on a kill. ``people`` lists the species with the trait
``keeps_coin_and_trades``, for the summary's person-on-person line only; rows are never split by it.
"""
import inspect
from collections import Counter
from typing import Dict

NAME = "predation"
KIND = "patch"
PATCH_TARGETS = ("src.engine.apply.ApplyPath.apply_generation",)
MIN_CALLS = 1
EXEMPT_WORLDS: Dict[str, str] = {}
KILL_CAUSES = ("COMBAT", "DEFEAT")
PEOPLE_TRAIT = "keeps_coin_and_trades"


class Kills:
    """``classify(prior, killer, victim) -> (relation name, feeding)``; ``species_of(entity) -> str``."""

    def __init__(self, classify, species_of):
        self.classify, self.species_of = classify, species_of
        self.rows = Counter()  # (attacker species, victim species, relation, feeding) -> kills
        self.first = {}
        self.no_attacker = 0
        self.seen = set()
        self.observed, self.last_tick = 0, None  # ticks seen: a spy that ran for only part of a cell must show

    def observe(self, prior, current):
        self.observed += int(current.tick != self.last_tick)
        self.last_tick = current.tick
        for eid, victim in current.entities.items():
            record = victim.lifecycle.death_record
            if record is None:
                self.seen.discard(eid)  # a revived body can be killed again
                continue
            before = prior.entities.get(eid)
            if eid in self.seen or before is None or before.lifecycle.death_record is not None:
                continue
            self.seen.add(eid)
            if str(getattr(record.cause, "value", record.cause)) not in KILL_CAUSES:
                continue
            killer = prior.entities.get(record.last_attacker_id) if record.last_attacker_id is not None else None
            if killer is None:
                self.no_attacker += 1
                continue
            name, feeding = self.classify(prior, killer, before)
            key = (self.species_of(killer), self.species_of(before), name, bool(feeding))
            self.rows[key] += 1
            self.first.setdefault(key, current.tick)

    def report(self):
        return [{"attacker": k[0], "victim": k[1], "relation": k[2], "feeding": k[3], "kills": n, "first_tick": self.first[k]} for k, n in sorted(self.rows.items())]


def relation_form(relation):
    """Which call form the tree under test takes, read from the signature (never from a caught TypeError, which would hide one raised inside ``relation``).

    ``state``: the prior state as ``state=`` (main since #1203). ``night_tick``: ``night=`` and ``tick=`` (the older trees a comparison runs on).
    """
    params = inspect.signature(relation).parameters
    if "state" in params:
        return "state"
    if "night" in params and "tick" in params:
        return "night_tick"
    raise ValueError(f"unsupported relation() signature {sorted(params)}: the spy knows 'state' and 'night_tick'")


def make_classify(relation, is_feeding_kill, is_night):
    """``classify(state, killer, victim)`` for this tree's ``relation`` form."""
    form = relation_form(relation)

    def classify(state, killer, victim):
        extra = {"state": state} if form == "state" else {"night": is_night(state.world_time), "tick": state.tick}
        verdict = relation(killer, victim, **extra)
        return str(getattr(verdict, "name", verdict)), is_feeding_kill(state, killer.id, victim)

    return classify


def engine_kills():
    from src.core.calendar import is_night
    from src.core.species import species_of
    from src.engine.hostility import is_feeding_kill, relation

    return Kills(make_classify(relation, is_feeding_kill, is_night), species_of)


class _Hooks:
    def __init__(self):
        self.kills = None
        self.ticks = 0

    def on_call(self, ctx, target, args, kwargs, result):
        if self.kills is None:
            self.kills = engine_kills()
        self.kills.observe(args[0] if args else kwargs["prior_state"], result)

    def on_tick(self, ctx, tick):
        self.ticks = tick

    def on_end(self, ctx):
        return None

    def records(self):
        if self.kills is None:
            return {}
        from src.engine.behavior_consumers import get_catalog

        catalog = get_catalog()
        species = sorted({s for key in self.kills.rows for s in key[:2]})
        people = [s for s in species if (d := catalog.get_species(s)) is not None and PEOPLE_TRAIT in d.natural_traits]
        return {"kills": self.kills.report(), "people": people, "no_attacker": self.kills.no_attacker, "ticks": self.ticks, "observed": self.kills.observed}


def make_hooks():
    return _Hooks()

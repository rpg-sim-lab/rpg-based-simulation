---
status: active
layer: testing
authority: P1
audience: developer
---

# Daily batch runbook (long runs on main)

The rules are the owner's decision #1093 8024911069: full-world runs happen on main, once or twice a day; a finding becomes a ticket and merging
continues; deaths and extinctions are listed and reviewed once per milestone. This page is how to work the tool:
`.github/workflows/nightly-batch.yml`, config `tools/test_architecture/nightly_batch/config.yaml`.

## What a run does

12 worlds x 2 seeds (42, 43) x 7,200 ticks, one job per world, and one job that runs `hash_pair`'s cell again under another `PYTHONHASHSEED`.
The report lists, per world and seed, people's deaths, all deaths, person-days,
species with no body left and the run time, then the known losses with their tickets and new person-on-person pairs. None of these is flagged.

| Finding | Report | What follows |
|---|---|---|
| A cell's run failed (`run_error`, `metric_error` or `harness_error`, which includes a timeout) | red, alarm | ticket, P0; merging stops only if main cannot run |
| A person ate from a person's body | red, alarm | ticket, P0 |
| A hard-law ERROR | red, alarm | ticket, P0 |
| The pair cell's final state differs between the two hash seeds (the report names the fields) | red, alarm | ticket, P0 |
| A hard rule broken: V1 food source, V2 meat books, V6 minted coin, V8 undeclared spawns (the RPG gate's own checks) | red, alarm | ticket |
| The same break named in `known_rule_breaks` | listed with its ticket | remove the entry when it reads "no longer breaks" |
| A check with no data | red, "not read" | read the reason; it is never a pass |
| Repeated moves (a body over 100 ticks on one move without getting closer) and ms per tick | listed | repeated moves go to rpg-planner after the first week; a clear slowdown becomes a ticket |
| A cell with no document, or one of another commit | red, "not run" | dispatch again; never read as zero deaths |
| A reference that should be there and could not be read | red | fix the lookup or give `reference_run_ids` |
| Deaths, extinctions, person-days, changed final hashes, new person pairs | listed | read; reviewed once per milestone |

The comparison is with the last good batch of main that has the same worlds and seeds. A first batch of a new set reads "nothing to compare
with yet", can be green, and becomes the first last good batch. The scheduled run is skipped when `src/`, `data/` and `config/` are unchanged
since the last completed batch.

## Known losses

`known_losses` in the config names losses already on record, with their tickets or the reason there is none. They are listed in the report and
change nothing else. File no new balance ticket for them.

## The added checks

- `known_rule_breaks: {world: {V6: TCK-...}}` names an open ticket given by rpg-planner. It starts empty.
- A dispatch with `seeds` that leave out the pair's seed has no first run to compare with, so the report says "not compared" for the hash check, stays green and the extra job does not run. A batch with a side missing is red.
- Tick time is wall time minus the metric module's own time, divided by ticks. It includes compile and imports, and runner speed varies.
- Repeated moves do not look at kiting or guarding. Pursuit, intercept and bracketing are measured to the target body, other moves to their target position.

## New game logic

So that a merged change with no effect does not look like one that works, the report counts per world, summed over its seeds, beside the reference
batch. None of these raises an alarm.

| Count | Read from | What a 0 means |
|---|---|---|
| level-ups | the recorder's `level_up` count, taken before any event is dropped | no body gained a level |
| inheritances, accepted and rejected | the run ledger's transfer tally, kind INHERIT | no estate moved: no body with an heir died holding coin or goods |
| acts after death: blows, meals, loot, moves | blows and moves from the replay, meals and loot from the cause record | expected; no body did anything in a tick after the one it died in |

Acts in the tick of death itself are never counted: no record holds the order inside a tick. `not measured` means the data was missing or not
whole (the reason is listed under the table) and is never a 0.

## Merged changes and watch lines

The report lists every merge since the reference batch that touches `src/`, `data/` or `config/`. A PR body may hold lines such as these (one per
line, in the Review notes; lines in HTML comments or code fences do not count):

```
Watch: hungry bodies eat at carcasses. Wrong if: a body eats with no food in reach [count=record:meal; wrong=InvariantViolation]
Watch: nobody is refused at the inn for good. Wrong if: a body is refused all day [wrong=record:refusal]
```

A plain name is an event type; `record:<kind>` is a cause-record row kind. Both names and the whole bracket part are optional. Per world the report
says one of:

| Result | Meaning |
|---|---|
| seen and wrong | the `wrong` name occurred |
| seen and fine | the `count` name occurred and the named `wrong` did not |
| seen, read by hand | the `count` name occurred and no `wrong` is named |
| never happened | the `count` name did not occur (the name is printed: check the spelling) |
| wrong not seen | only `wrong` is named and it did not occur |
| not read | a cell of the world has no counts, so nothing can be said |

A line with no bracket part (read by hand), a malformed line and an unknown name are listed once. A name is known when a cell counted it or it is a
string literal in `src/`; there is no event registry, so a mistyped name that equals another literal reads "never happened". A line that the batch
does not settle is carried for 7 batches, then listed once as "never seen" and dropped. None of this turns the report red.

## Review records

Every shard cell runs with the review record on ([`review_record.md`](../observability/review_record.md)): where every body is on every tick, so
a finding can be looked up without a new run. The hash pair cell runs with the same setting. The batch's governor is pinned, so the record does
not change a state hash. Each world's records are an artifact of its own, `nightly-batch-review-records-<world>`, packed as
`<world>__s<seed>.review_record.jsonl.gz` and kept 14 days. The report lists per world how many are whole; a `missing`, `size_cap`, `gap`, `cut`
or `copy_failed` record is named there and is no alarm. A crashed or timed-out cell's record is kept as far as it got.

Download one and unpack it:

```
gh run download <run id> -n nightly-batch-review-records-<world> -D records
gunzip records/<world>__s<seed>.review_record.jsonl.gz
```

The review page that plays this file is not built yet (TCK-20261224-A-REVIEW-PAGE-PLAYS-BACK-A-COMPLETED-RUN-FOR-THE-WORLD-OR-ONE-BODY). Once it
is, open the unpacked file in it. Until then read the JSON lines by the reader rule in `review_record.md`.

A shard must stay under 45 min (its job limit is 90). If one does not, the record is kept for the first seed only.

## Worlds

`wilderness_survival` (animals only, no people) is the spare. A world whose cell does not fit the 3,000 s limit is replaced by it, after asking
rpg-planner. `hero_guild_routing` (16 people, 31 bodies) has not been measured in the batch yet.

## Dispatches

| Purpose | `ref` | `seeds` | `batch` | `reference_run_ids` |
|---|---|---|---|---|
| Early batch | empty | empty | yes | empty |
| Try a branch | the branch | empty | no | empty |
| Compare with a chosen run | a commit | empty | no | that run's id |

Only a commit that contains this tool can be run. A run with `batch` is accepted only from main with the config's seeds and no
`reference_run_ids`. Runs dispatched from main share one concurrency group, and GitHub keeps only one waiting run there: a third cancels the
second. Do not re-run an older batch once a newer one exists: the re-run uploads its summary again and becomes the newest batch. Run artifacts
are kept 30 days.

To compare two runs of one commit cell by cell, download both `summary.json` files and run
`python -m tools.test_architecture.nightly_batch_runs repeat first.json second.json` (the run time is not compared). A cell that differs is two
results from one seed: file a P0 ticket with both hashes and keep both artifacts.

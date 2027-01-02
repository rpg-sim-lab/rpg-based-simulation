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

## Land and towns

Each cell's `land_towns` block holds three numbers from 0 to 100 against the start of the run, listed and never an alarm. The settings are
`land_towns` in the config.

- `resources`: how full the places are over the last day, as a share of the start. Food places and material places are read apart and the lower
  one counts. Places that appear during the run count.
- `livable_land`: the share of the land, by region area, whose danger grew by no more than the smallest change.
- `working_buildings`: of the buildings that worked at the start, the share not closed at every reading of the last day and not wrecked.

A number that nothing in the world can carry is left out and `counts` says why; a run that cannot be read is `not_read`. The values are carried
forward from the replay and must equal the run's final state. That catches a stream that is missing or wrong at the end, not every missed change.

## Quests

The checks table shows three counts per world and seed, read from the replay and never an alarm. A quest is one record with a quest status on one
body, counted once per body and quest; a route project to go and accept a quest is not one.

- `quests created`: the record was written to a body during the run. A quest held before tick 1 is not new, so it counts only if the run writes its
  record again.
- `quests taken`: of those, the ones that were at least once the body's current project.
- `quests finished`: reached completed, reward pending or rewarded, each quest once.
  It can be higher than taken: a body makes progress on every quest it holds, so a quest can finish without ever being its current project.

A quest stays counted when its body drops it or dies. Offers that no body holds are not counted. `not read` means the replay was missing or not
whole (the reason is listed) and is never a 0.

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
Watch: nobody is refused at the inn for good. Wrong if: a body is refused all day [count=record:refusal]
```

A plain name is an event type; `record:<kind>` is a cause-record row kind. Both names and the whole bracket part are optional. Per world the report
says one of:

| Result | Meaning |
|---|---|
| seen and wrong | the `wrong` name occurred, and the last good batch did not have it |
| cannot be judged by this event | the `wrong` name occurred, and the last good batch had it too, or there is none, or its counts cannot be read: read by hand, never red |
| seen and fine | the `count` name occurred and the named `wrong` did not |
| seen, read by hand | the `count` name occurred and no `wrong` is named |
| never happened | the `count` name did not occur (the name is printed: check the spelling) |
| wrong not seen | only `wrong` is named and it did not occur |
| not read | a cell of the world has no counts, so nothing can be said |

The event after `wrong=` must be one that should never happen; otherwise leave the bracket out. A line with no bracket part (read by hand), a malformed line and an unknown name are listed once. A name is known when a cell counted it or it is a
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

## The daily report

A scheduled run of main and an early batch get one plain comment on an issue of a private repository (see "Where the report is posted"; the older
reports are on issue #1355). It never changes the batch's result, and it is apart from the technical report above, which keeps its own rules. A pull
request number names its repository (`owner/name#12`). It starts with an "In short" line written by a
fixed rule from the numbers, then five numbered sections and "Exploring and making" after the third. A number that cannot be computed shows "–", never 0.

| Section | What it shows |
|---|---|
| 1. What changed | one table of the items (at most five), the owner's answer or the reply words, what moved too little to be an item (⚪), "still so" lines, hidden and watched items; each item in full is folded under it |
| 2. World stability score | the total, last → now, the Life and Land and towns parts, one row per world with its Danger column, and how the score works |
| 3. World at a glance (folded) | who survives, deaths by day, who killed whom, meals and who never ate, how two runs of one world differ, what creatures do, rest, levels, money and inns, how far creatures of one kind grow apart, how strong they are, who stands still for long |
| Exploring and making | the share of the land visited and of the named places reached over the run, per kind and per world |
| 4. History | one row per batch: total, Life, Land and towns, starved, hazard and combat deaths |
| 5. Can you trust this run? | hard checks, runs completed, the duration, both runs and the merges between them, what could not be read, days without a report |

### The stability score

100 means the world lost nothing it cannot get back. Weights, colour limits, the kind groups and the thresholds of the "In short" line are in
`tools/test_architecture/nightly_batch/daily_report_score.yaml`.

- **Life**, per world with its runs added together, each part 0 to 100 and never over 100: creatures left, newcomers (bodies that appear after tick
  1) per 100 deaths, kinds left and townspeople left, each against the start. A world with no townspeople leaves that part out; a world with no
  death has 100 for replacement.
- **Land and towns** reads the `land_towns` block of each cell: `resources`, `livable_land`, `working_buildings` (0 to 100), or `not_read`. Without it
  the half shows "–" and the score is Life only.
- A world's score is the average of its halves. The total is the average of the worlds both days have, each read over the runs both have. The part
  rows count all those runs together, so their average can differ a little from the total.
- One or two worlds without a land record are left out of both days' total and named. With more than two (`land_worlds_left_out`) the day's total is
  Life only. When only one of the two days has the half in its total, the report says that the score jumped for that reason and shows the Life half.
- A world where a run has no whole cause record is left out of both days' total and named.
- "Last" reads the earlier batch's cause records from that run's `nightly-batch-records-*` artifacts (kept 14 days). If they are gone, "last"
  shows "–" for every number that comes from them; numbers from its summary stay.
- History rows are carried in each report's folded key numbers, so they outlive the artifacts. The rows of 12-24 and 12-25 are in
  `nightly_batch/daily_report_history.json`.

### The danger column

The world table shows, beside the score, how much the creatures of a world fight: a world in which nothing threatens anyone scores high on
stability. It changes no score, order or history row. The cell reads `4.1 → 1.0, **runs out**`: the rate on the first day, the rate on the last
day, and one word. A rate is blows per living creature per day: the blows of that day in all the world's runs, divided by the creature-days lived
on it. A blow is one `fight` mark of the review record, so hits are counted and misses are not, a body hit by several attackers in one tick counts
once, and deaths from hazards are not danger from enemies. Only full days count.

The first word that applies, with the limits in `danger` of `nightly_batch/daily_report_activity.yaml`:

| Word | Rule |
|---|---|
| no fights | no blow on any day (shown without rates) |
| low | the rate over the whole run is below `low_below` (2) |
| too much | the rate over the whole run is `too_much_from` (7) or more |
| runs out | the last day's rate is below `runs_out_below_share` (a third) of the first day's, or nobody lived on the last day |
| steady | everything else |

A day without a living creature shows "–" for its rate. The whole cell shows "–" and no word when the world cannot be read: a run failed, or its
record is missing, not whole or stops early; a day is not a multiple of `span_ticks`; there are fewer than two full days; the runs differ in
length of day or number of days; or nobody lived at all. "–" is never the same as "no fights". With two runs per world a word can change from one
day to the next by chance.

### What creatures do

Summed per run from its review record while the record is packed, and carried in `summary.json` as the cell's `activity` block; the report job does
not download the records. Goal names, the rows they fall in and the kind columns are in `nightly_batch/daily_report_activity.yaml`.

- **Living time** is every tick from tick 1 in which a body is alive; the death tick is not counted. A row's share is its part of the living ticks of
  that column. "No long-term goal" is a row of its own and is not the same as idle: such a body can still eat, flee or fight.
- "Stuck, looking for a way" is a body that cannot get what its goal needs: a material, a partner or a free path.
- The project's kind names what a body is doing; its objective's kind does only when the project name is missing or generic. A party follower's
  project can carry its leader's objective kind, so a follower reads as doing what the leader does.
- **Tiles walked** is each body's steps (along the two axes) per living day; the column shows the median body. **Different goals** counts the rows
  (not "No long-term goal") a body had, over bodies that lived a full day: the median and the lowest. A column with fewer than three such bodies
  shows "–".
- A run whose record is missing, not whole, or stops before the run's end is not measured and is left out; the line above the table says how many
  runs it covers. With an earlier batch that has the numbers, both days cover the runs measured on both.

### Rest, levels, fights, money and inns

Five rows, each last → now over the runs both days have.

- **Collapsed from tiredness** and **level-ups**, per 100 living days: the run's `body_collapsed` and `level_up` event counts, divided by the living
  days of the `activity` block. Every kind of creature counts.
- **Fights started**, per 100 living days: the `combat_engagement_started` event count, divided the same way. The game writes it when a body at full
  health is hit, so an attack on a body that is already hurt is not counted, nor is a miss, and a body that healed fully counts again. Good for
  comparing days, not for the true number of fights. The three "before" runs of the creature milestone read 37, 34 and 35.
- **Townspeople with less coin than a bed costs**, at the end of each full day: living humans outside the bandit company. The bed price is
  `REST_PRICE_GOLD` of `src/engine/service_prices.py`, read by the shard while it sums the record and carried in the block.
- **All four tiles beside an inn held**, share of each full day: every one of the four tiles (not the diagonal ones) has a living body that is not
  lodged. Inns are those standing at the start.
- The last two come from the `town` part of the `activity` block, so only a whole record gives them.
- "–" shows for a side with a run that lacks the numbers (an earlier batch from before them, or a record that is not whole), and, for the two
  shares, for runs of different length or a day that is not a multiple of the span. It is never 0.

### Creatures of one kind grow apart

Two tables, by kind and for all kinds together, for the creature milestone. The limits are in `growth` of
`nightly_batch/daily_report_activity.yaml`, and each run's sum travels in the `growth` key of its `activity` block.

- **Before and after** are each three batches of one commit, with three different pairs of seeds. "Before" is taken on the commit before the
  milestone's changes and "after" on the commit after the last change, with the same three pairs of seeds. Each run has its own column, named by its
  seeds, never an average. Under the section head one line per side names the commit and the runs. The runs are started by hand with `batch` off, one
  after the other. They are held in `nightly_batch/creature_milestone_before.json` and `creature_milestone_after.json`; without a file that side has
  no columns.
- **Writing the files.** The summary of a run is in its artifact `nightly-batch-other` (in `nightly-batch-summary` for a scheduled batch), kept 30 days.
  - `python3 -m tools.test_architecture.daily_report_growth --run <summary.json> --run <summary.json> --run <summary.json> --out <before file>`
  - For "after", the same command with `--same-seeds-as <before file> --out <after file>`.
  - It writes nothing, prints why and returns 2 for: another number than three; a repeated run; different commits or worlds; a seed in two runs; a run
    without exactly one cell for each world and seed, or without the numbers for all of them; different limits; a summary that cannot be read. With
    `--same-seeds-as` also for: other seeds, worlds or limits than "before", or the same commit.
- **Target.** Under the pairs table one line says whether each of the three "after" runs has `target_percent` (10) or more pairs apart in every 100,
  for all kinds together, on the exact counts (9.6 in 100 prints as 10% and has not reached it). Without the "after" file it says "not measured yet".
  A daily run never counts for it.
- **Days.** The daily runs are a trend only. One column is one calendar day of the report (today and the two before it; with an "after" file only
  today), with the newest scheduled batch of that day, or "–". A batch started by hand is not a daily run: an earlier one is skipped, and today's is
  shown, marked "(started by hand)". Each column covers all runs of its batch. The earlier days are read from their batch summaries on GitHub (kept 30
  days).

- **Pairs apart.** Two bodies of the same kind, work and level (`pair_level_from`, 2 or more) are a pair; bodies without a work pair with each other.
  A pair is apart when their full health differs by `apart_percent` (10%) of the smaller one, or more. The number of pairs is printed beside the
  share, because a share of a few pairs moves a lot by chance.
- **Grown creatures.** The share of creatures at `grown_level` (3) or more, and the highest level reached.
- A creature counts with its last level and full health, also when it died. Runs are added together before dividing.
- "–" shows for a day without a batch, for a batch with a run that lacks the numbers, for any column made with other limits than today's, and for a
  kind without pairs or creatures there. It is never 0.
- The five pairs of brothers come from a scene, not from the daily worlds, and are not in these numbers.

### How strong are they?

Three tables over all runs of today's batch: who begins a fight against whom, whether the stronger wins one against one, and how strong the bodies of
one kind are at the end. Each run's numbers are made by `nightly_batch_power.py` and travel in the cell's `power` key; the limits are in `power` of
`nightly_batch/daily_report_activity.yaml`, the score's weights in `tools/rpg_measure/power_score/first_test_result.yaml`. Never an alarm and no
part of the stability score. A run with `not_read` is left out and counted.

A fight is put together from the blows of one pair in the cause record, not from the start events (a struck body that hits back at an unhurt
attacker writes a second one). It ends after more than `gap_ticks` ticks without a blow of the pair, or with the death of one of the two. It has
helpers when a third body struck or was struck by either in that time; the winner is the one the death row names as the killer. A fight can be judged
only with a `combat_engagement_started` event on its first tick, so only when it begins with a hit on an unhurt body. The record keeps one attacker
per struck body and tick, so a helper whose every blow lands on the same tick as a partner's is not seen.

### Who stands still for long?

One table over all runs of today's batch, one row per goal and kind: the stands, how many were mostly at night, in how many the body lost health, the longest and where to find it. Each
run's numbers are made by `nightly_batch_stand.py` from the review record and travel in the `stands` key of its `activity` block; the limits
(`longer_than`, `rows_shown`) and the row whose goals are rest (`rest_row`) are in `stands` of `nightly_batch/daily_report_activity.yaml`. A stand is a
living body on one tile that holds a goal not of rest and is not lodged; a step, no goal, a rest goal, a bed, a hit given or taken, death and the end
of the run close it. It is counted above `longer_than` ticks, under the goal held for most of it. The record does not show whether a body works or eats
where it stands, so such a body counts while it holds its goal. A search for food pauses in the dark on purpose: read the night column. A blow closes a stand, so
health lost in one comes from hunger or the surroundings. Never an alarm
and no part of the stability score. A run without the numbers is left out and counted.

### Exploring and making

A section of its own, after section 3. It is information: no score, no limit, no alarm. Each run's numbers are made by `nightly_batch_explore.py` from
the review record and travel in the `explore` key of its `activity` block; the settings are in `explore` of `nightly_batch/daily_report_activity.yaml`.

- **Land.** Each map is cut into squares of 10 x 10 tiles (`square_tiles`); a square counts when it has a tile with terrain. A square is visited when a
  living creature stood in it. The square where a creature began or was born never counts for that creature.
- **Curves.** The share of the squares visited, and of the named places reached, after 3 hours, 12 hours, 1, 2 and 3 days (`curve_ticks`), all runs added
  together. A run that ends earlier has no number for the later ticks; the later columns count only the runs that lasted.
- **Curious.** How many squares were first entered by a creature that held a `curiosity` goal. On one tick the lower body id enters first.
- **Named places** are the buildings and resource nodes at the start. One is reached when a creature, on a tick in which it moved, stands on its tile or
  on one of the four beside it.
- **Kinds.** The share of the land of the runs a kind lived in, and the squares per creature (middle and highest). Kinds whose drive profile holds a
  curiosity drive stand first; the others are under "moved about". This is read from `data/content/living/drive_profiles.yaml` and `species.yaml`; when
  they cannot be read, all kinds are in one list.
- **Worlds.** The share of the land visited by the end, lowest first.
- A run without the numbers (a record that is not whole, or a map that cannot be read) is left out and counted.

### The items

**What becomes an item:** a failed hard check; a town that ends empty in every seed (shown in full once, then one "still so" line); a count that
moved by 25% and by 8 or more against the last good batch, over the runs both have (the earlier batch need not
hold the same worlds, unlike the technical report's reference), and outside the range of the earlier batches when there are
five of them; a watch line of a merged PR that was seen. A gain is an item too. Both numbers in the rule are a first guess. A count that moved
only because a merge changed how it is counted is named, not listed (`daily_report_counting_changes.json`: merge sha, counts, one sentence).
"May be related" is a match of words in a merge title, never a cause. "Possible in principle" means the world holds a way to eat that the body
could have used had it known every place; it does not mean the body could reach it. Food records are written when a body begins to starve, not
when it dies. The folded block stores every death cause the batch or its reference has; a cause an old report did not store does not count
toward the five earlier batches.

**How to answer** (owner only): a new comment that holds only the item's number and one word, for example `2 fine`, or one such pair on each line.
Letter case does not matter.

| Word | Effect |
|---|---|
| `investigate` | listed as "asked to investigate" until a ticket is given for it |
| `watch` | stays listed |
| `fine` | hidden until it is clearly worse than at the reply (by 8 and by 25%: more deaths, or fewer townspeople left); an item without a number stays hidden; a hard check is never hidden |

Seats never answer an item: they post from the same account. Every comment a seat or a script writes starts with its marker line, so it is not
read as an answer. A seat that filed the ticket (through rpg-planner) writes a comment with `ticket <item id> <TCK-id>`; the id is in the folded
block of the report.

**Explanations** are a seat's addition; the report is complete without them and says "not explained yet". Write the why, the related merges
and your confidence to a file and run `python -m tools.test_architecture.daily_report_post explain --repo <target repository> --issue <target issue>
--run-id <run> --item <n> --text-file <file>` (`--out <file>` shows the result and changes nothing; `--batch <dir>` of downloaded artifacts allows numbers from
the summary and the cause records). It refuses a number that is not in the data of that batch. That catches typing errors only: with `--batch` nearly every number occurs
somewhere, so the check is no proof that the explanation is right. Write a pull
request as `owner/name#12`: a bare `#12` leads into the target repository.

A report is dated the day its run was due (scheduled) or asked for (dispatched), also when the run ends after midnight.

### Where the report is posted

The report is a comment on an issue of a private repository. A job on the host builds and posts it (`daily_report_publish`), with the `gh`
login that is already there; the workflow writes no report and may not write to issues. Issue #1355 keeps the older reports and the answers given
there, which still count. The technical batch report, the batch's artifacts and the failure reports stay public.

- **Target file:** `<git common dir>/session-roles/daily-world-report/target.json`, holding `{"repo": "<owner>/<name>", "issue": <n>}`. It is a
  setting of the host and is never committed. Nothing is posted when it is missing, when the repository is not private or is the source
  repository, or when the comments of either issue cannot be read.
- **Install** (the owner; no seat does), from the main checkout, which must be on a current `main`:
  - `mkdir -p ~/.config/systemd/user`
  - `sed "s#@REPO@#$(pwd)#g" tools/sessions/systemd/daily-world-report.service > ~/.config/systemd/user/daily-world-report.service`
  - `cp tools/sessions/systemd/daily-world-report.timer ~/.config/systemd/user/`
  - `systemctl --user daemon-reload`
  - `systemctl --user enable --now daily-world-report.timer`
- **By hand**, in the main checkout after `git fetch origin main`: `python -m tools.test_architecture.daily_report_publish`. With
  `--dry-run --out <dir>` it writes the text, posts nothing, needs no target file and reads the answers of #1355 only. With `--run-id <run>` it takes
  that one run, also when it already has a report (the comment on the target is then changed).
- It runs every hour and posts each finished daily batch of main that is newer than the newest reported one, oldest first, at most 5 at a time. A
  run that is still going holds back the ones after it. A missed hour is made up.

**No comment appeared:** run it by hand; it says in one line why it stopped (`journalctl --user -u daily-world-report` shows the same for the
timer). A scheduled run that failed, was skipped, or whose report could not be written gets a comment that says which. The next report names the
days that have none.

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

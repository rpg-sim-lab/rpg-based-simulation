---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD
artifact_type: plan
tags: [process-improvement, agent-monitoring]
---

# Plan (draft 1, no code yet)

## 1. Two store trees, so no overlap has to be detected
- `<common>/agent-monitoring/data/…`: the `both`-mode mirror, as now. Never folded and never read by readers.
- `<common>/agent-monitoring/only/<week>/<kind>.jsonl`: rows written in `store` mode. They exist nowhere else. One
  append-only file per week and kind, under the writer's lock.
- If the `only/` write fails, the writer writes the git shard (counted once, not lost).

## 2. Export into git, and the per-host marker
- Host id: `<common>/agent-monitoring/host-id`, created once as `<hostname>-<6 hex>`. A re-clone gets a new id, so it
  cannot overwrite what the old clone committed.
- Export: copy each complete line of `only/<week>/<kind>.jsonl` to `data/<week>/<host-id>@store.<kind>.jsonl`
  (atomic rewrite). If the git file is not a byte prefix of the store file, refuse that kind and report it.
  `@store` instead of the ticket's `-store`: a branch named `…-store` would match `*-store.<kind>.jsonl`.
- **The committed file is the marker.** With N lines in it, a reader in that tree takes git rows plus store lines
  after N. A tree without the commit has N = 0 and reads them from the store. Marker and rows cannot disagree, and
  nothing is matched by content, so equal rows are all kept.
- **Differs from the ticket's "then folds as today":** the close does not fold the `@store` files into
  `<kind>.jsonl` and does not delete them. Reasons: the fold drops exact duplicates; two hosts would rewrite one
  canonical file on two branches. Cost: up to 7 files per host per closed week stay in git.
  `week_close`, `week_close_nudge` and `main_integrity_report` exclude them from "shards to fold".
- Both hosts, same week: separate files, so no conflict and no order between them. A second export adds nothing.
- Same host, two branches exporting one week: `.gitattributes` turns `merge=union` off for `*@store.*.jsonl`, so it is
  a visible conflict; resolve by running the export again.
- `week_close_nudge` also names a finished week for which this host's `only/` has more lines than its git file; a
  host that did not run the close would otherwise never be told.

## 3. Trees without the new code, after the switch
A row is written to exactly one place that anyone folds:
| writer's code | git shard | mirror | `only/` | counted from |
|---|---|---|---|---|
| before 8858107a3 | yes | no | no | git |
| step 1 (`both`) | yes | yes | no | git |
| switched | no | no | yes | `only/`, then the `@store` file |
Git shards are folded as today (main-checkout sweep included). So nothing is lost or doubled, whatever the mix, and the
switch week needs no cut-off time. A test writes one row in each of the three ways and expects 3 after the close.
A tree that holds an `@store` file got it from a main that has this code, so old close code never folds one.

## 4. Readers
One helper beside `monitoring_shard_paths` yields `(week, line)` = tree files + this host's `only/` lines after N. It
reads the store only when the data root is a checkout's monitoring data directory (test roots read no store). Every
live, close and report reader in the investigation moves to it. Before the switch `only/` is empty, so this changes no
output and can merge early. `build_index` and the retro's staleness check also take the `only/` mtimes.

Seen only after export/close (AC6, named in the README): git-ref readers, `main_integrity_report`, the ops dashboard,
`agent_replay*`, and the other host's rows.

## 5. Rollback (AC5)
Revert the flip commit (`MODE` back to `both`, or `shards`), then `monitoring_store_export.py --all` (any week,
current included) and commit. New rows go to git again; readers still read the `only/` tail. Trees still on `store`
keep writing `only/`; the next export or close picks those up. Tested: switch, write, revert, export, count.

## 6. Order
1. Host id, `only/` target, export, tests. Flag unchanged.
2. Reader helper and reader changes.
3. Week close, nudge, integrity report, `.gitattributes`, README.
4. Last commit: `MODE = "store"` and the test that pins it. Not before AC1 and AC2.

The stranded and pre-push warnings need **no change**: a switched tree makes no new moved-kind rows, so they fall
silent, and they still report older trees' rows. This differs from the ticket's Scope line; recommended.

About 20 files, not the ticket's estimate of 8. `src/` 0.

## Questions for review
1. `MODE` is `both` on main, not `shards`. I keep `both` until the flip: `shards` would stop the parallel run.
2. "Everything else merges before 12-29" needs a PR that closes a ticket, but AC1 and AC2 cannot be met by then.
   Recommend: a new ticket for the flip (takes AC1, AC2 and step 4); this one closes on steps 1 to 3.
3. Accept the two departures: `@store` files not folded into the canonical file; warnings unchanged.
4. Who runs the week close on Ubuntu? If nobody, its rows never reach git after the switch.

---
status: active
layer: platform
authority: P2
audience: agent
tags: [platform, observability]
---

# Judging a container memory limit

This page is the one rule for judging a `mem_limit` in `compose.yaml`. It replaces the "anon + active_file" reading that
some earlier records under `records/` use; those records stay as written.

## The rule

Read the container's cgroup over a run of at least 60 minutes.

- **A limit is enough** when it is at least **1.5 x the anon peak** and the `oom_kill` count in `memory.events` has not
  moved (delta 0, counted from the container's start).
- **Otherwise raise it** to **2 x the anon peak, rounded up to a 64 MiB step**. After an OOM kill the anon peak may be
  cut off by the old limit, so measure again after the raise.
- A change to `mem_limit` cites the record with the measurement.

`anon` (in `memory.stat`) is memory the kernel cannot free. `active_file` is file cache: the kernel drops clean file
pages inside a container before it OOM-kills, so cache grows towards any limit and `anon + active_file` near the limit
does not mean the limit is too small. Show it beside anon for reference only. The `high` and `max` counts in
`memory.events` are reference too: `max` moves every time usage reaches the limit and cache is reclaimed.

## Not covered by this rule

A short run shows the peak of that run only. Dirty or locked file pages cannot be dropped at once; an `oom_kill` is what
would show it.

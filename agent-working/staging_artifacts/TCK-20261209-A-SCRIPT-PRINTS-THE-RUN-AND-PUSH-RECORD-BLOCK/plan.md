---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261209-A-SCRIPT-PRINTS-THE-RUN-AND-PUSH-RECORD-BLOCK
artifact_type: plan
tags: [delivery, process-improvement]
---

# Plan: tools/delivery/verify_record.py

Route R1 by the router's own triggers (tools/ and tests/ only, under 150 src lines, no src). Standard tier.

## Files
- `tools/delivery/verify_record.py` (new, about 250 lines).
- `tests/tools/test_delivery_verify_record.py` (new, about 200 lines).
Nothing else. No gate, no busy_gate, no route_select change, no docs text (Scope 5 is an owner ask after review).

## CLI (Scope 1)
`python3 -B -m tools.delivery.verify_record --head <40 hex> [--worktree PATH] [--script PATH ...] [--absent PATH ...] [--branch NAME] [--base-ref origin/main]`
- `--head` is required and must match `^[0-9a-f]{40}$`. A short or non-hex value is refused with a message and exit 2 (argparse `error`), before any command runs.
- `--worktree` defaults to the current directory. Every git call is `git -C <worktree> ...`.
- `--script` and `--absent` repeat. `--branch` is optional; without it the ls-remote and `gh` lines are left out of the block (not asked for, so not a failure).
- `-B` appears in the usage line of `--help` and in the module docstring's invocation, so a copied command carries it.

## The block (Scope 2)
One line per fact, each ends with `(executed: <exact command>)`, where the command is the argv joined as run. A line that could not run says `NOT CHECKED: <reason>` and still names the command.
1. `HEAD == <head>`: `git -C wt rev-parse HEAD`. Equal: `HEAD == <sha>`. Different: `MISMATCH: worktree HEAD is <actual>, expected <head>`. Reported, not an exit failure.
2. Parents of the head: `git -C wt rev-list --parents -n 1 <head>`; prints the parent shas and a count.
3. Porcelain: `git -C wt status --porcelain`; tracked-modified count, untracked count, and, separately, how many of each are monitoring shards (paths under `agent-working/agent-monitoring/data/`).
4. `git -C wt rev-list --left-right --count <base>...<head>` as `behind/ahead`; plus `git -C wt rev-parse <base>` so the block names the base sha it resolved (a stale local `origin/main` is then visible; the tool never fetches).
5. Base ancestry: `git -C wt merge-base --is-ancestor <base> <head>`: rc 0 yes, 1 no, other = not checked.
6. Driverless merge-tree: `git -C wt -c merge.registry-regen.driver= merge-tree --write-tree <base> <head>`. rc 0: prints the result tree and whether it equals `git -C wt rev-parse <head>^{tree}` ("equals the head tree: nothing new to merge"). rc 1: prints the conflicted paths (lines after the blank line). Anything else: NOT CHECKED with stderr.
7. src diff vs base: `git -C wt diff --numstat <base>...<head>`: src/ file count and +/-; all changed files grouped by top-level directory with counts (monitoring paths via `changed_files.is_excluded` shown as their own group).
8. Each `--script`: sha256 of the file (hashlib over the bytes; labelled `(executed: sha256 of <path>, read in-process)`), and its kept siblings, both `<name>.vN<ext>` and `<name><ext>.vN`, each with its own sha256, sorted by N.
9. Each `--absent`: `ABSENT` or `PRESENT` by `os.path.lexists(<worktree>/<path>)`; PRESENT is a reported fact.
10. `git -C wt ls-remote origin refs/heads/<branch>`: the remote sha, or `no remote branch`; equal-to-head or not is stated. Then `gh pr list --head <branch> --state all --json number,state,headRefOid,baseRefName` and `gh pr list --base <branch> --state all --json number,state,headRefName` (PRs stacked on it), through `_gh_json`. No `gh` on PATH: `NOT CHECKED: gh not found` (exit unaffected). A `gh` call that fails: `NOT CHECKED: <reason>` (exit 1).

## Exit codes (Scope 3)
0 when every check ran, whatever it found (a MISMATCH, PRESENT, a dirty tree and conflicts are facts); 2 for a usage error (including a short sha); 1 when any check the caller asked for could not run (a git or gh call failed, a `gh` call that ran and failed); a missing `gh` prints `NOT CHECKED: gh not found` and does not count (ruling Q3). The reason is printed on its line. Lines the caller did not ask for (no `--branch`, no `--script`, no `--absent`) are absent, not failures. The block is for reading and never a gate.

## Read-only (Scope 1, AC3)
- Allowed git subcommands only: `rev-parse`, `rev-list`, `status`, `merge-base`, `merge-tree`, `diff`, `ls-remote`; plus `gh pr list`. No `fetch`, `pull`, `checkout`, `switch`, `add`, `gc`, `update-ref`. A test pins this allowlist against every recorded command.
- No file is written by the tool. Exception, stated in `--help` and the block header: `merge-tree --write-tree` adds tree objects to `.git/objects` (no file, ref or index changes).

## Reuse
Import from `tools.delivery.pr_status`: `CommandResult`, `CommandRunner`, `default_run_command`, `_git`, `_gh_json`; from `tools.gate_checks.changed_files`: `is_excluded`. The tool takes `run_command: CommandRunner = default_run_command`.

## Structure
Small functions, one per line of the block, each returning a `Line(text, ok)` record (`ok` False = could not run); `build_block(args, run_command) -> list[Line]`; `render(lines) -> str`; `main(argv, run_command) -> int`. A frozen `Options` dataclass carries the CLI values (no function with more than 4 parameters).

## Later, not code (plug-in note)
Once the route v1 and the selector are merged, `--route` can append route_select's `Route:` line and the selector's `# route rN; <pass rule>` header, with the changed-file list taken once from route_select's `compute()`. Not in this ticket.

## Rulings after review (agent-working-planner-u24)
- Q1: `_git` and `_gh_json` are imported from `tools.delivery.pr_status` as they are, with a one-line comment naming the reuse. No change to pr_status in this ticket.
- Q2: tree objects written by `merge-tree --write-tree` are accepted, disclosed in `--help` and in the block header. AC3 tests porcelain, refs and file hashes, not `.git/objects`.
- Q3: a MISSING `gh` prints `NOT CHECKED: gh not found` and does NOT count toward exit 1 (an optional source). A `gh` call that runs and fails DOES count. No `--no-gh` flag.

## Additions from the lead's review of this plan (code stage)
- **Merge-tree stderr.** With `-c merge.registry-regen.driver=` (empty), git prints `error: cannot run : No such file or directory` on stderr and still reports the REGISTRY conflict. The merge-tree line always carries the first stderr line as ` | stderr: <line>` and never drops it. The empty-driver argv stays: it is the repo's documented driverless check and the exact-command test pins it. `-c merge.registry-regen.driver=false` would be quieter but is not the documented form.
- **Reuse pin.** One test imports exactly the reused names (`CommandResult, CommandRunner, default_run_command, _git, _gh_json` from `tools.delivery.pr_status`), so a rename fails in this file.
- **Porcelain clean** means no non-shard tracked-modified or untracked entries: monitoring shards are dirty by design and are counted apart.

---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261116-PRE-PUSH-ADVISORY-CHECKS-THE-PUSH-TARGET
phase: plan
date: 2027-01-01
tags: [ai, delivery]
---

# Plan: the pre-push advisory checks what is being pushed

Written before the build, for a background worker. The ticket is a hotfix; this page only fixes the order and the shape.

## Shape

A small frozen record, the push target, holds the directory and the pushed ref. One function reads a shell command and returns
one of four answers: no push, a push that only deletes, a target, or a push whose target cannot be determined. The checks take
the target; none of them reads the session's own directory any more.

## Steps

1. Tests first: the controls of scope point 5, on a temporary repository with two worktrees, at the top of the advisory's test file.
   The incident control must fail on the old code.
2. The reader. Reuse the command splitting in `tools/sessions/classify.py` (heredocs, quotes, `cd`, `git -C`, push arguments)
   and do not change what that module classifies. Directory: the last literal `cd` before the push in the same command, then
   `git -C`, both resolved against the hook's own directory (the payload's `cwd` when it has one). Ref: the source of the
   explicit refspec, or else `HEAD` there.
3. Undeterminable (a variable directory, `bash -c`, a subshell, a loop, several refspecs or several pushes with different
   targets): run no branch-sensitive check and print one line that says so.
4. Every check runs its git commands in the target directory; every `HEAD` in a branch-sensitive check becomes the pushed ref.
   Checks that read files of the tree (the lane, ticket and ledger reads) take them from the target directory. When the pushed
   ref is not what that directory has checked out, a check that can only read files on disk is left out, not run on the wrong files.
5. The default branch base stays `origin/main`.

## Scope guards

No change to what a check looks for, to the hook registration, or to the exit code (always 0). No new dependency.

## Acceptance map

| Criterion | Proof |
|---|---|
| 1, 3 | the controls of step 1 |
| 2 | the existing tests in the same file, unchanged |
| 4 | the heredoc, echo and comment controls |

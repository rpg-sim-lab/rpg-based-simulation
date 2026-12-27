<!--
Mirrors tools/delivery/templates/pr_body.md (the PR body template) for hand-written PRs; see
docs/guides/delivery_process.md ("PR Body Template"). Everything above "## Review notes" is meant to be rendered by
tools/delivery/pr_render.py from the ticket files on the branch -- fill it by hand only when the renderer isn't available.
Keep each section to a few lines: the PR changes show the rest.

Do not add a Co-Authored-By line, a session link, or any tool-attribution
line to this PR body. That trailer belongs in commit messages only, never
here -- see delivery_process.md's PR Lifecycle step 3.
-->

## Summary
<!-- 1-2 lines: what this PR does -->

## Problem
<!-- what was broken or missing, and why (a few lines; a path:line for a bug) -->

## Change
<!-- how it works, and what it leaves out (no file list: the diff shows it) -->

## Behaviour change
- Durable state, lifecycle and clocks: <!-- `N/A: no src change` when the diff touches no src/ -->

## SimQ coverage
<!-- a diff that touches src/: name the event this PR records for its new logic; then what SimQ still cannot see, and for
     each piece whether it is worth measuring. Or "no new logic" and why.
     No src/ change: `n/a: no src/ change` -->

## Verification
- Result: <!-- scoped commands run and the result -->
- Record: <!-- where the full output is -->

## Revert path
<!-- how to undo it -->

## Tickets
| ticket | tier | title |
|---|---|---|
| TCK-… | standard | … |

## Review notes
<!-- the only hand-written section: what the user should look at first, and
     any judgement call made that they may want to reverse.
     A PR that changes game behaviour can add, as a plain line (the bracket part is optional):
     Watch: <what a full world should show>. Wrong if: <what would be wrong> [count=<event>; wrong=<event>] -->

Closes: TCK-…

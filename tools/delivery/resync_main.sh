#!/usr/bin/env bash
# Resync the current feature branch with origin/main: merge, regenerate docs/REGISTRY.yaml, check it, commit.
# TCK-20261213-REGISTRY-RESYNC-SCRIPT-MERGES-MAIN-AND-REGENERATES.
# TCK-20261206-DOCS-REGISTRY-UNTRACK-PHASE-2 would make this script unneeded.
#
#   tools/delivery/resync_main.sh [--push]
#
# One merge commit with two parents, never a rebase. Only docs/REGISTRY.yaml may conflict; any other conflict aborts
# the merge. The PR's own diff is hashed before and after (merge_ready.py --own-diff-hash, without the registry and the
# monitoring shards). --push does a plain push, never a forced one; without it the push command is printed.
#
# Exit: 0 done or already up to date; 1 stopped; 2 usage; 3 merged and committed, but the own diff changed (not pushed:
# look at the merge first; a file that both sides touched can change the hash with no own edit).
set -euo pipefail

usage() { echo "usage: resync_main.sh [--push]" >&2; }
stop() { echo "STOPPED: $*" >&2; exit 1; }

push=0
for arg in "$@"; do
    case "$arg" in
        --push) push=1 ;;
        -h | --help) usage; exit 0 ;;
        *) usage; exit 2 ;;
    esac
done

script_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
top=$(git rev-parse --show-toplevel) || stop "not a git worktree"
cd "$top"

branch=$(git symbolic-ref -q --short HEAD) || stop "detached HEAD"
[ "$branch" != "main" ] || stop "on main; run it on a feature branch"
if git rev-parse -q --verify MERGE_HEAD >/dev/null; then
    stop "a merge is already in progress"
fi

shards="agent-working/agent-monitoring/data"
dirty=$(git status --porcelain --untracked-files=all)
if [ -n "$dirty" ]; then
    if ! grep -qv "^...$shards/" <<<"$dirty"; then
        echo "Only monitoring shards are dirty. Commit them first:" >&2
        echo "  git add $shards && git commit -m '<TCK-ID>: monitoring shards'" >&2
        stop "the tree is not clean"
    fi
    echo "$dirty" >&2
    stop "the tree is not clean"
fi

# The hash of the branch's own diff against $main_sha; "empty" when the branch has no own change. Only stdout is the hash;
# on a failure the command is run once more for its message.
own_diff_hash() {
    local out
    local hash_cmd=(python3 -B "$script_dir/merge_ready.py" --own-diff-hash "$main_sha" HEAD)
    if out=$("${hash_cmd[@]}" 2>/dev/null); then
        echo "$out"
        return
    fi
    out=$("${hash_cmd[@]}" 2>&1 >/dev/null) || true
    if [[ $out == *"own diff is empty"* ]]; then
        echo "empty"
    else
        echo "$out" >&2
        return 1
    fi
}

git fetch -q origin main || stop "git fetch origin main failed"
main_sha=$(git rev-parse origin/main) # pinned: another worktree's fetch can move origin/main while this runs
old_head=$(git rev-parse HEAD)
if git merge-base --is-ancestor "$main_sha" HEAD; then
    echo "up to date: $branch already contains origin/main $main_sha"
    exit 0
fi
before=$(own_diff_hash) || stop "could not hash the own diff"

# Staging the registry first lets `merge --abort` also undo a regenerated copy.
abort() {
    git add docs/REGISTRY.yaml 2>/dev/null || true
    git merge --abort || stop "$*; merge --abort failed, the tree is mid-merge: resolve by hand"
    stop "$*"
}

# The empty driver cannot run (git says so: "cannot run"), so every two-sided registry change is a conflict, and it is
# regenerated below.
message="Merge remote-tracking branch 'origin/main' into $branch"
if ! git -c merge.registry-regen.driver= merge --no-ff --no-commit -m "$message" "$main_sha"; then
    git rev-parse -q --verify MERGE_HEAD >/dev/null || stop "git merge failed (see above)"
    conflicts=$(git diff --name-only --diff-filter=U)
    [ "$conflicts" = "docs/REGISTRY.yaml" ] || abort "conflicts other than docs/REGISTRY.yaml: ${conflicts//$'\n'/ }"
fi

python3 -B tools/generate_registry.py || abort "generate_registry.py failed"
git add docs/REGISTRY.yaml || abort "could not stage docs/REGISTRY.yaml"
python3 -B tools/generate_registry.py --check || abort "generate_registry.py --check failed"
git commit --no-edit || abort "git commit failed"

new_head=$(git rev-parse HEAD)
after=$(own_diff_hash) || after="unreadable"
if [ "$before" = "$after" ]; then verdict=UNCHANGED; else verdict=CHANGED; fi

echo "branch: $branch"
echo "old head: $old_head"
echo "new head: $new_head"
echo "merged origin/main: $main_sha"
echo "own diff: $before -> $after $verdict"

if [ "$verdict" = "CHANGED" ]; then
    echo "WARN: the own diff changed. The merge commit is kept and not pushed; look at it first." >&2
    exit 3
fi
if [ "$push" -eq 1 ]; then
    git push origin "HEAD:refs/heads/$branch" || stop "push failed; the merge commit is kept"
else
    echo "push with: git push origin HEAD:refs/heads/$branch"
fi

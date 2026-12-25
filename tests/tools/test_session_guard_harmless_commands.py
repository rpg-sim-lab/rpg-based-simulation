"""Harmless commands do not ask the owner, and every critical one still does (owner, 2026-12-25, #1093 8059222653).

TCK-20261225-THE-SESSION-GUARD-ASKS-THE-OWNER-ABOUT-HARMLESS-COMMANDS: a command the guard cannot fully read asked when
`merge` and `gh` were both anywhere in it, and for a push of a seat's own feature branch beside a `$(...)`.
"""
import pytest

from tools.sessions import guard
from tools.sessions.classify import classify
from tools.sessions.roster import load_authority

AUTHORITY = load_authority()
SEAT = guard.Caller(True, "rpg-planner", "rpg-planner", "planner")
PLAIN_CLAUDE = guard.Caller(False)


def _asks(command, caller=SEAT, on_default=False):
    decision, _ = guard.decide(classify("Bash", {"command": command}), caller, AUTHORITY, None, False, on_default, command)
    return decision == guard.ASK


@pytest.mark.parametrize("caller", [SEAT, PLAIN_CLAUDE])
@pytest.mark.parametrize("command", [
    "S=$(git rev-parse HEAD); gh pr view 5 --json state; git merge --ff-only origin/main",
    "gh pr checks 5; T=$(git merge-tree --write-tree origin/main HEAD); echo $T",
    "H=$(gh pr view 5 --json headRefOid); python3 tools/delivery/merge_ready.py --pr 5; git merge --ff-only $H",
    "X=$(gh pr list | grep merge); git merge-base HEAD origin/main",
    "S=$(git rev-parse HEAD); git push -u origin my-feature 2>&1 | tail -3",
    "S=$(git rev-parse HEAD); git push origin HEAD:refs/heads/my-feature",
    "git push -q origin my-feature && echo $(gh pr view 5 --json state)",
    "git switch my-feature && git push origin my-feature",
    "git -C $W push origin my-feature; echo $(git log -1)",
])
def test_a_harmless_command_does_not_ask(command, caller):
    assert classify("Bash", {"command": command}).uncertain, "the case must be one the guard cannot fully read"
    assert not _asks(command, caller)


CRITICAL = {
    "gh pr merge": "gh pr merge 5 --squash",
    "gh pr merge with a repo option": "gh pr -R o/r merge 5",
    "gh pr merge over two lines": "gh pr \\\n  merge 5",
    "gh pr merge, repo from a pipeline": "gh pr -R $(git remote get-url origin | sed s/x/y/) merge 5",
    "gh pr merge, repo from a quoted pipeline": 'gh pr -R "$(git remote get-url origin | sed s/x/y/)" merge 5',
    "gh pr merge, gh in a variable": "$GH pr -R o/r merge 5",
    "merge API": "gh api -X PUT repos/o/r/pulls/5/merge",
    "merge API, gh in a variable": "$GH api -X PUT repos/o/r/pulls/5/merge",
    "GraphQL merge": "gh api graphql -f query='mutation { mergePullRequest(input: {x: 1}) { id } }'",
    "GraphQL auto-merge": "gh api graphql -f query='mutation { enablePullRequestAutoMerge(input: {x: 1}) { id } }'",
    "push to main": "git push origin main",
    "push to main by refspec": "git push origin x:refs/heads/main",
    "push to main beside a feature branch": "git push origin my-feature main",
    "push of every branch": "git push --all origin",
    "push to a branch in a variable": "git push origin $B",
    "push to a branch from a command": "git push origin $(git branch --show-current)",
    "push with a brace list": "git push origin {my-feature,main}",
    "push to a short ref path": "git push origin x:heads/main",
    "push with arguments in a variable": "git push $A my-feature",
    "push through xargs": "echo main | xargs git push origin",
    "remote branch delete": "git push origin --delete my-feature",
    "remote branch delete by refspec": "git push origin :my-feature",
    "remote branch delete by API": "gh api -X DELETE repos/o/r/git/refs/heads/my-feature",
    "PR close with branch delete": "gh pr close 5 --delete-branch",
}


@pytest.mark.parametrize("caller", [SEAT, PLAIN_CLAUDE])
@pytest.mark.parametrize("beside", [
    "S=$(git log -1 --grep merge); {}", "S=$(gh pr view 5); git merge --ff-only origin/main; {}",
    "S=$(git rev-parse HEAD); git push -u origin my-feature; {}", "{}; S=$(git log --grep push); git push origin my-feature",
])
@pytest.mark.parametrize("name", CRITICAL)
def test_a_critical_operation_still_asks_beside_harmless_ones(name, beside, caller):
    assert _asks(beside.replace("{}", CRITICAL[name]), caller)


@pytest.mark.parametrize("command", [
    "X=$(gh pr merge 5)", 'echo "r: $(gh pr merge 5)"', "X=`gh pr merge 5`", 'bash -c "gh pr merge 5"', "eval 'gh pr merge 5'",
    "X=`gh pr -R $(git remote get-url origin | sed s/x/y/) merge 5`", "echo 5 | xargs gh pr merge",
    "X=$(git push origin main)", 'echo "r: $(git push origin main)"', 'bash -c "git push origin main"',
    'echo "r: $(git push origin my-feature -o "$(git log -1)" main)"',
    "git push origin my-feature; bash -c 'git push origin main'",
    "python3 -c \"import os; os.system('git push origin main')\"; git push origin my-feature",
])
def test_a_critical_operation_inside_other_code_still_asks(command):
    assert _asks(command)


def test_deletes_count_as_critical_text_also_beside_a_readable_push():
    for command in ("git worktree remove w", "git branch --delete x", "gh api x -X DELETE"):
        assert guard.critical_text(command + "; git push origin my-feature", readable_push=True)


@pytest.mark.parametrize("command", ["git push origin 2>&1", "git push origin > push.log", "git push -q -u origin 2>/dev/null"])
def test_a_redirection_is_not_a_branch_so_the_push_goes_to_the_current_branch(command):
    assert classify("Bash", {"command": command}).push_implicit
    assert _asks(command, on_default=True) and not _asks(command, on_default=False)


def test_a_push_to_another_default_branch_name_still_asks():
    command = "S=$(git rev-parse HEAD); git push origin trunk"
    assert not classify("Bash", {"command": command}, ("main", "trunk")).readable_push

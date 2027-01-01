"""Structural test for .claude/settings.json's `hooks` block (TCK-20260904-TEST-SCOPER-HANG-GUARD).

Placement note: this is a new file rather than an addition to
tests/agent_orchestration/test_contract_structure.py, deliberately. That file's own tests assert
content governed by the agent-working/agent-orchestration/ contract bundle (contract.yaml, hook-events.yaml,
hook-surface-policy.yaml, roles/, etc. -- everything `agent_orchestration.loader.load_contract`
parses). `.claude/settings.json` is a real, separate, Claude-Code-native config file that the
contract bundle does not govern or load at all -- it is read directly here, by plain `json.load`,
with no dependency on `agent_orchestration.loader` or its PYTHONPATH requirements. Folding this
into test_contract_structure.py would misrepresent `.claude/settings.json` as contract-governed
content when it structurally is not.
"""
import json
from pathlib import Path

_REPO_ROOT = Path(__file__).parent.parent.parent
_SETTINGS_PATH = _REPO_ROOT / ".claude" / "settings.json"


def _load_settings() -> dict:
    return json.loads(_SETTINGS_PATH.read_text(encoding="utf-8"))


def test_new_hook_event_key_not_previously_wired():
    settings = _load_settings()
    hooks = settings["hooks"]

    # Proves this is a genuinely new deterministic surface, not a restatement of the existing
    # PreToolUse/PostToolUse writers (AC #2).
    assert "SubagentStop" in hooks
    assert {"PreToolUse", "PostToolUse"} <= set(hooks)

    matcher_groups = hooks["SubagentStop"]
    assert isinstance(matcher_groups, list) and len(matcher_groups) == 1
    assert matcher_groups[0]["matcher"] == "*"

    commands = [entry["command"] for entry in matcher_groups[0]["hooks"]]
    assert any("subagent_stop_background_guard.py" in command for command in commands)


def test_subagent_stop_command_not_suffixed_with_swallowing_fallback():
    # Critical deviation from every existing hook command in this file (plan.md Step 3): a
    # trailing `|| true` would unconditionally yield exit status 0 regardless of the script's own
    # exit code, silently swallowing the deliberate exit-2 block signal this ticket exists to
    # produce. Every existing PreToolUse/PostToolUse command DOES end in `|| true` (advisory-only,
    # by design) -- this new command must not, or the guard would parse correctly but never
    # actually block anything.
    settings = _load_settings()
    matcher_groups = settings["hooks"]["SubagentStop"]
    for group in matcher_groups:
        for entry in group["hooks"]:
            assert "|| true" not in entry["command"], (
                f"SubagentStop hook command must not swallow its own exit code: {entry['command']!r}"
            )


def test_subagent_stop_hook_references_script_that_exists():
    settings = _load_settings()
    matcher_groups = settings["hooks"]["SubagentStop"]
    script_path = _REPO_ROOT / "tools" / "agent-monitoring" / "subagent_stop_background_guard.py"
    assert script_path.exists()

    commands = [
        entry["command"]
        for group in matcher_groups
        for entry in group["hooks"]
    ]
    assert any("tools/agent-monitoring/subagent_stop_background_guard.py" in c for c in commands)


def test_existing_hook_writers_untouched():
    # Do NOT touch: the permissions.allow block or the existing PreToolUse/PostToolUse array
    # contents (plan.md Step 3's explicit constraint).
    settings = _load_settings()
    # Count includes the TCK-20260904-BASH-SECRET-SCAN-HOOK PreToolUse[4] entry, the
    # TCK-20260923-CD-PREFIX-ADVISORY-HOOK PreToolUse[5] entry, and the later, purely-additive
    # TCK-20260924-DELIVERY-PRE-PUSH-ADVISORY PreToolUse[6] entry. PostToolUse count 5 includes the purely
    # additive, last-appended TCK-20261004-EDIT-RATCHET-HOOK entry (the first four are unchanged).
    # 8 since TCK-20261004-SESSION-LAYER-M5B-ROLE-CONDITIONAL-PRETOOLUSE-HOOK: the role-conditional guard is the
    # purely-additive, last-appended PreToolUse[7] entry (matcher Bash|Edit|Write|MultiEdit|NotebookEdit).
    # 6 since TCK-20261213-SEAT-CONTEXT-SIZE-CHECK-AND-WARNING: the owner approved and applied the last-appended
    # seat_hook.py group (#1093 7687328886).
    # 7 since TCK-20261220-HOOK-SEARCH-REMINDER-WIRE-NARROWED-HOOK (owner #1093 7884061139): the inline Agent-matcher
    # search_docs reminder was removed and the Bash one became a call to tools/agent-monitoring/context_search_hook.py.
    assert len(settings["hooks"]["PreToolUse"]) == 7
    assert len(settings["hooks"]["PostToolUse"]) == 6
    assert "permissions" in settings
    assert "allow" in settings["permissions"]


def test_edit_write_hook_reads_scoped_sidecar_via_env_var():
    # TCK-20260904-SIDECAR-SETTINGS-HOOK-MIGRATE, AC #1 / AC #4: the Edit|Write PreToolUse hook's
    # RUN_ID=$(...) subshell must read the session-scoped sidecar file first (falling back to the
    # unscoped file) rather than the old unscoped-only read. Originally modeled on
    # tools/retrieval_cache.py::read_current_run_sidecar()'s scoped-then-unscoped preference order
    # (INFRA-410); that function was removed by TCK-20260910-RETRIEVAL-CACHE-ACCESS-LOG-CHAIN-
    # REMOVAL, this hook's own independent behavior is unaffected.
    settings = _load_settings()
    command = [e for e in settings["hooks"]["PreToolUse"] if e.get("matcher") == "Edit|Write"][0]["hooks"][0]["command"]

    assert "os.environ.get('CLAUDE_CODE_SESSION_ID','')" in command
    assert ".claude/current_run.'+sid" in command
    assert "os.path.exists(" in command
    assert "else '.claude/current_run'" in command

    # The old single-branch (unscoped-only) form must be fully replaced, not merely appended
    # alongside the new one.
    old_form = (
        "RUN_ID=$(python3 -c \\\"import json; "
        "print(json.load(open('.claude/current_run')).get('run_id') or '')\\\""
    )
    assert old_form not in command


def test_edit_write_hook_still_fail_open_and_advisory():
    # Regression guard (test_plan.md #2): the edit must not drop or relocate the fail-open
    # wrapper on either subshell, nor reword the advisory reminder text.
    settings = _load_settings()
    command = [e for e in settings["hooks"]["PreToolUse"] if e.get("matcher") == "Edit|Write"][0]["hooks"][0]["command"]

    file_subshell = command.split("RUN_ID=$(", 1)[0]
    assert "FILE=$(python3 -c" in file_subshell
    assert "2>/dev/null || true" in file_subshell

    run_id_subshell = command.split("RUN_ID=$(", 1)[1]
    assert "2>/dev/null || true" in run_id_subshell

    assert (
        "sidecar-check: agent-working/tickets/inprogress/ has an active ticket but .claude/current_run has no run_id."
        in command
    )


def test_edit_write_hook_json_still_valid_after_edit():
    # Regression guard (test_plan.md #3): the file must still parse as valid JSON with its
    # top-level shape intact after the RUN_ID segment edit.
    settings = _load_settings()
    assert "permissions" in settings
    assert "allow" in settings["permissions"]
    assert {"PreToolUse", "PostToolUse", "SubagentStop"} <= set(settings["hooks"])


def test_edit_ratchet_hook_is_wired_advisory():
    # TCK-20261004-EDIT-RATCHET-HOOK: the code-health edit hook is one PostToolUse group, matches only
    # Edit|Write|MultiEdit, and is fail-open (`|| true`) so it can never block a tool call.
    groups = _load_settings()["hooks"]["PostToolUse"]
    (ratchet,) = [g for g in groups if any("edit_ratchet_hook" in h["command"] for h in g["hooks"])]
    assert ratchet["matcher"] == "Edit|Write|MultiEdit"
    assert [h["command"] for h in ratchet["hooks"]] == ["python3 -m codebase.hooks.edit_ratchet_hook 2>/dev/null || true"]
    assert sum("edit_ratchet_hook" in h["command"] for g in groups for h in g["hooks"]) == 1


def test_precompact_runs_the_seat_hook_on_auto_compaction_only_and_fail_open() -> None:
    """TCK-20261222-CONTEXT-PILOT-SWITCH-ON (owner, #1093 7944111649): it must never block a compaction."""
    ((group,),) = [_load_settings()["hooks"]["PreCompact"]]
    (entry,) = group["hooks"]
    assert group["matcher"] == "auto" and entry["timeout"] == 5
    command = entry["command"]
    assert command.endswith("|| true")
    assert command.index("test -f") < command.index('python3 "$R/tools/sessions/seat_hook.py"')


def test_seat_hook_is_wired_once_per_event_and_fail_open() -> None:
    """TCK-20261213-SEAT-CONTEXT-SIZE-CHECK-AND-WARNING (owner, #1093 7687328886)."""
    hooks = _load_settings()["hooks"]
    for event, matcher in (("UserPromptSubmit", None), ("PostToolUse", "*")):
        ((group, entry),) = [(g, h) for g in hooks[event] for h in g["hooks"] if "seat_hook.py" in h["command"]]
        assert group.get("matcher") == matcher, event
        assert entry["timeout"] == 5
        command = entry["command"]
        assert command.endswith("|| true")
        assert command.index("test -f") < command.index('python3 "$R/tools/sessions/seat_hook.py"')


def test_the_status_page_events_run_the_seat_hook_and_no_turn_waits_for_them() -> None:
    """TCK-20270101-A-STATUS-PAGE-OF-ALL-SEATS-UPDATED-BY-THEIR-HOOKS (owner, rpg-private#2 8279772456). `SessionEnd`
    waits: the session may be gone before an async hook has run."""
    hooks = _load_settings()["hooks"]
    for event in ("Stop", "StopFailure", "Interrupt", "Notification", "SessionEnd"):
        ((group, entry),) = [(g, h) for g in hooks[event] for h in g["hooks"] if "seat_hook.py" in h["command"]]
        assert group.get("matcher") == ("permission_prompt" if event == "Notification" else None), event
        assert entry.get("async", False) is (event != "SessionEnd"), event
        assert entry["timeout"] == 5
        assert entry["command"].endswith("|| true")


def test_the_owner_rules_have_two_entries_that_run_only_after_a_compaction() -> None:
    """TCK-20261224-COMPACTION-PRINTS-THE-OWNER-RULES-IN-FORCE (owner, #1093 8020159812). Claude Code limits each hook
    output to 10,000 characters, so the role card and the two halves of the rules are separate entries."""
    card, rules = _load_settings()["hooks"]["SessionStart"]
    assert card["matcher"] == "*" and "session_start_hook.py" in card["hooks"][0]["command"]
    assert rules["matcher"] == "compact"
    for entry, args in zip(rules["hooks"], ("", " --rules-part 2"), strict=True):
        command = entry["command"]
        assert entry["timeout"] == 5
        assert command.endswith(f'python3 "$R/tools/sessions/seat_hook.py"{args} 2>/dev/null || true')
        assert command.index("test -f") < command.index("python3")

"""Static kit analysis: classify by invoked commands (R1), behaviour-kit stages (R2), every step heavy unless allowlisted (R3)."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.tools.host_queue_support import CFG, GOOD_KIT, REPO
from tools.sessions.host_queue import classify

STEP = "rpg_host_gate || exit 9\ntimeout {t} systemd-run --user --scope -p MemoryMax={m} -- {cmd}\n"


def kit(*steps: str) -> str:
    """Kit."""
    return ". /x/busy_gate.sh\n" + "".join(steps)


def step(cmd: str, t: str = "600", m: str = "2G") -> str:
    """Step."""
    return STEP.format(t=t, m=m, cmd=cmd)


def run(text: str, root: Path = REPO) -> classify.Analysis:
    """Run."""
    return classify.analyze(text, CFG, root)


def test_kit_3_shape_is_planner_path_even_with_probe_named_test_files() -> None:
    """Kit 3 shape is planner path even with probe named test files."""
    a = run(kit(step("python3 -B -m pytest tests/architecture/state_digest_probe.py tests/mechanic_scenarios -q")))
    assert a.rpg_reasons == [] and a.refusals == [] and a.planner_ok


@pytest.mark.parametrize("cmd", ["python3 tools/cell_probe.py --x", "python3 tools/hold_spy.py", "rpg_measure --run", "python3 -m rpg_measure.go"])
def test_rpg_probe_spy_and_measure_steps_are_rpg_only(cmd: str) -> None:
    """Rpg probe spy and measure steps are rpg only."""
    a = run(kit(step(cmd)))
    assert a.rpg_only and not a.planner_ok


def test_the_required_gate_word_does_not_mark_a_kit_as_measure() -> None:
    """The required gate word does not mark a kit as measure."""
    assert run(GOOD_KIT).rpg_reasons == []


def _behaviour(tmp: Path, config: str | None, flag: str | None = None) -> classify.Analysis:
    if config is not None:
        (tmp / "cfg.yaml").write_text(config, encoding="utf-8")
    arg = flag if flag is not None else "--config cfg.yaml"
    return run(kit(step(f"python3 tools/test_architecture/behaviour_kit/runner.py {arg}")), tmp)


def test_behaviour_kit_with_static_and_tests_stages_is_planner_path(tmp_path: Path) -> None:
    """Behaviour kit with static and tests stages is planner path."""
    assert _behaviour(tmp_path, "stages: [static, tests]\n").rpg_only is False


@pytest.mark.parametrize("config, flag", [("stages: [static, cells]\n", None), (None, "--config missing.yaml"), ("stages: [tests]\n", "--config $CFG"),
                                          ("not: a stages list\n", None), (None, "")])
def test_behaviour_kit_cells_missing_variable_or_unreadable_config_goes_to_rpg(tmp_path: Path, config: str | None, flag: str | None) -> None:
    """Behaviour kit cells missing variable or unreadable config goes to rpg."""
    assert _behaviour(tmp_path, config, flag).rpg_only is True


@pytest.mark.parametrize("cmd", ["uv run pytest tests/tools", "python -m pytest tests/tools", ".venv/bin/pytest tests/tools", "bash run_tests.sh"])
def test_every_python_form_and_bash_script_is_a_heavy_step_needing_scope_and_gate(cmd: str) -> None:
    """Every python form and bash script is a heavy step needing scope and gate."""
    a = run(kit(f"timeout 600 {cmd}\n"))
    assert any("MemoryMax" in r for r in a.refusals) and any("gate" in r for r in a.refusals)


def test_allowlisted_commands_need_no_scope() -> None:
    """Allowlisted commands need no scope."""
    a = run(kit("echo hi\ncp a b\nmkdir -p x\nsha256sum f\ngit rev-parse HEAD\n"))
    assert a.refusals == []


BWRAP = "bwrap --ro-bind / / --bind /w /w --setenv A b --die-with-parent"


def test_the_command_behind_bwrap_is_read_and_judged() -> None:
    """Bwrap is a wrapper: the reader judges what it runs."""
    assert run(kit(step(f"{BWRAP} -- python3 -B -m pytest tests/tools"))).planner_ok
    assert run(kit(step(f"{BWRAP} -- rpg_measure --run"))).rpg_only


@pytest.mark.parametrize("cmd", [f"{BWRAP} python3 -m pytest tests/tools", "bwrap --unknown x -- python3 -m pytest tests/tools",
                                 f"{BWRAP} -- $PY -m pytest tests/tools"])
def test_a_bwrap_step_that_cannot_be_read_is_refused(cmd: str) -> None:
    """No `--`, an unknown option or a variable command word."""
    assert run(kit(step(cmd))).refusals


@pytest.mark.parametrize("m, ok", [("2G", True), ("2048M", True), ("2147483648", True), ("1G", True), ("3G", False), ("infinity", False)])
def test_memory_max_forms(m: str, ok: bool) -> None:
    """Memory max forms."""
    a = run(kit(step("pytest tests/tools", m=m)))
    assert (a.refusals == []) is ok


@pytest.mark.parametrize("t, ok", [("3600", True), ("60m", True), ("1h", True), ("61m", False), ("2h", False)])
def test_timeout_forms(t: str, ok: bool) -> None:
    """Timeout forms."""
    assert (run(kit(step("pytest tests/tools", t=t))).refusals == []) is ok


def test_timeout_with_kill_after_is_parsed() -> None:
    """Timeout with kill after is parsed."""
    text = kit("rpg_host_gate || exit 9\ntimeout -k 10 600 systemd-run --user --scope -p MemoryMax=2G -- pytest tests/tools\n")
    assert run(text).refusals == []


def test_sum_rule_and_a_step_without_timeout() -> None:
    """Sum rule and a step without timeout."""
    assert run(kit(step("pytest a", t="30m"), step("pytest b", t="31m"))).refusals
    assert run(kit(step("pytest a", t="30m"), step("pytest b", t="29m"))).refusals == []
    no_timeout = kit("rpg_host_gate || exit 9\nsystemd-run --user --scope -p MemoryMax=2G -- pytest tests/tools\n")
    assert any("timeout" in r for r in run(no_timeout).refusals)


def test_top_level_timeout_wrapping_the_whole_job() -> None:
    """Top level timeout wrapping the whole job."""
    text = 'exec timeout 3000 bash "$0"\n' + kit("rpg_host_gate || exit 9\nsystemd-run --user --scope -p MemoryMax=2G -- pytest tests/tools\n")
    a = run(text)
    assert a.top_level_cap_s == 3000 and a.refusals == []
    assert run(text.replace("3000", "7200")).refusals


@pytest.mark.parametrize("text", ["rpg_host_gate\ntimeout $T systemd-run --scope -p MemoryMax=2G -- pytest x\n",
                                  "rpg_host_gate\ntimeout 60 systemd-run --scope -p MemoryMax=$M -- pytest x\n",
                                  "source ./limits.sh\n", "x=$(date)\n", "$CMD tests\n"])
def test_variables_sourced_files_and_substitution_are_refused(text: str) -> None:
    """Variables sourced files and substitution are refused."""
    assert run(kit(text)).refusals


def test_a_step_in_a_loop_needs_the_top_level_cap() -> None:
    """A step in a loop needs the top level cap."""
    text = kit("for d in a b; do\nrpg_host_gate || exit 9\ntimeout 600 systemd-run --scope -p MemoryMax=2G -- pytest $d\ndone\n")
    assert any("loop" in r for r in run(text).refusals)


def test_rpg_light_counts_as_scoped_and_gated() -> None:
    """Rpg light counts as scoped and gated."""
    assert run(kit("PY=python3 rpg_light.sh /tree tests/tools\n")).refusals == []


def test_a_for_header_with_command_substitution_is_refused() -> None:
    """The word list of a for header can run a command; it is refused, never skipped."""
    text = kit("for f in $(pytest --collect-only -q x); do\nrpg_host_gate || exit 9\ntimeout 60 systemd-run --scope -p MemoryMax=2G -- true\ndone\n")
    assert any("command substitution" in r for r in run(text).refusals)


def test_a_one_line_for_loop_still_scans_its_do_body() -> None:
    """Skipping the for header must not drop the body on the same line."""
    a = run(kit("for x in a b; do rpg_host_gate || exit 9; pytest tests/tools; done\n"))
    assert any(s.words[0] == "pytest" and s.heavy for s in a.steps)
    assert any("MemoryMax" in r for r in a.refusals)


@pytest.mark.parametrize("cmd", ["python3 -B -m pytest tests/tools 2>&1 < /dev/null", "python3 -B -m pytest tests/tools 2>&1",
                                 "python3 -B -m pytest tests/tools &>/dev/null", "python3 -B -m pytest tests/tools <&- >&2"])
def test_an_ampersand_that_belongs_to_a_redirection_does_not_split_the_step(cmd: str) -> None:
    """An ampersand that belongs to a redirection does not split the step."""
    a = run(kit(step(cmd)))
    assert a.refusals == [] and len([s for s in a.steps if s.heavy]) == 1


@pytest.mark.parametrize("line", ["true && pytest x", "true & pytest x", "true 2>&1& pytest x", "true 2>&1 && pytest x", "echo a\\>& pytest x"])
def test_an_ampersand_that_separates_commands_still_splits(line: str) -> None:
    """An ampersand that separates commands still splits."""
    assert any("MemoryMax" in r for r in run(kit(line + "\n")).refusals)


@pytest.mark.parametrize("line", ["&>/tmp/echo pytest x", ">&/tmp/echo pytest x", ">/tmp/echo pytest x"])
def test_a_redirection_in_the_command_position_never_passes_as_the_file_name(line: str) -> None:
    """A redirection in the command position never passes as the file name."""
    assert run(kit(line + "\n")).refusals


@pytest.mark.parametrize("line", ['git -C "$W" rev-parse HEAD', "git -C $W status", "git -C /some/tree log -1", 'git --no-pager -C "$W" diff'])
def test_the_git_allow_list_applies_to_the_subcommand_after_dash_c_directory(line: str) -> None:
    """The git allow list applies to the subcommand after -C <dir>."""
    a = run(kit(line + "\n"))
    assert a.refusals == [] and a.steps == []


@pytest.mark.parametrize("where", ['"$W"', "$W", "/some/tree"])
@pytest.mark.parametrize("sub", ["push", "checkout"])
def test_push_and_checkout_after_dash_c_directory_are_still_refused(where: str, sub: str) -> None:
    """Push and checkout after -C <dir> are still refused."""
    a = run(kit(f"git -C {where} {sub} origin x\n"))
    assert any("MemoryMax" in r for r in a.refusals) and any("gate" in r for r in a.refusals)


@pytest.mark.parametrize("line", ['git -C "$W"', "git -c core.fsmonitor=x status", 'git -C "$W" -c a.b=c log', "git -C log push"])
def test_other_git_forms_stay_heavy(line: str) -> None:
    """Other git forms stay heavy."""
    assert run(kit(line + "\n")).refusals


SIM_COMMANDS = ["python -m src cli", "python -m src sweep", "python -m src serve", "python src/__main__.py cli",
                "env -i A=1 python -m src.simulation_quality.x", "env -u V python tools/evaluate_simq.py", "nice -n 10 python tools/evaluate_simq.py",
                "stdbuf -oL python tools/evaluate_simq.py", "python -X dev tools/evaluate_simq.py", "uv run python tools/evaluate_simq.py"]


@pytest.mark.parametrize("cmd", SIM_COMMANDS)
def test_a_simulation_step_with_limits_and_gate_is_rpg_only(cmd: str) -> None:
    """A simulation step with limits and gate is rpg only."""
    a = run(kit(step(cmd)))
    assert a.rpg_only and not a.planner_ok


@pytest.mark.parametrize("cmd", ["/usr/bin/env -i python -m src cli", "python -Wignore -Xdev -Bm src cli", "python -msrc cli",
                                 "uv run --with x python -X dev -m src cli", "uv run -m src cli", "uv run src/__main__.py cli",
                                 "env --unset=V -C /tmp -- python -m src cli", "nice -10 python -m src cli", "stdbuf -o L python -m src cli",
                                 'python "$W/src/__main__.py" cli', "python tools/x.py -m rpg_measure"])
def test_other_spellings_of_a_simulation_step_are_rpg_only(cmd: str) -> None:
    """Other spellings of a simulation step are rpg only."""
    assert run(kit(step(cmd))).rpg_only


@pytest.mark.parametrize("cmd", ['env -S "python -m src cli"', "env --split-string=x python x.py", "env -v python x.py", "nice --foo python x.py",
                                 "stdbuf -x python x.py", "setsid -w python x.py", "command -v python", "env -u", "-i python -m pytest"])
def test_an_unknown_wrapper_option_or_an_option_as_the_command_word_is_refused(cmd: str) -> None:
    """An unknown wrapper option or an option as the command word is refused."""
    refusals = run(kit(step(cmd))).refusals
    assert any("unparsable wrapper" in r or "command word is an option" in r for r in refusals)


@pytest.mark.parametrize("target", ["tests/tools -q", "tests/tools/test_simq_scoring.py -q", 'tests/tools -m "not slow"'])
def test_a_plain_test_kit_under_env_i_passes_with_its_timeout_read(target: str) -> None:
    """A plain test kit under env -i passes with its timeout read."""
    line = f"env -i HOME=/h PATH=/usr/bin timeout 300 systemd-run --user --scope -p MemoryMax=2G -- python -m pytest {target}\n"
    a = run(kit("rpg_host_gate || exit 9\n" + line))
    assert a.planner_ok and [s.timeout_s for s in a.steps if s.heavy] == [300]


def test_env_i_without_a_scope_still_needs_the_memory_limit() -> None:
    """env -i without a scope still needs the memory limit, and no false `no timeout` is reported."""
    refusals = run(kit("rpg_host_gate || exit 9\nenv -i PATH=/usr/bin timeout 300 python -m pytest tests/tools\n")).refusals
    assert len(refusals) == 1 and "MemoryMax" in refusals[0]


UNREAD = ["ionice -c3 python -m src cli", "taskset -c 0 python -m src cli", "nohup python -m src cli", "xargs python -m src cli",
          "flock /l python -m src cli", "time python -m src cli", "coverage run -m src cli", "pypy3 -m src cli", "pypy3 -msrc cli",
          "nohup pytest tests/tools", "ionice -c3 /x/bin/uv run python x.py"]


@pytest.mark.parametrize("cmd", UNREAD)
def test_a_heavy_step_behind_a_command_the_check_does_not_read_is_refused(cmd: str) -> None:
    """A heavy step behind a command the check does not read is refused."""
    assert any("was not read" in r for r in run(kit(step(cmd))).refusals)


def test_a_systemd_run_option_with_a_separate_value_does_not_hide_the_step() -> None:
    """A systemd-run option with a separate value does not hide the step."""
    line = "timeout 600 systemd-run --user --scope -p MemoryMax=2G --unit x python -m src cli\n"
    assert any("behind `x`" in r for r in run(kit("rpg_host_gate || exit 9\n" + line)).refusals)


@pytest.mark.parametrize("cmd", ["/usr/bin/timeout 300 python -m src cli", "/usr/bin/env -i /usr/bin/timeout 300 python -m src cli"])
def test_timeout_named_by_its_system_path_is_stripped(cmd: str) -> None:
    """Timeout named by its system path is stripped."""
    assert run(kit(step(cmd))).rpg_only


def test_systemd_run_named_by_its_system_path_counts_as_the_scope() -> None:
    """Systemd-run named by its system path counts as the scope."""
    line = "/usr/bin/timeout 600 /usr/bin/systemd-run --user --scope -p MemoryMax=2G -- python -m pytest tests/tools\n"
    assert run(kit("rpg_host_gate || exit 9\n" + line)).planner_ok


@pytest.mark.parametrize("cmd", ["mypy --python-executable /x/bin/python src", "ruff check tools/python", "python -m pytest tests/tools -k python",
                                 "coverage report", "grep -m 1 python log.txt"])
def test_words_after_a_read_or_allowed_command_are_not_taken_for_a_hidden_step(cmd: str) -> None:
    """Words after a read or allowed command are not taken for a hidden step."""
    assert run(kit(step(cmd))).planner_ok

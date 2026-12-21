"""The behaviour kit's job renderer: one tracked template, a golden render for fixed params, ``--check`` on a clean render and on a one-character edit, and the render's refusals."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from tools.test_architecture.behaviour_kit import cli, job

GOLDEN = Path(__file__).parent / "fixtures" / "behaviour_kit" / "job" / "kit.golden.sh"
PARAMS = {
    "base": "a" * 40,
    "head": "b" * 40,
    "kit_head": "c" * 40,
    "stages": ["tests"],
    "roots": [],
    "repo": "/srv/repo",
    "python": "/srv/venv/bin/python",
    "job_dir": "/srv/jobs/q1",
    "host_gate": "/srv/lib/busy_gate.sh",
}


def test_the_render_of_fixed_params_is_the_golden_file():
    assert job.render(PARAMS) == GOLDEN.read_text(encoding="utf-8")


def test_the_template_names_no_host_path():
    text = job.TEMPLATE.read_text(encoding="utf-8")
    assert "/mnt/" not in text and "/home/" not in text


def test_a_render_passes_bash_n_also_for_a_path_with_a_space_and_a_quote(tmp_path):
    params = {**PARAMS, "job_dir": "/srv/my jobs/it's q1", "roots": ["tests/unit/a", "tests/unit/b"], "stages": ["static", "tests"]}
    script = tmp_path / "kit.sh"
    script.write_text(job.render(params), encoding="utf-8")
    assert subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True).returncode == 0
    assert "'/srv/my jobs/it'\"'\"'s q1'" in script.read_text(encoding="utf-8")


def test_the_first_lines_print_the_template_and_params_sha():
    first = job.render(PARAMS).splitlines()
    assert any(l.startswith("# template sha256: ") for l in first[:5]) and any(l.startswith("# params sha256:") for l in first[:5])


def test_check_passes_on_a_clean_render_and_names_its_template(tmp_path):
    job.write(PARAMS, tmp_path)
    rc, text = job.check(tmp_path, "deadbeef")
    assert rc == 0 and str(job.TEMPLATE) in text and "tree HEAD deadbeef" in text


def test_check_fails_on_a_one_character_edit_with_a_diff(tmp_path):
    kit, _ = job.write(PARAMS, tmp_path)
    kit.write_text(kit.read_text().replace("-B -m", "-m", 1), encoding="utf-8")
    rc, text = job.check(tmp_path)
    assert rc == 1 and "kit.sh differs from a fresh render" in text and text.count("\n-") >= 1


def test_check_fails_when_params_json_was_edited_or_the_template_recorded_is_stale(tmp_path):
    job.write(PARAMS, tmp_path)
    meta = tmp_path / job.PARAMS_NAME
    data = json.loads(meta.read_text())
    meta.write_text(json.dumps({**data, "base": "d" * 40}), encoding="utf-8")
    rc, text = job.check(tmp_path)
    assert rc == 1 and "params.json was edited" in text
    meta.write_text(json.dumps({**data, "template_sha256": "0" * 64}), encoding="utf-8")
    rc, text = job.check(tmp_path)
    assert rc == 1 and "template drift" in text


def test_check_reports_missing_or_unrenderable_files(tmp_path):
    assert job.check(tmp_path)[0] == 2
    job.write(PARAMS, tmp_path)
    (tmp_path / job.PARAMS_NAME).write_text("not json", encoding="utf-8")
    assert job.check(tmp_path)[0] == 2


@pytest.mark.parametrize(
    "mutate,needle",
    [
        (lambda p: p.pop("base"), "missing param"),
        (lambda p: p.update(extra="x"), "unknown param"),
        (lambda p: p.update(base="abc"), "base: must be a full 40-hex sha"),
        (lambda p: p.update(kit_head="X" * 40), "kit_head"),
        (lambda p: p.update(repo="relative/path"), "repo: must be an absolute path"),
        (lambda p: p.update(stages=[]), "stages: must not be empty"),
        (lambda p: p.update(stages=["nope"]), "unknown stage"),
        (lambda p: p.update(roots=["a b"]), "roots"),
        (lambda p: p.update(python="/x\n/y"), "python"),
    ],
)
def test_the_render_refuses_a_bad_param_naming_it(mutate, needle):
    params = {**PARAMS, "stages": list(PARAMS["stages"]), "roots": list(PARAMS["roots"])}
    mutate(params)
    with pytest.raises(job.JobError, match=needle):
        job.render(params)


def test_a_leftover_placeholder_or_a_placeholder_with_no_param_fails():
    with pytest.raises(job.JobError, match="no param: NOPE"):
        job.render(PARAMS, template=b"echo @@NOPE@@\n")
    with pytest.raises(job.JobError, match="left over"):
        job.render({**PARAMS, "job_dir": "/srv/@@BASE@@"})  # a value that carries placeholder text must not slip through


def test_the_cli_job_subcommand_writes_and_checks(tmp_path, capsys):
    out = tmp_path / "q1"
    argv = ["job", "--base", PARAMS["base"], "--head", PARAMS["head"], "--kit-head", PARAMS["kit_head"], "--stages", "tests", "--out-dir", str(out), "--repo", PARAMS["repo"], "--python", PARAMS["python"], "--host-gate", PARAMS["host_gate"]]
    assert cli.main(argv) == 0
    assert json.loads((out / "params.json").read_text())["job_dir"] == str(out.resolve())
    assert cli.main(["job", "--check", str(out)]) == 0
    (out / "kit.sh").write_text((out / "kit.sh").read_text() + "# x\n")
    assert cli.main(["job", "--check", str(out)]) == 1
    assert cli.main(["job", "--base", PARAMS["base"]]) == 2  # a missing flag is a usage error
    assert "missing" in capsys.readouterr().err


def test_a_render_of_kit_3s_q131_params_holds_every_guard_line_of_its_hand_written_kit_v2():
    """CI stand-in for AC2: q131's parameters (the change 9b06ac052 under the kit head 1e713c457, tests stage only) render with each guard kit.v2.sh carried by hand."""
    params = {
        **PARAMS,
        "base": "af2de310a37f4b6bca96f8dec5d095e021af2a2d",
        "head": "9b06ac052058ce09dff97d4a5366eb66c0259313",
        "kit_head": "1e713c457de5e66cd64f3cdbe7cd71b6d206752b",
        "stages": ["tests"],
    }
    text = job.render(params)
    for guard in (
        'HEAD_WANT',  # the HEAD_WANT check
        'git -C "$REPO" worktree add --detach "$SRC" "$KIT_HEAD"',  # a detached worktree at the kit head
        "trap 'git -C \"$REPO\" worktree remove --force",  # removed on exit
        'test "$(git rev-parse HEAD)" = "$KIT_HEAD"',  # the head check
        'assert list(cfg.stages) == sys.argv[2].split()',  # the stages assert (yaml-built, not sed)
        'qid=$(basename "$(dirname "$(readlink -f "$0")")"); [[ $qid =~ ^q[0-9]+$ ]] || qid=unknown',
        'BEHAVIOUR_KIT_HOST_SLOT_ID="queue $qid"',
        "rpg_host_gate",  # the busy gate, before the kit
        "gate kit",
        '/usr/bin/time -v -o "$B/time.out"',
        '"$PY" -B -m tools.test_architecture.behaviour_kit run',
        'echo "kit_rc=$rc" | tee "$B/kit.rc"',
        "HOST JOB ENDED rc=",
    ):
        assert guard in text, guard

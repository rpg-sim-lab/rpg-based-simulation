"""The behaviour kit's job renderer: one tracked template, a golden render for fixed params, ``--check`` on a clean render and on a one-character edit, and the render's refusals."""
from __future__ import annotations

import json
import os
import re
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


def _run_job(tmp_path, job_dir: Path, path_prefix: str = "") -> "subprocess.CompletedProcess[str]":
    gate = tmp_path / "gate.sh"
    gate.write_text("rpg_host_gate() { return 0; }\n", encoding="utf-8")
    script = tmp_path / "kit.sh"
    script.write_text(job.render({**PARAMS, "job_dir": str(job_dir), "host_gate": str(gate), "repo": str(tmp_path)}), encoding="utf-8")
    env = {**os.environ, "PATH": path_prefix + os.environ["PATH"]}
    env.pop("HEAD_WANT", None)
    return subprocess.run(["bash", str(script)], capture_output=True, text=True, env=env, timeout=30)


def test_a_job_directory_that_cannot_be_made_exits_70_with_the_end_line(tmp_path):
    (tmp_path / "blocker").write_text("a file, not a directory", encoding="utf-8")
    res = _run_job(tmp_path, tmp_path / "blocker" / "job")
    assert res.returncode == 70 and res.stdout.splitlines()[-1] == "HOST JOB ENDED rc=70"


def test_a_kit_worktree_that_cannot_be_entered_exits_72_with_the_end_line(tmp_path):
    fake_git = tmp_path / "bin" / "git"
    fake_git.parent.mkdir()
    fake_git.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")  # "worktree add" succeeds and makes nothing
    fake_git.chmod(0o755)
    res = _run_job(tmp_path, tmp_path / "job", f"{fake_git.parent}{os.pathsep}")
    assert res.returncode == 72 and res.stdout.splitlines()[-1] == "HOST JOB ENDED rc=72"


def test_every_exit_of_a_rendered_job_prints_the_end_line():
    lines = job.render({**PARAMS, "stages": ["cells"], **ONE_CELL}).splitlines()
    exits = [n for n, line in enumerate(lines) if re.search(r"\bexit (\d+|\$rc)\b", line)]
    assert exits and all("HOST JOB ENDED" in lines[n] or "HOST JOB ENDED" in lines[n - 1] for n in exits), [lines[n] for n in exits]


# ------------------------------------------------------------------------------------------------------------ cells overrides (optional)
OLD_BODY_SHA = "245aecd4befde5584bef36c9b6f46c70173ddee40a4d23bc2de50e63e3ecf8e9"  # the no-override render minus its four sha header lines (re-pinned when a restarted job began to keep the earlier kit.out and time.out)
SHA_LINES = __import__("re").compile(r'^(# template sha256:|# params sha256:|echo "template sha256|echo "params sha256).*\n', __import__("re").M)
ONE_CELL = {"worlds": ["crowded_frontier"], "seeds": [42], "ticks": 1000, "spies": []}


def test_a_render_without_overrides_is_the_old_render_but_for_its_four_sha_lines():
    import hashlib

    text = job.render(PARAMS)
    assert hashlib.sha256(SHA_LINES.sub("", text).encode()).hexdigest() == OLD_BODY_SHA
    assert "overrides" not in text and "OVERRIDE" not in text


def test_an_override_render_records_and_applies_the_overrides_and_params_json_holds_them(tmp_path):
    params = {**PARAMS, "stages": ["cells"], **ONE_CELL}
    text = job.render(params)
    assert 'echo cells overrides ' in text and '"seeds": [42]' in text and "overrides.json" in text and "OVERRIDE" not in text
    assert text.index("overrides.json") < text.index("config assert failed")  # applied before the config is asserted
    job.write(params, tmp_path)
    assert json.loads((tmp_path / job.PARAMS_NAME).read_text(encoding="utf-8"))["ticks"] == 1000
    assert job.check(tmp_path)[0] == 0


def test_the_override_changes_the_params_sha_and_a_no_override_params_sha_is_unchanged():
    assert job.params_sha(job.validate(PARAMS)) == job.params_sha(PARAMS)
    assert job.params_sha(job.validate({**PARAMS, **ONE_CELL})) != job.params_sha(PARAMS)


@pytest.mark.parametrize("override, needle", [
    ({"worlds": ["nowhere"]}, "unknown world"),
    ({"worlds": "crowded_frontier"}, "worlds: must be a list"),
    ({"seeds": [0.5]}, "seeds: must be a list of integers"),
    ({"seeds": []}, "cells.seeds"),
    ({"ticks": 0}, "ticks: must be a positive integer"),
    ({"ticks": True}, "ticks: must be a positive integer"),
    ({"spies": ["no_such_spy"]}, "unknown spy"),
    ({"spies": ["state_hash"]}, "always on"),
])
def test_a_bad_override_is_refused_before_any_host_work(override, needle):
    with pytest.raises(job.JobError, match=needle):
        job.render({**PARAMS, **override})


def test_the_cli_overrides_reach_params_json_and_a_bad_seed_is_refused(tmp_path, capsys):
    base = ["job", "--base", "a" * 40, "--head", "b" * 40, "--kit-head", "c" * 40, "--stages", "cells", "--repo", "/srv/repo", "--python", "/srv/py", "--host-gate", "/srv/gate.sh", "--out-dir", str(tmp_path)]
    assert cli.main([*base, "--worlds", "crowded_frontier", "--seeds", "42", "--ticks", "1000"]) == 0
    assert json.loads((tmp_path / job.PARAMS_NAME).read_text(encoding="utf-8"))["seeds"] == [42]
    assert cli.main([*base, "--seeds", "x"]) == 2 and "--seeds must be integers" in capsys.readouterr().err


def test_a_cells_job_renders_pins_into_params_json_the_params_sha_and_the_job_config(tmp_path):
    import hashlib

    from tools.rpg_measure.behaviour_probes import spies as spy_lib

    # its own repo: the host kit runs this file in a `git archive` extract, which has no .git
    repo = tmp_path / "repo"
    repo.mkdir()
    for cmd in (["init", "-q"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "x"]):
        subprocess.run(["git", "-C", str(repo), *cmd], check=True, capture_output=True)
    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    base = ["job", "--base", "a" * 40, "--head", head, "--kit-head", "c" * 40, "--repo", str(repo), "--python", "/srv/py", "--host-gate", "/srv/gate.sh"]
    assert cli.main([*base, "--stages", "cells", "--out-dir", str(tmp_path / "c")]) == 0
    doc = json.loads((tmp_path / "c" / job.PARAMS_NAME).read_text(encoding="utf-8"))
    assert doc["pins"]["state_hash"]["spy_file"] == hashlib.sha256((spy_lib.HERE / "state_hash.py").read_bytes()).hexdigest()
    assert '"pins"' in (tmp_path / "c" / job.KIT_NAME).read_text(encoding="utf-8") and doc["params_sha256"] == job.params_sha({k: v for k, v in doc.items() if not k.endswith("_sha256")})
    assert job.check(tmp_path / "c")[0] == 0
    assert cli.main([*base, "--stages", "tests", "--out-dir", str(tmp_path / "t")]) == 0
    assert "pins" not in json.loads((tmp_path / "t" / job.PARAMS_NAME).read_text(encoding="utf-8"))


def test_pins_are_a_mapping_and_a_malformed_one_is_refused_at_render():
    with pytest.raises(job.JobError, match="pins: must be a mapping"):
        job.render({**PARAMS, "pins": ["x"]})
    with pytest.raises(job.JobError, match="cells.pins"):
        job.render({**PARAMS, "pins": {"state_hash": {"spy_file": "a"}}})


def test_the_new_cells_settings_reach_params_json_and_the_override_step(tmp_path):
    base = ["job", "--base", "a" * 40, "--head", "b" * 40, "--kit-head", "c" * 40, "--stages", "tests", "--repo", "/srv/repo", "--python", "/srv/py", "--host-gate", "/srv/gate.sh", "--out-dir", str(tmp_path)]
    assert cli.main([*base, "--hash-every", "1", "--twin-all", "--recording", "off", "--cause-record", "on"]) == 0
    doc = json.loads((tmp_path / job.PARAMS_NAME).read_text(encoding="utf-8"))
    assert (doc["hash_every"], doc["twin_all"], doc["recording"], doc["cause_record"]) == (1, True, "off", "on")
    assert '"recording": "off"' in (tmp_path / job.KIT_NAME).read_text(encoding="utf-8") and job.check(tmp_path)[0] == 0


@pytest.mark.parametrize("override, needle", [
    ({"hash_every": 0}, "hash_every: must be a positive integer"),
    ({"hash_every": 7201}, "larger than ticks"),
    ({"hash_every": 100, "ticks": 50}, "larger than ticks"),
    ({"twin_all": "yes"}, "twin_all: must be true or false"),
    ({"recording": "maybe"}, "recording: must be on or off"),
    ({"cause_record": True}, "cause_record: must be on or off"),
])
def test_a_bad_new_setting_is_refused_at_render(override, needle):
    with pytest.raises(job.JobError, match=needle):
        job.render({**PARAMS, **override})


def test_a_restarted_job_keeps_the_earlier_kit_out_and_time_out(tmp_path):
    text = job.render(PARAMS)
    block = text[text.index("for f in kit.out time.out; do"):]
    block = block[:block.index("\ndone\n") + len("\ndone\n")]
    for attempt in ("first", "second", "third"):
        subprocess.run(["bash", "-uc", block], env={**os.environ, "B": str(tmp_path)}, check=True)
        (tmp_path / "kit.out").write_text(attempt, encoding="utf-8")
    assert [(tmp_path / n).read_text(encoding="utf-8") for n in ("kit.out.1", "kit.out.2", "kit.out")] == ["first", "second", "third"]
    assert text.index("for f in kit.out time.out") > text.index("gate kit")  # a busy restart moves nothing

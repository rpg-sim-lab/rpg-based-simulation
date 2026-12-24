"""``behaviour_kit job``: render one host job script (``kit.sh``) and its ``params.json`` from the single tracked template, and check a rendered job on disk.

A kit review is then "template sha + params.json + ``job --check <dir>``": every guard lives once in ``templates/host_job.sh.tmpl``; a hand edit of ``kit.sh`` is a non-empty diff.
Host paths are params (flags or env), never template text. ``base`` and ``head`` are the change under test; ``kit_head`` is the kit code that runs (the queue's HEAD_WANT).
"""
from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import yaml

from tools.test_architecture.behaviour_kit import config as config_mod

TEMPLATE = Path(__file__).with_name("templates") / "host_job.sh.tmpl"
KIT_NAME, PARAMS_NAME = "kit.sh", "params.json"
SCALARS = ("base", "head", "kit_head", "repo", "python", "job_dir", "host_gate")
LISTS = ("stages", "roots")
# Optional cells overrides of default.yaml. Absent means "as the default"; an absent key leaves the render and the params sha exactly as they were before these existed.
OPTIONAL = ("worlds", "seeds", "ticks", "spies", "pins", "hash_every", "twin_all", "recording", "cause_record")  # pins are rendered by `main` from the spy files and the head commit, never typed
PARAM_NAMES = frozenset(SCALARS + LISTS)
OVERRIDE_MARK = "@@OVERRIDE_STEP@@"
SHA = re.compile(r"^[0-9a-f]{40}$")
PLACEHOLDER = re.compile(r"@@([A-Z_]+)@@")
ENV = {"repo": "BEHAVIOUR_KIT_REPO", "python": "BEHAVIOUR_KIT_PYTHON", "host_gate": "BEHAVIOUR_KIT_HOST_GATE"}


class JobError(ValueError):
    """The params are not valid, or the template and params do not render; the message names the param."""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def params_sha(params: Mapping[str, Any]) -> str:
    return sha256_bytes(json.dumps(params, sort_keys=True, separators=(",", ":")).encode("utf-8"))


def validate(params: Mapping[str, Any]) -> Dict[str, Any]:
    """Exactly the known params, each of the right shape. Returns a normalized copy."""
    unknown, missing = sorted(set(params) - PARAM_NAMES - set(OPTIONAL)), sorted(PARAM_NAMES - set(params))
    if unknown:
        raise JobError(f"unknown param(s): {', '.join(unknown)}")
    if missing:
        raise JobError(f"missing param(s): {', '.join(missing)}")
    out: Dict[str, Any] = {}
    for key in SCALARS:
        value = params[key]
        if not isinstance(value, str) or not value.strip() or "\n" in value or "\x00" in value:
            raise JobError(f"{key}: must be a non-empty one-line string")
        out[key] = value
    for key in ("base", "head", "kit_head"):
        if not SHA.match(out[key]):
            raise JobError(f"{key}: must be a full 40-hex sha")
    for key in ("repo", "python", "job_dir", "host_gate"):
        if not out[key].startswith("/"):
            raise JobError(f"{key}: must be an absolute path")
    for key in LISTS:
        value = params[key]
        if not isinstance(value, list) or any(not isinstance(v, str) or not v.strip() or re.search(r"\s", v) for v in value):
            raise JobError(f"{key}: must be a list of non-empty strings without whitespace")
        out[key] = list(value)
    if not out["stages"]:
        raise JobError("stages: must not be empty")
    bad = [s for s in out["stages"] if s not in config_mod.KNOWN_STAGES]
    if bad:
        raise JobError(f"stages: unknown stage(s) {', '.join(bad)}; known: {', '.join(config_mod.KNOWN_STAGES)}")
    out.update(_overrides(params))
    return out


def _overrides(params: Mapping[str, Any]) -> Dict[str, Any]:
    """The optional cells overrides, validated through the config layer itself (the same validators ``default.yaml`` goes through), so a bad value refuses at render time."""
    given = {k: params[k] for k in OPTIONAL if k in params and params[k] is not None}
    if not given:
        return {}
    raw = yaml.safe_load(config_mod.DEFAULT_CONFIG.read_text(encoding="utf-8"))
    default_worlds = tuple(raw["cells"]["worlds"])
    for key, value in given.items():
        if key == "pins":
            if not isinstance(value, dict):
                raise JobError("pins: must be a mapping of spy name to its pins")
        elif key in ("ticks", "hash_every"):
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise JobError(f"{key}: must be a positive integer")
        elif key == "twin_all":
            if not isinstance(value, bool):
                raise JobError("twin_all: must be true or false")
        elif key in ("recording", "cause_record"):
            if value not in ("on", "off"):
                raise JobError(f"{key}: must be on or off")
        elif not isinstance(value, list) or any(isinstance(v, bool) or not isinstance(v, int if key == "seeds" else str) for v in value):
            raise JobError(f"{key}: must be a list of {'integers' if key == 'seeds' else 'strings'}")
    bad = [w for w in given.get("worlds", []) if w not in default_worlds]
    if bad:
        raise JobError(f"worlds: unknown world(s) {', '.join(bad)}; known: {', '.join(default_worlds)}")
    raw["cells"].update(given)
    if "hash_every" in given and given["hash_every"] > raw["cells"]["ticks"]:
        raise JobError(f"hash_every: {given['hash_every']} is larger than ticks {raw['cells']['ticks']}")
    try:
        config_mod.parse(yaml.safe_dump(raw, sort_keys=False))
    except config_mod.ConfigError as exc:
        raise JobError(str(exc)) from exc
    return {k: (list(v) if isinstance(v, list) else v) for k, v in given.items()}


def render_pins(spies: Sequence[str], repo: str, head: str) -> Dict[str, Any]:
    """Pins for ``state_hash`` and each listed spy: the spy file from the kit's own tree, each patch-target module as it is in the ``head`` commit."""
    from tools.rpg_measure.behaviour_probes import spies as spy_lib
    from tools.test_architecture.behaviour_kit import spy_pins

    read = spy_pins.git_reader(Path(repo), head)
    try:
        return {n: spy_pins.pin_with(read, d.path, d.patch_targets, spy_lib.pinned_extras(d)) for n in (spy_lib.BUILTIN, *spies) for d in [spy_lib.load(n)]}
    except spy_lib.SpyError as exc:
        raise JobError(f"pins: {exc}") from exc


def override_step(p: Mapping[str, Any]) -> str:
    """The one extra script step for a job that overrides the cell matrix: it records the overrides, then sets them on the job config (config.load validates them again)."""
    over = {k: p[k] for k in OPTIONAL if k in p}
    if not over:
        return ""
    text = json.dumps(over, sort_keys=True)
    return (
        f"echo cells overrides {shlex.quote(text)}\n"
        f"printf '%s\\n' {shlex.quote(text)} > \"$B/overrides.json\"\n"
        "\"$PY\" -B - \"$CONFIG\" \"$B/overrides.json\" <<'PYEOF' || { echo \"override build failed\"; echo \"HOST JOB ENDED rc=75\"; exit 75; }\n"
        "import json\nimport sys\nimport yaml\n"
        "raw = yaml.safe_load(open(sys.argv[1], encoding=\"utf-8\"))\n"
        "raw[\"cells\"].update(json.load(open(sys.argv[2], encoding=\"utf-8\")))\n"
        "open(sys.argv[1], \"w\", encoding=\"utf-8\").write(yaml.safe_dump(raw, sort_keys=False))\n"
        "PYEOF\n"
    )


def render(params: Mapping[str, Any], template: Optional[bytes] = None) -> str:
    """The kit.sh text. Fails on an unknown or missing param and on any placeholder left over; every value goes in through ``shlex.quote``."""
    p = validate(params)
    raw = TEMPLATE.read_bytes() if template is None else template
    values = {k.upper(): shlex.quote(p[k]) for k in SCALARS}
    values.update({k.upper(): shlex.quote(" ".join(p[k])) for k in LISTS})
    values["TEMPLATE_SHA"], values["PARAMS_SHA"] = sha256_bytes(raw), params_sha(p)
    text = raw.decode("utf-8")
    names = set(PLACEHOLDER.findall(text)) - {"OVERRIDE_STEP"}
    if names - set(values):
        raise JobError(f"the template names placeholder(s) with no param: {', '.join(sorted(names - set(values)))}")
    step = override_step(p)
    text = text.replace(OVERRIDE_MARK + "\n", step)  # a line of its own: no overrides drops the line, so the render is the old one
    names = set(PLACEHOLDER.findall(text))
    out = PLACEHOLDER.sub(lambda m: values[m.group(1)], text)
    left = PLACEHOLDER.findall(out)
    if left:
        raise JobError(f"placeholder(s) left over after rendering: {', '.join(sorted(set(left)))}")
    return out


def write(params: Mapping[str, Any], out_dir: Path) -> Tuple[Path, Path]:
    text = render(params)
    out_dir.mkdir(parents=True, exist_ok=True)
    kit, meta = out_dir / KIT_NAME, out_dir / PARAMS_NAME
    kit.write_text(text, encoding="utf-8")
    kit.chmod(0o755)
    meta.write_text(json.dumps({**validate(params), "template_sha256": sha256_bytes(TEMPLATE.read_bytes()), "params_sha256": params_sha(validate(params))}, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return kit, meta


def check(job_dir: Path, tree_head: str = "unknown") -> Tuple[int, str]:
    """Re-render from ``params.json`` and compare with ``kit.sh`` on disk. rc 0 identical, 1 a difference (or template drift), 2 unreadable files. The text says which template was used."""
    kit, meta = job_dir / KIT_NAME, job_dir / PARAMS_NAME
    if not kit.is_file() or not meta.is_file():
        return 2, f"job --check: {job_dir} needs both {KIT_NAME} and {PARAMS_NAME}\n"
    try:
        recorded = json.loads(meta.read_text(encoding="utf-8"))
        recorded_template = recorded.pop("template_sha256", None)
        recorded_params = recorded.pop("params_sha256", None)
        fresh = render(recorded)
    except (ValueError, OSError) as exc:  # JobError is a ValueError
        return 2, f"job --check: params.json does not render: {exc}\n"
    template_sha = sha256_bytes(TEMPLATE.read_bytes())
    lines = [f"job --check: template {TEMPLATE} sha256 {template_sha}; tree HEAD {tree_head}", f"job --check: params sha256 {params_sha(recorded)}"]
    problems: List[str] = []
    if recorded_template != template_sha:
        problems.append(f"template drift: params.json records template {recorded_template}, the template on disk is {template_sha}")
    if recorded_params != params_sha(recorded):
        problems.append("params.json was edited: its recorded params sha256 no longer matches its params")
    disk = kit.read_text(encoding="utf-8")
    if disk != fresh:
        problems.append("kit.sh differs from a fresh render:\n" + "".join(difflib.unified_diff(fresh.splitlines(True), disk.splitlines(True), "fresh render", "kit.sh on disk")))
    if problems:
        return 1, "\n".join(lines + problems) + "\n"
    return 0, "\n".join(lines + ["job --check: kit.sh is exactly the render of params.json"]) + "\n"


def _git_head() -> str:
    try:
        return subprocess.run(["git", "-C", str(Path(__file__).parent), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _csv(value: Optional[str]) -> List[str]:
    return [v for v in (value or "").replace(",", " ").split() if v]


def add_arguments(ap: Any) -> None:
    ap.add_argument("--check", type=Path, default=None, metavar="DIR", help="re-render DIR/params.json and diff against DIR/kit.sh; exit 1 on any difference")
    ap.add_argument("--base", help="40-hex sha of the base of the change under test")
    ap.add_argument("--head", help="40-hex sha of the head of the change under test")
    ap.add_argument("--kit-head", help="40-hex sha of the kit code that runs (the queue's HEAD_WANT)")
    ap.add_argument("--stages", help="comma or space separated stage list, in order")
    ap.add_argument("--roots", default="", help="comma or space separated test roots (tests.roots); empty = every selected target")
    ap.add_argument("--worlds", default=None, help="override cells.worlds of default.yaml (comma or space separated)")
    ap.add_argument("--seeds", default=None, help="override cells.seeds (integers)")
    ap.add_argument("--ticks", type=int, default=None, help="override cells.ticks")
    ap.add_argument("--spies", default=None, help="override cells.spies (names in the spy directory; state_hash is always on)")
    ap.add_argument("--hash-every", type=int, default=None, help="override cells.hash_every")
    ap.add_argument("--twin-all", action="store_true", default=None, help="a state_hash-only twin of every head cell (a new probe version)")
    ap.add_argument("--recording", choices=("on", "off"), default=None, help="override cells.recording, on every cell")
    ap.add_argument("--cause-record", choices=("on", "off"), default=None, help="override cells.cause_record (on in default.yaml): each base and head cell writes its own cause record, twins never do")
    ap.add_argument("--out-dir", type=Path, help="where kit.sh and params.json are written")
    ap.add_argument("--job-dir", default=None, help="the host folder the job writes its outputs to (default: --out-dir, absolute)")
    ap.add_argument("--repo", default=os.environ.get(ENV["repo"]), help=f"the git checkout the kit worktree is added to (or ${ENV['repo']})")
    ap.add_argument("--python", default=os.environ.get(ENV["python"]), help=f"the interpreter (or ${ENV['python']})")
    ap.add_argument("--host-gate", default=os.environ.get(ENV["host_gate"]), help=f"the busy_gate script (or ${ENV['host_gate']})")


def main(args: Any) -> int:
    if args.check is not None:
        rc, text = check(args.check, _git_head())
        (sys.stdout if rc == 0 else sys.stderr).write(text)
        return rc
    missing = [f for f in ("base", "head", "kit_head", "stages", "out_dir", "repo", "python", "host_gate") if not getattr(args, f)]
    if missing:
        print(f"behaviour_kit job: missing {', '.join('--' + m.replace('_', '-') for m in missing)}", file=sys.stderr)
        return 2
    job_dir = args.job_dir or str(args.out_dir.resolve())
    params = {"base": args.base, "head": args.head, "kit_head": args.kit_head, "stages": _csv(args.stages), "roots": _csv(args.roots), "repo": args.repo, "python": args.python, "job_dir": job_dir, "host_gate": args.host_gate}
    try:
        over = {"worlds": _csv(args.worlds) if args.worlds is not None else None, "seeds": [int(x) for x in _csv(args.seeds)] if args.seeds is not None else None, "ticks": args.ticks, "spies": _csv(args.spies) if args.spies is not None else None}
        over.update({k: getattr(args, k) for k in ("hash_every", "twin_all", "recording", "cause_record")})
    except ValueError:
        print("behaviour_kit job: --seeds must be integers", file=sys.stderr)
        return 2
    params.update({k: v for k, v in over.items() if v is not None})
    if "cells" in params["stages"]:
        try:
            validate(params)  # refuse a bad override before any pin is read
            params["pins"] = render_pins(params.get("spies", []), args.repo, args.head)
        except JobError as exc:
            print(f"behaviour_kit job: {exc}", file=sys.stderr)
            return 2
    try:
        kit, meta = write(params, args.out_dir)
    except JobError as exc:
        print(f"behaviour_kit job: {exc}", file=sys.stderr)
        return 2
    print(f"behaviour_kit job: wrote {kit} and {meta}")
    return 0

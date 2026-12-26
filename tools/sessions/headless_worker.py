"""What one headless worker is started with: limits, environment, `claude -p` command, files and start pack.

TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE, plan sections 3, 6 and 9.
"""
from __future__ import annotations

import json
import os
import subprocess
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import yaml

from tools.agent_working_paths import STAGING_ARTIFACTS, STORED_ARTIFACTS, TICKETS
from tools.delivery.host_test_caps import host_tag
from tools.sessions import headless_runs as hr
from tools.sessions.headless_sandbox import HostPaths
from tools.sessions.launch import Target, build_command

HEADLESS_DIR = Path("registries/headless")
LIMITS_FILE = HEADLESS_DIR / "limits.yaml"
KILL_AFTER_S = 30
LIMITS_REF = "origin/main"  # limits and settings are read here, never from a working tree
CHARS_PER_TOKEN = 4
REMOVED_PREFIXES = ("CLAUDE",)
REMOVED_VARS = ("AI_AGENT", "SESSION_ROLE", "SEAT", "GH_TOKEN", "GITHUB_TOKEN", "SSH_AUTH_SOCK",
                "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")  # workers use the subscription sign-in: a key would bill money

WORKER_RULES = """## Worker rules
- Do the one step above, then report and stop. Do not /clear and do not restate the ticket.
- A refused command may be repeated only in a form these rules already name. Anything else that is refused: report
  `blocked`, never work around it.
- Tests run only through the light script or a queued job, each called by its full path with no `VAR=` prefix (PY,
  RPG_LIGHT_CACHE_DIR and SEAT are already set; a bare script name or a prefix is refused):
  - `/mnt/data2/rpg-measure/lib/rpg_light.sh <worktree> <test paths under tests/tools or tests/static>`
  - `/mnt/data2/rpg-measure/lib/host_ask.sh <kit> <full head sha>` (queued job; prints its id)
  - `/mnt/data2/rpg-measure/lib/host_wait.sh <job id> 540` (give that Bash call a 600000 ms timeout; rc 3 = still
    waiting, call it again or report `waiting_host` with the id)
- One refused part refuses the whole compound command: run each test call alone, with no `&&`, `;` or pipe.
- ruff has no allow rule: do not try it, and say in the report that it was not run.
- Do not quote refused commands (pytest, headless_cli end) in the report text: the report call can be refused.
- Run git in your own directory: `git -C` and `git -c` are refused.
- Commit locally. Never push or open a PR: the planner does both. You have no GitHub credentials; do not fetch.
- Last action: `python3 -m tools.sessions.headless_cli report --status <ok|question|waiting_host|blocked|failed>`.
  There is no `--summary`: put the report text, quoted, in `--evidence` (repeatable, as are `--command` and
  `--open-question`); single values: `--question`, `--question-for`, `--next-step-safe`, `--waiting-job`.
"""


@dataclass(frozen=True)
class Limits:
    max_open_runs_per_host: int
    pack_cap_tokens: int
    phases: Mapping[str, tuple[int, float]]  # phase -> (timeout seconds, budget USD)
    worker_env: Mapping[str, str]  # extra variables of the worker
    sandbox: HostPaths
    max_open_runs_per_planner: int


def load_limits(root: Path, ref: str | None = None) -> Limits:
    """The limits of this host; a host with no entry starts no worker."""
    raw = yaml.safe_load(git_show(root, ref or LIMITS_REF, LIMITS_FILE.as_posix()))
    phases = {name: (int(p["timeout_min"]) * 60, float(p["budget_usd"])) for name, p in raw["phases"].items()}
    tag = host_tag(root)
    host = raw.get("hosts", {}).get(tag)
    if host is None:
        raise hr.RunRefused(f"host {tag!r} has no entry under hosts in {LIMITS_FILE.as_posix()}")
    paths = HostPaths(tuple(map(str, host.get("writable", []))), tuple(map(str, host.get("read_only", []))))
    return Limits(int(host["max_open_runs"]), int(raw["pack_cap_tokens"]), phases,
                  {str(k): str(v) for k, v in host.get("worker_env", {}).items()}, paths,
                  int(raw["max_open_runs_per_planner"]))


def git_show(root: Path, ref: str, path: str) -> str:
    """A file as it is at `ref`: the worker's own tree never supplies its limits."""
    out = subprocess.run(["git", "-C", str(root), "show", f"{ref}:{path}"], capture_output=True, text=True, timeout=30)
    if out.returncode != 0:
        raise hr.RunRefused(f"{path} is not readable at {ref}: {out.stderr.strip()}")
    return out.stdout


@dataclass(frozen=True)
class RefFiles:
    settings: str  # the worker's settings file
    project_settings: str  # for its ask list, to label refusals
    mcp: str  # knowledge-search only


def read_ref_files(root: Path, ref: str, role: str) -> RefFiles:
    mcp = json.loads(git_show(root, ref, ".mcp.json"))["mcpServers"]["knowledge-search"]
    return RefFiles(
        git_show(root, ref, f"{HEADLESS_DIR.as_posix()}/{role}.json"),
        git_show(root, ref, ".claude/settings.json"),
        json.dumps({"mcpServers": {"knowledge-search": mcp}}),
    )


def write_run_files(folder: Path, files: RefFiles, pack: str) -> None:
    (folder / "pack").mkdir(parents=True, exist_ok=True)
    (folder / "gh").mkdir(exist_ok=True)  # an empty gh config: no login
    (folder / "tmp").mkdir(exist_ok=True)  # the worker's /tmp
    _copy_claude_json(folder)
    (folder / "pack" / "pack.md").write_text(pack, encoding="utf-8")
    (folder / "settings.json").write_text(files.settings, encoding="utf-8")
    (folder / "project_settings.json").write_text(files.project_settings, encoding="utf-8")
    (folder / "mcp.json").write_text(files.mcp, encoding="utf-8")


def _copy_claude_json(folder: Path) -> None:
    """A private copy of `~/.claude.json`: others replace it by rename, which a file mount cannot follow."""
    real = Path.home() / ".claude.json"
    if not real.is_file():
        return
    fd = os.open(folder / hr.CLAUDE_COPY, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as out:
        out.write(real.read_bytes())


def worker_env(base: Mapping[str, str], seat: str, run_id: str, folder: Path,
               extra: Mapping[str, str] | None = None) -> dict[str, str]:
    """The planner's environment without its identity and credentials, plus the worker's own."""
    env = {k: v for k, v in base.items() if not k.startswith(REMOVED_PREFIXES) and k not in REMOVED_VARS}
    env.update(extra or {})
    env.update({
        "SESSION_ROLE": seat, "SEAT": seat, hr.MARKER: run_id, "GH_CONFIG_DIR": str(folder / "gh"),
        "GIT_SSH_COMMAND": "/bin/false", "GIT_TERMINAL_PROMPT": "0", "TMPDIR": "/tmp",
        # automatic git cleanup writes to the shared git folder, which the sandbox keeps read-only
        "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "gc.auto", "GIT_CONFIG_VALUE_0": "0",
    })
    return env


def worker_argv(target: Target, record: hr.RunRecord, folder: Path, card_root: Path, timeout_s: int) -> list[str]:
    """`timeout` around `claude -p`. The prompt follows `-p` so no list-valued flag can swallow it."""
    command, _ = build_command(target, root=card_root)
    prompt = f"Read {folder / 'pack' / 'pack.md'} and do the step it names."
    return [
        "timeout", "-k", str(KILL_AFTER_S), str(timeout_s), command[0], "-p", prompt, *command[1:],
        "--session-id", record.session_id, "--output-format", "stream-json", "--verbose",
        "--max-budget-usd", str(record.max_budget_usd), "--permission-mode", "dontAsk",
        "--permission-prompts", "none", "--setting-sources", "user,project",
        "--settings", str(folder / "settings.json"), "--strict-mcp-config", "--mcp-config", str(folder / "mcp.json"),
        "--add-dir", str(folder / "pack"), "--tools", "Bash,Read,Edit,Write",
    ]


# ---- start pack -------------------------------------------------------------------------------------

def _read(path: Path) -> str | None:
    return path.read_text(encoding="utf-8") if path.is_file() else None


def _artifact(worktree: Path, ticket_id: str, name: str) -> str | None:
    """A ticket's artifact from `stored_artifacts/`, else from `staging_artifacts/` (older tickets)."""
    for folder in (STORED_ARTIFACTS, STAGING_ARTIFACTS):
        text = _read(worktree / folder / ticket_id / name)
        if text is not None:
            return text
    return None


def _previous_run(root: Path, ticket_id: str) -> str | None:
    ended = [r for r in hr.all_runs(root) if r.ticket_id == ticket_id and r.ended_at]
    if not ended:
        return None
    last = ended[-1]
    keys = ("run_id", "phase", "status", "reported_status", "head_sha", "changed_files", "commands",
            "open_questions", "next_step_safe")
    return "\n".join(f"- {k}: {getattr(last, k)}" for k in keys)


def build_pack(state_root: Path, worktree: Path, ticket_id: str, phase: str, step: str, *,
               cap_tokens: int, rulings: Path | None = None) -> str:
    """The worker's one input. Ticket, plan and step must fit; later items are cut and named."""
    ticket = _read(worktree / TICKETS / "inprogress" / f"{ticket_id}.md")
    if ticket is None:
        raise hr.RunRefused(f"no in-progress ticket {ticket_id} in {worktree}")
    plan = _artifact(worktree, ticket_id, "plan.md")
    if plan is None and phase == "build":
        raise hr.RunRefused(f"a build run needs a plan.md for {ticket_id}")
    must = [("Ticket", ticket), ("Plan", plan), ("Step", f"Phase: {phase}\n{step}\n\n{WORKER_RULES.replace('<worktree>', str(worktree))}")]
    later = [
        ("Previous run", _previous_run(state_root, ticket_id)),
        ("Rulings", _read(rulings) if rulings else None),
        ("Test plan", _artifact(worktree, ticket_id, "test_plan.md")),
    ]
    room = cap_tokens * CHARS_PER_TOKEN
    parts = [f"# {title}\n\n{text}\n" for title, text in must if text]
    room -= sum(len(p) for p in parts)
    if room < 0:
        raise hr.RunRefused(f"ticket, plan and step are over the {cap_tokens} token start-pack cap")
    cut = []
    for title, text in later:
        if not text:
            continue
        part = f"# {title}\n\n{text}\n"
        if len(part) > room:
            cut.append(title)
            part = part[:room]
        room -= len(part)
        parts.append(part)
    if cut:
        parts.append(f"\n(Cut at the start-pack cap, read the files if needed: {', '.join(cut)}.)\n")
    return "\n".join(parts)

"""Static kit analysis for the planner path: what a kit invokes, never what its text mentions (testing-planner R1-R3).

`analyze(kit_text, cfg, repo_root)` returns an Analysis: `rpg_only` (+ reasons) says the kit must go to rpg-planner; `refusals`
lists planner-path rules the kit breaks. Conservative and syntactic: anything it cannot parse (command substitution, a
variable-expanded command word, a variable limit, a sourced file other than the busy gate) is a refusal, never a pass.
"""

from __future__ import annotations

import fnmatch
import json
import re
import shlex
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from tools.sessions.host_queue.config import Config

_KEYWORDS = {"if", "then", "else", "elif", "fi", "for", "do", "done", "while", "until", "case", "esac", "in", "{", "}", "!", "select", "time"}
_LOOP_OPEN = {"for", "while", "until", "select"}
_ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_SPLIT = re.compile(r"(?:&&|\|\||;|\||\n|&)")
_PY_NAMES = ("python", "pytest", "py.test", "uv", "uvx", "mypy", "ruff", "coverage", "tox")
# Command words whose own arguments are judged (or, for the last three, run no code they are given), besides `python*`.
_READ_COMMANDS = {"pytest", "py.test", "uv", "uvx", "mypy", "ruff", "rpg_light.sh"}
# The options of the stripped wrappers that are read: (flags without a value, options whose value is attached or the next word).
_WRAPPER_OPTIONS = {
    "env": (re.compile(r"-|-i|--ignore-environment"), ("-u", "--unset", "-C", "--chdir")),
    "nice": (re.compile(r"-\d+"), ("-n", "--adjustment")),
    "stdbuf": (re.compile(r"(?!)"), ("-i", "-o", "-e", "--input", "--output", "--error")),
}
MEMORY_NAME = "MEM_WANT"
CHECK_KIT = "tools/sessions/host_queue/worker_check_kit.sh"
# A variable memory limit is read, as its default, only in the repository's own check kit: any other kit could set the variable itself.
# approve.py sends every job asked with a MEM_WANT value to rpg-planner.
_MEMORY_DEFAULT = re.compile(r"\$\{" + MEMORY_NAME + r":-([^{}]+)\}")
_SYSTEM_BINS = ("/usr/bin/", "/bin/")  # a wrapper named by one of these paths is the same wrapper
# The `bwrap` options that are read, with how many words each takes; any other one makes the step unparsable.
_BWRAP_ARITY = {"--die-with-parent": 0, "--proc": 1, "--dev": 1, "--tmpfs": 1, "--chdir": 1,
                "--bind": 2, "--ro-bind": 2, "--dev-bind": 2, "--setenv": 2}


@dataclass
class Step:
    """Step."""
    words: list[str]
    heavy: bool = False
    scoped: bool = False
    memory_bytes: int | None = None
    timeout_s: int | None = None
    gated: bool = False
    in_loop: bool = False


@dataclass
class Analysis:
    """Analysis."""
    steps: list[Step] = field(default_factory=list)
    rpg_reasons: list[str] = field(default_factory=list)
    refusals: list[str] = field(default_factory=list)
    top_level_cap_s: int | None = None

    @property
    def rpg_only(self) -> bool:
        """Rpg only."""
        return bool(self.rpg_reasons)

    @property
    def planner_ok(self) -> bool:
        """Planner ok."""
        return not self.rpg_reasons and not self.refusals


def parse_memory(text: str) -> int | None:
    """Parse memory."""
    m = re.fullmatch(r"(\d+)([KMGT]?)(?:i?B?)?", text.strip(), re.I)
    if not m or text.strip().lower() == "infinity":
        return None
    mult = {"": 1, "K": 1024, "M": 1024**2, "G": 1024**3, "T": 1024**4}[m.group(2).upper()]
    return int(m.group(1)) * mult


def parse_duration(text: str) -> int | None:
    """Parse duration."""
    m = re.fullmatch(r"(\d+(?:\.\d+)?)([smhd]?)", text.strip())
    if not m:
        return None
    return int(float(m.group(1)) * {"": 1, "s": 1, "m": 60, "h": 3600, "d": 86400}[m.group(2)])


def _logical_lines(text: str) -> list[str]:
    out, buf = [], ""
    for raw in text.split("\n"):
        line = raw.rstrip()
        if line.endswith("\\"):
            buf += line[:-1] + " "
            continue
        out.append(buf + line)
        buf = ""
    if buf:
        out.append(buf)
    return out


def _redirect_amp(line: str, i: int, cur: str) -> bool:
    """True when the `&` at `line[i]` belongs to a redirection (`>&`, `<&`, `&>`) and so separates nothing."""
    if cur.endswith((">", "<")):
        before = cur[:-1]
        return (len(before) - len(before.rstrip("\\"))) % 2 == 0  # an escaped `\>` is a word, so this `&` still separates
    return line[i + 1:i + 2] == ">"


def _statements(line: str) -> list[str]:
    """Split one logical line into simple commands (quotes respected by walking it)."""
    parts, cur, quote, i = [], "", "", 0
    while i < len(line):
        ch = line[i]
        if quote:
            cur += ch
            if ch == quote:
                quote = ""
        elif ch in "'\"":
            quote = ch
            cur += ch
        elif ch == "#" and (not cur or cur[-1] in " \t"):
            break
        else:
            m = None if ch == "&" and _redirect_amp(line, i, cur) else _SPLIT.match(line, i)
            if m:
                parts.append(cur)
                cur = ""
                i = m.end()
                continue
            cur += ch
        i += 1
    parts.append(cur)
    return [p.strip() for p in parts if p.strip()]


def _skip_options(name: str, words: list[str]) -> list[str] | None:
    """The words after the wrapper `name` and its options. None = an option that is not read, so the command is unknown."""
    flags, valued = _WRAPPER_OPTIONS.get(name, (re.compile(r"(?!)"), ()))
    i = 1
    while i < len(words) and words[i].startswith("-"):
        word = words[i]
        if word == "--":
            return words[i + 1:]
        if flags.fullmatch(word):
            i += 1
        elif word in valued:
            i += 2
        elif any(word.startswith(v + "=") if v.startswith("--") else word.startswith(v) for v in valued):
            i += 1
        else:
            return None
    return words[i:] if i <= len(words) else None


def _after_bwrap(words: list[str]) -> list[str] | None:
    """The command `bwrap` runs: the words after its `--`. None = an option that is not read, or no `--`."""
    i = 1
    while i < len(words):
        if words[i] == "--":
            return words[i + 1:]
        arity = _BWRAP_ARITY.get(words[i])
        if arity is None:
            return None
        i += 1 + arity
    return None


def _unwrap(  # noqa: C901, PLR0912 - one pass over the wrapper words; the order of the cases is the rule
    words: list[str], step: Step) -> list[str] | None:
    """Strip env assignments and timeout/systemd-run/env/nice/setsid/exec/bwrap wrappers, recording limits. None = unparsable."""
    while words:
        w = words[0]
        name = next((w[len(d):] for d in _SYSTEM_BINS if w.startswith(d)), w)
        if _ASSIGN.match(w):
            words = words[1:]
        elif name in {"exec", "env", "nice", "setsid", "command", "stdbuf"}:
            after = _skip_options(name, words)
            if after is None:
                return None
            words = after
        elif name == "bwrap":
            after = _after_bwrap(words)
            if after is None:
                return None
            words = after
        elif name == "timeout":
            i = 1
            while i < len(words) and words[i].startswith("-"):
                i += 2 if words[i] in {"-k", "-s", "--kill-after", "--signal"} else 1
            if i >= len(words):
                return None
            secs = parse_duration(words[i])
            if secs is None:
                return None
            step.timeout_s = secs if step.timeout_s is None else min(step.timeout_s, secs)
            words = words[i + 1:]
        elif name == "systemd-run":
            i, props = 1, []
            while i < len(words) and words[i] != "--":
                if words[i] == "--scope":
                    step.scoped = True
                if words[i] in {"-p", "--property"} and i + 1 < len(words):
                    props.append(words[i + 1])
                    i += 1
                elif words[i].startswith("--property="):
                    props.append(words[i].split("=", 1)[1])
                elif not words[i].startswith("-"):
                    break
                i += 1
            for prop in props:
                if prop.startswith("MemoryMax="):
                    step.memory_bytes = parse_memory(prop.split("=", 1)[1]) or -1
            words = words[i + 1:] if i < len(words) and words[i] == "--" else words[i:]
        else:
            break
    return words


def _git_subcommand(words: list[str]) -> str:
    """The first word after `git` that is not an option or the directory of a `-C <dir>` ("" when there is none)."""
    i = 1
    while i < len(words) and words[i].startswith("-"):
        i += 2 if words[i] == "-C" else 1
    return words[i] if i < len(words) else ""


def _unread_command(words: list[str], cfg: Config) -> bool:
    """True when the command word is not one the check reads and a later word starts python, pytest, uv or an rpg-only module."""
    cmd = Path(words[0]).name
    if cmd.startswith("python") or cmd in _READ_COMMANDS:
        return False
    for i, word in enumerate(words[1:], start=1):
        name = Path(word).name
        if name.startswith("python") or name in {"pytest", "py.test", "uv", "uvx"}:
            return True
        module = word[2:] if word.startswith("-m") and len(word) > 2 else (words[i + 1] if word == "-m" and i + 1 < len(words) else "")
        if module and _module_reason(module, cfg):
            return True
    return False


def _is_heavy(words: list[str], cfg: Config) -> bool:
    if "<" in words[0] or ">" in words[0]:
        return True  # a redirection in the command position: the command behind it was not read
    cmd = Path(words[0]).name
    if cmd == "git":
        return _git_subcommand(words) not in cfg.allowlist_git
    return cmd not in cfg.allowlist_commands


def _python_target(args: list[str]) -> tuple[str, str]:
    """What `python <args>` runs: ("module" | "script" | "", name). Options that take a value do not count as the script."""
    i = 0
    while i < len(args):
        word = args[i]
        if word == "--":
            i += 1
            break
        if not word.startswith("-") or word == "-":
            break
        if word.startswith("--"):
            i += 2 if word == "--check-hash-based-pycs" else 1
            continue
        for j in range(1, len(word)):
            if word[j] in "mcWX":
                value = word[j + 1:]
                if not value:
                    i += 1
                    value = args[i] if i < len(args) else ""
                if word[j] == "m":
                    return "module", value
                if word[j] == "c":
                    return "", ""  # inline code is not read
                break
        i += 1
    return ("script", args[i]) if i < len(args) and args[i] != "-" else ("", "")


def _module_reason(mod: str, cfg: Config) -> str | None:
    if any(mod == p or mod.startswith(p + ".") or mod.startswith(p) for p in cfg.rpg_module_prefixes):
        return f"runs module {mod}"
    return None


def _script_reason(script: str, cfg: Config) -> str | None:
    path = Path(script)
    if any(fnmatch.fnmatch(path.stem, p.removesuffix(".py")) for p in cfg.rpg_command_patterns) or set(path.parts) & cfg.rpg_script_dirs:
        return f"runs script {path.name}"
    return None


def _python_reason(args: list[str], cfg: Config, repo_root: Path) -> str | None:
    kind, target = _python_target(args)
    # a later `-m <rpg module>` counts too: a script may hand it on
    modules = [args[i + 1] for i, a in enumerate(args[:-1]) if a == "-m"] + ([target] if kind == "module" else [])
    reason = next(filter(None, (_module_reason(m, cfg) for m in modules)), None)
    if reason is None and kind == "script":
        reason = _script_reason(target, cfg)
    if reason is None and kind and cfg.behaviour_marker in target:
        return _behaviour_reason(args, cfg, repo_root)
    return reason


def _uv_reason(args: list[str], cfg: Config, repo_root: Path) -> str | None:
    """`uv run` / `uvx`: uv's own options are not parsed, so the first python, module or script among the words is judged."""
    for i, word in enumerate(args):
        name = Path(word).name
        if name.startswith("python"):
            return _python_reason(args[i + 1:], cfg, repo_root)
        if name in {"pytest", "py.test", "mypy", "ruff"}:
            return None
        if word in {"-m", "--module"}:
            return _python_reason(["-m", *args[i + 1:]], cfg, repo_root)
        if word.endswith(".py"):
            return _python_reason(args[i:], cfg, repo_root)
        if name in cfg.rpg_command_names or any(fnmatch.fnmatch(name, p) for p in cfg.rpg_command_patterns):
            return f"invokes {name}"
    return None


def _rpg_reason(words: list[str], cfg: Config, repo_root: Path) -> str | None:
    cmd = Path(words[0]).name
    if cmd in cfg.rpg_command_names or any(fnmatch.fnmatch(cmd, p) for p in cfg.rpg_command_patterns):
        return f"invokes {cmd}"
    if cmd.startswith("python"):
        return _python_reason(words[1:], cfg, repo_root)
    if cmd in {"uv", "uvx"}:
        return _uv_reason(words[1:], cfg, repo_root)
    return None


def _behaviour_reason(args: list[str], cfg: Config, repo_root: Path) -> str | None:
    """R2: planner path only for a literal, readable --config whose stages are a subset of the allowed stages."""
    cfg_path = None
    for i, a in enumerate(args):
        if a == "--config" and i + 1 < len(args):
            cfg_path = args[i + 1]
        elif a.startswith("--config="):
            cfg_path = a.split("=", 1)[1]
    if not cfg_path or "$" in cfg_path or "`" in cfg_path:
        return "behaviour kit without a literal --config"
    path = Path(cfg_path) if Path(cfg_path).is_absolute() else repo_root / cfg_path
    try:
        text = path.read_text(encoding="utf-8")
        data = json.loads(text) if path.suffix == ".json" else yaml.safe_load(text)
        stages = data["stages"]
        stage_names = {s if isinstance(s, str) else s["name"] for s in stages}
    except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError):
        return "behaviour kit config unreadable or without a stages list"
    if not stage_names <= cfg.planner_stages:
        return f"behaviour kit stages {sorted(stage_names - cfg.planner_stages)} are rpg-planner's"
    return None


def analyze(text: str, cfg: Config, repo_root: Path) -> Analysis:  # noqa: C901, PLR0912, PLR0915 - one pass over a shell script; the order of the cases is the rule
    """Analyze."""
    result = Analysis()
    own_kit = repo_root / CHECK_KIT
    if own_kit.is_file() and text == own_kit.read_text(encoding="utf-8"):
        text = _MEMORY_DEFAULT.sub(r"\1", text)
    depth_loops = 0
    gate_armed = False
    for line in _logical_lines(text):
        if "`" in line or "$(" in line:
            for stmt in _statements(line):
                if "`" in stmt or "$(" in stmt:
                    result.refusals.append(f"command substitution is not parsed: {stmt[:60]}")
            continue
        for stmt in _statements(line):
            try:
                words = shlex.split(stmt, comments=True)
            except ValueError:
                result.refusals.append(f"unparsable statement: {stmt[:60]}")
                continue
            while words and words[0] in _KEYWORDS:
                if words[0] in _LOOP_OPEN:
                    depth_loops += 1
                if words[0] in ("for", "select"):
                    words = []  # the header `for x in a b` names a variable and a word list; it runs nothing
                    break
                if words[0] == "done":
                    depth_loops = max(0, depth_loops - 1)
                words = words[1:]
            if not words or (len(words) == 1 and words[0].endswith("()")) or re.fullmatch(r"[A-Za-z_]\w*\(\)", words[0] if words else ""):
                continue
            step = Step(words=list(words), in_loop=depth_loops > 0)
            rest = _unwrap(words, step)
            if not rest:
                if not words or all(_ASSIGN.match(w) for w in words):
                    continue
                result.refusals.append(f"unparsable wrapper: {stmt[:60]}")
                continue
            step.words = rest
            cmd = Path(rest[0]).name
            if rest[0].startswith("-"):
                result.refusals.append(f"command word is an option: {stmt[:60]}")
                continue
            if rest[0] in {"source", "."}:
                if len(rest) < 2 or not Path(rest[1]).name.startswith("busy_gate"):
                    result.refusals.append(f"sources a file other than the busy gate: {stmt[:60]}")
                continue
            if "$" in rest[0]:
                result.refusals.append(f"command word is a variable: {rest[0]}")
                continue
            if step.timeout_s is None and "$" in stmt and re.search(r"timeout\s+\S*\$", stmt):
                result.refusals.append(f"timeout value is a variable: {stmt[:60]}")
                continue
            if cmd == "rpg_host_gate":
                gate_armed = True
                continue
            if cmd == "exec" or cmd == "rpg_light.sh":
                pass
            reason = _rpg_reason(rest, cfg, repo_root)
            if reason:
                result.rpg_reasons.append(reason)
            top = step.timeout_s is not None and any(("$0" in w or "BASH_SOURCE" in w) for w in rest)
            if top and cmd in {"bash", "sh"}:
                result.top_level_cap_s = step.timeout_s
                continue
            step.heavy = _is_heavy(rest, cfg)
            if cmd == "rpg_light.sh":
                step.heavy, step.scoped, step.memory_bytes, step.gated = False, True, 1024**3, True
            if step.heavy and _unread_command(rest, cfg):
                result.refusals.append(f"a command behind `{rest[0]}` was not read: {stmt[:60]}")
            if step.heavy:
                step.gated = gate_armed
                gate_armed = False
                result.steps.append(step)
    _apply_rules(result, cfg)
    return result


def _apply_rules(result: Analysis, cfg: Config) -> None:  # noqa: C901 - one flat list of independent rules
    heavy = [s for s in result.steps if s.heavy]
    for s in heavy:
        label = " ".join(s.words[:3])
        if not s.scoped or s.memory_bytes is None:
            result.refusals.append(f"MemoryMax: step `{label}` is not in a systemd --scope with MemoryMax")
        elif s.memory_bytes < 0 or s.memory_bytes > cfg.max_memory_bytes:
            result.refusals.append(f"MemoryMax: step `{label}` has a MemoryMax that is unparsable, infinity or above the cap")
        if not s.gated:
            result.refusals.append(f"gate: step `{label}` has no rpg_host_gate before it")
    cap = cfg.max_job_seconds
    if result.top_level_cap_s is not None:
        if result.top_level_cap_s > cap:
            result.refusals.append(f"cap: top-level timeout {result.top_level_cap_s} s is above {cap} s")
    elif heavy:
        if any(s.timeout_s is None for s in heavy):
            result.refusals.append("cap: no top-level timeout and a heavy step has no timeout of its own")
        elif any(s.in_loop for s in heavy):
            result.refusals.append("cap: a heavy step sits in a loop and there is no top-level timeout")
        elif sum(s.timeout_s or 0 for s in heavy) > cap:
            result.refusals.append(f"cap: step timeouts sum to {sum(s.timeout_s or 0 for s in heavy)} s, above {cap} s")

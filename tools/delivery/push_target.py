"""Which directory and ref a shell command pushes (TCK-20261116-PRE-PUSH-ADVISORY-CHECKS-THE-PUSH-TARGET).

Pure: a command and the directory it starts in go in, one `PushRead` comes out. No git call and no file read. The shell
splitting (heredocs, quotes, comments, `cd`, `git -C`, push arguments) is `tools/sessions/classify.py`'s, used as it is.

Four answers: `NONE` (no push command, or the command cannot be parsed), `DELETE` (pushes that only delete), `TARGET`
(one directory and one pushed ref) and `UNKNOWN` (a push, but not certainly where or what: never guess).
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass

from tools.sessions import classify

NONE, DELETE, TARGET, UNKNOWN = "none", "delete", "target", "unknown"


@dataclass(frozen=True)
class PushRead:
    kind: str
    directory: str = ""  # TARGET only: where the push runs (not yet the top of the working tree)
    ref: str = "HEAD"  # TARGET only: the refspec's source, or HEAD of that directory


_NO_PUSH, _DELETES, _UNSURE = PushRead(NONE), PushRead(DELETE), PushRead(UNKNOWN)

_SEPARATOR = re.compile(f"({classify._SEGMENT_SPLIT.pattern})")
# a push these words or brackets surround may run elsewhere, several times or not at all
_BLOCK = re.compile(r"^\s*(?:(?:for|while|until|if|case|function|select)\b|\(|\{|[\w-]+\s*\(\))")
_SUBSTITUTED_PUSH = re.compile(r"(?:\$\(|`)\s*git(?:\s+-C\s+\S+)?\s+push\b")
_GIT_LOCATION = re.compile(r"\bGIT_(?:DIR|WORK_TREE)=")
_HEAD_ASSIGNMENT = re.compile(r"^\s*([A-Za-z_]\w*)=\$\(git rev-parse HEAD\)\s*$")
_VARIABLE_SOURCE = re.compile(r"^\$\{?(\w+)\}?$")


def _join(directory: str | None, path: str) -> str | None:
    path = os.path.expanduser(path)
    if os.path.isabs(path):
        return os.path.normpath(path)
    return None if directory is None or not path else os.path.normpath(os.path.join(directory, path))


def _git_push(tokens: list[str]) -> tuple[list[str], list[str]] | None:
    """(git's own options, the push arguments) when the tokens run `git push`, else None."""
    command = classify._unwrap(tokens)
    if not command or command[0].rsplit("/", 1)[-1] != "git":
        return None
    sub, args = classify._git_subcommand(command)
    if sub != "push":
        return None
    return command[1:len(command) - len(args) - 1], args


def _push_source(args: list[str], head_variables: set[str]) -> str | None:
    """The one ref the push arguments send: "" when they only delete, None when it cannot be told. `$H:dst` is HEAD when
    `H` is in `head_variables`."""
    args = classify._without_redirections(args)
    positionals: list[str] = []
    skip = deletes = False
    for a in args:
        if skip:
            skip = False
        elif a in classify._PUSH_OPTS_WITH_ARG:
            if a == "--repo":
                return None  # the positionals are then all refspecs
            skip = True
        elif a in ("--all", "--mirror", "--tags") or a.startswith("--repo="):
            return None
        elif a.startswith("-"):
            deletes = deletes or bool(classify._is_delete_push([a]))
        else:
            positionals.append(a)
    if deletes:
        return ""
    refspecs = positionals[1:]
    if not refspecs:
        return "HEAD"
    sources = {spec.lstrip("+").split(":", 1)[0] for spec in refspecs if not re.match(r"\+?:.", spec)}
    if not sources:
        return ""
    if len(sources) != 1:
        return None
    source = sources.pop()
    variable = _VARIABLE_SOURCE.match(source)
    if variable and variable.group(1) in head_variables and any(":" in spec for spec in refspecs):
        return "HEAD"
    if source in ("", "tag") or classify._UNRESOLVABLE_REF.search(source):
        return None
    return "HEAD" if source == "@" else source


def _one_push(directory: str | None, tokens: list[str], options: list[str], args: list[str], switched: bool,
              head_variables: set[str]) -> PushRead:
    words = tokens[:len(tokens) - len(args)]
    if "xargs" in words or any(w.startswith(("--git-dir", "--work-tree", "--chdir")) for w in words):
        return _UNSURE
    if words[:1] == ["env"] and "-C" in words[:words.index("git") if "git" in words else 0]:
        return _UNSURE
    for i, option in enumerate(options):
        if option == "-C":
            value = options[i + 1] if i + 1 < len(options) else ""
            directory = None if classify._UNRESOLVABLE_CD.search(value) else _join(directory, value)
    source = _push_source(args, head_variables)
    if source == "":
        return _DELETES
    if source is None or directory is None or (switched and source == "HEAD"):
        return _UNSURE
    return PushRead(TARGET, directory, source)


def _walk(text: str, cwd: str) -> list[PushRead]:
    """One read per `git push` in the stripped command, following `cd` from `cwd`."""
    parts = _SEPARATOR.split(text)
    directory: str | None = cwd
    switched = block = False
    pushes: list[PushRead] = []
    head_variables: set[str] = set()  # set once in the command, to HEAD of the folder the command is still in
    for i in range(0, len(parts), 2):
        block = block or bool(_BLOCK.match(parts[i]))
        assigned = _HEAD_ASSIGNMENT.match(parts[i])
        if assigned and len(re.findall(rf"(?<![$\w{{]){assigned.group(1)}\b", text)) == 1:
            head_variables.add(assigned.group(1))
            continue
        segment = classify._strip_grouping(parts[i])
        tokens = classify._tokens(segment) if segment else None
        if not tokens:
            continue
        is_cd, cd_to = classify._cd_target(tokens)
        if is_cd:
            piped = "".join(parts[i + 1:i + 2]) in ("|", "&")  # that `cd` runs in a shell of its own
            directory = None if cd_to is None or piped else _join(directory, cd_to)
            head_variables.clear()
        elif tokens[0] == "popd":
            directory = None
        elif classify._switches_branch(tokens):
            switched = True
        else:
            push = _git_push(tokens)
            if push:
                read = _one_push(directory, tokens, *push, switched, head_variables)
                pushes.append(_UNSURE if block and read.kind == TARGET else read)
    return pushes


def _stripped(command: str) -> str | None:
    """The command without heredoc bodies, comments and quoted text; None on an unbalanced quote."""
    text = classify._strip_heredocs(command.replace("\\\n", " "))
    return classify._strip_quotes(text)


def _hidden_push(command: str, text: str, depth: int = 0) -> bool:
    """A push inside a substitution, an `eval` / `sh -c` string or a heredoc fed to a shell."""
    if _SUBSTITUTED_PUSH.search(text):
        return True
    if not classify._CODE_PAYLOAD_RE.search(text) or depth >= 3:
        return False
    for code in classify._nested_code(command):
        inner = _stripped(code)
        if inner is not None and (_walk(inner, "/") or _hidden_push(code, inner, depth + 1)):
            return True
    return False


def _shell_fed(command: str) -> bool:
    return any("<<" in line and classify._SHELL_FEED.search(line.split("<<", 1)[0]) for line in command.split("\n"))


def read_push(command: str, cwd: str) -> PushRead:
    """What `command`, started in `cwd`, pushes."""
    text = _stripped(command or "")
    if text is None:
        return _NO_PUSH
    pushes = _walk(text, cwd)
    if _hidden_push(command, text) or (pushes and (_shell_fed(command) or _GIT_LOCATION.search(text))):
        return _UNSURE
    if not pushes:
        return _NO_PUSH
    sending = set(pushes) - {_DELETES}
    if not sending:
        return _DELETES
    return sending.pop() if len(sending) == 1 else _UNSURE

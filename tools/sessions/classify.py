"""Pure classifier for the role-conditional PreToolUse guard (`tools/sessions/guard.py`).

TCK-20261004-SESSION-LAYER-M5B-ROLE-CONDITIONAL-PRETOOLUSE-HOOK. Plan: docs/plans/agent_infrastructure/
session_layer_working_process.md section 10. No I/O: a tool call goes in, a set of authority-class actions
and an `uncertain` flag come out. Deciding what to do about them (deny, ask, allow) is the guard's job,
because that depends on the caller's role.

Action names reuse `registries/session_authority.yaml`'s: commit, push, open_pr, merge,
delete_remote_branch, governing_file_edit, plus `authority_file_edit` (a role must not rewrite the policy that
constrains it) and `push_default_branch` (TCK-20261006-GUARD-OWN-BRANCH-GIT-ALLOWED: a push whose destination is the
default branch; a push to any other branch is a plain `push`). A push with no explicit destination goes to the
current branch, which a pure function cannot know: it is flagged `push_implicit` and the guard resolves the branch. Of
`delete_worktree_or_data` only `git worktree remove` is classified; the other Bash-visible deletes are covered by the M5A
permission rules. `workflow_run` is not classified: the Workflow tool is not Bash/Edit/Write.

Uncertainty is never silently allowed: a command that partly matches an authority pattern, or hides it behind
shell indirection (`eval`, `bash -c`, a variable-expanded `git`/`gh`, command substitution), is flagged.
This is a guardrail against mistakes, not a sandbox (plan section 10 threat model).

TCK-20261031-SDLC-GUARD-PAYLOADS-AND-SECRET-REDACTION closes four forms the classifier let through as "no action":
`env git push` (a wrapper before the real command: `env`, `command`, `nohup`, `time`, `exec`, `setsid`, `nice`,
`timeout`), `python3 -c` / `node -e` (an interpreter payload that names `git push`, a PR merge or a delete),
`gh api -X PUT` (a merge, or any other write that can change repository settings) and `gh pr close --delete-branch`.
Ordinary commands stay allowed: a read-only `python3 -c`, a `gh api` GET, `gh pr view`, a `gh api -X PATCH` PR edit.
An interpreter payload is read as text, so string-building around the words (`'pu' + 'sh'`) is not seen.
"""

from __future__ import annotations

import re
import shlex
from dataclasses import dataclass

COMMIT, PUSH, OPEN_PR, MERGE = "commit", "push", "open_pr", "merge"
PUSH_DEFAULT_BRANCH = "push_default_branch"
DEFAULT_BRANCHES = ("main",)
DELETE_REMOTE_BRANCH = "delete_remote_branch"
DELETE_WORKTREE = "delete_worktree_or_data"
GOVERNING_FILE_EDIT, AUTHORITY_FILE_EDIT = "governing_file_edit", "authority_file_edit"

AUTHORITY_FILE = "registries/session_authority.yaml"
GOVERNING_FILES = ("CLAUDE.md", ".claude/settings.json", ".claude/settings.local.json")
# Text that was moved out of CLAUDE.md keeps the question the guard asks before an edit of CLAUDE.md (#1093 8177857682)
GOVERNING_TEXT_DIRS = (".claude/rules/", ".claude/skills/closing-a-ticket/")
GOVERNING_DIR_MARKERS = ("/hooks/", ".claude/hooks/")

# The REPORTED governing paths (TCK-20261031-GOVERNING-FILE-EDITS-VISIBLE-TO-OWNER): the one definition behind the PR-body
# list, the guard's `governing_edits` event and the retro line, and the one plan section 28a's gate job reuses. Repo-relative.
# It is a SECOND list on purpose: `GOVERNING_FILE_EDIT` and its tests keep the three files, the moved text and the loose `/hooks/` marker above,
# and nothing here changes a classification or a guard decision. `/hooks/` is not used here (it matches frontend/src/hooks);
# hook scripts wired from other directories are not on the list.
GOVERNING_PATHS_EXACT = (*GOVERNING_FILES, "tools/sessions/guard.py", "tools/sessions/classify.py", AUTHORITY_FILE)
GOVERNING_PATH_PREFIXES = (*GOVERNING_TEXT_DIRS, ".claude/hooks/", "tools/hooks/", "codebase/hooks/", ".github/workflows/")
_GOVERNING_MENTION = re.compile(
    r"(?<![\w.-])(?:"
    + "|".join(re.escape(p) + r"[\w./-]*" for p in GOVERNING_PATH_PREFIXES)
    + "|"
    + "|".join(re.escape(p) for p in GOVERNING_PATHS_EXACT)
    + r")(?![\w-])"
)


def is_governing_path(rel: str) -> bool:
    """Exact check of ONE repo-relative path (posix, no leading `./`) against the reported governing list.

    For edit tools, the PR-body list and the retro. A path outside the repo is the caller's to drop before calling."""
    rel = rel.replace("\\", "/").removeprefix("./")
    return rel in GOVERNING_PATHS_EXACT or rel.startswith(GOVERNING_PATH_PREFIXES)


def governing_mentions(command_text: str) -> tuple[str, ...]:
    """Governing paths a command's TEXT names, matched tokens only (never the rest of the command), in order, once each.

    A mention is not an edit: callers record it as `basis: mention`, which over-counts."""
    return tuple(dict.fromkeys(m.group(0) for m in _GOVERNING_MENTION.finditer(command_text or "")))

_EDIT_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
_READ_ONLY_VERBS = frozenset({"cat", "head", "tail", "grep", "rg", "ls", "wc", "diff", "stat", "less", "file"})
_READ_ONLY_GIT = frozenset({"diff", "log", "show", "blame", "status", "ls-files", "grep", "cat-file"})
_GIT_OPTS_WITH_ARG = frozenset({"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"})
_SEGMENT_SPLIT = re.compile(r"&&|\|\||;|\||\n|(?<![&<>])&(?![&>])")  # the last one: a single `&`, not `2>&1` or `&>log`
_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=\S*$")
_CODE_PAYLOAD = r"(?:^|[\s;&|(])(?:eval|(?:ba|z|da)?sh\s+(?:-\S+\s+(?:pipefail\s+)?)*-\w*c|xargs\s+(?:git|gh))\b"
_INDIRECTION = re.compile(
    _CODE_PAYLOAD
    + r"|\$\{?[A-Za-z_]\w*\}?\s+(?:push|commit|pr\b|api\b)"
    r"|(?:\$\(|`)[^)`]*\b(?:git|gh)\b"
)
_AUTHORITY_WORDS = re.compile(r"\b(?:push|commit|merge|delete|pr\s+(?:create|merge))\b|--force|session_authority|settings\.json|CLAUDE\.md")


_HEREDOC = re.compile(r"<<(?!<)(-?)[ \t]*(?:'(\w+)'|\"(\w+)\"|\\?(\w+))")
_SHELL_FEED = re.compile(r"\b(?:(?:ba|z|da|k)?sh|source|eval)\b")
_CODE_PAYLOAD_RE = re.compile(_CODE_PAYLOAD)
_PLAIN_WORD = re.compile(r"^[\w./:@%+=,~${}*?\[\]-]*$")  # one token: an operand (`"main"`, `"$BRANCH"`), not text
_UNRESOLVABLE_REF = re.compile(r"[$`*?\[({]")


def _strip_heredocs(command: str) -> str:
    """Drop heredoc bodies (`<<EOF`, `<<'EOF'`, `<<-EOF`, through the terminator line): they are data for the command,
    not commands. The line holding `<<` stays (so `cat > CLAUDE.md <<EOF` keeps its write target). A body fed to a shell
    (`bash <<EOF`) is code and stays; so does a heredoc with no terminator line (nothing is assumed)."""
    out: list[str] = []
    pos = 0
    while True:
        m = _HEREDOC.search(command, pos)
        if not m:
            break
        delim = m.group(2) or m.group(3) or m.group(4)
        nl = command.find("\n", m.end())
        line_start = command.rfind("\n", 0, m.start()) + 1
        if nl < 0 or _SHELL_FEED.search(command[line_start:m.start()]):
            out.append(command[pos:m.end()])
            pos = m.end()
            continue
        lines = command[nl + 1:].split("\n")
        for i, line in enumerate(lines):
            if (line.lstrip("\t") if m.group(1) else line) == delim:
                out.append(command[pos:nl + 1])
                rest = "\n".join(lines[i + 1:])
                command, pos = command[:nl + 1] + rest, nl + 1
                break
        else:
            out.append(command[pos:m.end()])
            pos = m.end()
    out.append(command[pos:])
    return "".join(out)


def _substitutions(text: str) -> list[str]:
    """The inner commands of `$(...)` and backtick substitutions in a double-quoted string (they run)."""
    found: list[str] = []
    i = 0
    while i < len(text):
        if text.startswith("$(", i):
            depth, j = 1, i + 2
            while j < len(text) and depth:
                depth += (text[j] == "(") - (text[j] == ")")
                j += 1
            found.append(text[i + 2:j - 1])
            i = j
        elif text[i] == "`":
            j = text.find("`", i + 1)
            j = len(text) if j < 0 else j
            found.append(text[i + 1:j])
            i = j + 1
        else:
            i += 1
    return found


def _strip_quotes(command: str, keep_substitutions: bool = True) -> str | None:
    """Replace quoted text strings with `''`, keeping what runs: command substitutions inside double quotes are
    re-emitted as `; <inner> ;` (dropped without `keep_substitutions`, so the words around them stay one command). A quoted
    plain word (an operand such as `"main"`) stays. None on an unbalanced quote."""
    out: list[str] = []
    i = 0
    while i < len(command):
        c = command[i]
        if c == "#" and (i == 0 or command[i - 1] in " \t\n;&|("):  # a comment: an apostrophe in it opens no quote
            i = (command + "\n").index("\n", i)
        elif c == "\\":
            out.append(command[i:i + 2])
            i += 2
        elif c in "'\"":
            j = i + 1
            while j < len(command) and command[j] != c:
                j += 2 if (c == '"' and command[j] == "\\") else 1
            if j >= len(command):
                return None
            body = command[i + 1:j]
            if _PLAIN_WORD.match(body):
                out.append(command[i:j + 1])
            else:
                subs = _substitutions(body) if c == '"' else []
                out.append('"$_"' if subs else "''")  # a substitution's value is unknown, not empty
                if keep_substitutions:
                    out.extend(f" ; {sub} ; " for sub in subs)
            i = j + 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def _joined_substitutions(command: str) -> str:
    """The stripped command with every substitution reduced to `$_`, so the words around one stay a single command."""
    text = strip_text(command, keep_substitutions=False).replace("\\\n", " ")
    for substitution in (re.compile(r"[$<>]\([^()]*\)"), re.compile(r"`[^`]*`")):
        found = 1
        while found:
            text, found = substitution.subn("$_", text)
    return text


def _nested_code(command: str) -> list[str]:
    """Code inside one string of the command: `eval` and `sh -c` payloads, and substitutions in double quotes."""
    found: list[str] = []
    text = _strip_heredocs(command)
    for m in re.finditer(_CODE_PAYLOAD + r"\s+(?:'([^']*)'|\"((?:[^\"\\]|\\.)*)\")", text):
        found.append(m.group(1) if m.group(1) is not None else re.sub(r"\\(.)", r"\1", m.group(2)))
    for m in re.finditer(r"'[^']*'|\"((?:[^\"\\]|\\.)*)\"", text):
        found += _substitutions(m.group(1) or "")
    return found


def strip_text(command: str, keep_substitutions: bool = True) -> str:
    """The command with its data removed (heredoc bodies and quoted text strings), for classifying what is left.

    `eval` / `sh -c` payloads are code, so quoted text is kept when one is present. An unbalanced quote also keeps the
    text (fail closed: the authority-word checks then see the whole command)."""
    text = _strip_heredocs(command)
    if _CODE_PAYLOAD_RE.search(text):
        return text
    stripped = _strip_quotes(text, keep_substitutions)
    return text if stripped is None else stripped


@dataclass(frozen=True)
class Classification:
    actions: frozenset[str]
    uncertain: bool = False
    detail: str = ""
    push_implicit: bool = False  # a push with no explicit destination: it goes to the call's current branch
    cd_chain: tuple[str, ...] = ()  # literal `cd`/`pushd` targets that precede the first commit/push, in order
    readable_push: bool = False  # every push the command names was parsed, with only literal, non-default destination branches
    governing_mentions: tuple[str, ...] = ()  # reported governing paths named by a non-read-only Bash segment (never a decision input)

    @property
    def is_authority(self) -> bool:
        return bool(self.actions) or self.uncertain


NONE = Classification(frozenset())


def classify(tool_name: str, tool_input: dict, default_branches: tuple[str, ...] = DEFAULT_BRANCHES) -> Classification:
    """Classify one tool call. Never reads files or state."""
    if tool_name == "Bash":
        return classify_command(str((tool_input or {}).get("command", "")), default_branches)
    if tool_name in _EDIT_TOOLS:
        path = (tool_input or {}).get("file_path") or (tool_input or {}).get("notebook_path") or ""
        return classify_path(str(path))
    return NONE


def classify_path(path: str) -> Classification:
    norm = path.replace("\\", "/")
    if norm == AUTHORITY_FILE or norm.endswith("/" + AUTHORITY_FILE):
        return Classification(frozenset({AUTHORITY_FILE_EDIT}), detail=f"edit of {AUTHORITY_FILE}")
    if any(norm == f or norm.endswith("/" + f) for f in GOVERNING_FILES) or any(m in norm for m in GOVERNING_DIR_MARKERS) \
            or any(norm.startswith(d) or "/" + d in norm for d in GOVERNING_TEXT_DIRS):
        return Classification(frozenset({GOVERNING_FILE_EDIT}), detail=f"edit of governing file {norm}")
    return NONE


def _tokens(segment: str) -> list[str] | None:
    segment = _QUOTED_REDIRECTION_TARGET.sub(r"\1_", segment)  # a quoted file name was reduced to `''`: still one word
    try:
        tokens = shlex.split(segment, posix=True)
    except ValueError:
        return None
    while tokens and _ASSIGNMENT.match(tokens[0]):
        tokens = tokens[1:]
    return tokens


def _git_subcommand(tokens: list[str]) -> tuple[str | None, list[str]]:
    """The git subcommand and its arguments, skipping global options (`-C path`, `-c k=v`, `--no-pager`)."""
    i = 1
    while i < len(tokens):
        tok = tokens[i]
        if tok in _GIT_OPTS_WITH_ARG:
            i += 2
        elif tok.startswith("-"):
            i += 1
        else:
            return tok, tokens[i + 1:]
    return None, []


def _is_delete_push(args: list[str]) -> bool:
    """`--delete` in any short form git accepts (`--del`, `-d`, `-qd`), or a refspec with an empty source (`:x`, `+:x`)."""
    return any((a.startswith("--de") and "--delete".startswith(a)) or re.match(r"-[^-o]*d", a) or re.match(r"\+?:.", a)
               for a in args)


_PUSH_OPTS_WITH_ARG = frozenset({"-o", "--push-option", "--repo", "--receive-pack", "--exec"})
_REPO_REDIRECTING_GIT_OPTS = frozenset({"-C", "--git-dir", "--work-tree"})
_PLAIN_REDIRECTION = re.compile(r"^\d*>{1,2}(?:&\d|[\w./~-]+)$")  # `2>&1`, `>log`, `2>/dev/null`
_REDIRECTION_OPERATOR = re.compile(r"^\d*>{1,2}$")  # `> log`: the target is the next token
_QUOTED_REDIRECTION_TARGET = re.compile(r"(>[ \t]*)''")
_READABLE_PUSH_OPTS = frozenset({"-u", "--set-upstream", "-q", "--quiet", "-v", "--verbose", "-f", "--force", "--force-with-lease",
                                 "-n", "--dry-run", "--no-verify", "--progress", "--porcelain", "--atomic"})
# The command word, not a part of a folder, file or branch name (`/x/small-push/`, `push.sh`); `git-push` is git's own, and a `--push` option pushes.
PUSH_WORD = re.compile(r"(?<![\w./-])push(?![\w./-])|\bgit-push\b|(?<!\S)--push\b")
_HEAD_SOURCE = re.compile(r"^\$\{?(\w+)\}?(:[^$`]+)$")  # `$H:refs/heads/x`: only the commit is in a variable
_CONDITIONAL = re.compile(r"\b(?:if|then|else|case|do)\b|[(){}]")
_SIMPLE_VALUE = re.compile(r"\$\([^()]*\)|\$\{\w+\}")
_OTHER_FOLDER = re.compile(r"\b(?:cd|pushd|popd)\b|\s-C\b|--git-dir|--work-tree")
_LITERAL_BRANCH = re.compile(r"^(?!refs/|heads/)\w[\w./-]*$")  # no variable, glob, brace list or short ref path


def _without_redirections(args: list[str]) -> list[str]:
    """The arguments without plain output redirections (`2>&1`, `>log`, `> log`), which are not refspecs. Any other form
    stays, so it reads as an odd refspec and never as a readable push."""
    kept: list[str] = []
    i = 0
    while i < len(args):
        if _REDIRECTION_OPERATOR.match(args[i]) and re.match(r"^[\w./~-]+$", "".join(args[i + 1:i + 2])):
            i += 1
        elif not _PLAIN_REDIRECTION.match(args[i]):
            kept.append(args[i])
        i += 1
    return kept


def _push_destinations(args: list[str]) -> tuple[list[str], bool, bool]:
    """(explicit destination branches, implicit, all_refs) for `git push` arguments.

    `--all`/`--mirror` may include the default branch (all_refs). Refspecs are the positionals after the remote:
    `+src:dst` pushes to dst, a bare `x` to x, and a bare `HEAD` to the current branch (implicit). No refspec means the
    current branch (implicit). `--tags` with no refspec pushes no branch."""
    positionals: list[str] = []
    all_refs = tags_only = False
    skip = False
    for a in _without_redirections(args):
        if skip:
            skip = False
        elif a in _PUSH_OPTS_WITH_ARG:
            skip = True
        elif a in ("--all", "--mirror"):
            all_refs = True
        elif a == "--tags":
            tags_only = True
        elif not a.startswith("-"):
            positionals.append(a)
    refspecs = positionals[1:]
    if not refspecs:
        return [], not tags_only, all_refs
    explicit: list[str] = []
    implicit = False
    for spec in refspecs:
        dst = spec.lstrip("+").split(":", 1)[-1]
        dst = dst.removeprefix("refs/").removeprefix("heads/")
        if dst in ("", "HEAD", "@"):
            implicit = True
        elif _UNRESOLVABLE_REF.search(dst):
            all_refs = True  # a variable, substitution or glob: the target branch is unknown, so it may be the default
        else:
            explicit.append(dst)
    return explicit, implicit, all_refs


def _without_known_commits(command: str) -> str:
    """The command with `$H:refs/heads/x` read as `HEAD:refs/heads/x` where `H` surely holds one commit: it is set once, to
    `$(git rev-parse HEAD)` or a literal sha, by a plain statement of its own before the push and in the same folder.
    Anything else stays as it is: an empty variable would make the push delete the branch, and one with a space could name
    a second branch."""
    def commit_of(name: str, before: str) -> bool:
        if len(re.findall(rf"(?<![$\w])(?<!\$\{{){name}\b", command)) != 1:
            return False  # set again, or changed by `read H`, `unset H`, `for H in`
        found = re.search(rf"(?:^|[;\n])[ \t]*{name}=(?:\$\(git rev-parse HEAD\)|[0-9a-f]{{7,40}})[ \t]*(?:;|&&|\n)", before)
        return bool(found) and not _CONDITIONAL.search(_SIMPLE_VALUE.sub("", before[:found.start()])) and not (
            _OTHER_FOLDER.search(before[found.end():]))

    out, pos = [], 0
    for m in re.finditer(r"\S+", command):
        source = _HEAD_SOURCE.match(m.group(0).strip("\"'"))
        if source and commit_of(source.group(1), command[:m.start()]):
            out += [command[pos:m.start()], "HEAD", source.group(2)]
            pos = m.end()
    return "".join([*out, command[pos:]])


def _is_readable_push(segment: str, tokens: list[str], default_branches: tuple[str, ...]) -> bool:
    """Whether one segment is a single `git push` whose destinations are all literal branches other than the default one.
    A `$` or a backtick anywhere in its arguments makes it unreadable (it could add a refspec), and so does an option that
    is not known to leave the destinations alone."""
    if "xargs" in tokens:
        return False  # its input can add a refspec
    tokens = _unwrap(tokens)
    if not tokens or tokens[0].rsplit("/", 1)[-1] != "git" or len(PUSH_WORD.findall(segment)) != 1:
        return False
    sub, args = _git_subcommand(tokens)
    if sub != "push" or _is_delete_push(args) or any("$" in a or "`" in a for a in args):
        return False
    if any(a.startswith("-") and a.split("=", 1)[0] not in _READABLE_PUSH_OPTS for a in args):
        return False
    explicit, implicit, all_refs = _push_destinations(args)
    return bool(explicit) and not implicit and not all_refs and all(
        _LITERAL_BRANCH.match(dst) and dst not in default_branches for dst in explicit)


_PLAIN_WRAPPERS = frozenset({"nohup", "time", "exec", "setsid", "command", "builtin", "nice", "timeout", "sudo", "stdbuf", "watch", "xargs"})
# the options of each wrapper that take their value as the next token
_WRAPPER_OPTS_WITH_ARG = {
    "nice": frozenset({"-n"}),
    "timeout": frozenset({"-k", "-s"}),
    "sudo": frozenset({"-u", "-g", "-h", "-p", "-C", "-D", "-R", "-T", "-U", "-r", "-t"}),
    "stdbuf": frozenset({"-i", "-o", "-e"}),
    "watch": frozenset({"-n", "--interval"}),
    "xargs": frozenset({"-I", "-n", "-P", "-L", "-d", "-a", "-s", "-E"}),
}
_ENV_OPTS_WITH_ARG = frozenset({"-u", "--unset", "-C", "--chdir"})


def _unwrap(tokens: list[str]) -> list[str]:
    """The command a wrapper runs: `env [-i] [-u X] [VAR=v] CMD ...`, `command CMD`, `nohup`, `time`, `exec`, `setsid`,
    `nice [-n N]`, `timeout [opts] DURATION`, `sudo [opts]`, `stdbuf [opts]` and `watch [opts]`. A wrapper that only looks something up (`command -v`) runs nothing."""
    for _ in range(8):  # nested wrappers; bounded
        if not tokens:
            return tokens
        verb = tokens[0].rsplit("/", 1)[-1]
        if verb == "env":
            i = 1
            while i < len(tokens):
                tok = tokens[i]
                if tok in _ENV_OPTS_WITH_ARG:
                    i += 2
                elif tok.startswith("-") or _ASSIGNMENT.match(tok):
                    i += 1
                else:
                    break
            tokens = tokens[i:]
        elif verb in _PLAIN_WRAPPERS:
            if verb == "command" and any(t in ("-v", "-V") for t in tokens[1:3]):
                return []
            i = 1
            while i < len(tokens) and tokens[i].startswith("-"):
                i += 2 if tokens[i] in _WRAPPER_OPTS_WITH_ARG.get(verb, ()) else 1
            if verb == "timeout" and i < len(tokens) and re.match(r"^[\d.]+[smhd]?$", tokens[i]):
                i += 1  # the duration
            tokens = tokens[i:]
        else:
            return tokens
    return tokens


_INTERPRETER = re.compile(r"^(?:python[\d.]*|node(?:js)?|perl|ruby)$")
_EVAL_FLAGS = frozenset({"-c", "-e", "-E", "--eval", "-p", "--print"})
_PAYLOAD_PUSH = re.compile(r"\bgit\b[\s\S]*\bpush\b")
_PAYLOAD_GH = re.compile(r"\bgh\b")


def _interpreter_payloads(command: str) -> list[str]:
    """The code strings handed to `python3 -c`, `node -e`, `perl -e` and `ruby -e` in a command, read from the raw text
    (quoted strings are what they carry). An unbalanced quote yields none: the raw-text checks cover that case."""
    try:
        lexer = shlex.shlex(_strip_heredocs(command), posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        tokens = list(lexer)
    except ValueError:
        return []
    found: list[str] = []
    for i, tok in enumerate(tokens):
        if not _INTERPRETER.match(tok.rsplit("/", 1)[-1]):
            continue
        for j in range(i + 1, min(i + 8, len(tokens))):
            if tokens[j] in (";", "&&", "||", "|", "&"):
                break
            if tokens[j] in _EVAL_FLAGS and j + 1 < len(tokens):
                found.append(tokens[j + 1])
                break
    return found


def _payload_actions(payload: str) -> tuple[set[str], str]:
    """Authority-class actions a code payload names, as text: `git` with `push`, `gh` with a merge, a PUT or a branch
    delete. Always uncertain (text, not a parse), so the guard asks only for push, merge and delete."""
    actions: set[str] = set()
    names: list[str] = []
    if _PAYLOAD_PUSH.search(payload):
        actions.add(PUSH)
        names.append("git push")
    if _PAYLOAD_GH.search(payload):
        if re.search(r"\bmerge\b", payload):
            actions.add(MERGE)
            names.append("a PR merge")
        elif re.search(r"\bPUT\b", payload):
            actions.add(MERGE)
            names.append("a PUT write")
    if re.search(r"--delete-branch|\bDELETE\b", payload) and (_PAYLOAD_GH.search(payload) or _PAYLOAD_PUSH.search(payload)):
        actions.add(DELETE_REMOTE_BRANCH)
        names.append("a delete")
    return actions, ("interpreter payload names " + ", ".join(names)) if names else ""


_API_FIELD_FLAGS = frozenset({"-f", "-F", "--field", "--raw-field", "--input"})
_GRAPHQL_MERGE = re.compile(r"\bmergePullRequest\b|\benablePullRequestAutoMerge\b")
_GRAPHQL_DELETE = re.compile(r"\bdeleteRef\b")
_GRAPHQL_REF_WRITE = re.compile(r"\bupdateRef\b|\bcreateRef\b")
_REFS_PATH = re.compile(r"/git/refs(?:/|$)")
_REFS_HEADS = re.compile(r"/git/refs/heads/(.+)$")


def _gh_api_method(tokens: list[str]) -> str:
    """The HTTP method of a `gh api` call, upper-cased: explicit (`-X PUT`, `-XPUT`, `--method PUT`, `--method=PUT`), else
    POST when it sends fields (`-f`, `-F`, `--field`, `--raw-field`, `--input`), else GET."""
    for i, tok in enumerate(tokens):
        if tok in ("-X", "--method") and i + 1 < len(tokens):
            return tokens[i + 1].upper()
        if tok.startswith("--method="):
            return tok.split("=", 1)[1].upper()
        if tok.startswith("-X") and len(tok) > 2:
            return tok[2:].upper()
    if any(t in _API_FIELD_FLAGS or t.startswith(("--field=", "--raw-field=", "--input=")) or re.match(r"^-[fF].", t) for t in tokens):
        return "POST"
    return "GET"


def _gh_api_actions(tokens: list[str], default_branches: tuple[str, ...]) -> tuple[set[str], bool, list[str]]:
    """(actions, uncertain, details) for one `gh api ...` call (tokens start at `gh`). What it can do to the repository:
    a PUT (a PR merge, or settings such as rulesets and protection), a POST to `/merges`, a GraphQL `mergePullRequest`,
    any DELETE, and a write to `/git/refs` (a ref created, moved or deleted). A GET, a PATCH on a pull request or an
    issue and a POST of a comment stay allowed. A ref write whose target branch cannot be told is flagged uncertain,
    which the guard asks about like a push."""
    method = _gh_api_method(tokens)
    args = [t for t in tokens[2:] if not t.startswith("-")]
    endpoint = next((a for a in args if "/" in a or a == "graphql"), "")
    path = "/" + endpoint.split("?", 1)[0].strip("/")
    text = " ".join(tokens)
    unread_query = re.search(r"(?:^| )(?:--input[ =]|(?:-[fF]|--field|--raw-field)[ =]?query=(?:@|\$|`))", text)
    actions: set[str] = set()
    details: list[str] = []
    uncertain = False
    if endpoint == "graphql" or path == "/graphql":
        if _GRAPHQL_MERGE.search(text) or unread_query:
            actions.add(MERGE)
            details.append("gh api graphql: a pull request merge, or a query that is not in the command")
        if _GRAPHQL_DELETE.search(text):
            actions.add(DELETE_REMOTE_BRANCH)
            details.append("gh api graphql: deleteRef")
        if _GRAPHQL_REF_WRITE.search(text):
            actions.add(PUSH)
            uncertain = True
            details.append("gh api graphql: a ref is created or moved")
        return actions, uncertain, details
    if method == "DELETE":
        actions.add(DELETE_REMOTE_BRANCH)
        details.append("gh api DELETE: a deletion in the repository")
    elif method == "PUT":
        actions.add(MERGE)
        details.append("gh api PUT: a PR merge, or a write to repository settings")
    elif method == "POST" and re.search(r"/merges$", path):
        actions.add(MERGE)
        details.append("gh api POST .../merges: a branch merge")
    elif method in ("POST", "PATCH") and _REFS_PATH.search(path):
        heads = _REFS_HEADS.search(path)
        if method == "PATCH" and heads and heads.group(1) in default_branches:
            actions |= {PUSH, PUSH_DEFAULT_BRANCH}
            details.append("gh api PATCH on the default branch's ref: moves it")
        else:
            actions.add(PUSH)
            uncertain = True
            details.append(f"gh api {method} on git refs: a branch is created or moved, target not known")
    return actions, uncertain, details


def _gh_api_calls(command: str, default_branches: tuple[str, ...]) -> tuple[set[str], bool, list[str]]:
    """Every `gh api` call in the raw command text (quoted arguments are what they carry, so GraphQL bodies are seen),
    through wrappers: `gh` followed by `api`, up to the next command separator."""
    try:
        lexer = shlex.shlex(_strip_heredocs(command).replace("`", " ; "), posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        tokens = list(lexer)
    except ValueError:
        return set(), False, []
    actions: set[str] = set()
    uncertain = False
    details: list[str] = []
    for i, tok in enumerate(tokens):
        if not (tok.rsplit("/", 1)[-1] == "gh" or _VARIABLE.match(tok)) or tokens[i + 1:i + 2] != ["api"]:
            continue
        end = next((j for j in range(i + 1, len(tokens)) if tokens[j] in (";", "&&", "||", "|", "&")), len(tokens))
        a, u, d = _gh_api_actions(tokens[i:end], default_branches)
        actions |= a
        uncertain = uncertain or u
        details += d
    return actions, uncertain, details


def _gh_words(args: list[str]) -> list[str]:
    """The non-flag words of a `gh` command, skipping the value of `-R`/`--repo` (`gh pr -R o/r merge 5`)."""
    words: list[str] = []
    skip = False
    for tok in args:
        if skip:
            skip = False
        elif tok in ("-R", "--repo") or re.match(r"^(?:\d*|&)[<>]{1,2}$", tok):
            skip = True
        elif re.match(r"^(?:\d*|&)[<>]", tok):
            continue
        elif not tok.startswith("-"):
            words.append(tok)
    return words


# the words that can stand before a command in a loop, a condition, a `case` branch or a function body
_SHELL_KEYWORDS = re.compile(r"^(?:(?:do|then|else|elif|if|while|until|!)\s+|case\s+\S+\s+in\s+|[\w*.-]+\)\s*"
                             r"|(?:function\s+)?[\w-]+\s*\(\)\s*(?=[{(])|function\s+[\w-]+\s*(?=\{))+")


def _strip_grouping(segment: str) -> str:
    """A command inside `( ... )` or `{ ...; }`, without the grouping: `(git push origin main)` is `git push origin main`."""
    seg = _SHELL_KEYWORDS.sub("", segment.strip())
    while seg.startswith("("):
        seg = seg[1:].lstrip()
    if seg.startswith("{") and (len(seg) == 1 or seg[1].isspace()):
        seg = seg[1:].lstrip()
    if seg.count(")") > seg.count("("):
        seg = seg.rstrip().rstrip(")").rstrip()
    if seg == "}" or seg.endswith(" }"):
        seg = seg[:-1].rstrip()
    return seg


_VARIABLE = re.compile(r"^\$\{?\w+\}?$")


def _segment_actions(tokens: list[str], default_branches: tuple[str, ...] = DEFAULT_BRANCHES) -> tuple[set[str], bool, bool]:
    """(actions, push_implicit, uncertain_repo) for one segment."""
    tokens = _unwrap(tokens)
    if not tokens:
        return set(), False, False
    verb = tokens[0].rsplit("/", 1)[-1]
    if verb == "git":
        sub, args = _git_subcommand(tokens)
        redirected = any(t in _REPO_REDIRECTING_GIT_OPTS or t.startswith("--git-dir=") or t.startswith("--work-tree=")
                         for t in tokens[1:tokens.index(sub) if sub in tokens else len(tokens)])
        if sub == "commit":
            return {COMMIT}, False, redirected
        if sub == "worktree" and args[:1] == ["remove"]:
            return {DELETE_WORKTREE}, False, False
        if sub in ("push", "send-pack"):
            actions = {PUSH, DELETE_REMOTE_BRANCH} if _is_delete_push(args) else {PUSH}
            explicit, implicit, all_refs = _push_destinations(args)
            if all_refs or any(dst in default_branches for dst in explicit):
                actions.add(PUSH_DEFAULT_BRANCH)
            return actions, implicit, redirected
        return set(), False, False
    if verb == "gh" or (_VARIABLE.match(tokens[0]) and tokens[1:2] in (["pr"], ["api"])):
        rest = _gh_words(tokens[1:])
        delete_branch = any(t in ("-d", "--delete-branch") or t.startswith("--delete-branch=") for t in tokens[1:])
        if rest[:2] == ["pr", "create"]:
            return {OPEN_PR}, False, False
        if rest[:1] == ["pr"] and (rest[1:2] == ["merge"] or re.search(r"[$`{]", "".join(rest[1:2]))):  # unread: may be merge
            return ({MERGE, DELETE_REMOTE_BRANCH} if delete_branch else {MERGE}), False, False
        if rest[:2] == ["pr", "close"] and delete_branch:
            return {DELETE_REMOTE_BRANCH}, False, False
        if rest[:1] == ["api"]:
            joined = " ".join(tokens)
            if re.search(r"(?:-X|--method)[ =]DELETE\b", joined, re.IGNORECASE):
                return {DELETE_REMOTE_BRANCH}, False, False
    return set(), False, False


_REDIRECT_OUT = re.compile(r"^\d*>>?(?!&)(.*)$")


def _writes_via_redirect(tokens: list[str]) -> bool:
    """True when a token redirects output to something other than /dev/null (`> f`, `>>f`, `2> f`)."""
    for i, tok in enumerate(tokens):
        m = _REDIRECT_OUT.match(tok)
        if m:
            target = m.group(1) or (tokens[i + 1] if i + 1 < len(tokens) else "")
            if target != "/dev/null":
                return True
    return False


def _is_read_only(tokens: list[str]) -> bool:
    if not tokens:
        return True
    if _writes_via_redirect(tokens):
        return False
    verb = tokens[0].rsplit("/", 1)[-1]
    if verb in _READ_ONLY_VERBS:
        return True
    if verb == "git":
        sub, _ = _git_subcommand(tokens)
        return sub in _READ_ONLY_GIT
    return False


_UNRESOLVABLE_CD = re.compile(r"[$`*?\[]|^-$|^~[^/]")


def _cd_target(tokens: list[str]) -> tuple[bool, str | None]:
    """(is_cd, literal target). A target is None when it cannot be resolved without running the shell: a variable,
    command substitution, glob, `cd -` or `~user`. A bare `cd` is the home directory."""
    while tokens and tokens[0] in ("(", "{"):  # `( cd x && ... )`
        tokens = tokens[1:]
    if not tokens:
        return False, None
    head = tokens[0].lstrip("(")
    if head not in ("cd", "pushd"):
        return False, None
    args = [t for t in tokens[1:] if t == "-" or not t.startswith("-")]
    if not args:
        return True, "~" if head == "cd" else None
    if len(args) != 1 or _UNRESOLVABLE_CD.search(args[0]):
        return True, None
    return True, args[0]


def _switches_branch(tokens: list[str]) -> bool:
    if not tokens or tokens[0].rsplit("/", 1)[-1] != "git":
        return False
    sub, _ = _git_subcommand(tokens)
    return sub in ("checkout", "switch")


_ALWAYS_CRITICAL = frozenset({MERGE, PUSH_DEFAULT_BRANCH, DELETE_REMOTE_BRANCH, DELETE_WORKTREE})


def _hidden_critical(command: str, default_branches: tuple[str, ...], depth: int = 0) -> set[str]:
    """Critical actions that the segment walk misses: a command with a substitution among its words, and code inside a
    string (`eval`, `sh -c`, a quoted substitution)."""
    actions: set[str] = set()
    for segment in _SEGMENT_SPLIT.split(_joined_substitutions(command)):
        actions |= _segment_actions(_tokens(_strip_grouping(segment)) or [], default_branches)[0]
    for code in _nested_code(command) if depth < 3 else []:
        actions |= _gh_api_calls(code, default_branches)[0] | _hidden_critical(code, default_branches, depth + 1)
    return actions & _ALWAYS_CRITICAL


def classify_command(command: str, default_branches: tuple[str, ...] = DEFAULT_BRANCHES) -> Classification:
    """Classify a Bash command, splitting compound commands and checking every segment.

    Data (heredoc bodies, quoted text) is removed first (`strip_text`), so a note that merely mentions "push" is not one."""
    raw_command = command
    command = strip_text(command)
    actions: set[str] = set()
    details: list[str] = []
    uncertain = False
    push_implicit = False
    switches_branch = False
    cd_chain: list[str] = []
    mentions: list[str] = []
    bad_cd = cd_after_action = False
    # never readable: a push in an `eval` / `sh -c` payload or in a quoted substitution, where nested quotes hide words
    readable_push = not _CODE_PAYLOAD_RE.search(command) and (
        len(PUSH_WORD.findall(command)) == len(PUSH_WORD.findall(strip_text(raw_command, keep_substitutions=False))))
    mentions_governed = any(f in command for f in (AUTHORITY_FILE, *GOVERNING_FILES, *GOVERNING_TEXT_DIRS))

    api_actions, api_uncertain, api_details = _gh_api_calls(raw_command, default_branches)
    actions |= api_actions
    uncertain = uncertain or api_uncertain
    details += api_details
    actions |= _hidden_critical(raw_command, default_branches)
    readable_push = readable_push and PUSH not in api_actions
    for payload in _interpreter_payloads(raw_command):
        payload_actions, payload_detail = _payload_actions(payload)
        if payload_actions:
            actions |= payload_actions
            uncertain = True
            readable_push = False
            details.append(payload_detail)

    if _INDIRECTION.search(command) and _AUTHORITY_WORDS.search(command):
        uncertain = True
        details.append("shell indirection around an authority-class word")

    for segment in _SEGMENT_SPLIT.split(_without_known_commits(command)):
        segment = _strip_grouping(segment)
        if not segment:
            continue
        tokens = _tokens(segment)
        if PUSH_WORD.search(segment) and not _is_readable_push(segment, tokens or [], default_branches):
            readable_push = False
        if tokens is None:
            if _AUTHORITY_WORDS.search(segment):
                uncertain = True
                details.append("unparseable command containing an authority-class word")
            continue
        is_cd, cd_to = _cd_target(tokens)
        if is_cd:
            if {COMMIT, PUSH} & actions:
                cd_after_action = True
            elif cd_to is None:
                bad_cd = True
            else:
                cd_chain.append(cd_to)
            continue
        seg_actions, seg_implicit, seg_redirected = _segment_actions(tokens, default_branches)
        actions |= seg_actions
        if MERGE in seg_actions and DELETE_REMOTE_BRANCH in seg_actions:
            details.append("a PR merge that also deletes the branch")
        push_implicit = push_implicit or seg_implicit
        switches_branch = switches_branch or _switches_branch(tokens)
        if seg_redirected and ({COMMIT, PUSH} & seg_actions):
            uncertain = True
            details.append("git -C/--git-dir/--work-tree: the branch of the repository acted on is not the call's cwd")
        if not _is_read_only(tokens):
            mentions += governing_mentions(segment)
        if mentions_governed and not _is_read_only(tokens):
            seg = segment
            if AUTHORITY_FILE in seg:
                actions.add(AUTHORITY_FILE_EDIT)
                details.append(f"non-read-only command touching {AUTHORITY_FILE}")
            if any(f in seg for f in (*GOVERNING_FILES, *GOVERNING_TEXT_DIRS)):
                actions.add(GOVERNING_FILE_EDIT)
                details.append("non-read-only command touching a governing file")

    if {COMMIT, PUSH} & actions and (bad_cd or cd_after_action):
        uncertain = True
        details.append("a cd/pushd that cannot be resolved, or that follows the commit or push: the branch acted on is not known")
    if switches_branch and ({COMMIT, PUSH} & actions):
        uncertain = True
        details.append("a branch switch in the same command: the branch committed or pushed is not the cwd's current one")
    if DELETE_REMOTE_BRANCH in actions:
        details.append("remote branch deletion")
    return Classification(frozenset(actions), uncertain, "; ".join(dict.fromkeys(details)), push_implicit, tuple(cd_chain),
                          readable_push and PUSH in actions, tuple(dict.fromkeys(mentions)))

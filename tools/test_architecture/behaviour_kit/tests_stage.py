"""The tests stage: the touched domains' tests (@slow included), then every red compared with base by test id.

Order, strictly serial, the host gate before every command: one pytest per selected group on head, a ``--collect-only`` for the @slow list, then each red id rerun alone
on head and (when its file exists there) on base. A group that does not account for every selected test, has no summary or shows INTERNALERROR is a STOP, and so is a collected @slow id with no outcome line in a group's ``-v`` output. A red on head
that is green on base, or new, is a FINDING; a red on both is "pre-existing". Past ``red_rerun_cap`` reds the rest are listed unclassified and the stage is a STOP.
The pytest basetemp is removed after the ``.out`` files are written.
"""
from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from tools.test_architecture.behaviour_kit import pytest_parse, test_selector
from tools.test_architecture.behaviour_kit.model import EXIT_HOST_BUSY, FINDINGS, PASS, STOP, CommandResult, StageResult
from tools.test_architecture.behaviour_kit.runner import Command, clean_env, run_command
from tools.test_architecture.behaviour_kit.static_stage import Context

PYTEST_SUMMARY = re.compile(r"^=+ .* in [\d.]+s")
COLLECT_SUMMARY = re.compile(r"\b(tests?|items?) collected\b|^no tests collected")
RC_NO_TESTS = 5  # pytest: nothing collected
RC_NOT_FOUND = 4  # pytest: a node id that does not exist (a new test inside a file that exists at base)
NOT_FOUND_SUMMARY = re.compile(r"^=+ .* in [\d.]+s|^ERROR: not found:|^\(no match in any of")


def _slug(label: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", label).strip("_") or "x"


class TestsStage:
    __test__ = False  # not a pytest class, whatever its name says
    name = "tests"

    def run(self, ctx: Context) -> StageResult:
        result = StageResult(self.name)
        cfg = ctx.config.tests
        if not cfg.domains:
            result.stops.append("tests: the config has no `tests:` section")
            result.status = STOP
            return result
        head = ctx.trees["head"]
        changed = [x for x in ctx.git(["diff", "--name-only", ctx.base, ctx.head]).splitlines() if x.strip()]
        test_files = sorted(p.relative_to(head).as_posix() for p in (head / "tests").rglob("test_*.py"))
        sel = test_selector.select(changed, cfg, test_files, lambda rel: (head / rel).read_text(encoding="utf-8", errors="replace"))
        result.selection = sel.lines()
        result.notes += sel.uncovered
        result.notes.append("tests selected by naming a changed module: " + (", ".join(f"{m} {n}" for m, n in sorted(sel.name_counts.items())) or "none") + f"; {sel.covered_by_dir} of those sit under a selected directory")
        groups = test_selector.groups(sel, cfg)
        if not groups:
            result.stops.append("tests: nothing was selected (the config's `always` list is empty and no package matched)")
            result.status = STOP
            return result
        tmp = ctx.out / "tmp"
        tmp.mkdir(parents=True, exist_ok=True)
        basetemp = ctx.out / "pytest_basetemp"
        env = clean_env(ctx.python, tmp)
        base_argv = [ctx.python, "-B", "-m", "pytest", "-p", "no:cacheprovider", "-v", "--no-header", "-o", "addopts=", "-rfE", f"--basetemp={basetemp}", *cfg.pytest_args]
        try:
            labels = self._run_groups(ctx, result, groups, base_argv, env)
            collected = not result.stops and self._slow_list(ctx, result, groups, base_argv, env)
            if not result.stops:
                self._reds(ctx, result, groups, base_argv, env)
            if collected:
                self._slow_outcomes(ctx, result, labels)
        finally:
            if basetemp.exists():  # S11: after the .out files are written
                shutil.rmtree(basetemp, ignore_errors=True)
                if not basetemp.exists():
                    result.removed.append(str(basetemp))
        result.status = STOP if result.stops else (FINDINGS if result.findings else PASS)
        return result

    # ------------------------------------------------------------------------------------------------------------------------------ steps
    @staticmethod
    def _step(ctx: Context, result: StageResult, cmd: Command) -> Optional[CommandResult]:
        if ctx.gate() == EXIT_HOST_BUSY:
            result.host_busy = True
            result.stops.append(f"tests: the host became busy (busy_gate rc 9) before {cmd.label}; nothing further ran")
            return None
        res = run_command(cmd, ctx.out, ctx.process)
        result.commands.append(res)
        if not res.passed:
            result.stops.append(f"tests: {res.label}: {res.reason}")
        return res

    def _pytest(self, ctx: Context, label: str, tree: Path, argv: Sequence[str], env: Dict[str, str], summary: "re.Pattern[str]" = PYTEST_SUMMARY, ok: frozenset = frozenset({0, 1})) -> Command:
        return Command(label, list(argv), tree, env, summary, ok)

    def _run_groups(self, ctx: Context, result: StageResult, groups: List[List[str]], base_argv: List[str], env: Dict[str, str]) -> List[str]:
        cfg = ctx.config.tests
        labels: List[str] = []
        for group in groups:
            label = "tests_" + _slug(group[0] if len(group) == 1 else f"files_{len(group)}")
            deselect = [a for h in cfg.heavy_alone if any(t != h and h.startswith(t.rstrip("/") + "/") for t in group) for a in ("--deselect", h)]
            argv = [*base_argv, "-m", cfg.marker, "-n", str(cfg.workers), *deselect, *group]
            res = self._step(ctx, result, self._pytest(ctx, label, ctx.trees["head"], argv, env))
            if res is None:
                break
            labels.append(label)
            if res.passed:
                text = (ctx.out / f"{label}.out").read_text(encoding="utf-8", errors="replace")
                comp = pytest_parse.completeness(text)
                result.notes.append(f"{label}: {comp.describe()}")
                if not comp.ok:
                    result.stops.append(f"tests: {label} did not account for every selected test ({comp.describe()}); a failed step, not a red list")
            if result.stops:
                break
        return labels

    def _slow_list(self, ctx: Context, result: StageResult, groups: List[List[str]], base_argv: List[str], env: Dict[str, str]) -> bool:
        """Collects the @slow ids; True when the list was read and agrees with pytest's own count."""
        targets = [t for g in groups for t in g]
        argv = [*[a for a in base_argv if a != "-v"], "-p", "no:xdist", "--collect-only", "-q", "-m", f"slow and {ctx.config.tests.marker}", *targets]
        res = self._step(ctx, result, self._pytest(ctx, "tests_slow_collect", ctx.trees["head"], argv, env, COLLECT_SUMMARY, frozenset({0, RC_NO_TESTS})))
        if res is None or not res.passed:
            return False
        text = (ctx.out / "tests_slow_collect.out").read_text(encoding="utf-8", errors="replace")
        result.slow_tests = pytest_parse.slow_ids(text)
        expected = pytest_parse.collected_count(text)
        if expected is not None and expected != len(result.slow_tests):  # q131: a tree-form listing (-v with -q) parsed to 0 ids and nothing said so
            result.stops.append(f"tests: the @slow collect-only output says {expected} selected but {len(result.slow_tests)} test ids were read from it")
        (ctx.out / "slow_tests.txt").write_text("".join(f"{t}\n" for t in result.slow_tests), encoding="utf-8")
        return expected is None or expected == len(result.slow_tests)

    def _slow_outcomes(self, ctx: Context, result: StageResult, labels: List[str]) -> None:
        text = "\n".join((ctx.out / f"{label}.out").read_text(encoding="utf-8", errors="replace") for label in labels)
        seen = pytest_parse.outcomes(text, result.slow_tests)
        result.slow_ran = [t for t in result.slow_tests if seen.get(t, "SKIPPED") != "SKIPPED"]
        result.slow_skipped = [t for t in result.slow_tests if seen.get(t) == "SKIPPED"]
        result.stops += [f"tests: a collected @slow test has no outcome line in its group's .out: {t}" for t in result.slow_tests if t not in seen]

    def _reds(self, ctx: Context, result: StageResult, groups: List[List[str]], base_argv: List[str], env: Dict[str, str]) -> None:
        cfg = ctx.config.tests
        ids = sorted({i for out in sorted(ctx.out.glob("tests_*.out")) if out.name != "tests_slow_collect.out" for i in pytest_parse.red_ids(out.read_text(encoding="utf-8", errors="replace"))})
        if not ids:
            result.notes.append("no red test id on head")
            return
        classified, rest = ids[: cfg.red_rerun_cap], ids[cfg.red_rerun_cap:]
        for n, test_id in enumerate(classified, 1):
            rel = test_id.split("::", 1)[0]
            head_rc = self._rerun(ctx, result, f"tests_rerun_head_{n}", ctx.trees["head"], test_id, base_argv, env)
            if head_rc is None:
                return
            if (ctx.trees["base"] / rel).exists():
                base_rc = self._rerun(ctx, result, f"tests_rerun_base_{n}", ctx.trees["base"], test_id, base_argv, env, base=True)
                if base_rc is None:
                    return
            else:
                base_rc = None
            result.notes.append(f"red {n}: head_rc={head_rc} base_rc={'no such file at base' if base_rc is None else 'no such test at base' if base_rc == RC_NOT_FOUND else base_rc} {test_id}")
            if head_rc == 0:
                result.findings.append(f"red in its group run, green alone on head (order-dependent or flaky): {test_id}")
            elif base_rc is None:
                result.findings.append(f"red on head, a new test (no such file at base): {test_id}")
            elif base_rc == RC_NOT_FOUND:
                result.findings.append(f"red on head, a new test (no such test at base): {test_id}")
            elif base_rc == 0:
                result.findings.append(f"red on head, green on base: {test_id}")
            else:
                result.notes.append(f"pre-existing (red on base too): {test_id}")
        if rest:
            result.stops.append(f"tests: {len(ids)} red ids, more than the cap of {cfg.red_rerun_cap}: {len(rest)} are unclassified (listed in the notes); a human looks")
            result.notes += [f"unclassified red: {i}" for i in rest]

    def _rerun(self, ctx: Context, result: StageResult, label: str, tree: Path, test_id: str, base_argv: List[str], env: Dict[str, str], base: bool = False) -> Optional[int]:
        argv = [*base_argv, "-n", "0", test_id]
        # on base only, rc 4 (the id is not there) is an answer: a new test in a file that already exists at base
        cmd = self._pytest(ctx, label, tree, argv, env, NOT_FOUND_SUMMARY, frozenset({0, 1, RC_NOT_FOUND})) if base else self._pytest(ctx, label, tree, argv, env)
        res = self._step(ctx, result, cmd)
        return res.rc if res is not None and res.passed else None

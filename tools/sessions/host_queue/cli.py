"""CLI: python3 -m tools.sessions.host_queue.cli <command>. The queue root comes from --root or the env var in host_queue.yaml."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from tools.sessions import state
from tools.sessions.host_queue import approve, control, install, ledger, prune, standing
from tools.sessions.host_queue.config import REPO_ROOT, load_config
from tools.sessions.host_queue.identity import Refusal, resolve_approver
from tools.sessions.roster import load_roster


def _root(args: argparse.Namespace, env_name: str) -> Path:
    raw = args.root or os.environ.get(env_name, "")
    if not raw:
        raise SystemExit(f"no queue root: pass --root or set {env_name}")
    return Path(raw)


def _live_roots(cfg) -> tuple[Path, ...]:  # noqa: ANN001
    """The live queue root and the live lib dir, from the env vars the config names (empty when unset)."""
    return tuple(Path(v) for v in (os.environ.get(cfg.queue_root_env, ""), os.environ.get(cfg.live_lib_env, "")) if v)


def _gh_cited(job_id: str) -> bool:
    try:
        out = subprocess.run(["gh", "pr", "list", "--state", "open", "--json", "title,body", "--limit", "200"], capture_output=True, text=True, timeout=60, check=True)
    except (OSError, subprocess.SubprocessError):
        return True  # an unanswerable lookup counts as cited
    return job_id in out.stdout


def _ticket_closed(ticket: str) -> bool:
    return (REPO_ROOT / "agent-working/tickets/done" / f"{ticket}.md").is_file()


def main(argv: list[str] | None = None) -> int:  # noqa: C901, PLR0912, PLR0915 - one flat subcommand dispatch; each branch is one v5 command
    """Main."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default="")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("verify")
    ins = sub.add_parser("install")
    ins.add_argument("--force", action="store_true")
    ins.add_argument("--version", choices=("v5", "v6"), default="v6")
    ins.add_argument("--scratch", action="store_true", help="test root only: writes the marker that lets the runner skip the host gate")
    sub.choices["verify"].add_argument("--version", choices=("v5", "v6"), default="v6")
    for name in ("approve", "claim"):
        p = sub.add_parser(name)
        p.add_argument("job_id")
        if name == "approve":
            p.add_argument("--ticket", default="-")
            p.add_argument("--cap-minutes", type=int, default=None, help="rpg-planner: required. Planner path: at most 60, default 60")
            p.add_argument("--cap-mem-mb", type=int, default=None, help="rpg-planner: required. Planner path: at most 2048, default 2048")
    g = sub.add_parser("standing-grant")
    g.add_argument("wrapper")
    g.add_argument("--root-path", action="append", required=True, dest="roots")
    g.add_argument("--run-id", required=True)
    g.add_argument("--phase", required=True)
    g.add_argument("--hours", type=float, default=24)
    sub.add_parser("revoke").add_argument("standing_id")
    w = sub.add_parser("wait")
    w.add_argument("job_id")
    w.add_argument("--max-wait", type=int, required=True)
    wd = sub.add_parser("withdraw")
    wd.add_argument("job_id")
    wd.add_argument("--reason", required=True)
    cn = sub.add_parser("cancel")
    cn.add_argument("job_id")
    cn.add_argument("--reason", required=True)
    sub.add_parser("revert-statuses")
    bf = sub.add_parser("before")
    bf.add_argument("job_id")
    bf.add_argument("--before", required=True, dest="before_id")
    bf.add_argument("--reason", required=True)
    pr = sub.add_parser("prune")
    pr.add_argument("--apply", action="store_true")
    args = ap.parse_args(argv)
    cfg = load_config()
    try:
        if args.cmd == "verify":
            vdir = install.V6_DIR if args.version == "v6" else install.V5_DIR
            install.verify_vendored(vdir)
            live = os.environ.get(cfg.live_lib_env)
            bad = install.verify_live(Path(live), vdir) if live else []
            if live and args.version == "v6" and not install.verify_env(Path(live), cfg):
                bad.append(install.ENV_FILE + " (differs from registries/host_queue.yaml)")
            if live and args.version == "v6" and not (Path(live) / install.INSTALLED_MARKER).is_file():
                bad.append(install.INSTALLED_MARKER + " (missing: the client scripts would refuse to run)")
            print("vendored files verified" + (f"; live differs: {bad}" if bad else ""))
            return 1 if bad else 0
        root = _root(args, cfg.queue_root_env)
        if args.cmd == "install":
            vdir = install.V6_DIR if args.version == "v6" else install.V5_DIR
            print("\n".join(install.install(root, args.force, vdir, cfg=cfg, scratch=args.scratch, live_roots=_live_roots(cfg))))
            return 0
        roster = load_roster(REPO_ROOT)
        if args.cmd == "wait":
            rc = subprocess.run([str(root / "host_wait.sh"), args.job_id, str(args.max_wait)], check=False).returncode
            if rc == 3:
                row = ledger.get(root, args.job_id) or []
                print(f"waiting_host {args.job_id} console={row[8] if len(row) > 8 else '-'}")
            return rc
        if args.cmd == "prune":
            picked, skipped = prune.plan(root, cfg, _ticket_closed, _gh_cited)
            for s in skipped:
                print(f"skip {s.job_id}: {s.reason}")
            for c in picked:
                print(f"{'prune' if args.apply else 'would prune'} {c.job_id} {c.bytes} bytes")
            if args.apply:
                prune.apply(root, cfg, picked)
            return 0
        if args.cmd == "revoke":
            print("revoked" if standing.revoke(root, args.standing_id) else "no such standing approval")
            return 0
        approver = resolve_approver(os.environ, roster, state.state_root(str(REPO_ROOT)))
        if args.cmd == "withdraw":
            control.withdraw(root, args.job_id, approver, roster, args.reason)
            print(f"withdrawn {args.job_id} by {approver.instance}")
            return 0
        if args.cmd == "cancel":
            outcome = control.cancel(root, args.job_id, approver, roster, args.reason)
            print(f"{outcome} {args.job_id} by {approver.instance}" + ("" if outcome == "withdrawn" else ": the runner ends the job, then the row says cancelled"))
            return 0
        if args.cmd == "revert-statuses":
            done = control.revert_statuses(root, approver)
            print(f"reverted {len(done)} row(s) to stopped: {' '.join(done)}")
            return 0
        if args.cmd == "before":
            control.move_before(root, args.job_id, args.before_id, approver, args.reason)
            print(f"moved {args.job_id} before {args.before_id} by {approver.instance}")
            return 0
        if args.cmd == "approve":
            res = approve.approve(root, args.job_id, approver, roster, cfg, REPO_ROOT, ticket=args.ticket,
                                  cap_minutes=args.cap_minutes, cap_mem_mb=args.cap_mem_mb)
        elif args.cmd == "claim":
            res = standing.claim(root, args.job_id, roster, cfg, REPO_ROOT)
        else:
            print(standing.grant(root, approver, Path(args.wrapper), args.roots, args.run_id, args.phase, args.hours, cfg, REPO_ROOT))
            return 0
        print(f"approved {res.job_id} class={res.job_class} path={res.path} by {res.approver.instance}")
        return 0
    except (Refusal, install.InstallError, ledger.LedgerError, PermissionError) as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

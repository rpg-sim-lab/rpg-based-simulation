"""Reproduce the architecture-reviewer invocation coverage from a pinned ref (reads blobs with git show; no checkout)."""
import csv, io, json, math, subprocess, collections
REF = "169deedc017bd8285aa8676f47bbf06eeeb58edc"; SINCE = "2026-10-19"
def git(*a): return subprocess.check_output(["git", *a], text=True)
D = "agent-working/agent-monitoring/data"
paths = git("ls-tree", "-r", "--name-only", REF, D).split()
closed = set()
for r in csv.DictReader(io.StringIO(git("show", f"{REF}:agent-working/tickets/working_log.csv"))):
    if r["timestamp"] >= SINCE: closed.add(r["ticket_id"])
for p in paths:
    if p.endswith(".working_log.jsonl"):
        for l in git("show", f"{REF}:{p}").splitlines():
            if l.strip():
                r = json.loads(l)
                if r.get("timestamp", "") >= SINCE and r.get("ticket_id"): closed.add(r["ticket_id"])
any_ev, av = set(), []
for p in paths:
    if p.endswith(".events.jsonl"):
        for l in git("show", f"{REF}:{p}").splitlines():
            if not l.strip(): continue
            e = json.loads(l); t = e.get("ticket_id") or e.get("run_id")
            if e.get("phase"): any_ev.add(t)
            if e.get("phase") == "Architecture-Verify": av.append(e)
def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - m) / d, (c + m) / d
ran = [e for e in av if e.get("status") not in ("skipped",)]
sk = collections.Counter((e.get("status"), e.get("skip_reason")) for e in av)
lo, hi = wilson(len(ran), len(closed))
print(f"ref {REF[:9]} since {SINCE}\nclosed tickets {len(closed)}; with any phase event {len(closed & any_ev)}; none {len(closed - any_ev)}")
print(f"Architecture-Verify events {len(av)}: {dict(sk)}")
print(f"reviewer ran (status not skipped): {len(ran)} -> " + ", ".join(f"{e.get('ticket_id')} ({e.get('agent')})" for e in ran))
print(f"coverage {len(ran)}/{len(closed)} = {len(ran)/len(closed):.2%}  Wilson95 {lo:.2%} to {hi:.2%}")

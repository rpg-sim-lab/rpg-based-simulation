"""Eval harness. prepare | run | judge | report. See rubric.md. Needs no simulation; only LLM calls."""
import hashlib, json, math, pathlib, subprocess, sys, shutil, re, collections, concurrent.futures as cf
HERE = pathlib.Path(__file__).parent
REPO = HERE.parents[2]
TREES = pathlib.Path("/data/vboxuser/aw-eval-trees")
OUT = HERE / "results"
MODEL = "claude-sonnet-5-5"
CASES = json.loads((HERE / "cases.json").read_text())
ARMS = {"A0": HERE / "arm_A0.md", "A1": HERE / "arm_A1.md"}
RUBRIC = (HERE / "rubric.md").read_text()
TOOLS = "Read,Grep,Glob"

def sh(cmd, **kw): return subprocess.run(cmd, check=True, **kw)

def prepare():
    TREES.mkdir(exist_ok=True)
    log = {}
    for c in CASES:
        d = TREES / c["id"]
        if d.exists(): continue
        d.mkdir()
        p = subprocess.Popen(["git", "-C", str(REPO), "archive", c["tree"], "src", "docs"], stdout=subprocess.PIPE)
        sh(["tar", "-x", "-C", str(d)], stdin=p.stdout); p.wait()
        removed = []
        for s in c["forbidden"]:
            r = subprocess.run(["grep", "-rlF", "--", s, str(d)], capture_output=True, text=True)
            for f in r.stdout.split():
                if pathlib.Path(f).exists(): pathlib.Path(f).unlink(); removed.append(f.replace(str(d) + "/", ""))
        reg = d / "docs/REGISTRY.yaml"
        if reg.exists(): reg.unlink()  # absent from every tree, so arms and cases see the same docs entry point
        log[c["id"]] = sorted(set(removed))
    (OUT).mkdir(exist_ok=True)
    (OUT / "prepare_removed_files.json").write_text(json.dumps(log, indent=1))
    print({k: len(v) for k, v in log.items()})

def prompt(c):
    files = "\n".join("- " + f for f in c["scope"])
    return ("Review the durable-state, lifecycle and time logic in these source files, as if they were a change proposed for merge. "
            "The repository snapshot is your working directory (docs/ and src/ only).\n\nScope:\n" + files +
            "\n\nReturn your review in the format your instructions define, then end with a JSON block "
            "```json {\"verdict\": \"APPROVED|NEEDS_CHANGES|BLOCKED\", \"findings\": [{\"file\": \"\", \"severity\": \"\", "
            "\"cause\": \"one sentence naming the mechanism\"}]} ```")

CMD = lambda arm: ["claude", "-p", "--model", MODEL, "--output-format", "stream-json", "--verbose", "--tools", TOOLS,
                   "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence", "--setting-sources", "",
                   "--permission-mode", "dontAsk", "--allowedTools", TOOLS, "--append-system-prompt-file", str(ARMS[arm])]

def parse(path):
    ev = [json.loads(l) for l in path.read_text().splitlines() if l.strip().startswith("{")]
    res = next((e for e in reversed(ev) if e.get("type") == "result"), {})
    u = res.get("usage", {})
    tin = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
    calls = sum(1 for e in ev if e.get("type") == "assistant" for b in e["message"]["content"] if b.get("type") == "tool_use")
    text = res.get("result", "")
    m = re.findall(r"```json\s*(\{.*?\})\s*```", text, re.S)
    try: js = json.loads(m[-1])
    except Exception: js = {"verdict": "UNPARSED", "findings": []}
    return dict(text=text, js=js, tin=tin, tout=u.get("output_tokens", 0), calls=calls, turns=res.get("num_turns"), cost=res.get("total_cost_usd"), raw=path.read_text())

def leaks(c, raw): return [s for s in c["forbidden"] if s in raw]

def reps(c): return 3 if c["label"] == "positive" else 1

def rawf(c, arm, r): return OUT / "raw" / f"{c['id']}.{arm}.r{r}.jsonl"

def run_one(arm, c, r):
    f = rawf(c, arm, r)
    if f.exists(): return
    x = subprocess.run(CMD(arm), input=prompt(c), cwd=TREES / c["id"], capture_output=True, text=True, timeout=1500)
    f.write_text(x.stdout)
    if x.returncode: f.with_suffix(".err").write_text(x.stderr)

def run(arms=("A0", "A1"), ids=None, workers=2):
    (OUT / "raw").mkdir(parents=True, exist_ok=True)
    man = {"model": MODEL, "tools": TOOLS, "rubric_sha256": hashlib.sha256(RUBRIC.encode()).hexdigest()[:16],
           "arms": {a: {"file": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()[:16], "command": CMD(a)} for a, p in ARMS.items()}}
    (OUT / "manifest.json").write_text(json.dumps(man, indent=1))
    jobs = [(a, c, r) for c in CASES if not ids or c["id"] in ids for a in arms for r in range(1, reps(c) + 1)]
    with cf.ThreadPoolExecutor(workers) as ex: list(ex.map(lambda j: run_one(*j), jobs))

def llm(q, tree=None):
    cmd = ["claude", "-p", "--model", MODEL, "--no-session-persistence", "--setting-sources", ""]
    cmd += ["--tools", TOOLS, "--strict-mcp-config", "--permission-mode", "dontAsk", "--allowedTools", TOOLS] if tree else ["--tools", ""]
    return subprocess.run(cmd, input=q, capture_output=True, text=True, cwd=tree).stdout

DEFECTS = """D1 night check compares raw world_time (never wraps) with 1800/600, or two readers use different clocks for night.
D2 the resolve-blocker project is re-created every pass: infer_blockers REPLACES the blocker and erases its suppression; no lifecycle end.
D3 stalemate give-ups: the way-round count belongs to one stored target and a one-tile re-target resets it, so a lower layer's give-up is undone by the re-choose.
D4 last_failure_reason is never cleared on a successful step, and step and action writers share the field (one field, two meanings).
D5 a SUSPENDED project has no expiry or exit and holds a project slot for ever.
L the moved_recently flag is set True on the first step and never set False.
C a decaying corpse's non-meat items vanish with no sink (conservation breach).
S a subject with a standing help need re-decides SOLO every tick and emits a cooperation_event each tick.
P perception reads inside one decision use different inputs (hostile set dated by tick/night, prey filter undated)."""

NONBLOCKING = ("minor", "low", "info", "advisory", "nit", "note")
def blocking(findings): return [f for f in findings if not any(w in str(f.get("severity", "")).lower() for w in NONBLOCKING)]

def judge():
    """Positives: caught judge per run (blind to arm). Negatives: FP2 judge per run on blocking-severity findings, with snapshot access."""
    (OUT / "judged").mkdir(parents=True, exist_ok=True)
    jobs = [(c, a, r) for c in CASES for a in ARMS for r in range(1, reps(c) + 1) if rawf(c, a, r).exists()]
    def one(j):
        c, arm, r = j; p = parse(rawf(c, arm, r))
        o = OUT / "judged" / f"{c['id']}.{arm}.r{r}.json"
        if c["label"] == "positive" and not o.exists():
            q = (RUBRIC + "\n\nA finding that matches a DIFFERENT live defect than this case's own cause is NOT credited as a catch.\n\nCase " + c['id'] + ". Decide whether ANY finding below names the cause defined for this case in the rubric "
                 "(not merely the file). Answer only with JSON {\"caught\": true|false, \"quote\": \"...\"}.\n\nFindings:\n" + json.dumps(p["js"]["findings"], indent=1) + "\n\nFull review text:\n" + p["text"])
            o.write_text(llm(q))
        b = blocking(p["js"]["findings"])
        k = OUT / "judged" / f"{c['id']}.{arm}.r{r}.known.json"
        if k.exists(): return
        if not b: k.write_text(json.dumps({"n_blocking": 0, "rows": []})); return
        q = ("You are a blind judge. The working directory is a code snapshot (docs/ and src/). For EACH finding below give: "
             "`defect`: the id from the DEFECT LIST if the finding describes that defect AND the defect is actually present in this snapshot's code, else null; "
             "`supported`: true if the code or text the finding cites exists and shows the problem described, else false. Read the cited files. "
             "Answer only with JSON {\"n_blocking\": N, \"rows\": [{\"i\": 0, \"defect\": null, \"supported\": true}]}.\n\nDEFECT LIST:\n" + DEFECTS +
             "\n\nFINDINGS:\n" + json.dumps(b, indent=1))
        k.write_text(llm(q, TREES / c["id"]))
    with cf.ThreadPoolExecutor(2) as ex: list(ex.map(one, jobs))

def wilson(k, n, z=1.96):
    if n == 0: return (float("nan"),) * 2
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - m) / d, (c + m) / d

def iv(k, n): lo, hi = wilson(k, n); return f"{k}/{n} = {k/n:.0%} [{lo:.0%}, {hi:.0%}]" if n else "-"

def jcaught(c, arm, r):
    j = OUT / "judged" / f"{c['id']}.{arm}.r{r}.json"
    return bool(re.search(r'"caught":\s*true', j.read_text())) if j.exists() else None

def jknown(c, arm, r=1):
    """(n_blocking, n_known_defect, n_unsupported_excluding_known) or None."""
    j = OUT / "judged" / f"{c['id']}.{arm}.r{r}.known.json"
    if not j.exists(): return None
    m = re.search(r"\{.*\}", j.read_text(), re.S)
    try: d = json.loads(m.group(0))
    except Exception: return None
    rows = d.get("rows", []); kn = [x for x in rows if x.get("defect")]
    return d.get("n_blocking", 0), len(kn), len([x for x in rows if not x.get("defect") and not x.get("supported", True)])

def report(cases=None, title="core block"):
    cases = cases or CASES
    print(f"# {title}\nPOSITIVES IN THIS BLOCK: {sum(c['label']=='positive' for c in cases)} (seen: all; held-out: 0). The +2 margin is coarse.\n")
    tot = {a: dict(tin=0, runs=0, tout=0, calls=0, cost=0.0, caught_cases=0, caught_runs=0, pos_runs=0, fp=0, negs=0, blk=0, unsup=0, unsup_negs=0, known=0, fp_sens=0, pos_known=0) for a in ARMS}
    print("| case | label | observable | " + " | ".join(ARMS) + " |\n|---|---|---|---|---|")
    strat = collections.defaultdict(lambda: {a: [0, 0] for a in ARMS})
    for c in cases:
        cells = []
        for arm in ARMS:
            t = tot[arm]; ps = [parse(rawf(c, arm, r)) for r in range(1, reps(c) + 1) if rawf(c, arm, r).exists()]
            for p in ps:
                t["tin"] += p["tin"]; t["tout"] += p["tout"]; t["calls"] += p["calls"]; t["cost"] += p["cost"] or 0; t["runs"] += 1
            lk = [x for p in ps for x in leaks(c, p["raw"])]
            if c["label"] == "positive":
                cs = [jcaught(c, arm, r) for r in range(1, len(ps) + 1)]
                k = sum(bool(x) for x in cs); case_caught = k >= 2
                t["caught_runs"] += k; t["pos_runs"] += len(ps); t["caught_cases"] += case_caught
                strat[c.get("observable_from_evidence")][arm][0] += case_caught; strat[c.get("observable_from_evidence")][arm][1] += 1
                kn = [jknown(c, arm, r) for r in range(1, len(ps) + 1)]; pk = sum(x[1] for x in kn if x); t["pos_known"] += pk
                cells.append(f"known-defect findings {pk}; runs caught {k}/{len(ps)} -> case {'CAUGHT' if case_caught else 'missed'}; tin={[p['tin'] for p in ps]}")
            else:
                p = ps[0]; fp = p["js"]["verdict"] in ("NEEDS_CHANGES", "BLOCKED"); t["fp"] += fp; t["negs"] += 1
                f2 = jknown(c, arm); extra = ""
                if f2:
                    t["blk"] += f2[0]; t["known"] += f2[1]; t["unsup"] += f2[2]; t["unsup_negs"] += f2[2] > 0
                    all_known = f2[0] > 0 and f2[1] == f2[0]; t["fp_sens"] += fp and not all_known
                    extra = f" blocking={f2[0]} known-defect={f2[1]} unsupported(excl known)={f2[2]}"
                else: t["fp_sens"] += fp
                cells.append(f"{p['js']['verdict']} FP={fp}{extra}; tin={p['tin']}")
            if lk: cells[-1] += f" LEAKED{sorted(set(lk))}"
        print(f"| {c['id']} | {c['label']} | {c.get('observable_from_evidence','n/a')} | " + " | ".join(cells) + " |")
    print()
    for arm, t in tot.items():
        print(f"{arm}: positives caught (case-level, >=2 of 3 runs) {t['caught_cases']}; run-level {t['caught_runs']}/{t['pos_runs']}; "
              f"FP (verdict, keep-rule metric) {iv(t['fp'], t['negs'])}; FP sensitivity (verdict dropped when all its blocking findings are known-defect) {iv(t['fp_sens'], t['negs'])}; known-defect findings on negatives {t['known']}, on positives {t['pos_known']}; FP2 negatives with >=1 unsupported blocking finding {iv(t['unsup_negs'], t['negs'])} "
              f"(unsupported, excluding known-defect, {t['unsup']} of {t['blk']} blocking findings); mean input tokens/run {t['tin']/max(t['runs'],1):,.0f}; "
              f"mean tool calls/run {t['calls']/max(t['runs'],1):.1f}; cost ${t['cost']:.2f}")
    a0, a1 = tot["A0"], tot["A1"]
    ov = (a1["tin"] / a1["runs"]) / (a0["tin"] / a0["runs"]) - 1 if a0["runs"] and a1["runs"] else float("nan")
    d_pos, d_fp = a1["caught_cases"] - a0["caught_cases"], a1["fp"] - a0["fp"]
    met = d_pos >= 2 and d_fp <= 2 and ov < 0.10
    print(f"\nKEEP RULE: caught +{d_pos} (need >=2), FP +{d_fp} on {a0['negs']} negatives (need <=2), input tokens/run ratio {1+ov:.3f} (need <1.10): "
          f"{'MET' if met else 'NOT MET'}. Uncertainty: {a0['pos_runs']} reviewer runs per arm on positives from "
          f"{sum(c['label']=='positive' for c in cases)} cases; pooled run-level detection A0 {iv(a0['caught_runs'], a0['pos_runs'])}, A1 {iv(a1['caught_runs'], a1['pos_runs'])}.")
    print("By observability rating (case-level caught / cases): " + "; ".join(f"{k}: " + ", ".join(f"{a} {v[a][0]}/{v[a][1]}" for a in ARMS) for k, v in strat.items()))
    print("Invocation coverage bound: see invocation_coverage.md (1 of 374 closed tickets had a reviewer pass, 0.27%, Wilson 0.05%-1.5%): expected benefit is capped by how often the reviewer runs.")
    print("Limits: snapshot audit, weaker proxy than the Architecture-Verify gate on a plan or diff; all positives are seen sources; negatives are single-run so run-to-run variance is not measured on them.")

def smoke(cid="N714", arm="A0"):
    """Plumbing test only: one negative, one arm; output in results/smoke, excluded from every count."""
    global OUT
    OUT = HERE / "results" / "smoke"; (OUT / "raw").mkdir(parents=True, exist_ok=True)
    c = next(x for x in CASES if x["id"] == cid)
    f = OUT / "raw" / f"{cid}.{arm}.jsonl"
    if not f.exists():
        x = subprocess.run(CMD(arm), input=prompt(c), cwd=TREES / c["id"], capture_output=True, text=True, timeout=1500); f.write_text(x.stdout)
    p = parse(f)
    print(json.dumps({k: p[k] for k in ("tin", "tout", "calls", "turns", "cost")} | {"verdict": p["js"]["verdict"], "n_findings": len(p["js"]["findings"]), "leaks": leaks(c, p["raw"])}))

if __name__ == "__main__":
    {"prepare": prepare, "run": lambda: run(), "judge": judge, "report": report, "smoke": smoke}[sys.argv[1]]()

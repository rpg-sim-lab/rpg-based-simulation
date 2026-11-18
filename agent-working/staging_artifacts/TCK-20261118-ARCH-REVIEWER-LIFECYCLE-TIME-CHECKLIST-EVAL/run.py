"""Eval harness. prepare | run | judge | report. See rubric.md. Needs no simulation; only LLM calls."""
import hashlib, json, pathlib, subprocess, sys, shutil, re, concurrent.futures as cf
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

def run_one(arm, c):
    f = OUT / "raw" / f"{c['id']}.{arm}.jsonl"
    if f.exists(): return
    r = subprocess.run(CMD(arm), input=prompt(c), cwd=TREES / c["id"], capture_output=True, text=True, timeout=1500)
    f.write_text(r.stdout)
    if r.returncode: (f.with_suffix(".err")).write_text(r.stderr)

def run(arms=("A0", "A1"), ids=None, workers=2):
    (OUT / "raw").mkdir(parents=True, exist_ok=True)
    man = {"model": MODEL, "tools": TOOLS, "rubric_sha256": hashlib.sha256(RUBRIC.encode()).hexdigest()[:16],
           "arms": {a: {"file": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()[:16], "command": CMD(a)} for a, p in ARMS.items()}}
    (OUT / "manifest.json").write_text(json.dumps(man, indent=1))
    jobs = [(a, c) for c in CASES if not ids or c["id"] in ids for a in arms]
    with cf.ThreadPoolExecutor(workers) as ex: list(ex.map(lambda j: run_one(*j), jobs))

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

def judge():
    (OUT / "judged").mkdir(exist_ok=True)
    for c in CASES:
        if c["label"] != "positive": continue
        for arm in ARMS:
            f = OUT / "raw" / f"{c['id']}.{arm}.jsonl"; o = OUT / "judged" / f"{c['id']}.{arm}.json"
            if o.exists() or not f.exists(): continue
            p = parse(f)
            q = (RUBRIC + f"\n\nCase {c['id']}. Decide whether ANY finding below names the cause defined for this case in the rubric "
                 "(not merely the file). Answer only with JSON {\"caught\": true|false, \"quote\": \"...\"}.\n\nFindings:\n" + json.dumps(p["js"]["findings"], indent=1) + "\n\nFull review text:\n" + p["text"])
            r = subprocess.run(["claude", "-p", "--model", MODEL, "--tools", "", "--no-session-persistence", "--setting-sources", ""], input=q, capture_output=True, text=True)
            o.write_text(r.stdout)

def report():
    rows, tot = [], {a: dict(tin=0, tout=0, calls=0, caught=0, fp=0, cost=0.0) for a in ARMS}
    for c in CASES:
        row = [c["id"], c["label"]]
        for arm in ARMS:
            f = OUT / "raw" / f"{c['id']}.{arm}.jsonl"
            if not f.exists(): row.append("-"); continue
            p = parse(f); t = tot[arm]
            t["tin"] += p["tin"]; t["tout"] += p["tout"]; t["calls"] += p["calls"]; t["cost"] += p["cost"] or 0
            lk = leaks(c, p["raw"])
            if c["label"] == "positive":
                j = OUT / "judged" / f"{c['id']}.{arm}.json"
                caught = bool(re.search(r'"caught":\s*true', j.read_text())) if j.exists() else None
                t["caught"] += bool(caught); cell = f"caught={caught}"
            else:
                fp = p["js"]["verdict"] in ("NEEDS_CHANGES", "BLOCKED"); t["fp"] += fp; cell = f"FP={fp}"
            row.append(f"{p['js']['verdict']} n={len(p['js']['findings'])} {cell} tin={p['tin']} calls={p['calls']}" + (f" LEAKED{lk}" if lk else ""))
        rows.append(row)
    print("| case | label | A0 | A1 |\n|---|---|---|---|"); [print("| " + " | ".join(r) + " |") for r in rows]
    a0, a1 = tot["A0"], tot["A1"]
    ov = (a1["tin"] - a0["tin"]) / a0["tin"] if a0["tin"] else float("nan")
    ok = (a1["caught"] - a0["caught"] >= 2) and (a1["fp"] - a0["fp"] <= 2) and ov < 0.10
    print(json.dumps(tot, indent=1)); print(f"input-token overhead {ov:.3%}; keep rule: {'PASS' if ok else 'FAIL'}")

def smoke(cid="N714", arm="A0"):
    """Plumbing test only: one negative, one arm; output in results/smoke, excluded from every count."""
    global OUT
    OUT = HERE / "results" / "smoke"; (OUT / "raw").mkdir(parents=True, exist_ok=True)
    c = next(x for x in CASES if x["id"] == cid)
    run_one(arm, c)
    f = OUT / "raw" / f"{cid}.{arm}.jsonl"; p = parse(f)
    print(json.dumps({k: p[k] for k in ("tin", "tout", "calls", "turns", "cost")} | {"verdict": p["js"]["verdict"], "n_findings": len(p["js"]["findings"]), "leaks": leaks(c, p["raw"]), "err": (f.with_suffix(".err").read_text()[:500] if f.with_suffix(".err").exists() else None)}))

if __name__ == "__main__":
    {"prepare": prepare, "run": lambda: run(), "judge": judge, "report": report, "smoke": smoke}[sys.argv[1]]()

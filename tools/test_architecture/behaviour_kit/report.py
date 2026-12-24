"""``report.json`` and ``report.md``: one header, one section per stage, a FINDINGS list, a STOP list, the hand steps and a block to paste into the PR body."""
from __future__ import annotations

import json
from dataclasses import asdict
from typing import Any, Dict, List

from tools.test_architecture.behaviour_kit.model import NOT_AUTOMATED, StageResult

SCHEMA = 1
MAX_LISTED = 40  # per list in report.md; report.json keeps every entry


def build(header: Dict[str, Any], stages: List[StageResult], preflight_stops: List[str], cleanup: Dict[str, List[str]], rerun: Dict[str, Any], code: int) -> Dict[str, Any]:
    findings = [f"{s.name}: {f}" if not f.startswith(s.name) else f for s in stages for f in s.findings]
    stops = list(preflight_stops) + [x for s in stages for x in s.stops]
    return {
        "schema": SCHEMA,
        "header": header,
        "exit_code": code,
        "stages": [asdict(s) for s in stages],
        "findings": findings,
        "stops": stops,
        "hand_steps": [s.hand_step for s in stages if s.status == NOT_AUTOMATED],
        "cleanup": cleanup,
        "rerun": rerun,
    }


def _listed(items: List[str]) -> List[str]:
    shown = [f"- {i}" for i in items[:MAX_LISTED]]
    if len(items) > MAX_LISTED:
        shown.append(f"- ... and {len(items) - MAX_LISTED} more (all in report.json)")
    return shown or ["- none"]


def _slow_counts(stage: Dict[str, Any]) -> str:
    """"collected N, ran N", read from the group outputs; never "ran" from the collect-only list alone."""
    collected, ran = stage.get("slow_tests", []), stage.get("slow_ran")
    if ran is None:
        return (f"collected {len(collected)}, " if collected else "") + "outcomes not read (the tests stage stopped first)"
    skipped = len(stage.get("slow_skipped", []))
    missing = len(collected) - len(ran) - skipped
    return f"collected {len(collected)}, ran {len(ran)}" + (f", skipped {skipped}" if skipped else "") + (f", no outcome line {missing}" if missing else "")


def _slow_ids(stage: Dict[str, Any]) -> List[str]:
    """Each collected id as `id`, marked when it did not run."""
    ran, skipped = stage.get("slow_ran"), set(stage.get("slow_skipped", []))
    ran_set = set(ran or [])
    return [f"`{i}`" + ("" if ran is None or i in ran_set else " (skipped)" if i in skipped else " (no outcome line)") for i in stage.get("slow_tests", [])]


def _slow_block(stages: List[Dict[str, Any]]) -> List[str]:
    stage = next((s for s in stages if s["name"] == "tests"), None)
    if stage is None or stage["status"] == NOT_AUTOMATED:
        return ["- @slow tests: none (the tests stage did not run)"]
    ids = _slow_ids(stage)
    return [f"- @slow tests: {_slow_counts(stage)}", *[f"  - {i}" for i in ids[:MAX_LISTED]], *([f"  - ... and {len(ids) - MAX_LISTED} more (slow_tests.txt, report.json)"] if len(ids) > MAX_LISTED else [])]


def render_md(data: Dict[str, Any]) -> str:
    h = data["header"]
    lines = [
        "# Behaviour kit report",
        "",
        f"- base: `{h.get('base')}`",
        f"- kitted head: `{h.get('head')}`",
        f"- config sha256: `{h.get('config_sha256')}`",
        f"- host slot: {h.get('host_slot_id')}",
        f"- run id: {h.get('run_id')}",
        *([f"- resumed attempt {h['attempt']}"] if h.get("attempt", 1) > 1 else []),
        f"- tool versions: {', '.join(f'{k} {v}' for k, v in sorted(h.get('tool_versions', {}).items()))}",
        f"- exit code: {data['exit_code']}",
        "",
        "## Helper shas (read from the kitted head, not from the running kit)",
        *[f"- `{p}`: {s}" for p, s in sorted(h.get("helper_shas", {}).items())],
        "",
    ]
    for s in data["stages"]:
        lines += [f"## Stage: {s['name']} ({s['status']})", ""]
        if s["hand_step"]:
            lines += [s["hand_step"], ""]
        for c in s["commands"]:
            lines.append(f"- `{c['out']}`: {'pass' if c['passed'] else 'NOT A PASS: ' + c['reason']} (rc {c['rc']})")
        lines += [f"- note: {n}" for n in s["notes"]]
        if s.get("tables"):
            lines += ["", *s["tables"]]
        if s.get("selection"):
            lines += ["", f"Selected targets ({len(s['selection'])}), each with the reasons that picked it:", *[f"- {x}" for x in s["selection"]]]
        if s.get("slow_tests"):
            lines += ["", f"@slow tests ({_slow_counts(s)}):", *_listed(_slow_ids(s))]
        lines.append("")
    lines += ["## FINDINGS", *_listed(data["findings"]), "", "## STOP", *_listed(data["stops"]), "", "## Hand steps", *_listed(data["hand_steps"]), ""]
    rr = data["rerun"]
    if rr:
        lines += ["## Rerun rule", f"- rerun needed: {rr.get('needed')}", *[f"- {r}" for r in rr.get("reasons", [])], ""]
    removed = data["cleanup"]
    lines += ["## Removed by the kit", *_listed([p for ps in removed.values() for p in ps]), ""]
    lines += [
        "## Paste into PR body",
        "",
        f"Behaviour kit: base `{h.get('base')}`, head `{h.get('head')}`, config `{str(h.get('config_sha256'))[:12]}`, exit {data['exit_code']}.",
        *[f"- {s['name']}: {s['status']}" for s in data["stages"]],
        f"- findings: {len(data['findings'])}, stops: {len(data['stops'])}",
        *[f"- hand step: {x}" for x in data["hand_steps"]],
        *_slow_block(data["stages"]),
        "",
    ]
    return "\n".join(lines)


def write(out_dir, data: Dict[str, Any]) -> None:
    (out_dir / "report.json").write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (out_dir / "report.md").write_text(render_md(data), encoding="utf-8")

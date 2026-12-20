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
        f"- tool versions: {', '.join(f'{k} {v}' for k, v in sorted(h.get('tool_versions', {}).items()))}",
        f"- exit code: {data['exit_code']}",
        "",
        "## Helper shas",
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
        "- @slow tests that ran: none (the tests stage is not automated yet)",
        "",
    ]
    return "\n".join(lines)


def write(out_dir, data: Dict[str, Any]) -> None:
    (out_dir / "report.json").write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (out_dir / "report.md").write_text(render_md(data), encoding="utf-8")

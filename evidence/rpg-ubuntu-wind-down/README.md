# RPG ubuntu host wind-down data (owner #1093 7898379701)

Copied before the ubuntu host's disk is wiped. Nothing here is merged; cite this branch by sha.

- `r3a/<root>/`, for the three sealed SimQ roots (r3a-control-2 = CONTROL on c06874b56, r3a-r3a-arm-2 = R3A arm on 75ec9efbd, r3a-repin = 12-17 729-run re-pin on f0d28e556): the root's own SHA256SUMS, KIT_SHA256, STATUS, summaries, and `cell_json.tar.gz` (every cells/*/cell.json). The full roots (1.8 to 3.0 GB each: trees, run dirs, pytest logs) are not kept.
- `r3a/r3a-attribution.tsv`: the CONTROL vs R3A per-row attribution behind the 3 pins in #1185 (`r3a-attribution.py` builds it). `r3a-check.py` is the CHECK2 completeness check. The launch scripts and logs are the ones that produced the arms.
- `r3a/r3a-evidence/`: the R1/R2 behaviour-tier evidence for #1185 (`extract.jsonl`, outputs, and the scripts that are also on evidence/r3a-behaviour-kit).
- `drafts/`: the rpg seats' local drafts from `.claude/handover/drafts/`, including the terrain-hazard TTD draft (rpg-designer-ubuntu, 2026-12-04) and the planner's terrain ticket texts.
- `handover/`: the rpg-planner-ubuntu and rpg-implementer-ubuntu handover notes at wind-down.

`MANIFEST.sha256` lists the sha256 of every file on this branch's folder.

# Mechanism System Rollup View

Generated from `registries/mechanisms.yaml` + `registries/system_registry.jsonl` — regenerate with `make mechanism-system-rollup-view`. Do not hand-edit.

**What features the simulation actually has, and which are loose versus deep, without reading all 93 mechanisms individually** — declared system membership (`TCK-20260918-MECHANISM-SYSTEM-MEMBERSHIP-FOUNDATION`), never derived from `depends_on` or any other edge.

**Counts only, never a single summary status.** A badge reading "combat: partial" would conceal that most members are unverified — the verification axis exists so that unverified renders visibly rather than being summarised away; a badge here would rebuild that failure one tier higher.

**Every rate is shown against the whole-registry baseline, never in isolation** — a raw per-system percentage looked informative in this program's own value investigation until checked against baseline and found statistically indistinguishable from it. The baseline below is computed live from the current registry, not a fixed snapshot.

**Reading caution — a system standing out from baseline may reflect recent attention, not a property of the simulation.** A system this session (or any prior one) spent a week investigating will show a higher bound/verified rate for that reason alone — the view describes where work has concentrated, not an independent discovery that some systems are inherently deeper than others. Read a high rate as "recently worked on," not as "this system is more real."

**"Bound, Unverified" is this view's most actionable column.** It splits `unverified` into two problems with different costs that the per-mechanism view doesn't separate: *bound-but-unverified* (a real `implemented_by` binding exists — the expensive part, locating the code, is already done, so this is the cheapest verification target available) versus *unbound-and-unverified* (`unverified` minus this column — we don't even know where to look yet, and investigation has to happen before verification can start).

**Baseline (all 114 mechanisms)**: 102 bound (89.5%), 106 verified (93.0% — 49 runtime, 57 static, 46.2% of verified is runtime), 8 unverified (0 of those bound-but-unverified). State breakdown: done 57, partial 22, gap 12, orphan 15, gated 8, skeleton 0.

**Runtime Share is a property of the verification method, not of coverage — track it separately.** `Verified` counts mechanisms confirmed by *any* instrument; `code_trace` (the code says it should work) and `scenario`/`corpus_run` (the simulation actually did it) are not interchangeable evidence, and a batch of code_trace-only re-confirmations can raise `Verified` while silently lowering `Runtime Share` — exactly what happened in `TCK-20260920-MECHANISM-BOUND-UNVERIFIED-INSTRUMENT-RUN` (batch 3 of the unbound-claims program), whose 20 new `code_trace` verifications moved the registry-wide runtime share from 27% to 46.2% while `Verified` itself grew. Neither number tells the whole story alone.

| System | Mechanisms | Bound (vs baseline) | Verified (vs baseline) | Runtime Share of Verified (vs baseline) | Bound, Unverified | done | partial | gap | orphan | gated | skeleton |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `cognition` | 25 | 24/25 (96.0%, +6.5pt vs baseline) | 25/25 (100.0%, +7.0pt vs baseline) [15 runtime, 10 static] | 15/25 (60.0%, +13.8pt vs baseline) | 0 | 11 | 1 | 1 | 7 | 5 | 0 |
| `combat` | 8 | 8/8 (100.0%, +10.5pt vs baseline) | 8/8 (100.0%, +7.0pt vs baseline) [4 runtime, 4 static] | 4/8 (50.0%, +3.8pt vs baseline) | 0 | 6 | 1 | 0 | 1 | 0 | 0 |
| `economy` | 13 | 12/13 (92.3%, +2.8pt vs baseline) | 12/13 (92.3%, -0.7pt vs baseline) [5 runtime, 7 static] | 5/12 (41.7%, -4.6pt vs baseline) | 0 | 7 | 3 | 1 | 2 | 0 | 0 |
| `faction` | 15 | 12/15 (80.0%, -9.5pt vs baseline) | 13/15 (86.7%, -6.3pt vs baseline) [4 runtime, 9 static] | 4/13 (30.8%, -15.5pt vs baseline) | 0 | 8 | 3 | 3 | 1 | 0 | 0 |
| `progression` | 15 | 15/15 (100.0%, +10.5pt vs baseline) | 15/15 (100.0%, +7.0pt vs baseline) [8 runtime, 7 static] | 8/15 (53.3%, +7.1pt vs baseline) | 0 | 8 | 6 | 0 | 0 | 1 | 0 |
| `social` | 13 | 10/13 (76.9%, -12.6pt vs baseline) | 10/13 (76.9%, -16.1pt vs baseline) [2 runtime, 8 static] | 2/10 (20.0%, -26.2pt vs baseline) | 0 | 6 | 3 | 3 | 1 | 0 | 0 |
| `world` | 39 | 33/39 (84.6%, -4.9pt vs baseline) | 36/39 (92.3%, -0.7pt vs baseline) [18 runtime, 18 static] | 18/36 (50.0%, +3.8pt vs baseline) | 0 | 21 | 6 | 6 | 4 | 2 | 0 |
| `unassigned` | 0 | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

`unassigned` mechanism count is 0 — a mechanism with no declared system renders here explicitly rather than being silently dropped, same discipline as `mechanisms_by_system()`'s own `"unassigned"` key.

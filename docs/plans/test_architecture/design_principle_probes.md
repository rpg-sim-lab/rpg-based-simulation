---
status: active
layer: testing
authority: P2
audience: agent
tags: [testing, architecture, planning]
---

# Design-review harness T0: which design principles can be a probe

Status: reviewed by lead-planner-u24 on 2026-12-17, inside owner #1093 7800994277 (no owner ask needed); see "Lead rulings" at the end. Tickets are filed; ticket 1 (P3, P4, P8) is in #1160. Source: `docs/world_rules/design_principles.md` (P1-P9, owner-confirmed #1093 7800115598). This page lists, per principle, whether a fitness test in `tests/architecture` can check it, what that would cost and how often it would flag code that is fine. A probe never decides behaviour: a found row is a review prompt, and the allowlist ruling stays with the domain owner (rpg-planner for gate values and src decision code).

Counts below come from a parse-only AST scan (no `src` import) of the 15 gating packages in `tools/test_architecture/name_switch_scan.py::SCAN`, main 619c57d48, 2026-12-17. They are sizing estimates, not inventories.

Cost: S = extends an existing scan, under a day; M = new scan and allowlist, one ticket; L = needs a runtime trace or call graph.
False positives (FP): share of found rows a reviewer would rule fine.

| P | Probe? | Shape | Cost | FP | Notes |
|---|---|---|---|---|---|
| P1 brain is the only actor | partial | static: callers of the action-apply entry points from outside the thinking component, allowlist-baselined | L | medium | `in_place_survival_update` is the known row. A runtime form (every applied action has a decision-trace row) is a sim run and belongs in a behaviour kit, not here |
| P2 one selection picks | no (review) | an `if <need/danger>: return <action>` pattern has very low precision | M | high | keep as the architecture-reviewer plan check; revisit once the single selector exists as one named seam |
| P3 factors, not branches | yes | extend the name-switch scan: an `if` / ternary whose test is a bare time-of-day, weather, season or terrain read in a gating package | S | medium | raw count 36 `if` tests in 21 files, most are keyword args or physical limits (route cost on terrain); estimate 5-10 real rows. Kind branches already covered by #1156 |
| P4 no narrow exceptions | yes, with P3 | a P3 context read and a need/state threshold in the same boolean (`is_night and hunger >= 95`) | S | low | low recall: only catches the same-expression shape |
| P5 kinds are equal | covered | name-switch probe (#1156): enum, int-role, content-id compares and tables | - | - | gate-side splits (tools/) and "assumes natural biology" stay review checks |
| P6 neutral identity | no (review) | identity naming its first use is a semantic judgement | - | - | stays the plan-stage architecture-reviewer question; per-record tripwire tests (AreaSearch second-kind) are the mechanical part |
| P7 tuning lives in data | yes | new numeric literal in a gating package, allowlist-baselined | M | medium-high | see below; first probe |
| P8 never case-specific | yes | a string compare against a real world, scenario or seed id in a gating package | S | low once matched on real ids | naive match on data file stems gives generic names (`resources`, `buildings`); match only world/scenario ids from the world registry |
| P9 judge by play | no | acceptance-argument quality | - | - | review only |

Order (lead ruling): P3+P4 and P8 first, as one small extension of the name-switch scan; P7 second. P1 waits for the cognition milestone, because the brain rework reshapes the call paths it would check; that is a recorded limit. P2, P6 and P9 stay review checks.

## P7 first probe: shape

Found in the 15 gating packages:

- 170 module-level UPPER_CASE numeric constants in 72 files (most in `src/domains/combat_engagement/power.py` 11, `src/cognition/self_assessment.py` 8);
- 224 numeric literals in comparisons, excluding 0, ±1, 2, 0.5, 1.0, 100;
- 257 float literals in `*` or `/`.

Proposal:

1. Version 1 scans named constants (module and class level) and literals in comparisons (about 400 rows), not arithmetic literals. Arithmetic literals have the most false positives (unit conversions, halves, percentages) and are left for later as a recorded limit.
2. Rows are grouped per (file, symbol, value) with a count, like `name_switch_allowlist.yaml`: a new literal fails the test, and a removed one makes its row stale and the test fails until the row goes.
3. Each row has a ruling class (`unruled` until rpg-planner rules it, see the lead rulings):
   - `law`: a Mechanics Bible formula constant, citing its chapter. It stays in src.
   - `move`: the value belongs in data. The row names a move-to-data ticket (owner basis #715 6997644382).
   - `not_tuning`: an index, epsilon or unit conversion, with a reason.
4. Ticket count: one move-to-data ticket per package (about 15), not one per row. Ruling 400 rows one by one would take rpg-planner's time for little gain.
5. rpg-planner gives the rulings, because the rows are gate values in src decision code. The test-side scan and allowlist machinery are mine.

Open questions for the lead:

- (a) Is one move-to-data ticket per package acceptable as the "each row names a ticket" basis?
- (b) Should `law` rows cite the Bible chapter, or only the parity-ledger id?
- (c) Timing: is the scan code with a provisional all-`move` baseline acceptable now, with rpg-planner's rulings after M1? Or should both wait until after M1?

## P7 as built

`tools/test_architecture/tuning_literal_scan.py`, held by `tests/architecture/test_no_new_tuning_literals_in_decision_paths.py`. At its baseline it found 446 rows, all `unruled`. The count is above the estimate above, which did not count class-level constants.

Recorded limits (a new number in these shapes passes): lower-case class field defaults (dataclass fields, 453 on c0d9f5d3f), argument defaults, numbers in arithmetic or passed to a call, numbers inside dict, tuple, list or set constants, tuple-unpacking assignment, and an Enum subclass of a local Enum base. The check cannot tell who wrote a ruling, nor that a raised count on a ruled row is a new number that inherits it.

## Lead rulings (lead-planner-u24, 2026-12-17)

- Order: P3+P4 and P8 first (S, low false positives). P7 second. P1 after the cognition milestone, recorded as a limit.
- (a) One move-to-data ticket per package is enough, as long as each ticket lists its rows or names the allowlist filter that selects them.
- (b) A `law` row cites its parity-ledger id when one exists, and the probe checks that the id exists. A row with no ledger entry cites the Bible chapter and section, and is counted as a gap.
- (c) Build the scan now, but do not write `move` into baseline rows: that would record a ruling nobody made. Rows found at the baseline sha get the explicit class `unruled`. The probe accepts `unruled` only for rows present at that sha, so any new unruled row fails. rpg-planner rules the rows after M1, by the deadline set in the P7 ticket.
- Parse-only AST work needs no host slot. Any pytest run of a probe follows the host-slot rule.

Tickets:

- TCK-20261217-THE-NAME-SWITCH-PROBE-SEES-CONTEXT-BRANCHES-NARROW-EXCEPTIONS-AND-WORLD-ID-COMPARES (P3+P4, P8)
- TCK-20261217-A-TUNING-LITERAL-PROBE-HOLDS-NEW-NUMBERS-IN-DECISION-CODE-TO-A-RULED-ALLOWLIST (P7)

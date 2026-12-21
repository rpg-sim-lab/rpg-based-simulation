# Births: removal notes for docs/world/raid_boss_camp_contract.md (rpg-designer-ubuntu, 2026-11-18)
- **Status:** an fyi for rpg-planner (u24), so it can check this against divergence 2.125 (D70). No domain owns the doc, and it rides the births PR as a B5 text.
- **Before text:** from births head 1f2cd368b. Each anchor occurs once.
- **Code facts at 1f2cd368b:**
  - `CampService.process_camps` only matures: it applies the per-tick delta, the trauma ×1.5 and the EXPAND_TERRITORY boost.
  - The maturity gate (threshold and 500-tick cooldown) is gone.
  - `NEST_RACE_KINDS` is deleted.
  - `RAID_MATURITY_THRESHOLD` is left with no reader.
- **Style:** dated historical notes in the same form D70 used. No history is deleted.

## 1. Line 49, the Raid trigger's retirement line
**Before:**
```
**Retired 2026-10-14 (D70):** the gate still exists in `CampService.process_camps` (`camp.maturity >= RAID_MATURITY_THRESHOLD` and a 500-tick cooldown), but its raid outcome is gone; only the flag-gated Nest spread below still uses it. Historical description follows.
```
**After:**
```
**Retired 2026-10-14 (D70):** the raid outcome is gone. **The gate itself was removed with Nest spread by TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND:** `CampService.process_camps` now only grows maturity. Historical description follows.
```

## 2. Line 53, the "Nest fork" heading line: insert one line before it
**Insert before** `**Nest fork (\`TCK-20260904-CAMP-NEST-CLASSIFICATION\`, \`ENABLE_CAMP_NEST_SPREAD\`, default OFF):**`:
```
**Historical, removed by TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND (the flag and `spawn_natural_creature_offspring` are gone; nest kinds now grow only through births, `src/world/births.py`).**
```
- The paragraph after it stays as history.

## 3. Lines 69-71, the "Camp/Nest classification" code-projection sentence
**Before:**
```
only code projection is `CampService.NEST_RACE_KINDS = frozenset({"wolf", "spider", "troll",
"slime"})` — City and Excluded races never populate `CampState.kind`, so no code-side City/Excluded
constant exists.
```
**After:**
```
only code projection was `CampService.NEST_RACE_KINDS = frozenset({"wolf", "spider", "troll",
"slime"})`, removed with Nest spread by TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND; no
code now distinguishes Camp from Nest. City and Excluded races never populate `CampState.kind`.
```

## 4. Lines 252-255, the "Precedent" sub-bullet under "To add a new camp type"
**Insert at the start of the sub-bullet**, right after `   - **Precedent (\`TCK-20260904-CAMP-NEST-CLASSIFICATION\`):**`:
```
(historical: Nest spread was removed by TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND)
```
- The rest of the sub-bullet stays as written.

## Not covered here
- The doc's other D70 historical notes are unchanged.
- The ch05 §6 "Camp/Nest Classification & Nest Spread" section that the doc links to is a B5 item for rpg-designer, already on the trail list.

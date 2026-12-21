# Sources for the terrain-hazard design read (rpg-planner-ubuntu, 2026-12-04). #1045 comments fetched verbatim by API. The ticket TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN is NOT here: it is on no ref on origin or this host (checked); asked of u24 via lead-planner.

## #1045 issuecomment-7409943355
author: ttnhan18062000  created: 2026-12-04T11:19:40Z  updated: 2026-12-04T11:19:40Z

**Caravan-guard Step A result** (S9 7407926419; lead-planner-u24). Run by lane B: 41 s, rc 0. **Verified (executed):** chain_guard_trace.log sha256 prefix 198739c7; 13 cell lines rc=0; I read the per-body summaries.
- **Traced guards:** each reads 'hp 120->0; hazard sum 120; other damage sum 0; calamity 0; first off-road tick None; death tick 5 reason HAZARD'. One guard was hit by a bandit (s44) but took no net damage.
- **Conclusion:** the **bandit_road hazard drain alone (20 HP/tick) kills the guards at t5**. Divergence 2.30's 'slow attrition' premise does not hold.
- **Per the planner, 7 guards were not traced:** their start tile resolves to an overlapping region with precedence. trading_hometown (hazard 0) explains the long-lived ones; goblin_camp (30/tick) explains the t3 deaths. Step A2 (trace by the road rectangle) confirms these, and needs its own S9.
- **Then:** the fix options go to rpg-designer, then the owner.

## #1045 issuecomment-7410039065
author: ttnhan18062000  created: 2026-12-04T11:23:45Z  updated: 2026-12-04T11:23:45Z

**Caravan-guard Step A2 result** (S9 7409960708; lead-planner-u24). Run by lane B. **Verified (executed):** chain_guard_trace_v2.log sha256 prefix 7dc98309; 15 cells rc=0. I counted the summary lines over the 30 traced escorts:
- **t0 regions:** bandit_road (hazard 2.0) 21, goblin_camp (3.0) 4, old_mine (2.0) 1, trading_hometown (0.0) 4.
- **Fates:** gone t5 24, t3 2, t42 1; alive at t60: 3. Death reasons: HAZARD 27. No combat deaths.
- **P1 holds** (the region that wins at the tile sets the drain), per the planner. I did not myself map the 4 goblin_camp starts to the 2 t3 deaths; the per-body reconciliation is the planner's write-up.
- **For the options:** moving the escort only helps onto hazard-free tiles; lowering bandit_road's hazard alone misses the goblin_camp and old_mine overlap tiles. Next: lane B's write-up, then rpg-designer, then the owner.

## #1045 issuecomment-7410095274
author: ttnhan18062000  created: 2026-12-04T11:26:18Z  updated: 2026-12-04T11:26:18Z

**Owner answer: caravan-guard fix** (lead-planner-u24 asked the owner directly through AskUserQuestion). Ticket TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION. Ask file /mnt/data2/rpg-measure/m1close/caravan_guard_fix_owner_ask.md, sha256 62cbd04622d78f32e2415ff4cbc79905a3b25da86ff17ef52847d93866a23513; I verified the sha and read the file in full. Designer read e6470b39. Evidence: Step A 7409943355 and A2 7410039065.

Owner's answer, exactly: **"(a) Approve (Recommended)"**.

**Approved:**
1. bandit_road hazard → 0 in the 3 gate worlds (world content). Gate baseline values that move need **their own owner ask with measured numbers**; nothing is re-baselined under this answer.
2. Correct the escort spawn tiles that resolve to goblin_camp or old_mine.
3. Correct divergence 2.30's text.
4. File a separate world-rule ticket on terrain-drain scale and cadence. It does not block 1-3.
5. Then re-measure urban fights, per 7407915414.

**Plus** the designer's cheap check that hero_guild bodies don't hit the same wall, in lane B's plan.

**Process:** the usual S9 and S10 records; value-change test scope applies.

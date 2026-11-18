# Defect to git, and dropped cases (2026-11-18, origin/main f4ac858f9 plus rpg refs)
| Defect | Status | Reason |
|---|---|---|
| 1 night on raw world_time | USED (P1) | fix 3aafdb383 (#953); tree = 3aafdb383^ |
| 5 suspended slot leak | USED (P5) | fix dca5a8dbb (#954); tree = dca5a8dbb^ |
| perception inputs | USED (P7) | fix 3d2713603 (#955, open); tree = its parent |
| 2 resolve-blocker re-created | DROPPED | open, no fix; introducing code arrived in bulk commits 20d6a1ef5/894203b52/d2816ab6c (16.9k to 189k lines); nearest plan (TCK-20260817-STANDARD-HUNGER-STARVED-BY-RESOLVE-BLOCKER-FLAT-UTILITY) does not cover infer_blockers replace logic |
| 4 stale failure reason | DROPPED | open, no fix; field arrived in bulk commits 6e5c28992/9fcd8c811 (4.7k to 36k lines). "4 (the first defect)" resolved by rpg-designer: the stale reason was caught by review |
| moved_recently latch | DROPPED | open, no fix; bulk introducing commits as above |
| 3 stalemate give-ups | DROPPED | F1 commits 08b9dcae8, 6d2c6bc35, 46ac46e40 not reachable from origin |
| 6 births S9 | DROPPED | S9 criteria only on unpushed u24 branch rpg-ubuntu-planner-filings |
| corpse sink | DROPPED | ticket only on unpushed u24 branch |
| SOLO spam | DROPPED | ticket only on unpushed u24 branch |
`escaped-defect` mining: 0 tickets carry the tag. Usable positives: 3. Negatives: 10 merged src PRs from 2026-10-26 to 2026-11-07
(#826 #823 #789 #788 #785 #771 #753 #714 #762 #757), picked by: src change of 11 to 750 lines, no later commit subject citing the PR number.
Weak evidence of "no later defect" (subject search only); a latent defect in a negative cannot be excluded.
PR #841 was considered and excluded: it touches `_prey_in_sight`, the area of the perception defect.

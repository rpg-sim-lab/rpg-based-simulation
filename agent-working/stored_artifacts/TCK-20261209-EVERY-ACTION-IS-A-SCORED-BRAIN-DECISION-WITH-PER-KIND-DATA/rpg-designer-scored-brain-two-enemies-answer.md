# Scored brain, slice 1, step 2.3: two enemies, one of them hitting me

rpg-designer, 2026-12-25, answer to rpg-planner. INSPECTED: plan v2.2, design v3 sections 4 and 5, divergence 2.149. Numbers are arithmetic; nothing was run.

**Principle:** a strike answers only the danger of the kind of threat it is aimed at. v2.2 (from my design v3) let an easy target lend its
chance to win to a danger that came from somebody else. That was a gap in my design.

## Part 1: yes, the attacker comes first

The **defence strike** is aimed at one body, picked among the strike candidates in this order:
1. standing: engaged, then closing. Only bodies of the highest standing present count. If none of those is a candidate,
   there is no defence strike (an easy near enemy must not answer for a stronger one that is closing). With neither present, a near
   body is answered only if it is the chosen target (corrected 2026-12-25, designer's answer on D2 and row 5: no attack on sight);
2. in reach now (strike or held swing) before a body that needs a step;
3. the chosen target;
4. the larger strike weight;
5. today's tie-breaks (group focus, current target, and so on).

It bids its share of the danger with that body's own chance to win, plus grudge, plus the motive if it is the chosen target.

Reach comes second because a body named in a held flight has engaged standing up to 10 tiles away, and because a body should not turn its
back on an adjacent attacker to walk to an archer.

## Part 2: no fixed order; the chosen target makes its own bid

When the chosen target is not the defence target, it is a second strike proposal: motive x min(1, chance to win), with no part of the danger.
`choose` compares it with the others. What follows from the numbers in the plan:

| Beside the chosen target | Danger | Chosen strike | Result |
|---|---|---|---|
| another body is engaged with me | 180 to 200 | at most 160, or 175 when held | the attacker is answered first, always, if any answer is possible |
| an equal one closes, body unhurt | 150 | engage about 80; hunt at hunger 100: 160 | the engagement gives way; a starving hunter goes on |
| a weaker one closes, body unhurt | 30 | engage about 80 | the chosen fight goes on |
| an equal one stands near | 38 | engage about 80 | the chosen fight goes on |

If the chosen target is itself engaged with me and in reach, it is the defence target by the order above, as in v2.2.
Your version (keep it only while no other body is engaged) gives the same first row, but still lets easy prey answer for a closing wolf.

## Consequences

- Your scene: B is the defence target. With average bravery and caution, full stamina, an unhurt member equal to B and a way out, flight bids 180 and the strike
  at B 99, so the member first LEAVES B, and turns on it when its flight fails. So the restated test must say "if it strikes, it strikes B, never A",
  with a cornered variant where it does strike B. Do not assert that it always strikes.
- A group member hit by an equal enemy leaves more often than under v2.2, until companions count (slice 2). Disclose it.
- Divergence 2.149 is kept, not retired: its text changes to this form, and its 10-tick window becomes the engagement hold (21).
- No setting and no loader check changes. I expect no PR 1 change: the second proposal can go in as one more ready Proposal. If the PR 1 types
  do not allow that, tell me before working around it.

## Test rows

1. Your scene, open ground: never a strike at A while B is engaged. 2. The same, cornered: strikes B.
3. A chosen and near, B engaged: the chosen strike bids motive only and loses. 4. A and B both engaged and in reach, A chosen: A.
5. Hunter with easy prey, a stronger wolf closing that has not struck: prey's chance to win does not raise any danger bid.
6. An engaged archer at range and an adjacent engaged body: the adjacent one. 7. A weaker body closes on a hunter: the hunt goes on.

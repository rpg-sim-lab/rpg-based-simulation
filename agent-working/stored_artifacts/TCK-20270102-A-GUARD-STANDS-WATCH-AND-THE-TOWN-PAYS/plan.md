---
status: active
layer: simulation
authority: P2
audience: agent
artifact_type: plan
ticket_id: TCK-20270102-A-GUARD-STANDS-WATCH-AND-THE-TOWN-PAYS
date: 2027-01-02
tags: []
---

# Guarding is a job (v1, 2027-01-02)
Owner: rpg-private#2 8298362702. Goes with trade and hall. First values in data, no tuning. Code INSPECTED on main (data rows, law 3 section 4.1), nothing run.

**In one sentence:** a role that fills a job may name its work; who holds that role goes to work on its own accord, and the town council pays from the treasury.

1. **Data, not a guard branch.** The `job` of a role row (`social/roles.yaml`) gets an optional `work`: places in order of preference, action row, wage, most shifts a day. Only the guard row has one now; a healer or miner later is one more row. The second role row with `fills_job: guard` shares it.
   First values: places watchtower, then town hall; `paid_shift` (200 ticks); wage 6, as at the inn; at most 4 shifts a day.
2. **Why it goes.** Having the job is the reason, not hunger and not an empty purse (a guard starts with exactly the reserve, so a wish for coin alone gives 0). The goal bids 30 flat: over the floor of 20, under hunger (from 40), tiredness and danger. Nothing is forced: a better wish wins.
3. **The watch.** Stands at the place as in any shift; two guards may watch at one place. An attack, a cry for help or an own choice ends it, and the part done is paid, as the shift row says.
4. **Who pays.** The treasury of the council that holds the place, one typed WAGE transfer, tax as on every wage. A treasury that cannot pay the whole shift offers none; the guard sees that like any refused offer and looks again later. Upkeep and quests have no precedence rule: whoever comes first.
   It does not count as upkeep work and uses up no maintenance shift.
5. **For whom.** Bodies with the coin trait whose side holds the town. A bandit or orc with a guard's role in a camp: no treasury that serves them, no wage, nothing changes.
6. **Not now:** rounds on foot, night and day shifts, ranks, being dismissed, choosing a workplace, other jobs.

**Proof (real kernel):** a fed guard with 20 coins stands a watch and has more after it, the treasury less by the same; then with a worn sword and a smith in reach he mends. Controls: an empty treasury, no watch; a worker beside the tower, no watch; an attack during the watch, he answers and is paid for the part done.
**Read in the daily report:** coin of guards at the end of day 3, share without the price of a bed, treasury left. Wrong if a town's treasury is empty by day 3 where it was not before, or guards collapse more.

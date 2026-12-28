// One body's moments, folded. The wording and the rules are the text reader's (tools/rpg_measure/review_record_reader.py);
// tests/fixtures/review_record/timelines_expected.json holds both to the same lines.
import { UNKNOWN, bodyName, buildingName, firstFields, gapLine, gaps, peopleName, placeName } from '@/lib/reviewRecord/record'
import type { BodyFields, Goal, Mark, ReviewRecord } from '@/lib/reviewRecord/record'

export const QUIET_TICKS_THAT_END_A_FIGHT = 3
const ARRIVES = 2 // order within a tick; never read across a gap

export interface Fight { pair: [number, number]; first: number; last: number; hits: number; damage: Map<number, number>; cutByGap: boolean }
export interface Moment { tick: number; order: number; text: string; kind: string; late: boolean }
export interface TimelineLine { tick: number; text: string }

/** Hits of one unordered pair; a fight ends when the pair lands no hit for the quiet ticks, or at a gap. */
export function fights(record: ReviewRecord): Fight[] {
  const out: Fight[] = []
  const open = new Map<string, Fight>()
  const holes = gaps(record)
  for (const mark of record.marks) {
    if (mark.kind !== 'fight') continue
    const a = mark.attacker as number
    const pair: [number, number] = [Math.min(a, mark.victim as number), Math.max(a, mark.victim as number)]
    const tick = mark.t
    let fight = open.get(pair.join(':'))
    if (!fight || tick - fight.last > QUIET_TICKS_THAT_END_A_FIGHT || holes.some(([g]) => fight!.last < g && g <= tick)) {
      fight = { pair, first: tick, last: tick, hits: 0, damage: new Map(), cutByGap: false }
      open.set(pair.join(':'), fight)
      out.push(fight)
    }
    fight.last = tick
    fight.hits += 1
    fight.damage.set(a, (fight.damage.get(a) ?? 0) + (mark.damage ?? 0))
  }
  for (const fight of out) fight.cutByGap = holes.some(([g]) => fight.last < g && g <= fight.last + QUIET_TICKS_THAT_END_A_FIGHT)
  return out
}

export function goalText(record: ReviewRecord, goal: Goal | null | undefined): string {
  if (!goal) return 'none'
  const text = `${goal.project_kind ?? 'none'}/${goal.objective_kind ?? 'none'}`
  return goal.target_body === null || goal.target_body === undefined ? text : `${text} on ${bodyName(record, goal.target_body)}`
}

const same = (a: unknown, b: unknown): boolean => JSON.stringify(a) === JSON.stringify(b)

function changes(record: ReviewRecord, before: BodyFields, after: BodyFields): Array<[number, string, string]> {
  const out: Array<[number, string, string]> = []
  const differs = (name: keyof BodyFields) => !same(before[name] === undefined ? UNKNOWN : before[name], after[name] === undefined ? UNKNOWN : after[name])
  if (differs('target') && after.target) out.push([1, 'target', `heads to ${placeName(record, after.target)}`])
  const position = after.position
  if (position && !same(position, before.position) && (same(position, before.target) || same(position, after.target))) {
    out.push([ARRIVES, '', `arrives at ${placeName(record, position)}`])
  }
  if (differs('lodged_in')) {
    if (after.lodged_in !== null && after.lodged_in !== undefined) out.push([3, '', `lodges at ${buildingName(record, after.lodged_in)}`])
    else out.push([3, '', before.lodged_in !== null && before.lodged_in !== undefined ? `leaves ${buildingName(record, before.lodged_in)}` : 'leaves its lodging'])
  }
  if (differs('movement_mode')) out.push([4, '', `mode ${after.movement_mode ?? UNKNOWN}`])
  if (differs('goal')) out.push([5, '', `goal ${goalText(record, after.goal)}`])
  if (differs('faction_id')) out.push([6, '', `people ${peopleName(record, before.faction_id) ?? 'unknown'} -> ${peopleName(record, after.faction_id) ?? 'unknown'}`])
  if (differs('level')) out.push([6, '', `level ${before.level ?? UNKNOWN} -> ${after.level ?? UNKNOWN}`])
  if (differs('gold')) out.push([6, 'gold', `gold ${before.gold ?? UNKNOWN} -> ${after.gold ?? UNKNOWN}`])
  return out
}

function markMoments(record: ReviewRecord, bodyId: number, found: Fight[]): Moment[] {
  const out: Moment[] = []
  const add = (tick: number, order: number, text: string) => out.push({ tick, order, text, kind: '', late: false })
  for (const mark of record.marks as Mark[]) {
    if (mark.body !== bodyId) continue
    if (mark.kind === 'arrival') {
      const how = typeof mark.how === 'object' ? mark.how : undefined
      const source = how?.kind ?? UNKNOWN
      add(mark.t, 0, source === 'BIRTH' ? `born to ${(how?.parents ?? []).map((p) => bodyName(record, p)).join(', ')}` : `joins the world (${source})`)
    } else if (mark.kind === 'death') {
      const killer = mark.killer !== null && mark.killer !== undefined ? `, by ${bodyName(record, mark.killer)}` : ''
      const hazard = mark.hazard_kind ? `, ${mark.hazard_kind}` : ''
      add(mark.t, 9, `dies (${mark.cause ?? UNKNOWN}${hazard}${killer})`)
    } else if (mark.kind === 'gone') add(mark.t, 9, 'is gone, with no death record')
  }
  for (const fight of found) {
    if (!fight.pair.includes(bodyId)) continue
    const other = fight.pair[1] === bodyId ? fight.pair[0] : fight.pair[1]
    const tally = `${fight.hits} hit(s), ${fight.damage.get(bodyId) ?? 0} dealt, ${fight.damage.get(other) ?? 0} taken`
    const end = fight.cutByGap ? `unknown after tick ${fight.last}` : 'ends'
    if (fight.first === fight.last && !fight.cutByGap) {
      add(fight.first, 7, `fights ${bodyName(record, other)}: ${tally}`)
      continue
    }
    add(fight.first, 7, `fights ${bodyName(record, other)}`)
    add(fight.last, 8, `fight with ${bodyName(record, other)} ${end}: ${tally}`)
  }
  return out
}

export function moments(record: ReviewRecord, bodyId: number, found: Fight[] = fights(record)): Moment[] {
  const out = markMoments(record, bodyId, found)
  let before: BodyFields | null = null
  let lastSeen: number | null = null
  for (const [tick, bodies] of record.states) {
    const fields = bodies.get(bodyId)
    if (!fields) continue
    const late = lastSeen !== null && tick !== lastSeen + 1
    if (!before) {
      if (!out.some((m) => m.tick === tick && m.order === 0)) {
        out.push({ tick, order: 0, text: `first recorded at ${placeName(record, fields.position)}, goal ${goalText(record, fields.goal)}`, kind: '', late: false })
      }
    } else {
      for (const [order, kind, text] of changes(record, before, fields)) {
        if (!(late && order === ARRIVES)) out.push({ tick, order, text, kind, late })
      }
    }
    before = fields
    lastSeen = tick
  }
  return out.sort((a, b) => a.tick - b.tick || a.order - b.order)
}

function folded(found: Moment[]): TimelineLine[] {
  const lines: TimelineLine[] = []
  let run: Moment[] = []
  const flush = () => {
    if (!run.length) return
    const first = run[0]
    const last = run[run.length - 1]
    const at = first.late ? `by t${first.tick}` : `t${first.tick}`
    if (run.length === 1) lines.push({ tick: first.tick, text: `${at} ${first.text}` })
    else if (first.kind === 'gold') lines.push({ tick: first.tick, text: `${at}-t${last.tick} gold ${first.text.split(' ')[1]} -> ${last.text.split(' ').at(-1)} (${run.length} changes)` })
    else lines.push({ tick: first.tick, text: `${at}-t${last.tick} ${last.text} (after ${run.length - 1} other target(s))` })
    run = []
  }
  for (const moment of found) {
    if (run.length && !(moment.kind && moment.kind === run[run.length - 1].kind && !moment.late)) flush()
    run.push(moment)
  }
  flush()
  return lines
}

/** The timeline as known at `until`: later moments are cut before folding, so no line carries a later value. */
export function itinerary(record: ReviewRecord, bodyId: number, until = Infinity): TimelineLine[] {
  let found = moments(record, bodyId).filter((m) => m.tick <= until)
  const lines: TimelineLine[] = []
  for (const gap of gaps(record).filter(([first]) => first <= until)) {
    lines.push(...folded(found.filter((m) => m.tick < gap[0])))
    found = found.filter((m) => m.tick >= gap[0])
    lines.push({ tick: gap[0], text: gapLine(gap) })
  }
  return lines.concat(folded(found))
}

/** The body's name, its people and the level it was first recorded with. */
export function heading(record: ReviewRecord, bodyId: number): string {
  const first = firstFields(record, bodyId)
  const people = peopleName(record, first?.faction_id) ?? 'people unknown'
  return `${bodyName(record, bodyId)}, ${people}, level ${first?.level ?? UNKNOWN}`
}

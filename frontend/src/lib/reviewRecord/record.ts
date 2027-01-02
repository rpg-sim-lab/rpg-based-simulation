// A run's review record (docs/observability/review_record.md), parsed. The loss rule is the document's: a missing `seq` or tick is a gap,
// deltas are dropped until the next key, a body absent from a key is gone. tools/rpg_measure/review_record_reader.py reads the same way.
export const SCHEMA_VERSION = 1
export const UNKNOWN = 'UNKNOWN'
const LOSS_COUNTS = ['dropped', 'errors', 'write_failures', 'flush_failures'] as const

export type Tile = [number, number]
export interface Goal { project_kind: string | null; objective_kind: string | null; target_body: number | null }
export interface BodyFields {
  position?: Tile
  target?: Tile | null
  movement_mode?: string
  lodged_in?: number | null
  gold?: number
  hp?: number
  max_hp?: number
  alive?: boolean
  level?: number
  faction_id?: string | null
  work_kind?: string
  goal?: Goal | null
}
export interface Talent { talent: string; potential: number; traits?: string[] }
export interface Mark {
  t: number
  kind: string
  body?: number
  attacker?: number
  victim?: number
  damage?: number
  outcome?: string
  cause?: string
  hazard_kind?: string | null
  killer?: number | null
  how?: { kind?: string; parents?: number[] } | string
}
export interface WorldHeader {
  terrain?: { width: number; height: number; names: string[]; runs: number[] }
  buildings?: Array<{ id: number; kind: string; position: Tile }>
  nodes?: Array<{ id: number; kind: string; position: Tile; max_charges?: number }>
}
export interface ReviewRecord {
  runId: string
  seed: number | null
  world: WorldHeader
  /** faction id -> name, from the header; empty in a record written before it */
  peoples: Record<string, string>
  kinds: Map<number, string>
  /** birth rank and potential score of a body; a body whose row carries neither or no rank has no entry */
  talents: Map<number, Talent>
  /** recorded tick -> every followed body's fields */
  states: Map<number, Map<number, BodyFields>>
  marks: Mark[]
  problems: string[]
  firstTick: number
  lastTick: number
}

export class UnreadableRecord extends Error {}

type Row = Record<string, unknown> & { type?: string; seq?: number; t?: number; kind?: string }

/** A damaged line can still be valid JSON: a row without what its type needs is as unreadable as a cut one. */
function usable(row: unknown): row is Row {
  if (!row || typeof row !== 'object') return false
  const { type, t, bodies, id, kind } = row as Row
  if (type === 'key' || type === 'tick') return Number.isInteger(t) && !!bodies && typeof bodies === 'object'
  if (type === 'body') return id !== undefined && kind !== undefined
  return type !== 'mark' || Number.isInteger(t)
}

function rowsOf(text: string): { rows: Row[]; bad: number } {
  const rows: Row[] = []
  let bad = 0
  const lines = text.split('\n')
  if (lines[lines.length - 1] === '') lines.pop()
  for (const line of lines) {
    try {
      const row: unknown = JSON.parse(line)
      if (usable(row)) rows.push(row)
      else bad += 1
    } catch {
      bad += 1
    }
  }
  return { rows, bad }
}

export function gaps(record: Pick<ReviewRecord, 'states' | 'firstTick' | 'lastTick'>): Array<[number, number]> {
  const out: Array<[number, number]> = []
  if (record.states.size === 0) return out
  for (let tick = record.firstTick; tick <= record.lastTick; tick++) {
    if (record.states.has(tick)) continue
    const last = out[out.length - 1]
    if (last && last[1] === tick - 1) last[1] = tick
    else out.push([tick, tick])
  }
  return out
}

export const gapLine = ([first, last]: [number, number]): string => `ticks ${first} to ${last} missing`

export function parseRecord(text: string): ReviewRecord {
  const { rows, bad } = rowsOf(text)
  const header = rows[0]
  if (header?.type === 'footer') throw new UnreadableRecord('This run recorded no tick: the file holds only a footer.')
  if (!header || header.type !== 'header') throw new UnreadableRecord('This is not a review record: the first line is not a header.')
  if (header.schema !== SCHEMA_VERSION) throw new UnreadableRecord(`Schema version ${String(header.schema)}: this page reads version ${SCHEMA_VERSION}.`)
  const record: ReviewRecord = {
    runId: String(header.run_id), seed: (header.seed as number | undefined) ?? null, world: (header.world as WorldHeader | undefined) ?? {},
    peoples: (header.peoples as Record<string, string> | undefined) ?? {},
    kinds: new Map(), talents: new Map(), states: new Map(), marks: [], problems: [], firstTick: 0, lastTick: 0,
  }
  let footer: Row | null = null
  let seq = header.seq ?? 0
  let stale = true
  let current = new Map<number, BodyFields>()
  const ticks: number[] = []
  for (const row of rows.slice(1)) {
    if (row.seq !== seq + 1) stale = true // rows are lost: deltas mean nothing until the next full key
    seq = row.seq ?? seq + 1
    if (row.type === 'footer') footer = row
    else if (row.type === 'body') {
      record.kinds.set(row.id as number, row.kind as string)
      const { talent, potential, traits } = row
      if (typeof talent === 'string' && typeof potential === 'number') {
        record.talents.set(row.id as number, { talent, potential, ...(Array.isArray(traits) && traits.length ? { traits: traits.map(String) } : {}) })
      }
    } else if (row.type === 'mark') record.marks.push(row as unknown as Mark)
    else if (row.type === 'key' || row.type === 'tick') {
      const tick = row.t as number
      if (ticks.length && tick !== ticks[ticks.length - 1] + 1) stale = true
      ticks.push(tick)
      const changed = Object.entries(row.bodies as Record<string, BodyFields>).map(([id, fields]) => [Number(id), fields] as const)
      if (row.type === 'key') {
        current = new Map(changed)
        stale = false
      } else if (!stale) {
        current = new Map([...current].filter(([, f]) => f.alive !== false)) // a body is not followed after its death tick
        for (const [id, fields] of changed) current.set(id, { ...current.get(id), ...fields })
      }
      if (!stale) {
        for (let i = record.marks.length - 1; i >= 0 && record.marks[i].t === tick; i--) {
          if (record.marks[i].kind === 'gone') current.delete(record.marks[i].body as number)
        }
        record.states.set(tick, current)
      }
    }
  }
  if (ticks.length) {
    record.firstTick = ticks[0]
    record.lastTick = Math.max(ticks[ticks.length - 1], (footer?.t as number | undefined) ?? ticks[ticks.length - 1])
  }
  if (bad) record.problems.push(`${bad} unreadable line(s)`)
  if (!footer) record.problems.push('the record is not closed: the run is still going or stopped badly')
  else {
    if (footer.reason === 'size_cap') record.problems.push(`the record stopped at its size cap at tick ${String(footer.t)}`)
    for (const name of LOSS_COUNTS) if (footer[name]) record.problems.push(`the footer counts ${name} = ${String(footer[name])}`)
  }
  record.problems.push(...gaps(record).map(gapLine))
  return record
}

export const bodyName = (record: ReviewRecord, id: number | null | undefined): string =>
  id === null || id === undefined ? 'nobody' : `${record.kinds.get(id) ?? UNKNOWN}#${id}`

/** The faction's name from the header, or its plain id; null where the record says none. */
export const peopleName = (record: ReviewRecord, factionId: string | null | undefined): string | null =>
  factionId ? (record.peoples[factionId] ?? factionId) : null

/** The first fields recorded for a body. */
export function firstFields(record: ReviewRecord, id: number): BodyFields | undefined {
  for (const bodies of record.states.values()) {
    const fields = bodies.get(id)
    if (fields) return fields
  }
  return undefined
}

export function buildingName(record: ReviewRecord, id: number): string {
  return `${record.world.buildings?.find((b) => b.id === id)?.kind ?? UNKNOWN}#${id}`
}

/** A tile, named by the building on it or on one of its four neighbours. */
export function placeName(record: ReviewRecord, tile: Tile | null | undefined): string {
  if (!tile) return 'nowhere'
  const [x, y] = tile
  for (const [nx, ny] of [[x, y], [x, y - 1], [x + 1, y], [x, y + 1], [x - 1, y]]) {
    const near = record.world.buildings?.find((b) => b.position[0] === nx && b.position[1] === ny)
    if (near) return `${near.kind}#${near.id} (${x},${y})`
  }
  return `(${x},${y})`
}

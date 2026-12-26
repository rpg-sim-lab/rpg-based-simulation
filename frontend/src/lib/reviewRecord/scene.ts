// A recorded tick as the scene records the shared drawing takes (lib/scene). Nothing is invented: a gap has no bodies.
import { KIND_COLORS, STATE_COLORS } from '@/constants/colors'
import { buildTerrainPalette, type TerrainPalette } from '@/constants/terrainPalette'
import type { Manifest } from '@/types/api'
import type { PeopleMark, Point, Sign } from '@/lib/scene/overlay'
import type { SceneBody, SceneObjects, SceneTerrain } from '@/lib/scene/types'
import { peopleName, type BodyFields, type ReviewRecord } from '@/lib/reviewRecord/record'

export const SIGN_TICKS = 3

export function terrainOf(record: ReviewRecord): { terrain: SceneTerrain; palette: TerrainPalette } | null {
  const world = record.world.terrain
  if (!world) return null
  const tiles: number[] = []
  for (let i = 0; i + 1 < world.runs.length; i += 2) for (let n = 0; n < world.runs[i + 1]; n++) tiles.push(world.runs[i])
  const grid = Array.from({ length: world.height }, (_, y) => tiles.slice(y * world.width, (y + 1) * world.width))
  const terrain_types = Object.fromEntries(world.names.map((name, code) => [String(code), name]))
  return { terrain: { width: world.width, height: world.height, grid }, palette: buildTerrainPalette({ terrain_types } as unknown as Manifest) }
}

export function objectsOf(record: ReviewRecord): SceneObjects {
  return {
    groundItems: [], // the record does not hold them
    buildings: (record.world.buildings ?? []).map((b) => ({ x: b.position[0], y: b.position[1], type: b.kind })),
    nodes: (record.world.nodes ?? []).map((n) => ({ x: n.position[0], y: n.position[1], type: n.kind, available: true })),
  }
}

/** The live map's colour for a kind, or a steady colour made from the kind's name. */
export function kindColor(kind: string): string {
  const known = KIND_COLORS[kind]
  if (known) return known
  let hash = 0
  for (const char of kind) hash = (hash * 31 + char.charCodeAt(0)) % 360
  return `hsl(${hash}, 65%, 60%)`
}

/** A steady colour per people: by the faction's rank among the header's ids, so no two of them share one. */
export function peopleColor(record: ReviewRecord, factionId: string): string {
  const ids = Object.keys(record.peoples).sort()
  const rank = ids.includes(factionId) ? ids.indexOf(factionId) : ids.length
  return `hsl(${(rank * 137) % 360}, 90%, 50%)`
}

export interface KindCount { label: string; count: number; color: string; peopleColor: string | null }

/** The living bodies at `tick`, counted by kind and people. */
export function countsAt(record: ReviewRecord, tick: number): KindCount[] {
  const out = new Map<string, KindCount>()
  for (const body of bodiesAt(record, tick)) {
    const faction = record.states.get(tick)?.get(body.id)?.faction_id
    const people = peopleName(record, faction)
    const label = `${body.kind}, ${people ?? 'people unknown'}`
    const row = out.get(label) ?? { label, count: 0, color: body.color, peopleColor: faction ? peopleColor(record, faction) : null }
    out.set(label, { ...row, count: row.count + 1 })
  }
  return [...out.values()].sort((a, b) => a.label.localeCompare(b.label))
}

/** Where to mark each living body with its people's colour; a body of unknown people gets no mark. */
export function peopleMarksAt(record: ReviewRecord, tick: number): PeopleMark[] {
  const out: PeopleMark[] = []
  for (const [, fields] of record.states.get(tick) ?? []) {
    if (fields.alive !== false && fields.position && fields.faction_id) {
      out.push({ x: fields.position[0], y: fields.position[1], color: peopleColor(record, fields.faction_id) })
    }
  }
  return out
}

function fighting(record: ReviewRecord, tick: number): Set<number> {
  const out = new Set<number>()
  for (const mark of record.marks) {
    if (mark.kind === 'fight' && mark.t === tick) {
      out.add(mark.attacker as number)
      out.add(mark.victim as number)
    }
  }
  return out
}

function ringColor(fields: BodyFields, inFight: boolean): string {
  if (inFight) return STATE_COLORS.COMBAT
  const goal = fields.goal?.project_kind?.toUpperCase()
  if (goal?.startsWith('COMBAT_RETREAT')) return STATE_COLORS.FLEE
  if (goal?.startsWith('COMBAT')) return STATE_COLORS.HUNT
  return STATE_COLORS[fields.movement_mode ?? ''] ?? STATE_COLORS.IDLE
}

export function bodiesAt(record: ReviewRecord, tick: number): SceneBody[] {
  const bodies = record.states.get(tick)
  if (!bodies) return []
  const inFight = fighting(record, tick)
  const out: SceneBody[] = []
  for (const [id, fields] of bodies) {
    if (fields.alive === false || !fields.position) continue
    const kind = record.kinds.get(id) ?? 'unknown'
    out.push({
      id, kind, x: fields.position[0], y: fields.position[1], hp: fields.hp ?? 0, maxHp: fields.max_hp || 1,
      color: kindColor(kind), ringColor: ringColor(fields, inFight.has(id)), lootRatio: null,
    })
  }
  return out
}

/** Births, deaths and fights of the last few ticks, at the place the body had on the tick of the mark. */
export function signsAt(record: ReviewRecord, tick: number, span: number = SIGN_TICKS): Sign[] {
  if (!record.states.has(tick)) return []
  const out: Sign[] = []
  for (const mark of record.marks) {
    if (mark.t > tick || mark.t <= tick - span) continue
    const birth = mark.kind === 'arrival' && typeof mark.how === 'object' && mark.how.kind === 'BIRTH'
    const kind = birth ? 'birth' : mark.kind === 'death' ? 'death' : mark.kind === 'fight' ? 'fight' : null
    const at = record.states.get(mark.t)?.get((mark.body ?? mark.victim) as number)?.position
    if (kind && at) out.push({ kind, x: at[0], y: at[1] })
  }
  return out
}

/** The followed body's places up to `tick`, back to the last gap only: a trail never crosses one. */
export function trailOf(record: ReviewRecord, id: number, tick: number, length = 200): Point[] {
  const out: Point[] = []
  for (let t = tick; t >= record.firstTick && out.length < length; t--) {
    const at = record.states.get(t)?.get(id)?.position
    if (!at) break
    out.unshift(at)
  }
  return out
}

/** The ticks the page can jump between: a death, a birth, or the first tick of a fight after quiet. */
export function markTicks(record: ReviewRecord, bodyId: number | null): number[] {
  const ticks = new Set<number>()
  for (const mark of record.marks) {
    if (bodyId !== null && mark.body !== bodyId && mark.attacker !== bodyId && mark.victim !== bodyId) continue
    ticks.add(mark.t)
  }
  return [...ticks].sort((a, b) => a - b)
}

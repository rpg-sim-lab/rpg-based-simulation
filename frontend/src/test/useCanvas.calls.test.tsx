// Every canvas call the live map makes for one fixed scene, recorded before the drawing moved into lib/scene/. The snapshot is what
// "the live map looks the same" means; it changes only when the look is meant to change.
import { render } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useCanvas } from '@/hooks/useCanvas'
import type { Building, Entity, EntitySlim, GroundItem, Location, ResourceNode } from '@/types/api'

const calls: Record<string, string[]> = {}

function recorder(name: string): CanvasRenderingContext2D {
  const log = (calls[name] ??= [])
  const show = (v: unknown) => (typeof v === 'number' ? String(Math.round(v * 1000) / 1000) : JSON.stringify(v))
  return new Proxy({} as Record<string | symbol, unknown>, {
    get: (_, key) => (...args: unknown[]) => { log.push(`${String(key)}(${args.map(show).join(',')})`) },
    set: (_, key, value) => { log.push(`${String(key)}=${show(value)}`); return true },
  }) as unknown as CanvasRenderingContext2D
}

beforeEach(() => {
  for (const name of Object.keys(calls)) delete calls[name]
  const contexts = new Map<HTMLCanvasElement, CanvasRenderingContext2D>()
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockImplementation(function (this: HTMLCanvasElement) {
    if (!contexts.has(this)) contexts.set(this, recorder(this.dataset.layer ?? 'other'))
    return contexts.get(this) as never
  })
})
afterEach(() => { vi.restoreAllMocks() })

const mapData = { width: 6, height: 4, grid: Array.from({ length: 4 }, (_, y) => Array.from({ length: 6 }, (_, x) => (x + y) % 3)) }
const places: Location[] = [{ location_id: 'town', name: 'Town', location_type: 'city', x: 1, y: 1, region_id: 'r', tiles: { x: 0, y: 0, width: 2, height: 2 } }]
const groundItems = [{ x: 2, y: 1, items: ['a', 'b'] }, { x: 5, y: 3, items: ['c'] }] as GroundItem[]
const buildings = [{ building_id: 's', name: 'Store', x: 1, y: 1, building_type: 'store' }, { building_id: 'o', name: 'Odd', x: 4, y: 0, building_type: 'mine' }] as Building[]
const resourceNodes = [{ node_id: 1, resource_type: 'herb', x: 3, y: 2, is_available: true }, { node_id: 2, resource_type: 'odd', x: 0, y: 3, is_available: false }] as unknown as ResourceNode[]

const body = (over: Partial<EntitySlim>): EntitySlim => ({
  id: 1, kind: 'hero', x: 1, y: 2, hp: 30, max_hp: 40, state: 'IDLE', loot_progress: 0, loot_duration: 0, weapon_range: 1, combat_target_id: null, ...over,
}) as EntitySlim
const entities = [
  body({ id: 1, combat_target_id: 2 }),
  body({ id: 2, kind: 'goblin', x: 2, y: 2, hp: 5, state: 'COMBAT', weapon_range: 4, combat_target_id: 1 }),
  body({ id: 3, kind: 'no_such_kind', x: 5, y: 0, hp: 15, state: 'LOOTING', loot_progress: 1, loot_duration: 4 }),
]
const selected = {
  ...entities[0], vision_range: 2, terrain_memory: { '1,2': 1, '5,0': 1 },
  entity_memory: [{ id: 9, kind: 'wolf', x: 5, y: 0 }],
} as unknown as Entity

function LiveMap({ selectedId, full }: { selectedId: number | null; full: Entity | null }) {
  const { gridRef, entityRef, overlayRef } = useCanvas(mapData, entities, full, groundItems, buildings, resourceNodes, selectedId, () => undefined, undefined, undefined, 1, undefined, undefined, places)
  return (
    <>
      <canvas data-layer="grid" ref={gridRef} />
      <canvas data-layer="entity" ref={entityRef} />
      <canvas data-layer="overlay" ref={overlayRef} />
    </>
  )
}

describe('the live map draws the same calls', () => {
  it.each([
    ['nothing selected', null, null],
    ['a body selected', 1, selected],
    ['a body selected, its full data not yet here', 1, null],
  ] as const)('%s', (_, selectedId, full) => {
    render(<LiveMap selectedId={selectedId} full={full} />)
    expect(calls.grid.length).toBeGreaterThan(0)
    expect(calls.entity.length).toBeGreaterThan(0)
    expect(calls).toMatchSnapshot()
  })
})

import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'
import { TILE_NAMES } from '@/constants/colors'
import { DETAIL_SEED, pickDetail } from '../pickDetail'
import { BORDER_DEPTH, CRISP_TERRAINS, MASK_KEYS, TERRAIN_PRIORITY, TILE_PIXELS, borderOverlays, type MaskAvailability } from '../terrainBorders'
import { TERRAIN_DRAFT_KEYS } from '../terrainDrafts'

// The web side of the shared ground rules (visual_assets/ground/). The test values were computed by tests/visual_assets/ground_reference.py, not by this code.

interface Terrain { name: string; number: number }
interface Rules { seed: number; border_depth: number; tile_pixels: number; mask_keys: Record<string, string>; border_order: Terrain[]; hard_edged: Terrain[] }
interface Pick { key: string; x: number; y: number; values: string[]; result: string }
interface Piece { neighbour: string; kind: string; turn: number; variant: string }
interface GroundMap { map: string; masks: Record<string, string[]>; rows: string[][]; cells: { x: number; y: number; pieces: Piece[] }[] }
interface Values { aliases: Record<string, string>; picks: Pick[]; fringe_tiles: Pick[]; maps: GroundMap[] }

const read = (...parts: string[]) => JSON.parse(readFileSync(resolve(__dirname, '../../../..', ...parts), 'utf8'))
const rules: Rules = read('visual_assets', 'ground', 'ground_rules.json')
const values: Values = read('visual_assets', 'ground', 'ground_test_values.json')
const terrains = [...rules.border_order, ...rules.hard_edged]

describe('the web table equals the shared ground rules', () => {
  it('has the same order, hard-edged terrains, depth, tile size, seed and mask keys', () => {
    expect([...TERRAIN_PRIORITY]).toEqual(rules.border_order.map((t) => t.number))
    expect(new Set(CRISP_TERRAINS)).toEqual(new Set(rules.hard_edged.map((t) => t.number)))
    expect([BORDER_DEPTH, TILE_PIXELS, DETAIL_SEED]).toEqual([rules.border_depth, rules.tile_pixels, rules.seed])
    expect({ ...MASK_KEYS }).toEqual(rules.mask_keys)
  })

  it('gives every number the same terrain name', () => {
    expect(terrains.length).toBe(Object.keys(TERRAIN_DRAFT_KEYS).length)
    for (const { name, number } of terrains) {
      expect(TILE_NAMES[number].toLowerCase().replace(/ /g, '_')).toBe(name)
      expect(TERRAIN_DRAFT_KEYS[number]).toBe(`terrain.${name}`)
    }
  })
})

describe('the web code gives the shared test values', () => {
  it('picks the same variants', () => {
    for (const p of [...values.picks, ...values.fringe_tiles]) expect(pickDetail(p.key, p.x, p.y, DETAIL_SEED, p.values)).toBe(p.result)
  })

  it.each(values.maps)('draws the same border pieces: $map', (m) => {
    const numberOf = new Map(terrains.map((t) => [t.name, t.number]))
    // A name without a number is a terrain the web table does not know.
    const codeAt = (x: number, y: number) => {
      const name = m.rows[y]?.[x]
      return name === undefined ? undefined : (numberOf.get(values.aliases[name] ?? name) ?? -1)
    }
    const masks: MaskAvailability = { variants: (key) => m.masks[key] ?? [] }
    expect(m.cells.length).toBe(m.rows.length * m.rows[0].length)
    for (const cell of m.cells) {
      const expected = cell.pieces.map((p) => ({ neighbour: numberOf.get(p.neighbour), kind: p.kind, rotation: p.turn, maskKey: rules.mask_keys[p.kind], detail: p.variant }))
      expect(borderOverlays(codeAt, cell.x, cell.y, masks)).toEqual(expected)
    }
  })
})

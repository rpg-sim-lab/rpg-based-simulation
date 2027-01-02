// The review page on the committed fixtures: the same state by any way of reaching a tick, gaps with no bodies, one body to its death.
import { readFileSync } from 'node:fs'
import path from 'node:path'
import { act, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useCanvas } from '@/hooks/useCanvas'
import { parseRecord } from '@/lib/reviewRecord/record'
import { trailOf } from '@/lib/reviewRecord/scene'
import * as draw from '@/lib/scene/draw'
import * as overlay from '@/lib/scene/overlay'
import { ReviewApp } from '@/review/ReviewApp'

const fixture = (name: string) => readFileSync(path.join(process.cwd(), '..', 'tests', 'fixtures', 'review_record', name), 'utf8')
const stub = () => new Proxy({} as Record<string | symbol, unknown>, { get: () => () => undefined, set: () => true }) as unknown as CanvasRenderingContext2D

beforeEach(() => { vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockImplementation(() => stub() as never) })
afterEach(() => { vi.useRealTimers(); vi.restoreAllMocks() })

async function load(name: string) {
  render(<ReviewApp />)
  const file = new File([], name)
  file.text = () => Promise.resolve(fixture(name))
  fireEvent.change(screen.getByTestId('file'), { target: { files: [file] } })
  await screen.findByTestId(name === 'wrong_schema.jsonl' ? 'file' : 'slider')
}
const slide = (tick: number) => fireEvent.change(screen.getByTestId('slider'), { target: { value: String(tick) } })

type Drawn = { id: number; x: number; y: number; hp: number }
const drawnBodies = () => (vi.mocked(draw.drawBodies).mock.calls.at(-1)![1] as unknown as Drawn[]).map(({ id, x, y, hp }) => ({ id, x, y, hp }))

/** The file's state at a tick, folded from the raw rows here so the page is not checked against its own reader. */
function fileState(name: string, tick: number) {
  const state = new Map<string, { position: [number, number]; hp: number; alive?: boolean }>()
  for (const row of fixture(name).trim().split('\n').map((line) => JSON.parse(line))) {
    if ((row.type !== 'key' && row.type !== 'tick') || row.t > tick) continue
    for (const [id, f] of [...state]) if (f.alive === false) state.delete(id)
    if (row.type === 'key') state.clear()
    for (const [id, f] of Object.entries(row.bodies as Record<string, object>)) state.set(id, { ...state.get(id), ...f } as never)
  }
  return [...state].filter(([, f]) => f.alive !== false).map(([id, f]) => ({ id: Number(id), x: f.position[0], y: f.position[1], hp: f.hp }))
}
const byId = (rows: Drawn[]) => [...rows].sort((a, b) => a.id - b.id)

const REAL = 'frontier_living_world_42.jsonl'

describe('the review page', () => {
  it('draws the file\'s state at a tick, the same by playing, by the slider and by stepping back', async () => {
    vi.spyOn(draw, 'drawBodies')
    await load(REAL)
    slide(37)
    const bySlider = drawnBodies()
    expect(byId(bySlider)).toEqual(byId(fileState(REAL, 37)))
    slide(38)
    fireEvent.click(screen.getByText('step back'))
    expect(drawnBodies()).toEqual(bySlider)
    slide(32)
    vi.useFakeTimers()
    fireEvent.click(screen.getByText('play'))
    for (let i = 0; i < 5; i++) await act(() => vi.advanceTimersByTimeAsync(200))
    fireEvent.click(screen.getByText('pause'))
    vi.useRealTimers()
    expect(screen.getByTestId('tick').textContent).toBe('37')
    expect(drawnBodies()).toEqual(bySlider)
  })

  it('draws through the same functions as the live map', async () => {
    const spies = [vi.spyOn(draw, 'drawTerrain'), vi.spyOn(draw, 'drawObjects'), vi.spyOn(draw, 'drawBodies')]
    const entity = { id: 1, kind: 'hero', x: 0, y: 0, hp: 5, max_hp: 10, state: 'IDLE', level: 1 }
    function LiveMap() {
      const { gridRef, entityRef, overlayRef } = useCanvas({ width: 1, height: 1, grid: [[0]] }, [entity] as never, null, [], [], [], null,
        () => undefined, undefined, undefined, 1, undefined, undefined, [])
      return <><canvas ref={gridRef} /><canvas ref={entityRef} /><canvas ref={overlayRef} /></>
    }
    render(<LiveMap />)
    const liveMap = spies.map((spy) => spy.mock.calls.length)
    await load(REAL)
    spies.forEach((spy, i) => expect(spy.mock.calls.length).toBeGreaterThan(liveMap[i]))
    expect(liveMap[2]).toBeGreaterThan(0)
  })

  it('counts the world, then follows one body among the others until its death', async () => {
    vi.spyOn(draw, 'drawBodies')
    await load(REAL)
    slide(40)
    expect(screen.getByTestId('counts').textContent).toContain('living 55, born 1, died 1')
    fireEvent.change(screen.getByTestId('body'), { target: { value: '18' } })
    expect(screen.getByTestId('death').textContent).toBe('died at tick 37: COMBAT')
    slide(20)
    expect(drawnBodies()).toHaveLength(56)
    const followed = drawnBodies().find((body) => body.id === 18)!
    fireEvent.change(screen.getByTestId('zoom'), { target: { value: '1' } })
    const view = screen.getByTestId('bodies').parentElement!.parentElement!
    expect([view.scrollLeft, view.scrollTop]).toEqual([followed.x * 16, followed.y * 16])
  })

  it('shows nothing from after the tick it is on', async () => {
    await load(REAL)
    fireEvent.change(screen.getByTestId('body'), { target: { value: '18' } })
    slide(4)
    const lines = screen.getAllByRole('listitem').map((li) => li.textContent!)
    expect(lines.filter((l) => /t(?:[5-9]|[1-4]\d)\b/.test(l))).toEqual([])
    expect(lines.some((l) => l.startsWith('t3 goal combat_engage/defeat_enemy on human#16'))).toBe(true)
  })

  it('draws the trail, target line and signs, jumps between marks and follows as the tick moves', async () => {
    vi.spyOn(overlay, 'drawFocus')
    vi.spyOn(overlay, 'drawMarks')
    await load(REAL)
    fireEvent.change(screen.getByTestId('zoom'), { target: { value: '1' } })
    fireEvent.change(screen.getByTestId('body'), { target: { value: '18' } })
    slide(2)
    const view = screen.getByTestId('bodies').parentElement!.parentElement!
    const before = [view.scrollLeft, view.scrollTop]
    slide(20)
    expect([view.scrollLeft, view.scrollTop]).not.toEqual(before)
    const [, trail, from, target] = vi.mocked(overlay.drawFocus).mock.calls.at(-1)!
    expect(trail).toHaveLength(21)
    expect(trail.at(-1)).toEqual(from)
    expect(target).not.toBeNull()
    slide(36)
    fireEvent.click(screen.getByText('next mark'))
    expect(screen.getByTestId('tick').textContent).toBe('37')
    expect(vi.mocked(overlay.drawMarks).mock.calls.at(-1)![1].map((s) => s.kind)).toContain('death')
    fireEvent.click(screen.getByText('previous mark'))
    expect(Number(screen.getByTestId('tick').textContent)).toBeLessThan(37)
  })

  it('draws no body inside a gap, says which ticks are missing and breaks the trail', async () => {
    vi.spyOn(draw, 'drawBodies')
    await load('hole.jsonl')
    slide(30)
    expect(screen.getByTestId('gap').textContent).toBe('ticks 25 to 39 missing')
    expect(drawnBodies()).toEqual([])
    expect(screen.getByTestId('counts').textContent).toBe('not recorded at this tick')
    const record = parseRecord(fixture('hole.jsonl'))
    expect(trailOf(record, 14, 24)).toHaveLength(5)
    expect(trailOf(record, 14, 40)).toHaveLength(1)
  })

  it.each([['unclosed.jsonl', 'not closed'], ['size_cap.jsonl', 'size cap at tick 40']])('labels %s', async (name, label) => {
    await load(name)
    expect(screen.getAllByTestId('problem').map((p) => p.textContent).join('; ')).toContain(label)
  })

  it('shows the birth talent of the chosen body where its row has one', async () => {
    const rows = [
      { type: 'header', schema: 1, seq: 0, t: 0 },
      { type: 'body', id: 14, kind: 'human', talent: 'gifted', potential: 117, seq: 1, t: 0 },
      { type: 'body', id: 16, kind: 'human', talent: null, potential: 100, seq: 2, t: 0 },
      { type: 'key', t: 0, seq: 3, bodies: { 14: { position: [1, 1] }, 16: { position: [2, 1] } } },
    ]
    render(<ReviewApp />)
    const file = new File([], 'x.jsonl')
    file.text = () => Promise.resolve(rows.map((row) => JSON.stringify(row)).join('\n'))
    fireEvent.change(screen.getByTestId('file'), { target: { files: [file] } })
    await screen.findByTestId('slider')
    fireEvent.change(screen.getByTestId('body'), { target: { value: '14' } })
    expect(screen.getByTestId('talent').textContent).toBe('birth talent gifted, potential 117')
    fireEvent.change(screen.getByTestId('body'), { target: { value: '16' } })
    expect(screen.queryByTestId('talent')).toBeNull()
  })

  it('names the birth traits of the chosen body beside its talent', async () => {
    const rows = [
      { type: 'header', schema: 1, seq: 0, t: 0 },
      { type: 'body', id: 14, kind: 'human', talent: 'common', traits: ['strong_arms', 'big_frame'], potential: 113, seq: 1, t: 0 },
      { type: 'key', t: 0, seq: 2, bodies: { 14: { position: [1, 1] } } },
    ]
    render(<ReviewApp />)
    const file = new File([], 'x.jsonl')
    file.text = () => Promise.resolve(rows.map((row) => JSON.stringify(row)).join('\n'))
    fireEvent.change(screen.getByTestId('file'), { target: { files: [file] } })
    await screen.findByTestId('slider')
    fireEvent.change(screen.getByTestId('body'), { target: { value: '14' } })
    expect(screen.getByTestId('talent').textContent).toBe('birth talent common, potential 113, traits strong arms, big frame')
  })

  it('leaves the birth talent out for a record written before it', async () => {
    await load(REAL)
    fireEvent.change(screen.getByTestId('body'), { target: { value: '18' } })
    expect(screen.queryByTestId('talent')).toBeNull()
  })

  it('refuses a wrong schema', async () => {
    render(<ReviewApp />)
    const file = new File([], 'x.jsonl')
    file.text = () => Promise.resolve(fixture('wrong_schema.jsonl'))
    fireEvent.change(screen.getByTestId('file'), { target: { files: [file] } })
    expect((await screen.findByRole('alert')).textContent).toContain('Schema version 2')
    expect(screen.queryByTestId('slider')).toBeNull()
  })
})

// The review page on the committed fixtures: the same state by any way of reaching a tick, gaps with no bodies, one body to its death.
import { readFileSync } from 'node:fs'
import path from 'node:path'
import { fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import * as draw from '@/lib/scene/draw'
import { ReviewApp } from '@/review/ReviewApp'

const fixture = (name: string) => readFileSync(path.join(process.cwd(), '..', 'tests', 'fixtures', 'review_record', name), 'utf8')
const stub = () => new Proxy({} as Record<string | symbol, unknown>, { get: () => () => undefined, set: () => true }) as unknown as CanvasRenderingContext2D

beforeEach(() => { vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockImplementation(() => stub() as never) })
afterEach(() => { vi.restoreAllMocks() })

async function load(name: string) {
  render(<ReviewApp />)
  const file = new File([], name)
  file.text = () => Promise.resolve(fixture(name))
  fireEvent.change(screen.getByTestId('file'), { target: { files: [file] } })
  await screen.findByTestId(name === 'wrong_schema.jsonl' ? 'file' : 'slider')
}
const slide = (tick: number) => fireEvent.change(screen.getByTestId('slider'), { target: { value: String(tick) } })
const drawn = (spy: ReturnType<typeof vi.spyOn>) => (spy.mock.calls.at(-1) as unknown[])[1] as Array<{ id: number }>

describe('the review page', () => {
  it('draws the same bodies for a tick reached by the slider and by stepping back to it', async () => {
    const spy = vi.spyOn(draw, 'drawBodies')
    await load('frontier_living_world_42.jsonl')
    slide(37)
    const direct = drawn(spy)
    slide(38)
    fireEvent.click(screen.getByText('step back'))
    expect(screen.getByTestId('tick').textContent).toBe('37')
    expect(drawn(spy)).toEqual(direct)
  })

  it('counts the world and follows one body to its death', async () => {
    await load('frontier_living_world_42.jsonl')
    slide(40)
    expect(screen.getByTestId('counts').textContent).toContain('living 55, born 1, died 1')
    fireEvent.change(screen.getByTestId('body'), { target: { value: '18' } })
    expect(screen.getByTestId('death').textContent).toBe('died at tick 37: COMBAT')
  })

  it('draws no body inside a gap and says which ticks are missing', async () => {
    const spy = vi.spyOn(draw, 'drawBodies')
    await load('hole.jsonl')
    slide(30)
    expect(screen.getByTestId('gap').textContent).toBe('ticks 25 to 39 missing')
    expect(drawn(spy)).toEqual([])
  })

  it('labels an unclosed record', async () => {
    await load('unclosed.jsonl')
    expect(screen.getAllByTestId('problem').map((p) => p.textContent).join('; ')).toContain('not closed')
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

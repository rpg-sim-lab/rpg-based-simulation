// The review page's reading of a record, on the same committed fixtures the text reader is tested on.
import { readFileSync } from 'node:fs'
import path from 'node:path'
import { describe, expect, it } from 'vitest'
import { UnreadableRecord, gaps, parseRecord } from '@/lib/reviewRecord/record'
import { fights, heading, itinerary } from '@/lib/reviewRecord/timeline'

const fixture = (name: string) => readFileSync(path.join(process.cwd(), '..', 'tests', 'fixtures', 'review_record', name), 'utf8')
const REAL = 'frontier_living_world_42.jsonl'
const shared = JSON.parse(fixture('timelines_expected.json')) as Array<{ file: string; body: number; heading: string; lines: string[] }>

describe('reading a review record', () => {
  it.each(shared)('gives the same timeline as the text reader: $file body $body', ({ file, body, heading: head, lines }) => {
    const record = parseRecord(fixture(file))
    expect(heading(record, body)).toBe(head)
    expect(itinerary(record, body).map((l) => l.text)).toEqual(lines)
  })

  it('reads every tick of a whole record and finds nothing wrong with it', () => {
    const record = parseRecord(fixture(REAL))
    expect([record.firstTick, record.lastTick, record.states.size]).toEqual([0, 40, 41])
    expect(record.problems).toEqual([])
    expect(record.states.get(38)!.has(18)).toBe(false)
    expect(fights(record).length).toBeGreaterThan(0)
  })

  it('shows a hole as a gap, with no state inside it', () => {
    const record = parseRecord(fixture('hole.jsonl'))
    expect(gaps(record)).toEqual([[25, 39]])
    expect(record.states.has(30)).toBe(false)
    expect(record.problems).toContain('ticks 25 to 39 missing')
  })

  it.each([['unclosed.jsonl', 'not closed'], ['size_cap.jsonl', 'size cap at tick 40']])('labels %s', (name, message) => {
    expect(parseRecord(fixture(name)).problems.join('; ')).toContain(message)
  })

  it('refuses a schema it does not read, saying which', () => {
    expect(() => parseRecord(fixture('wrong_schema.jsonl'))).toThrow(UnreadableRecord)
    expect(() => parseRecord(fixture('wrong_schema.jsonl'))).toThrow('Schema version 2')
    expect(() => parseRecord('hello\n')).toThrow('not a review record')
  })
})

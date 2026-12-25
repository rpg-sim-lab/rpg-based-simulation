// The review page's reading of a record, on the same committed fixtures the text reader is tested on.
import { readFileSync } from 'node:fs'
import path from 'node:path'
import { describe, expect, it } from 'vitest'
import { UnreadableRecord, gaps, parseRecord } from '@/lib/reviewRecord/record'
import { countsAt, peopleMarksAt, signsAt } from '@/lib/reviewRecord/scene'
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

  it('counts a damaged but parseable row as unreadable and reads on', () => {
    const lines = fixture(REAL).trim().split('\n')
    lines.splice(5, 0, 'null', '{"type":"tick","seq":99}')
    expect(parseRecord(lines.join('\n')).problems).toContain('2 unreadable line(s)')
  })

  it('says a run that recorded no tick is just that', () => {
    expect(() => parseRecord('{"type":"footer","seq":0,"reason":"shutdown"}\n')).toThrow('recorded no tick')
  })

  it('shows the sign of a mark for as long as the frame that skipped over it', () => {
    const record = parseRecord(fixture(REAL))
    expect(signsAt(record, 41 - 1).filter((s) => s.kind === 'death')).toHaveLength(0)
    expect(signsAt(record, 40, 5).filter((s) => s.kind === 'death')).toHaveLength(1)
  })

  it('refuses a schema it does not read, saying which', () => {
    expect(() => parseRecord(fixture('wrong_schema.jsonl'))).toThrow(UnreadableRecord)
    expect(() => parseRecord(fixture('wrong_schema.jsonl'))).toThrow('Schema version 2')
    expect(() => parseRecord('hello\n')).toThrow('not a review record')
  })
})

describe('the people of a body', () => {
  const key = (t: number, seq: number, bodies: object) => JSON.stringify({ type: 'key', t, seq, bodies })
  const text = (header: object) => [
    JSON.stringify({ type: 'header', schema: 1, seq: 0, t: 0, ...header }),
    JSON.stringify({ type: 'body', id: 14, kind: 'human', seq: 1, t: 0 }),
    JSON.stringify({ type: 'body', id: 16, kind: 'human', seq: 2, t: 0 }),
    key(0, 3, { 14: { position: [1, 1], faction_id: 'bandit_company' }, 16: { position: [2, 1], faction_id: 'merchant_league' } }),
    key(1, 4, { 14: { position: [1, 1], faction_id: 'unlisted' }, 16: { position: [2, 1], faction_id: 'merchant_league' } }),
  ].join('\n')
  const record = parseRecord(text({ peoples: { bandit_company: 'Bandit Company', merchant_league: 'Merchant League' } }))

  it('is named by the header, else by the plain id, and a change of it is a line', () => {
    expect(heading(record, 14)).toBe('human#14, Bandit Company, level UNKNOWN')
    expect(itinerary(record, 14).map((l) => l.text)).toContain('t1 people Bandit Company -> unlisted')
  })

  it('counts and marks two peoples of one kind apart', () => {
    expect(countsAt(record, 0).map((row) => [row.label, row.count])).toEqual([['human, Bandit Company', 1], ['human, Merchant League', 1]])
    const [first, second] = peopleMarksAt(record, 0)
    expect(first.color).not.toBe(second.color)
  })

  it('is unknown in a record written before the field, with no mark', () => {
    const old = parseRecord(fixture(REAL))
    expect(heading(old, 14)).toContain('people unknown')
    expect(peopleMarksAt(old, 0)).toEqual([])
    expect(countsAt(old, 0).every((row) => row.label.endsWith('people unknown'))).toBe(true)
  })
})

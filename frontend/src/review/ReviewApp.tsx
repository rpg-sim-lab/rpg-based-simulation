// The dev-only review page: plays back one run's review record. It reads a file the user gives it and calls no server.
import { useEffect, useMemo, useRef, useState } from 'react'
import { CELL_SIZE } from '@/constants/colors'
import { bodyName, buildingName, firstFields, gapLine, gaps, parseRecord, peopleName, type ReviewRecord } from '@/lib/reviewRecord/record'
import { SIGN_TICKS, bodiesAt, countsAt, markTicks, objectsOf, peopleMarksAt, signsAt, terrainOf, trailOf } from '@/lib/reviewRecord/scene'
import { fights, goalText, heading, itinerary } from '@/lib/reviewRecord/timeline'
import { drawBodies, drawObjects, drawTerrain } from '@/lib/scene/draw'
import { drawFocus, drawMarks, drawPeoples } from '@/lib/scene/overlay'

const SPEEDS = [1, 5, 20, 100]
const FRAMES_PER_SECOND = 20

function Stage({ record, tick, signSpan, bodyId, follow, zoom, onPick }: {
  record: ReviewRecord; tick: number; signSpan: number; bodyId: number | null; follow: boolean; zoom: number; onPick: (id: number | null) => void
}) {
  const ground = useRef<HTMLCanvasElement>(null)
  const moving = useRef<HTMLCanvasElement>(null)
  const frame = useRef<HTMLDivElement>(null)
  const world = useMemo(() => terrainOf(record), [record])
  const objects = useMemo(() => objectsOf(record), [record])
  const bodies = useMemo(() => bodiesAt(record, tick), [record, tick])
  const width = (world?.terrain.width ?? 1) * CELL_SIZE
  const height = (world?.terrain.height ?? 1) * CELL_SIZE

  useEffect(() => {
    const ctx = ground.current?.getContext('2d')
    if (!ctx || !world) return
    drawTerrain(ctx, world.terrain, world.palette)
    drawObjects(ctx, objects, null)
  }, [world, objects])

  useEffect(() => {
    const ctx = moving.current?.getContext('2d')
    if (!ctx) return
    ctx.clearRect(0, 0, width, height)
    drawBodies(ctx, bodies, bodyId, null)
    const fields = bodyId === null ? undefined : record.states.get(tick)?.get(bodyId)
    if (bodyId !== null) drawFocus(ctx, trailOf(record, bodyId, tick), fields?.position ?? null, fields?.target ?? null)
    drawPeoples(ctx, peopleMarksAt(record, tick))
    drawMarks(ctx, signsAt(record, tick, signSpan))
  }, [record, tick, signSpan, bodyId, bodies, width, height])

  useEffect(() => {
    const at = bodies.find((b) => b.id === bodyId)
    const view = frame.current
    if (!follow || !at || !view) return
    view.scrollLeft = at.x * CELL_SIZE * zoom - view.clientWidth / 2
    view.scrollTop = at.y * CELL_SIZE * zoom - view.clientHeight / 2
  }, [bodies, bodyId, follow, zoom])

  const pick = (event: React.MouseEvent<HTMLCanvasElement>) => {
    const box = event.currentTarget.getBoundingClientRect()
    const x = Math.floor((event.clientX - box.left) / (CELL_SIZE * zoom))
    const y = Math.floor((event.clientY - box.top) / (CELL_SIZE * zoom))
    onPick(bodies.find((b) => Math.floor(b.x) === x && Math.floor(b.y) === y)?.id ?? null)
  }
  const size = { width: width * zoom, height: height * zoom }

  return (
    <div ref={frame} style={{ overflow: 'auto', flex: 1, height: '80vh' }}>
      <div style={{ position: 'relative', ...size }}>
        <canvas ref={ground} width={width} height={height} style={{ position: 'absolute', ...size }} />
        <canvas ref={moving} width={width} height={height} style={{ position: 'absolute', ...size }} onClick={pick} data-testid="bodies" />
      </div>
    </div>
  )
}

function BodyPanel({ record, tick, bodyId }: { record: ReviewRecord; tick: number; bodyId: number }) {
  const lines = useMemo(() => itinerary(record, bodyId, tick), [record, bodyId, tick])
  const fields = record.states.get(tick)?.get(bodyId)
  const death = record.marks.find((m) => m.kind === 'death' && m.body === bodyId && m.t <= tick)
  const born = record.talents.get(bodyId)
  return (
    <div>
      <h2>{heading(record, bodyId)}</h2>
      {born && <p data-testid="talent">birth talent {born.talent}, potential {born.potential}{born.traits && `, traits ${born.traits.map((id) => id.replace(/_/g, ' ')).join(', ')}`}</p>}
      {death && <p data-testid="death">died at tick {death.t}: {death.cause}</p>}
      {fields && !death && (
        <ul>
          <li>people {peopleName(record, fields.faction_id) ?? 'unknown'}</li>
          <li>goal {goalText(record, fields.goal)}</li>
          <li>action {fields.work_kind ?? 'UNKNOWN'}</li>
          <li>mode {fields.movement_mode ?? 'UNKNOWN'}</li>
          <li>lodged in {fields.lodged_in === null || fields.lodged_in === undefined ? 'nothing' : buildingName(record, fields.lodged_in)}</li>
          <li>gold {fields.gold ?? 'UNKNOWN'}, hp {fields.hp ?? 'UNKNOWN'}/{fields.max_hp ?? 'UNKNOWN'}, level {fields.level ?? 'UNKNOWN'}</li>
        </ul>
      )}
      {!fields && !death && <p>not recorded at this tick</p>}
      <ol style={{ listStyle: 'none', padding: 0 }}>
        {lines.slice(-20).map((l, i) => <li key={i}>{l.text}</li>)}
      </ol>
    </div>
  )
}

function WorldPanel({ record, tick }: { record: ReviewRecord; tick: number }) {
  const found = useMemo(() => fights(record), [record])
  if (!record.states.has(tick)) return <div><h2>World</h2><p data-testid="counts">not recorded at this tick</p></div>
  const bodies = bodiesAt(record, tick)
  const past = record.marks.filter((m) => m.t <= tick)
  const births = past.filter((m) => m.kind === 'arrival' && typeof m.how === 'object' && m.how.kind === 'BIRTH').length
  return (
    <div>
      <h2>World</h2>
      <p data-testid="counts">living {bodies.length}, born {births}, died {past.filter((m) => m.kind === 'death').length}, fights {found.filter((f) => f.first <= tick).length}</p>
      <ul>
        {countsAt(record, tick).map((row) => (
          <li key={row.label} style={{ color: row.color }}>
            {row.peopleColor && <span aria-hidden style={{ color: row.peopleColor }}>■ </span>}{row.label}: {row.count}
          </li>
        ))}
      </ul>
    </div>
  )
}

export function ReviewApp() {
  const [record, setRecord] = useState<ReviewRecord | null>(null)
  const [error, setError] = useState('')
  const [tick, setTick] = useState(0)
  const [playing, setPlaying] = useState(false)
  const [speed, setSpeed] = useState(SPEEDS[1])
  const [bodyId, setBodyId] = useState<number | null>(null)
  const [follow, setFollow] = useState(true)
  const [zoom, setZoom] = useState(0.5)

  const open = async (file: File | undefined) => {
    if (!file) return
    try {
      const next = parseRecord(await file.text())
      setRecord(next)
      setTick(next.firstTick)
      setBodyId(null)
      setPlaying(false)
      setError('')
    } catch (problem) {
      setRecord(null)
      setError(problem instanceof Error ? problem.message : String(problem))
    }
  }

  const last = record?.lastTick ?? 0
  const perFrame = Math.max(1, Math.round(speed / FRAMES_PER_SECOND))
  useEffect(() => {
    if (!playing) return
    const timer = window.setInterval(() => setTick((t) => Math.min(last, t + perFrame)),
      1000 / Math.min(speed, FRAMES_PER_SECOND))
    return () => window.clearInterval(timer)
  }, [playing, speed, last, perFrame])

  const jumps = useMemo(() => (record ? markTicks(record, bodyId) : []), [record, bodyId])
  const step = (to: number) => { setPlaying(false); if (record) setTick(Math.max(record.firstTick, Math.min(record.lastTick, to))) }
  const gap = record ? gaps(record).find(([a, b]) => a <= tick && tick <= b) : undefined
  const ids = record ? [...record.kinds.keys()].sort((a, b) => a - b) : []

  return (
    <main onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); void open(e.dataTransfer.files[0]) }} style={{ padding: 8, minHeight: '100vh' }}>
      <label>review_record.jsonl <input type="file" accept=".jsonl" data-testid="file" onChange={(e) => void open(e.target.files?.[0])} /></label>
      {error && <p role="alert">{error}</p>}
      {record && (
        <>
          <p>run {record.runId}, seed {record.seed}, ticks {record.firstTick} to {record.lastTick}</p>
          {record.problems.map((p) => <p key={p} data-testid="problem">{p}</p>)}
          <div>
            <button onClick={() => setPlaying(!playing)}>{playing ? 'pause' : 'play'}</button>
            <button onClick={() => step(tick - 1)}>step back</button>
            <button onClick={() => step(tick + 1)}>step</button>
            <button onClick={() => step(jumps.filter((t) => t < tick).at(-1) ?? tick)}>previous mark</button>
            <button onClick={() => step(jumps.find((t) => t > tick) ?? tick)}>next mark</button>
            <label> speed <select data-testid="speed" value={speed} onChange={(e) => setSpeed(Number(e.target.value))}>{SPEEDS.map((s) => <option key={s} value={s}>{s} ticks/s</option>)}</select></label>
            <label> zoom <select data-testid="zoom" value={zoom} onChange={(e) => setZoom(Number(e.target.value))}>{[0.25, 0.5, 1, 2].map((z) => <option key={z} value={z}>{z}</option>)}</select></label>
            <label> body <select data-testid="body" value={bodyId ?? ''} onChange={(e) => setBodyId(e.target.value ? Number(e.target.value) : null)}>
              <option value="">whole world</option>
              {ids.map((id) => {
                const people = peopleName(record, firstFields(record, id)?.faction_id)
                return <option key={id} value={id}>{people ? `${bodyName(record, id)} (${people})` : bodyName(record, id)}</option>
              })}
            </select></label>
            <label> <input type="checkbox" checked={follow} onChange={(e) => setFollow(e.target.checked)} />follow</label>
          </div>
          <label>tick <span data-testid="tick">{tick}</span>
            <input type="range" data-testid="slider" min={record.firstTick} max={record.lastTick} value={tick} onChange={(e) => step(Number(e.target.value))} style={{ width: '80%' }} />
          </label>
          {gap && <p data-testid="gap">{gapLine(gap)}</p>}
          <div style={{ display: 'flex', gap: 8 }}>
            <Stage record={record} tick={tick} signSpan={playing ? Math.max(SIGN_TICKS, perFrame) : SIGN_TICKS} bodyId={bodyId} follow={follow} zoom={zoom} onPick={setBodyId} />
            <aside style={{ width: 340, overflow: 'auto', height: '80vh' }}>
              {bodyId === null ? <WorldPanel record={record} tick={tick} /> : <BodyPanel record={record} tick={tick} bodyId={bodyId} />}
            </aside>
          </div>
        </>
      )}
    </main>
  )
}

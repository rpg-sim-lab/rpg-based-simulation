import { renderHook, waitFor, act } from '@testing-library/react'
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { useSimulation } from '../hooks/useSimulation'

// Mock the global fetch
const mockFetch = vi.fn()
globalThis.fetch = mockFetch

// Mock WebSocket
class MockWebSocket {
  url: string
  send = vi.fn()
  close = vi.fn()
  onopen: (() => void) | null = null
  onmessage: ((event: { data: string }) => void) | null = null
  onclose: (() => void) | null = null
  onerror: (() => void) | null = null

  constructor(url: string) {
    this.url = url
  }
}

// Ensure the mock is spyable by Vitest but retains newable constructor signature
globalThis.WebSocket = vi.fn(function (this: MockWebSocket, url: string) {
  this.url = url
  this.send = vi.fn()
  this.close = vi.fn()
  this.onopen = null
  this.onmessage = null
  this.onclose = null
  this.onerror = null
}) as unknown as typeof WebSocket

// The paged entity list the first load reads (GET /api/v1/entities?offset=&limit=): empty unless a test sets it.
type SummaryStub = { id: number; alive: boolean; x?: number }
let entityList: SummaryStub[] = []
let entityPageSize = 500
let failEntityPageAt: number | null = null

function summaryOf(b: SummaryStub) {
  return {
    id: b.id, kind: 'Hero', position: [b.x ?? 1, 1],
    combat: { hp: b.alive ? 10 : 0, max_hp: 10, alive: b.alive, range: 1 },
    identity: { faction: 1, faction_name: 'player', role: null, level: 1, class: null },
  }
}

function entityPage(url: string): Promise<{ ok: boolean; status: number; json: () => Promise<unknown> }> {
  const q = new URL(url, 'http://x').searchParams
  const offset = Number(q.get('offset') ?? 0)
  if (failEntityPageAt !== null && offset >= failEntityPageAt) {
    return Promise.resolve({ ok: false, status: 500, json: async () => ({}) })
  }
  const limit = Math.min(Number(q.get('limit') ?? 100), entityPageSize)
  const page = entityList.slice(offset, offset + limit).map(summaryOf)
  return Promise.resolve({ ok: true, status: 200, json: async () => ({ entities: page, total: entityList.length, offset, limit }) })
}

function defaultMockFetch(input: RequestInfo | URL) {
  const url = String(input)
  if (url.includes('/entities?')) {
    return entityPage(url)
  }
  if (url.includes('/map')) {
    return Promise.resolve({
      ok: true,
      json: async () => ({ width: 10, height: 10, grid: [] }),
    })
  }
  if (url.includes('/static')) {
    return Promise.resolve({
      ok: true,
      json: async () => ({ buildings: [], resource_nodes: [], treasure_chests: [], regions: [] }),
    })
  }
  if (url.includes('/manifest')) {
    return Promise.resolve({
      ok: true,
      json: async () => ({
        protocol_version: '1',
        dictionary_version: '1',
        terrain_types: {},
        entity_kinds: {},
        building_types: {},
      }),
    })
  }
  return Promise.resolve({
    ok: true,
    json: async () => ({
      total_spawned: 10,
      total_deaths: 5,
      running: true,
      paused: false,
    }),
  })
}

async function renderConnectedHook() {
  const { result } = renderHook(() => useSimulation())

  await waitFor(() => {
    expect(mockFetch).toHaveBeenCalledWith('/api/v1/map', { headers: undefined })
  })

  await waitFor(() => {
    expect(vi.mocked(globalThis.WebSocket).mock.instances.length).toBeGreaterThan(0)
  })

  const wsInstances = vi.mocked(globalThis.WebSocket).mock.instances
  const mockWS = wsInstances[wsInstances.length - 1] as unknown as MockWebSocket

  act(() => {
    mockWS.onopen?.()
  })

  return { result, mockWS }
}

describe('useSimulation hook', () => {
  beforeEach(() => {
    mockFetch.mockReset()
    mockFetch.mockImplementation(defaultMockFetch)
    vi.mocked(globalThis.WebSocket).mockClear()
    entityList = []
    entityPageSize = 500
    failEntityPageAt = null
  })

  afterEach(() => {
    vi.clearAllTimers()
    vi.useRealTimers()
  })

  it('initializes with default values', () => {
    const { result } = renderHook(() => useSimulation())

    expect(result.current.tick).toBe(0)
    expect(result.current.entities).toEqual([])
    // The real useState initial value is 'INITIALIZING', but loadInitial()'s synchronous
    // setStatus('FETCHING_WORLD_DATA') call is already flushed by act() inside renderHook()
    // before this assertion runs (React 19 + RTL 16 act() semantics) — see plan.md Step 3.
    expect(result.current.status).toBe('FETCHING_WORLD_DATA')
    expect(result.current.aliveCount).toBe(0)
  })

  it('starts at FETCHING_WORLD_DATA immediately (INITIALIZING is not observable post-renderHook in this harness)', () => {
    const { result } = renderHook(() => useSimulation())

    expect(result.current.status).toBe('FETCHING_WORLD_DATA')
  })

  it("transitions through FETCHING_WORLD_DATA while loadInitial's fetches are in flight", () => {
    // Hold the /map fetch open indefinitely (never resolved) so the assertion below observes
    // status strictly while the Promise.all in loadInitial() is still pending. Cleanup's unmount
    // sets loadInitial's `cancelled` flag, so the never-resolved promise cannot leak a state
    // update into a later test.
    mockFetch.mockImplementation((input: RequestInfo | URL) => {
      const url = String(input)
      if (url.includes('/map')) {
        return new Promise(() => {})
      }
      return defaultMockFetch(input)
    })

    const { result } = renderHook(() => useSimulation())

    expect(result.current.status).toBe('FETCHING_WORLD_DATA')
  })

  it('transitions to CONNECTING_LIVE once map/static/manifest load and the WS connection attempt begins', async () => {
    const { result } = renderHook(() => useSimulation())

    await waitFor(() => {
      expect(mockFetch).toHaveBeenCalledWith('/api/v1/map', { headers: undefined })
    })

    await waitFor(() => {
      expect(vi.mocked(globalThis.WebSocket).mock.instances.length).toBeGreaterThan(0)
    })

    // connectWS() calls setStatus('CONNECTING_LIVE') and then constructs the WebSocket from an async
    // continuation, outside act(): the mock instance can exist before React has flushed the state
    // update, so wait for the status itself (TCK-20261006-USE-SIMULATION-CONNECTING-LIVE-TEST-READS-STATE-BEFORE-FLUSH).
    await waitFor(() => {
      expect(result.current.status).toBe('CONNECTING_LIVE')
    })
  })

  it('transitions to SYNCING on WS open (handshake sent), stays SYNCING through the non-delta initial summary message', async () => {
    const { result, mockWS } = await renderConnectedHook()

    expect(result.current.status).toBe('SYNCING')

    const initialSummary = {
      tick: 0,
      world_time: 0,
      entities_count: 0,
      maturity: 'young',
      seed: 42,
    }

    act(() => {
      mockWS.onmessage?.({ data: JSON.stringify(initialSummary) })
    })

    expect(result.current.status).toBe('SYNCING')
  })

  it('transitions to READY exactly on the first isDelta-shaped message, not before', async () => {
    const { result, mockWS } = await renderConnectedHook()

    expect(result.current.status).toBe('SYNCING')

    const delta = {
      tick: 5,
      changed: [{ id: 1, kind: 'Hero', x: 1, y: 1, hp: 10, max_hp: 10, level: 1, faction: 'player', weapon_range: 1 }],
      removed: [],
      events: [],
      snapshot_as_of_tick: 5,
      region_id: null,
    }

    act(() => {
      mockWS.onmessage?.({ data: JSON.stringify(delta) })
    })

    await waitFor(() => {
      expect(result.current.status).toBe('READY')
    })
  })

  it("loadInitial's fetch-retry loop is bounded and transitions to LOAD_ERROR after N failures", async () => {
    vi.useFakeTimers()
    mockFetch.mockImplementation(() => Promise.resolve({ ok: false, status: 500, json: async () => ({}) }))

    const { result } = renderHook(() => useSimulation())

    // Flush the initial synchronous loadInitial() attempt's rejection.
    await act(async () => {
      await vi.advanceTimersByTimeAsync(0)
    })

    // 4 more attempts at the existing fixed 1000ms retry delay reach the N=5 limit.
    for (let i = 0; i < 4; i++) {
      await act(async () => {
        await vi.advanceTimersByTimeAsync(1000)
      })
    }

    expect(result.current.status).toBe('LOAD_ERROR')
  })

  it('LOAD_ERROR is terminal and does not auto-recover even once fetches would succeed', async () => {
    vi.useFakeTimers()
    mockFetch.mockImplementation(() => Promise.resolve({ ok: false, status: 500, json: async () => ({}) }))

    const { result } = renderHook(() => useSimulation())

    await act(async () => {
      await vi.advanceTimersByTimeAsync(0)
    })
    for (let i = 0; i < 4; i++) {
      await act(async () => {
        await vi.advanceTimersByTimeAsync(1000)
      })
    }

    expect(result.current.status).toBe('LOAD_ERROR')
    const callCountAtError = mockFetch.mock.calls.length

    mockFetch.mockImplementation(defaultMockFetch)

    await act(async () => {
      await vi.advanceTimersByTimeAsync(10000)
    })

    expect(mockFetch.mock.calls.length).toBe(callCountAtError)
    expect(result.current.status).toBe('LOAD_ERROR')
  })

  it('sends handshake as the first outgoing message before processing any data', async () => {
    const { mockWS } = await renderConnectedHook()

    expect(mockWS.send).toHaveBeenCalledTimes(1)
    expect(mockWS.send).toHaveBeenNthCalledWith(
      1,
      JSON.stringify({ type: 'handshake', format: 'json' })
    )
  })

  it('opens WebSocket to /api/v1/ws, not EventSource', async () => {
    expect((globalThis as { EventSource?: unknown }).EventSource).toBeUndefined()

    const { mockWS } = await renderConnectedHook()

    expect(mockWS.url).toMatch(/\/api\/v1\/ws$/)
  })

  it('ignores/threads the initial full-state message distinctly from delta messages', async () => {
    const { result, mockWS } = await renderConnectedHook()

    const initialSummary = {
      tick: 0,
      world_time: 0,
      entities_count: 0,
      maturity: 'young',
      seed: 42,
    }

    act(() => {
      mockWS.onmessage?.({ data: JSON.stringify(initialSummary) })
    })

    // No entity/tick state should have been touched by the non-delta message
    expect(result.current.entities.length).toBe(0)
    expect(result.current.tick).toBe(0)

    const delta = {
      tick: 5,
      changed: [{ id: 1, kind: 'Hero', x: 1, y: 1, hp: 10, max_hp: 10, level: 1, faction: 'player', weapon_range: 1 }],
      removed: [],
      events: [],
      snapshot_as_of_tick: 5,
      region_id: null,
    }

    act(() => {
      mockWS.onmessage?.({ data: JSON.stringify(delta) })
    })

    await waitFor(() => {
      expect(result.current.tick).toBe(5)
      expect(result.current.entities.length).toBe(1)
      expect(result.current.aliveCount).toBe(1)
    })
  })

  it('reduces a real {tick,changed,removed,events,snapshot_as_of_tick,region_id} delta correctly', async () => {
    const { result, mockWS } = await renderConnectedHook()

    const payload = {
      tick: 150,
      changed: [
        { id: 1, kind: 'Hero', x: 1, y: 1, hp: 10, max_hp: 10, level: 1, faction: 'player', weapon_range: 1 },
        { id: 2, kind: 'Slime', x: 2, y: 2, hp: 5, max_hp: 5, level: 1, faction: 'monster', weapon_range: 1 },
      ],
      removed: [3],
      events: [],
      snapshot_as_of_tick: 150,
      region_id: null,
    }

    act(() => {
      mockWS.onmessage?.({ data: JSON.stringify(payload) })
    })

    await waitFor(() => {
      expect(result.current.tick).toBe(150)
      expect(result.current.entities.length).toBe(2)
      expect(result.current.entities[0].id).toBe(1)
      expect(result.current.aliveCount).toBe(2)
    })
  })

  it('sendControl(pause) POSTs exactly to /api/v1/control/pause, sendControl(resume) POSTs exactly to /api/v1/control/resume', async () => {
    const { result } = await renderConnectedHook()

    mockFetch.mockClear()

    await act(async () => {
      await result.current.sendControl('pause')
    })
    expect(mockFetch).toHaveBeenCalledWith('/api/v1/control/pause', { method: 'POST', headers: undefined })

    mockFetch.mockClear()

    await act(async () => {
      await result.current.sendControl('resume')
    })
    expect(mockFetch).toHaveBeenCalledWith('/api/v1/control/resume', { method: 'POST', headers: undefined })
  })

  it('sendControl with an unrecognized action does not construct a generic /api/v1/control/{action} URL', async () => {
    const { result } = await renderConnectedHook()

    mockFetch.mockClear()

    for (const action of ['start', 'step', 'reset']) {
      await act(async () => {
        await result.current.sendControl(action)
      })
    }

    for (const call of mockFetch.mock.calls) {
      expect(String(call[0])).not.toMatch(/\/control\/(start|step|reset)/)
    }
  })

  it('reconnects after WebSocket close', async () => {
    const { mockWS } = await renderConnectedHook()
    vi.useFakeTimers()

    const priorInstanceCount = vi.mocked(globalThis.WebSocket).mock.instances.length

    act(() => {
      mockWS.onclose?.()
    })

    act(() => {
      vi.advanceTimersByTime(2000)
    })

    expect(vi.mocked(globalThis.WebSocket).mock.instances.length).toBe(priorInstanceCount + 1)
  })

  it('reconnects after WebSocket error', async () => {
    const { mockWS } = await renderConnectedHook()
    vi.useFakeTimers()

    const priorInstanceCount = vi.mocked(globalThis.WebSocket).mock.instances.length

    act(() => {
      mockWS.onerror?.()
    })

    act(() => {
      vi.advanceTimersByTime(2000)
    })

    expect(vi.mocked(globalThis.WebSocket).mock.instances.length).toBe(priorInstanceCount + 1)
  })

  it('a closed or failing socket of an unmounted hook does not reconnect', async () => {
    const { unmount } = renderHook(() => useSimulation())
    await waitFor(() => {
      expect(vi.mocked(globalThis.WebSocket).mock.instances.length).toBeGreaterThan(0)
    })
    const wsInstances = vi.mocked(globalThis.WebSocket).mock.instances
    const oldWS = wsInstances[wsInstances.length - 1] as unknown as MockWebSocket
    unmount()
    vi.useFakeTimers()
    const priorInstanceCount = wsInstances.length

    act(() => {
      oldWS.onclose?.()
      oldWS.onerror?.()
    })
    act(() => {
      vi.advanceTimersByTime(5000)
    })

    expect(vi.mocked(globalThis.WebSocket).mock.instances.length).toBe(priorInstanceCount)
  })

  it('loadInitial still fetches /map, /static, /manifest via one Promise.all', async () => {
    renderHook(() => useSimulation())

    await waitFor(() => {
      expect(mockFetch).toHaveBeenCalledWith('/api/v1/map', { headers: undefined })
      expect(mockFetch).toHaveBeenCalledWith('/api/v1/static', { headers: undefined })
      expect(mockFetch).toHaveBeenCalledWith('/api/v1/manifest', { headers: undefined })
    })
  })
})

// VITE_API_KEY is read once at module-evaluation time (a module-level const, not re-read per
// call), so each case here stubs the env var and re-imports the module fresh via
// vi.resetModules() -- a plain re-render with the already-loaded module would still see the
// first import's captured value. TCK-20260825-LIVE-MAP-DEV-AUTH-AND-WS-PROXY-FIX.
describe('first load of the living bodies (TCK-20261224-THE-LIVE-MAP-SHOWS-EVERY-LIVING-BODY-AND-DROPS-THE-DEAD)', () => {
  beforeEach(() => {
    mockFetch.mockReset()
    mockFetch.mockImplementation(defaultMockFetch)
    vi.mocked(globalThis.WebSocket).mockClear()
    entityList = []
    entityPageSize = 500
    failEntityPageAt = null
  })

  afterEach(() => {
    vi.clearAllTimers()
    vi.useRealTimers()
  })

  // The server's first message after the handshake: sent once it listens for ticks.
  const summary = (ws: MockWebSocket) => act(() => {
    ws.onmessage?.({ data: JSON.stringify({ tick: 0, world_time: 0, entities_count: 0, maturity: 0, seed: 42 }) })
  })
  const slim = (id: number, x = 1) => ({ id, kind: 'Hero', x, y: 1, hp: 10, max_hp: 10, level: 1, faction: 'player', weapon_range: 1 })
  const ids = (r: { current: { entities: { id: number }[] } }) => r.current.entities.map(e => e.id).sort((a, b) => a - b)

  it('holds every living body after connect, before any delta, across pages', async () => {
    entityList = [{ id: 1, alive: true }, { id: 2, alive: true }, { id: 3, alive: true }, { id: 4, alive: true }, { id: 5, alive: true }]
    entityPageSize = 2
    const { result, mockWS } = await renderConnectedHook()
    summary(mockWS)
    await waitFor(() => expect(ids(result)).toEqual([1, 2, 3, 4, 5]))
    expect(result.current.aliveCount).toBe(5)
    const pageCalls = mockFetch.mock.calls.filter(c => String(c[0]).includes('/entities?'))
    expect(pageCalls.length).toBe(3)
  })

  it('does not draw a body that died while no client was connected', async () => {
    entityList = [{ id: 1, alive: true }, { id: 2, alive: false }, { id: 3, alive: true }]
    const { result, mockWS } = await renderConnectedHook()
    summary(mockWS)
    await waitFor(() => expect(ids(result)).toEqual([1, 3]))
  })

  it('drops a body when a delta reports it removed', async () => {
    entityList = [{ id: 1, alive: true }, { id: 2, alive: true }]
    const { result, mockWS } = await renderConnectedHook()
    summary(mockWS)
    await waitFor(() => expect(ids(result)).toEqual([1, 2]))
    act(() => {
      mockWS.onmessage?.({ data: JSON.stringify({ tick: 7, changed: [], removed: [2], events: [] }) })
    })
    await waitFor(() => expect(ids(result)).toEqual([1]))
    expect(result.current.aliveCount).toBe(1)
  })

  it('a delta during the first load neither brings a dead body back nor loses a change', async () => {
    entityList = [{ id: 1, alive: true }, { id: 2, alive: true }]
    let releasePage: () => void = () => {}
    const gate = new Promise<void>(resolve => { releasePage = resolve })
    mockFetch.mockImplementation((input: RequestInfo | URL) => {
      const url = String(input)
      // The load reads the page before the deltas below and returns it only after them.
      if (url.includes('/entities?')) {
        const answer = entityPage(url)
        return gate.then(() => answer)
      }
      return defaultMockFetch(input)
    })
    const { result, mockWS } = await renderConnectedHook()
    act(() => {
      // body 2 dies, body 1 moves, body 9 is born: all while the page is in flight
      mockWS.onmessage?.({ data: JSON.stringify({ tick: 3, changed: [slim(1, 5)], removed: [2], events: [] }) })
      mockWS.onmessage?.({ data: JSON.stringify({ tick: 4, changed: [slim(9)], removed: [], events: [] }) })
    })
    expect(result.current.entities.length).toBe(0)
    await act(async () => { releasePage() })
    await waitFor(() => expect(ids(result)).toEqual([1, 9]))
    expect(result.current.entities.find(e => e.id === 1)?.x).toBe(5)
    expect(result.current.tick).toBe(4)
    expect(result.current.status).toBe('READY')
  })

  it('a reconnect replaces what the map held with a fresh load', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    entityList = [{ id: 1, alive: true }, { id: 2, alive: true }]
    const { result, mockWS } = await renderConnectedHook()
    summary(mockWS)
    await waitFor(() => expect(ids(result)).toEqual([1, 2]))

    // While disconnected, body 2 died and its single removal was missed.
    entityList = [{ id: 1, alive: true }, { id: 2, alive: false }, { id: 3, alive: true }]
    act(() => { mockWS.onclose?.() })
    await act(async () => { vi.advanceTimersByTime(2100) })
    const all = vi.mocked(globalThis.WebSocket).mock.instances
    const second = all[all.length - 1] as unknown as MockWebSocket
    expect(second).not.toBe(mockWS)
    act(() => { second.onopen?.() })
    summary(second)
    await waitFor(() => expect(ids(result)).toEqual([1, 3]))
  })

  it('a page that fails halfway leaves no partial map and loads again on reconnect', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    entityList = [{ id: 1, alive: true }, { id: 2, alive: true }, { id: 3, alive: true }]
    entityPageSize = 2
    failEntityPageAt = 2
    const errSpy = vi.spyOn(console, 'error').mockImplementation(() => {})
    const { result, mockWS } = await renderConnectedHook()
    summary(mockWS)
    await waitFor(() => expect(mockWS.close).toHaveBeenCalled())
    expect(result.current.entities.length).toBe(0)

    failEntityPageAt = null
    await act(async () => { vi.advanceTimersByTime(2100) })
    const all = vi.mocked(globalThis.WebSocket).mock.instances
    const second = all[all.length - 1] as unknown as MockWebSocket
    expect(second).not.toBe(mockWS)
    act(() => { second.onopen?.() })
    summary(second)
    await waitFor(() => expect(ids(result)).toEqual([1, 2, 3]))
    errSpy.mockRestore()
  })

  it('loads on the first message, not on open (the server listens for ticks only after the handshake)', async () => {
    entityList = [{ id: 1, alive: true }]
    const { result, mockWS } = await renderConnectedHook()
    expect(mockFetch.mock.calls.filter(c => String(c[0]).includes('/entities?')).length).toBe(0)
    summary(mockWS)
    await waitFor(() => expect(ids(result)).toEqual([1]))
  })
})

describe('dev-only API key wiring (VITE_API_KEY)', () => {
  beforeEach(() => {
    mockFetch.mockReset()
    mockFetch.mockImplementation(defaultMockFetch)
    vi.mocked(globalThis.WebSocket).mockClear()
  })

  afterEach(() => {
    vi.unstubAllEnvs()
    vi.resetModules()
  })

  it('omits X-API-Key header and ?key= query param when VITE_API_KEY is unset', async () => {
    vi.stubEnv('VITE_API_KEY', '')
    vi.resetModules()
    const { useSimulation: freshUseSimulation } = await import('../hooks/useSimulation')

    renderHook(() => freshUseSimulation())

    await waitFor(() => {
      expect(mockFetch).toHaveBeenCalledWith('/api/v1/map', { headers: undefined })
    })
    await waitFor(() => {
      expect(vi.mocked(globalThis.WebSocket).mock.instances.length).toBeGreaterThan(0)
    })
    const wsInstance = vi.mocked(globalThis.WebSocket).mock.instances[0] as unknown as { url: string }
    expect(wsInstance.url).not.toContain('?key=')
  })

  it('sends X-API-Key header and ?key= query param when VITE_API_KEY is set', async () => {
    vi.stubEnv('VITE_API_KEY', 'test-key-123')
    vi.resetModules()
    const { useSimulation: freshUseSimulation } = await import('../hooks/useSimulation')

    renderHook(() => freshUseSimulation())

    await waitFor(() => {
      expect(mockFetch).toHaveBeenCalledWith('/api/v1/map', { headers: { 'X-API-Key': 'test-key-123' } })
    })
    await waitFor(() => {
      expect(vi.mocked(globalThis.WebSocket).mock.instances.length).toBeGreaterThan(0)
    })
    const wsInstance = vi.mocked(globalThis.WebSocket).mock.instances[0] as unknown as { url: string }
    expect(wsInstance.url).toContain('?key=test-key-123')
  })
})

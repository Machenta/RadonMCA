import { toast } from 'svelte-sonner'
import { CHAINS, defaultPeaks, restorePeaks, type Calibration, type Chain, type Info, type Live, type Peak, type Preset, type Run, type Summary } from './core'

export type Page = 'live' | 'runs' | 'analysis' | 'setup' | 'report'
const pages: Page[] = ['live', 'runs', 'analysis', 'setup', 'report']

export function stored<T>(key: string, valid: (value: any) => value is T, fallback: T): T {
  try {
    const value = JSON.parse(localStorage.getItem(key) ?? '')
    if (valid(value)) return value
  } catch { /* missing, blocked or damaged */ }
  return fallback
}
export function store(key: string, value: unknown) {
  try { localStorage.setItem(key, JSON.stringify(value)) } catch { /* only a convenience */ }
}

async function request(path: string, method = 'GET', body?: unknown): Promise<Response> {
  const response = await fetch('/api' + path, {
    method,
    headers: body ? { 'content-type': 'application/json' } : {},
    body: body ? JSON.stringify(body) : undefined,
  })
  if (!response.ok) throw new Error((await response.text()) || response.statusText)
  return response
}
export const read = async <T>(path: string): Promise<T> => (await request(path)).json()

class App {
  live = $state.raw<Live | null>(null)
  online = $state(false)
  #saved = $state.raw<Summary[]>([])
  info = $state.raw<Info | null>(null)
  peaks = $state<Peak[]>(restorePeaks(stored('regions', (v): v is unknown => true, null)) ?? defaultPeaks.map(p => ({ ...p })))
  /** What the spectrum shows along its axis once a run is calibrated. */
  axis = $state(stored('axis', (v): v is string => v === 'energy' || v === 'channel', 'energy'))
  /** The decay chains marked on calibrated spectra. */
  marks = $state.raw<Chain[]>(stored('marks', (v): v is Chain[] => Array.isArray(v) && v.every(c => CHAINS.includes(c)), ['Radon']))
  /** The run that others are compared with in Analysis, and how the spectrum shows it. */
  reference = $state(stored('reference', (v): v is string => typeof v === 'string', ''))
  comparison = $state(stored('comparison', (v): v is string => v === 'overlay' || v === 'subtract', 'overlay'))
  /** By gain. New runs receive these. */
  calibrations = $state.raw<Record<string, Calibration>>({})
  page = $state<Page>('live')
  /** The run chosen for analysis. Empty means the one on the detector. */
  chosen = $state('')

  current = $derived(this.live?.run ?? null)
  /** Saved runs, newest first. The one on the detector is always up to date. */
  runs = $derived.by((): Summary[] => {
    const run = this.current
    if (!run) return this.#saved
    if (this.#saved.some(r => r.id === run.id)) return this.#saved.map(r => r.id === run.id ? run : r)
    return run.running && run.accepted ? [run, ...this.#saved] : this.#saved
  })
  ready = $derived(this.online && this.live?.link === 'receiving')
  status = $derived.by((): { text: string; tone: 'good' | 'idle' | 'bad' } => {
    if (!this.online) return { text: 'Host offline', tone: 'bad' }
    switch (this.live?.link) {
      case 'receiving': return this.current?.running ? { text: 'Acquiring', tone: 'good' } : { text: 'Stopped', tone: 'idle' }
      case 'waiting': return { text: 'Waiting for data', tone: 'bad' }
      case 'incompatible': return { text: 'Wrong firmware', tone: 'bad' }
      default: return { text: 'No detector', tone: 'bad' }
    }
  })

  route = () => {
    const [page, id = ''] = location.hash.replace(/^#\/?/, '').split('/')
    this.page = pages.find(p => p === page) ?? 'live'
    if (this.page === 'analysis' || this.page === 'report') this.chosen = id
    scrollTo({ top: 0 })
  }

  refresh = async () => {
    try { this.#saved = await read('/runs') } catch { /* shown as offline, and retried on reconnect */ }
  }

  loadCalibrations = async () => {
    try { this.calibrations = await read('/calibrations') } catch { /* next connection */ }
  }

  /** Performs a change and reports failure. Resolves to whether it worked. */
  async change(path: string, method: string, body?: unknown, done?: string): Promise<boolean> {
    try {
      await request(path, method, body)
      if (done) toast.success(done)
      return true
    } catch (e) {
      toast.error(e instanceof Error ? e.message : String(e))
      return false
    }
  }

  start = (body: { name: string; gain: number; preset: Preset; target: number; repeats: number | null }) =>
    this.change('/start', 'POST', body)
  stop = () => this.change('/stop', 'POST')

  /** Keeps the live state flowing, reconnecting after network drops. */
  connect(): () => void {
    let socket: WebSocket
    let retry: ReturnType<typeof setTimeout>
    let closed = false
    const open = () => {
      const scheme = location.protocol === 'https:' ? 'wss' : 'ws'
      socket = new WebSocket(`${scheme}://${location.host}/ws`)
      socket.onmessage = async e => {
        const live: Live = JSON.parse(e.data)
        const stale = !this.online || live.run?.id !== this.current?.id || live.run?.running !== this.current?.running
        const first = !this.online
        this.live = live
        this.online = true
        if (stale) this.refresh()
        if (first) this.loadCalibrations()
        if (first) try { this.info = await read('/info') } catch { /* next connection */ }
      }
      socket.onclose = () => {
        if (closed) return
        this.online = false
        retry = setTimeout(open, 1000)
      }
    }
    open()
    return () => { closed = true; clearTimeout(retry); socket.close() }
  }
}
export const app = new App()
export const runLink = (r: Pick<Run, 'id'>) => `#/analysis/${r.id}`

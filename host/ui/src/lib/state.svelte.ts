import { toast } from 'svelte-sonner'
import { CHAINS, defaultPeaks, restorePeaks, type Calibration, type Chain, type Info, type Live, type Peak, type Preset, type Run, type Summary, validRegion } from './core'

export type Page = 'live' | 'runs' | 'analysis' | 'setup' | 'report' | 'bench'
const pages: Page[] = ['live', 'runs', 'analysis', 'setup', 'report', 'bench']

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

const SILENCE = 12_000

/** The host answered, but refused. */
export class Failure extends Error {
  constructor(readonly status: number, message: string) { super(message) }
}
export async function request(path: string, method = 'GET', body?: unknown): Promise<Response> {
  const response = await fetch('/api' + path, {
    method,
    headers: body !== undefined ? { 'content-type': 'application/json' } : {},
    body: body === undefined ? undefined : JSON.stringify(body),
    keepalive: path === '/peaks', // arrives even if the page closes, but limited to 64 KB
  })
  if (!response.ok) throw new Failure(response.status, (await response.text()) || response.statusText)
  return response
}
export const read = async <T>(path: string): Promise<T> => (await request(path)).json()

/** For comparing sets of peaks. */
const fingerprint = (peaks: Peak[]) => peaks.map(p => `${p.number}:${p.first}-${p.last}`).join()

class App {
  live = $state.raw<Live | null>(null)
  online = $state(false)
  #saved = $state.raw<Summary[]>([])
  info = $state.raw<Info | null>(null)
  peaks = $state<Peak[]>(restorePeaks(stored('regions', (v): v is unknown => true, null)) ?? defaultPeaks.map(p => ({ ...p })))
  /** The peaks as this browser last sent or received them, and which change on the host that was. */
  #synced: string | null = fingerprint(this.peaks)
  #revision = -1
  #sending = false
  #timer: ReturnType<typeof setTimeout> | undefined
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

  /** Remembers the peaks and shares them, once they have settled and unless a number is half typed. */
  keepPeaks = () => {
    const text = fingerprint(this.peaks)
    clearTimeout(this.#timer)
    if (!this.peaks.every(validRegion)) return
    store('regions', this.peaks)
    if (text !== this.#synced) this.#timer = setTimeout(this.#sendPeaks, 300)
  }

  #sendPeaks = async () => {
    const text = fingerprint(this.peaks)
    if (!this.online || text === this.#synced || !this.peaks.every(validRegion)) return
    if (this.#sending) { this.#timer = setTimeout(this.#sendPeaks, 300); return }
    this.#sending = true
    this.#synced = text
    try { await request('/peaks', 'PUT', this.peaks) } catch (e) {
      this.#synced = null // sent again after the next change or connection
      if (this.online) toast.error(`Peaks not shared: ${e instanceof Error ? e.message : e}`)
    } finally { this.#sending = false }
  }

  /** For a page that is closing, which cannot wait. */
  flushPeaks = () => {
    clearTimeout(this.#timer)
    this.#sending = false
    this.#sendPeaks()
  }

  /** Follows changes made in other browsers, unless there is a newer one here. */
  #receivePeaks(shared: Live['peaks'], first: boolean) {
    if (first) this.#revision = -1 // another host may count differently
    if (!shared) {
      // The first browser with peaks of its own provides them.
      if (!first || fingerprint(this.peaks) === fingerprint(defaultPeaks)) return
      this.#synced = null
    } else if (shared.revision > this.#revision) {
      const unsent = fingerprint(this.peaks) !== this.#synced && this.peaks.every(validRegion)
      this.#revision = shared.revision
      this.#synced = fingerprint(shared.list)
      if (!unsent) this.peaks = shared.list
    } else return
    this.keepPeaks()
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
    let silence: ReturnType<typeof setTimeout>
    const drop = () => {
      // A dead connection can take minutes to report that it closed, so do not wait for it.
      socket.onmessage = socket.onclose = null
      socket.close()
      clearTimeout(silence)
      this.online = false
      retry = setTimeout(open, 1000)
    }
    // The host sends something at least every five seconds. A phone that slept can
    // come back with a connection that looks open but is not.
    const listen = () => { clearTimeout(silence); silence = setTimeout(drop, SILENCE) }
    const open = () => {
      const scheme = location.protocol === 'https:' ? 'wss' : 'ws'
      socket = new WebSocket(`${scheme}://${location.host}/ws`)
      listen()
      socket.onmessage = async e => {
        listen()
        const live: Live = JSON.parse(e.data)
        const stale = !this.online || live.run?.id !== this.current?.id || live.run?.running !== this.current?.running
        const first = !this.online
        this.live = live
        this.online = true
        this.#receivePeaks(live.peaks, first)
        if (stale) this.refresh()
        if (first) this.loadCalibrations()
        if (first) try { this.info = await read('/info') } catch { /* next connection */ }
      }
      socket.onclose = drop
    }
    open()
    return () => { drop(); clearTimeout(retry) }
  }
}
export const app = new App()
export const runLink = (r: Pick<Run, 'id'>) => `#/analysis/${r.id}`

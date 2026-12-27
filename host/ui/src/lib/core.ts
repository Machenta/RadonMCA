export type Preset = 'none' | 'live' | 'real' | 'counts'
export interface Part { id: string; index: number; total: number | null }
export interface Summary {
  id: string
  name: string
  notes: string
  tags: string[]
  series: Part | null
  source: string
  started_ms: number
  gain: number
  elapsed_us: number
  live_us: number
  accepted: number
}
export interface Run extends Summary {
  running: boolean
  complete: boolean
  preset: Preset
  target: number
  rejected: number
  restarts: number
  bins: number[]
}
export interface Series extends Part { name: string; run: string | null }
export interface Live {
  link: 'disconnected' | 'waiting' | 'incompatible' | 'receiving'
  storage_error: string | null
  run: Run | null
  series: Series | null
}
export interface Info { version: string; data: string; network: string | null }
export interface Region { first: number; last: number }
export interface Point { start_us: number; end_us: number; live_us: number; total: number; ranges: number[] }

export const CHANNELS = 1024
export const GAINS = [1, 2, 4, 8, 16, 32, 64, 128]
const SIDEBAND = 16
export const defaultRegions: Region[] = [{ first: 451, last: 529 }, { first: 586, last: 676 }]

export function validRegion({ first, last }: Region): boolean {
  return Number.isInteger(first) && Number.isInteger(last) &&
    first >= SIDEBAND && first <= last && last < CHANNELS - SIDEBAND
}

/** Gross counts minus a linear baseline estimated from the counts on both sides. */
function subtract(gross: number, sides: number, { first, last }: Region) {
  const scale = (last - first + 1) / (2 * SIDEBAND)
  const background = sides * scale
  // One standard deviation, from counting statistics only.
  return { gross, background, net: gross - background, error: Math.sqrt(gross + background * scale) }
}

export function analyze(bins: number[], region: Region) {
  const { first, last } = region
  const sum = (from: number, to: number) => bins.slice(from, to + 1).reduce((a, b) => a + b, 0)
  return subtract(sum(first, last), sum(first - SIDEBAND, first - 1) + sum(last + 1, last + SIDEBAND), region)
}

/** The channel ranges a history needs so that `peakRates` can subtract the background. */
export const historyRanges = (regions: Region[]) => regions.flatMap(({ first, last }) => [
  `${first}-${last}`, `${first - SIDEBAND}-${first - 1}`, `${last + 1}-${last + SIDEBAND}`,
]).join(',')

/** Net counts per second of live time in one region, for each point. */
export const peakRates = (points: Point[], regions: Region[], i: number) => points.map(p => {
  const [gross = 0, left = 0, right = 0] = p.ranges.slice(3 * i)
  return p.live_us ? subtract(gross, left + right, regions[i]!).net / p.live_us * 1e6 : null
})

export function clock(us: number): string {
  const s = Math.floor(us / 1e6)
  return [Math.floor(s / 3600), Math.floor(s / 60) % 60, s % 60]
    .map(n => String(n).padStart(2, '0')).join(':')
}

/** Two units at most, such as "2 h 5 min". */
export function span(seconds: number): string {
  const s = Math.round(seconds)
  const units: [number, string][] = [[86400, 'd'], [3600, 'h'], [60, 'min'], [1, 's']]
  const i = units.findIndex(([size]) => s >= size)
  if (i < 0) return '0 s'
  const [size, unit] = units[i]!
  const next = units[i + 1]
  const rest = next ? Math.floor(s % size / next[0]) : 0
  return `${Math.floor(s / size)} ${unit}` + (rest ? ` ${rest} ${next![1]}` : '')
}

/** How far a run is towards its preset, with an estimate of what remains. */
export function progress(run: Run): { fraction: number; text: string } | null {
  if (run.preset === 'none' || !run.target) return null
  const done = run.preset === 'counts' ? run.accepted : (run.preset === 'live' ? run.live_us : run.elapsed_us) / 1e6
  const fraction = Math.min(1, done / run.target)
  const goal = run.preset === 'counts' ? `${count(run.target)} counts` : `${span(run.target)} of ${run.preset} time`
  const left = done > 0 ? run.elapsed_us / 1e6 * (run.target - done) / done : 0
  if (run.complete) return { fraction: 1, text: `Finished after ${goal}` }
  if (!run.running) return { fraction, text: `Stopped before ${goal}` }
  return { fraction, text: `${Math.floor(fraction * 100)}% of ${goal}` + (done > 0 ? `, about ${span(left)} left` : '') }
}

export const count = (n: number) => Math.round(n).toLocaleString('en-US')
export const rate = (r: Summary) => (r.live_us ? r.accepted / r.live_us * 1e6 : 0).toFixed(2)
export const when = (ms: number) =>
  new Date(ms).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })
export const part = (s: Part) => s.total ? `${s.index} of ${s.total}` : `${s.index}`
export const title = (r: Summary) =>
  (r.name || when(r.started_ms)) + (r.series ? `, run ${part(r.series)}` : '')

export function search(runs: Summary[], text: string, tag: string): Summary[] {
  const words = text.toLowerCase().split(/\s+/).filter(Boolean)
  return runs.filter(r => {
    if (tag && !r.tags.includes(tag)) return false
    const haystack = [title(r), when(r.started_ms), r.notes, r.source, ...r.tags].join('\n').toLowerCase()
    return words.every(w => haystack.includes(w))
  })
}

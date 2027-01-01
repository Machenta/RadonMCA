export type Preset = 'none' | 'live' | 'real' | 'counts'
export interface Part { id: string; index: number; total: number | null }
export interface Reference { channel: number; energy_kev: number }
export interface Line { offset_kev: number; kev_per_channel: number }
export interface Calibration extends Line { points: Reference[]; created_ms: number }
export interface Summary {
  id: string
  name: string
  notes: string
  tags: string[]
  location: string
  sample: string
  setup: string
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
  calibration: Calibration | null
}
export interface Series extends Part { name: string; run: string | null }
export interface Live {
  link: 'disconnected' | 'waiting' | 'incompatible' | 'receiving'
  storage_error: string | null
  run: Run | null
  series: Series | null
  /** Shared by every browser. Null until someone changes them for the first time. */
  peaks: { revision: number; list: Peak[] } | null
  /** Changes whenever the bench journal does. */
  bench: number
  /** Changes whenever files are attached to a run or removed. */
  files: number
}
export interface Attached { id: string; name: string; size: number }
export interface Info { version: string; data: string; network: string | null }
export interface Region { first: number; last: number }
/** The number stays with a peak for life, and also selects its color. */
export interface Peak extends Region { number: number }
export interface Point { start_us: number; end_us: number; live_us: number; total: number; ranges: number[] }

export const CHANNELS = 1024
export const GAINS = [1, 2, 4, 8, 16, 32, 64, 128]
export const MAX_PEAKS = 6
const SIDEBAND = 16
/** Regions need room for the background on both sides. */
export const LOWEST = SIDEBAND, HIGHEST = CHANNELS - SIDEBAND - 1
export const defaultPeaks: Peak[] = [{ number: 1, first: 451, last: 529 }, { number: 2, first: 586, last: 676 }]

export function validRegion({ first, last }: Region): boolean {
  return Number.isInteger(first) && Number.isInteger(last) &&
    first >= LOWEST && first <= last && last <= HIGHEST
}

/** Moves one edge, or the whole region, by as much as there is room for. */
export function moveRegion({ first, last }: Region, part: 'first' | 'last' | 'both', by: number): Region {
  const limit = (n: number, low: number, high: number) => Math.max(low, Math.min(high, Math.round(n)))
  if (part === 'first') return { first: limit(first + by, LOWEST, last), last }
  if (part === 'last') return { first, last: limit(last + by, first, HIGHEST) }
  const shift = limit(by, LOWEST - first, HIGHEST - last)
  return { first: first + shift, last: last + shift }
}

/** Adds a peak under the lowest free number. A click instead of a drag gets a usual width. */
export function addPeak(peaks: Peak[], from: number, to: number): Peak[] {
  const number = Array.from({ length: MAX_PEAKS }, (_, i) => i + 1).find(n => !peaks.some(p => p.number === n))
  if (!number) return peaks
  const limit = (n: number) => Math.max(LOWEST, Math.min(HIGHEST, Math.floor(n)))
  const [a, b] = from < to ? [from, to] : [to, from]
  const region = b - a < 4 ? { first: limit(a - 40), last: limit(b + 40) } : { first: limit(a), last: limit(b) }
  return [...peaks, { number, ...region }].sort((p, q) => p.number - q.number)
}

/** Accepts what older versions stored, which had no numbers. */
export function restorePeaks(value: unknown): Peak[] | null {
  if (!Array.isArray(value) || value.length > MAX_PEAKS) return null
  const peaks = value.map((p, i) => ({ number: p?.number ?? i + 1, first: p?.first, last: p?.last }) as Peak)
  const numbers = new Set(peaks.map(p => p.number))
  const valid = peaks.every(p => validRegion(p) && Number.isInteger(p.number) && p.number >= 1 && p.number <= MAX_PEAKS)
  return valid && numbers.size === peaks.length ? peaks : null
}

/**
 * The clear channels that give a peak its background. Peaks closer together than a
 * sideband share the ones outside the whole group, because a sideband that falls on
 * a neighboring peak would take its counts for background.
 */
function sidebands(region: Region, peaks: Region[]): { left: Region; right: Region } {
  let { first, last } = region
  for (let grown = true; grown;) {
    grown = false
    for (const p of peaks) if (p.first <= last + SIDEBAND && p.last >= first - SIDEBAND && (p.first < first || p.last > last)) {
      first = Math.min(first, p.first)
      last = Math.max(last, p.last)
      grown = true
    }
  }
  return { left: { first: first - SIDEBAND, last: first - 1 }, right: { first: last + 1, last: last + SIDEBAND } }
}

/** Gross counts minus a straight baseline through the middle of both sidebands. */
function subtract([gross = 0, left = 0, right = 0]: number[], region: Region, peaks: Region[]) {
  const sides = sidebands(region, peaks)
  // How far the middle of the peak is from the left sideband towards the right one.
  const across = ((region.first + region.last) / 2 - (sides.left.first + sides.left.last) / 2) / (sides.right.first - sides.left.first)
  const scale = (region.last - region.first + 1) / SIDEBAND
  const a = scale * (1 - across), b = scale * across
  const background = a * left + b * right
  // One standard deviation, from counting statistics only.
  return { gross, background, net: gross - background, error: Math.sqrt(gross + a * a * left + b * b * right) }
}

const total = (bins: number[], { first, last }: Region) => bins.slice(first, last + 1).reduce((a, b) => a + b, 0)
const parts = (region: Region, peaks: Region[]) => {
  const { left, right } = sidebands(region, peaks)
  return [region, left, right]
}

/** `peaks` are all the marked peaks, which decide where the background is taken. */
export const analyze = (bins: number[], region: Region, peaks: Region[]) =>
  subtract(parts(region, peaks).map(r => total(bins, r)), region, peaks)

/** Net counts of two runs in one region, with the other run scaled by `factor` to the same live time. */
export function compare(bins: number[], other: number[], factor: number, region: Region, peaks: Region[]) {
  const a = analyze(bins, region, peaks), b = analyze(other, region, peaks)
  return {
    own: { net: a.net, error: a.error },
    other: { net: factor * b.net, error: factor * b.error },
    difference: { net: a.net - factor * b.net, error: Math.hypot(a.error, factor * b.error) },
  }
}

/**
 * Mean position of the net counts in the upper half of the peak, on an axis where
 * channel n covers n to n + 1. Leaving out the lower half keeps the long tail that
 * alphas have towards low energies from pulling the position down.
 * Null when the peak does not stand out clearly from its background.
 */
export function centre(bins: number[], region: Region, peaks: Region[]): number | null {
  const { net, error } = analyze(bins, region, peaks)
  if (net <= 3 * error) return null
  const { left, right } = sidebands(region, peaks)
  const mean = (from: number, to: number) => total(bins, { first: from, last: to }) / (to - from + 1)
  const base = mean(left.first, left.last)
  const slope = (mean(right.first, right.last) - base) / (right.first - left.first)
  const background = (i: number) => base + slope * (i - (left.first + left.last) / 2)
  // Smoothed, so that single noisy channels decide neither the top nor the width.
  const height = (i: number) => mean(i - 4, i + 4) - background(i)
  // Where a neighboring peak slopes down into this one, start at the foot of that slope.
  let { first, last } = region
  if (left.last + 1 < region.first) while (first < last && height(first + 4) < height(first)) first++
  if (right.first - 1 > region.last) while (last > first && height(last - 4) < height(last)) last--
  let top = first
  for (let i = first; i <= last; i++) if (height(i) > height(top)) top = i
  const half = height(top) / 2
  let from = top, to = top
  while (from > first && height(from - 1) > half) from--
  while (to < last && height(to + 1) > half) to++
  let weight = 0, moment = 0
  for (let i = from; i <= to; i++) {
    const n = bins[i]! - background(i)
    weight += n
    moment += n * (i + .5)
  }
  const position = moment / weight
  return position >= from && position <= to + 1 ? position : null
}

export const CHAINS = ['Radon', 'Thoron', 'Am-241'] as const
export type Chain = typeof CHAINS[number]
/** Main alpha energies in keV, as emitted by the source. From the IAEA LiveChart of Nuclides. */
export const ISOTOPES: { name: string; kev: number; chain: Chain }[] = [
  { name: 'Po-210', kev: 5304, chain: 'Radon' }, { name: 'Am-241', kev: 5486, chain: 'Am-241' },
  { name: 'Rn-222', kev: 5489, chain: 'Radon' }, { name: 'Po-218', kev: 6002, chain: 'Radon' },
  { name: 'Bi-212', kev: 6051, chain: 'Thoron' }, { name: 'Rn-220', kev: 6288, chain: 'Thoron' },
  { name: 'Po-216', kev: 6778, chain: 'Thoron' }, { name: 'Po-214', kev: 7687, chain: 'Radon' },
  { name: 'Po-212', kev: 8785, chain: 'Thoron' },
]

/** Isotopes of the given chains too close to an energy to tell apart, nearest first. */
export const near = (kev: number, chains: Chain[]) => ISOTOPES
  .filter(i => chains.includes(i.chain) && Math.abs(i.kev - kev) <= 100)
  .sort((a, b) => Math.abs(a.kev - kev) - Math.abs(b.kev - kev))
  .map(i => i.name)

/** The first row where each label fits beside the earlier ones, or null when all `limit` rows are taken. */
export function stack(labels: { at: number; width: number }[], gap: number, limit: number): (number | null)[] {
  const rows: { at: number; width: number }[][] = Array.from({ length: limit }, () => [])
  return labels.map(label => {
    const row = rows.findIndex(r => r.every(l => Math.abs(l.at - label.at) >= (l.width + label.width) / 2 + gap))
    rows[row]?.push(label)
    return row < 0 ? null : row
  })
}

/** Preview of the fit that the host makes and stores. Returns a problem as text. */
export function fit(points: Reference[]): Line | string {
  if (!points.length) return 'Add at least one point'
  if (points.some(p => !(p.channel > 0 && p.channel < CHANNELS))) return 'Channels must be between 0 and 1024'
  if (points.some(p => !(p.energy_kev > 0 && p.energy_kev <= 20000))) return 'Choose an isotope or enter an energy for each point'
  if (points.some((p, i) => points.slice(0, i).some(q => Math.abs(p.channel - q.channel) < 1))) return 'Each point needs its own channel'
  const n = points.length
  if (n === 1) return { offset_kev: 0, kev_per_channel: points[0]!.energy_kev / points[0]!.channel }
  const x = points.reduce((a, p) => a + p.channel, 0) / n
  const y = points.reduce((a, p) => a + p.energy_kev, 0) / n
  const slope = points.reduce((a, p) => a + (p.channel - x) * (p.energy_kev - y), 0) /
    points.reduce((a, p) => a + (p.channel - x) ** 2, 0)
  return slope > 0 ? { offset_kev: y - slope * x, kev_per_channel: slope } : 'Energy must increase with channel'
}
export const energy = (line: Line, position: number) => line.offset_kev + line.kev_per_channel * position
export const mev = (kev: number, digits = 2) => (kev / 1000).toFixed(digits)

/** Round energies in keV that fall between two positions, at most `limit` of them. */
export function energyTicks(line: Line, from: number, to: number, limit: number) {
  const a = energy(line, from), b = energy(line, to)
  const rough = (b - a) / Math.max(1, limit)
  const unit = 10 ** Math.floor(Math.log10(rough))
  const step = [1, 2, 5, 10].map(m => m * unit).find(s => s >= rough * .999)!
  const ticks: number[] = []
  for (let i = Math.ceil(a / step); i * step <= b; i++) ticks.push(i * step)
  return { ticks, digits: Math.max(0, 3 - Math.floor(Math.log10(step) + 1e-9)) }
}

/** The channel ranges a history needs so that `peakRates` can subtract the background. */
export const historyRanges = (regions: Region[]) => regions
  .flatMap(r => parts(r, regions)).map(({ first, last }) => `${first}-${last}`).join(',')

/** What the host returns for `historyRanges`, from a complete spectrum. */
export const rangeSums = (bins: number[], regions: Region[]) => regions.flatMap(r => parts(r, regions)).map(r => total(bins, r))

export interface Measured { value: number; error: number }
/** Net counts per second of live time in each region of a whole run. */
export const runRates = (sums: number[], live_us: number, regions: Region[]): (Measured | null)[] => regions.map((r, i) => {
  const { net, error } = subtract(sums.slice(3 * i), r, regions)
  const seconds = live_us / 1e6
  return seconds ? { value: net / seconds, error: error / seconds } : null
})

/** Shows the error with two significant digits, and the value to match. */
export function measured({ value, error }: Measured): string {
  const digits = error > 0 ? Math.max(0, Math.min(6, 1 - Math.floor(Math.log10(error)))) : 2
  return `${value.toFixed(digits)} ± ${error.toFixed(digits)}`
}

/** Net counts per second of live time in one region, for each point. */
export const peakRates = (points: Point[], regions: Region[], i: number) => points.map(p =>
  p.live_us ? subtract(p.ranges.slice(3 * i), regions[i]!, regions).net / p.live_us * 1e6 : null)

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

// Adding 0 turns a rounded -0 into 0.
// Formatters are shared, because making one for each number or date is slow in long lists.
const whole = new Intl.NumberFormat('en-US')
export const count = (n: number) => whole.format(Math.round(n) + 0)
export const rate = (r: Summary) => (r.live_us ? r.accepted / r.live_us * 1e6 : 0).toFixed(2)
const moment = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' })
export const when = (ms: number) => moment.format(ms)
export const part = (s: Part) => s.total ? `${s.index} of ${s.total}` : `${s.index}`
export const title = (r: Summary) =>
  (r.name || when(r.started_ms)) + (r.series ? `, run ${part(r.series)}` : '')

/** What was filled in about where and how a run was measured, with a name for each. */
export const described = (r: Summary): [string, string][] =>
  ([['Location', r.location], ['Sample', r.sample], ['Detector setup', r.setup]] as [string, string][]).filter(([, text]) => text)

/** Values used before in a field, the latest first, so that spellings stay the same. */
export const used = (runs: Summary[], field: 'location' | 'sample' | 'setup') =>
  [...new Set(runs.map(r => r[field]).filter(Boolean))].slice(0, 50)

export function search(runs: Summary[], text: string, tag: string): Summary[] {
  const words = text.toLowerCase().split(/\s+/).filter(Boolean)
  if (!words.length) return tag ? runs.filter(r => r.tags.includes(tag)) : runs
  return runs.filter(r => {
    if (tag && !r.tags.includes(tag)) return false
    const haystack = [title(r), when(r.started_ms), r.location, r.sample, r.setup, r.notes, r.source, ...r.tags].join('\n').toLowerCase()
    return words.every(w => haystack.includes(w))
  })
}

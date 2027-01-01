import { CHANNELS, type Run } from './core'

export const paths = ['Pico direct', 'F6.10 input', 'A19.4 injection'] as const
export interface Settings {
  seconds?: number
  path: typeof paths[number]
  rig: string
  mv: number
  expected: number
  tolerance: number
  target: number
  percent: number
}
export type Capture = Pick<Run, 'id'|'name'|'started_ms'|'source'|'gain'|'running'|'preset'|'complete'|'accepted'|'rejected'|'restarts'|'elapsed_us'|'bins'>
export function inspect(run: Capture, s: Settings) {
  const { bins, accepted } = run
  const mode = bins.reduce((m, n, i) => n > bins[m]! ? i : m, 0)
  let area = 0, sum = 0, squares = 0
  bins.forEach((n, i) => {
    if (Math.abs(i - mode) > 8) return
    area += n
    sum += n * i
    squares += n * i * i
  })
  const channel = area ? sum / area : 0
  const sigma = area ? Math.sqrt(Math.max(0, squares / area - channel ** 2)) : 0
  const fraction = accepted ? area / accepted : 0
  const nominal = s.path === paths[2] ? s.target : s.mv * 2048 / 3300 * (s.path === paths[1] ? run.gain : 1)
  const valid = !!s.rig.trim() && Number.isFinite(s.mv) && s.mv > 0 &&
    Number.isSafeInteger(s.expected) && s.expected > 0 && Number.isSafeInteger(s.tolerance) &&
    s.tolerance >= 0 && s.tolerance < s.expected && nominal > 0 && nominal < CHANNELS - 1 &&
    s.percent > 0 && s.percent < 100
  const issues: string[] = []
  if (!valid) issues.push('Check the rig, stimulus, limits and predicted channel.')
  if (s.seconds && (run.preset !== 'real' || !run.complete || Math.abs(run.elapsed_us/1e6-s.seconds) > .1))
    issues.push('Requires a completed '+s.seconds+' s real-time run.')
  if (run.preset === 'counts') issues.push('A count preset forces the result. Repeat with manual stop or real time.')
  if (run.preset !== 'none' && !run.complete && !run.running) issues.push('Preset interrupted.')
  if (run.restarts || run.rejected) issues.push('Rejected pulses or sampling interruptions.')
  if (!accepted || bins.length !== CHANNELS || bins.reduce((a,b) => a+b, 0) !== accepted) issues.push('Empty or inconsistent spectrum.')
  if (bins[0] || bins[CHANNELS - 1]) issues.push('Events at the ADC channel limits.')
  if (Math.abs(accepted - s.expected) > s.tolerance) issues.push('Count outside tolerance.')
  if (fraction < .95) issues.push('Under 95% of events within ±8 channels of the mode.')
  if (Math.abs(channel - nominal) > nominal * s.percent / 100) issues.push('Peak outside tolerance.')
  return { valid, channel, sigma, fraction, nominal, issues, pass: !run.running && valid && !issues.length }
}
export type Entry = { run: Capture; settings: Settings; result: ReturnType<typeof inspect>; note: string; date: string }
export function fit(entries: Entry[], source: string, gain: number, s: Settings) {
  const points = entries.filter(e => e.result.pass && e.run.source === source && e.run.gain === gain &&
    e.settings.path === s.path && e.settings.rig === s.rig)
    .map(e => ({ x: e.result.channel, y: e.settings.mv, id: e.run.id })).sort((a,b) => a.x-b.x)
  const n = points.length
  if (new Set(points.map(p => p.y)).size < 3 || new Set(points.map(p => p.x)).size < 3) return null
  const x = points.reduce((a,p) => a+p.x, 0)/n
  const y = points.reduce((a,p) => a+p.y, 0)/n
  const slope = points.reduce((a,p) => a+(p.x-x)*(p.y-y), 0)/points.reduce((a,p) => a+(p.x-x)**2, 0)
  if (!(slope > 0)) return null
  const offset = y - slope*x
  const residuals = points.map(p => ({ ...p, error: p.y - (offset+slope*p.x) }))
  return { slope, offset, residuals, worst: Math.max(...residuals.map(p => Math.abs(p.error))) }
}

export const checks = [
  ['F6.10 · TP11 PROT', 'V', '> 4.55 to 5.10', (v:number) => v > 4.55 && v <= 5.1],
  ['F6.10 · TP2 VDD', 'V', '3.30 ± 5%', (v:number) => Math.abs(v-3.3) <= .165],
  ['F6.10 · TP4 MID', 'V', '1.65 ± 5%', (v:number) => Math.abs(v-1.65) <= .0825],
  ['F6.10 · C19.1 MID2', 'V', '1.65 ± 5%', (v:number) => Math.abs(v-1.65) <= .0825],
  ['F6.10 · VDD regulated after READY falls', 'ms', '≥ 150', (v:number) => v >= 150],
  ['F6.10 · MID at 150 ms', 'mV', '0 to <150', (v:number) => v >= 0 && v < 150],
  ['F6.10 · MID2 at 150 ms', 'mV', '0 to <150', (v:number) => v >= 0 && v < 150],
  ['A19.4 · TP2 VDD', 'V', '5.00 ± 5%', (v:number) => Math.abs(v-5) <= .25],
  ['A19.4 · TP8 baseline', 'V', '2.50 ± 5%', (v:number) => Math.abs(v-2.5) <= .125],
  ['A19.4 · TP8 pulse, 470 pF dummy, 534 mV step', 'mV', '219 ± 15%', (v:number) => Math.abs(v-219) <= 32.85],
] as const

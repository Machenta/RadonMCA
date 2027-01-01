import { expect, test } from 'vitest'
import {
  measured, rangeSums, runRates, analyze, centre, clock, compare, count, near, stack, energyTicks, fit, addPeak, defaultPeaks, historyRanges, moveRegion, restorePeaks, peakRates, progress, search, span, validRegion,
  type Point, type Run, type Summary, described, used } from './core'

const run = (r: Partial<Run>): Run => ({
  id: 'a-1', name: '', notes: '', tags: [], location: '', sample: '', setup: '', series: null, source: 'Pico', started_ms: 0, gain: 1,
  elapsed_us: 0, live_us: 0, accepted: 0, running: true, complete: false, preset: 'none', target: 0,
  rejected: 0, restarts: 0, bins: [], calibration: null, ...r,
})

test('linear background is removed from each peak', () => {
  const bins = Array.from({ length: 1024 }, (_, i) => 3 * i + 2)
  bins[490]! += 350
  bins[631]! += 510
  expect(defaultPeaks.map(r => Math.round(analyze(bins, r, defaultPeaks).net))).toEqual([350, 510])
})

test('uncertainty includes the background estimate', () => {
  const bins = Array.from({ length: 1024 }, () => 4)
  // 32 channels and 32 sideband channels: 128 gross, 128 background.
  const { net, error } = analyze(bins, { first: 100, last: 131 }, [])
  expect([net, error]).toEqual([0, 16])
})

test('close peaks share a baseline from outside the group', () => {
  const peaks = [{ first: 454, last: 543 }, { first: 395, last: 453 }, { first: 559, last: 600 }, { first: 640, last: 700 }]
  const bins = Array.from({ length: 1024 }, (_, i) => 3000 - 2 * i)
  const add = (at: number, height: number) => { for (let i = -20; i <= 20; i++) bins[at + i]! += height * (21 - Math.abs(i)) }
  add(500, 1000); add(425, 50); add(580, 200); add(670, 300)
  const nets = [441000, 22050, 88200, 132300]
  peaks.forEach((p, i) => expect(analyze(bins, p, peaks).net).toBeCloseTo(nets[i]!, 6))
  // The gap of 15 channels joins the first three. The fourth is 39 away and stands alone.
  expect(historyRanges(peaks)).toBe('454-543,379-394,601-616,395-453,379-394,601-616,559-600,379-394,601-616,640-700,624-639,701-716')
  runRates(rangeSums(bins, peaks), 1e6, peaks).forEach((r, i) => expect(r!.value).toBeCloseTo(nets[i]!, 6))
  // Exactly one sideband of room is enough for each to stand alone.
  expect(historyRanges([{ first: 100, last: 131 }, { first: 148, last: 180 }])).toBe('100-131,84-99,132-147,148-180,132-147,181-196')
})

test('the shared baseline has its own uncertainty', () => {
  const bins = Array.from({ length: 1024 }, () => 4)
  // The middle of the first region is a quarter of the way between the sidebands.
  const peaks = [{ first: 100, last: 115 }, { first: 116, last: 147 }]
  const { background, net, error } = analyze(bins, peaks[0]!, peaks)
  expect([background, net]).toEqual([64, 0])
  expect(error).toBeCloseTo(Math.sqrt(64 + 64 * .75 ** 2 + 64 * .25 ** 2), 9)
})

test('centre of a small peak on the slope of a large one', () => {
  const bins = Array.from({ length: 1024 }, (_, i) =>
    5 + 10000 * Math.exp(-(((i - 490) / 10) ** 2) / 2) + 300 * Math.exp(-(((i - 425) / 8) ** 2) / 2))
  const peaks = [{ first: 395, last: 460 }, { first: 461, last: 530 }]
  expect(centre(bins, peaks[0]!, peaks)).toBeCloseTo(425.5, 1)
  expect(centre(bins, peaks[1]!, peaks)).toBeCloseTo(490.5, 1)
})

test('centre ignores a sloping background', () => {
  const bins = Array.from({ length: 1024 }, (_, i) => 1024 - i)
  const region = { first: 451, last: 529 }
  expect(centre(bins, region, [])).toBeNull()
  for (let i = -20; i <= 20; i++) bins[500 + i]! += 100 * (21 - Math.abs(i))
  expect(centre(bins, region, [])).toBeCloseTo(500.5, 6)
})

test('centre ignores a tail towards low energies', () => {
  const peak = (tail: number) => Array.from({ length: 1024 }, (_, i) =>
    1000 * Math.exp(-(((i - 500) / 8) ** 2) / 2) + (i < 500 ? tail * Math.exp((i - 500) / 45) : 0))
  const region = { first: 420, last: 530 }
  expect(centre(peak(0), region, [])).toBeCloseTo(500.5, 3)
  expect(Math.abs(centre(peak(80), region, [])! - 500.5)).toBeLessThan(1)
})

test('isotopes near an energy', () => {
  expect(near(6010, ['Radon'])).toEqual(['Po-218'])
  expect(near(6040, ['Radon', 'Thoron'])).toEqual(['Bi-212', 'Po-218'])
  expect(near(6010, ['Am-241'])).toEqual([])
  expect(near(7000, ['Radon', 'Thoron', 'Am-241'])).toEqual([])
})

test('labels that would overlap move to another row', () => {
  const at = (...xs: number[]) => xs.map(at => ({ at, width: 40 }))
  expect(stack(at(200, 100, 144), 4, 3)).toEqual([0, 0, 0])
  expect(stack(at(100, 110, 120, 130, 150, 300), 4, 3)).toEqual([0, 1, 2, null, 0, 0])
})

test('another run is scaled before it is compared', () => {
  const flat = (level: number, net: number) => Array.from({ length: 1024 }, (_, i) => level + (i === 110 ? net : 0))
  // 32 channels and 32 sideband channels, so the errors are sqrt(gross + background).
  const r = compare(flat(4, 144), flat(8, 64), .5, { first: 100, last: 131 }, [])
  expect(r.own).toEqual({ net: 144, error: 20 })
  expect(r.other.net).toBe(32)
  expect(r.other.error).toBeCloseTo(.5 * Math.sqrt(576), 9)
  expect(r.difference.net).toBe(112)
  expect(r.difference.error).toBeCloseTo(Math.hypot(20, 12), 9)
  expect(count(-.3)).toBe('0')
})

test('rates of whole runs', () => {
  const bins = Array.from({ length: 1024 }, (_, i) => 4 + (i === 110 ? 144 : 0))
  const regions = [{ first: 200, last: 231 }, { first: 100, last: 131 }]
  const sums = rangeSums(bins, regions)
  expect(sums).toEqual([128, 64, 64, 272, 64, 64])
  expect(runRates(sums, 10e6, regions)).toEqual([{ value: 0, error: 1.6 }, { value: 14.4, error: 2 }])
  expect(runRates(sums, 0, regions)).toEqual([null, null])
  expect(measured({ value: 14.4, error: 2 })).toBe('14.4 ± 2.0')
  expect(measured({ value: .003123, error: .00042 })).toBe('0.00312 ± 0.00042')
  expect(measured({ value: 1234.5, error: 35 })).toBe('1235 ± 35')
})

// The same numbers are used in src/calibration.rs.
test('energy fit', () => {
  const line = (...points: [number, number][]) => fit(points.map(([channel, energy_kev]) => ({ channel, energy_kev })))
  const check = (result: ReturnType<typeof fit>, offset: number, slope: number) => {
    if (typeof result === 'string') throw new Error(result)
    expect(result.offset_kev).toBeCloseTo(offset, 6)
    expect(result.kev_per_channel).toBeCloseTo(slope, 9)
  }
  check(line([500, 6000]), 0, 12)
  check(line([490, 6000], [630, 7680]), 120, 12)
  check(line([100, 1000], [200, 2060], [300, 3000]), 20, 10)
  expect(line()).toMatch('at least one')
  expect(line([490, NaN])).toMatch('energy')
  expect(line([490, 6000], [490.5, 7000])).toMatch('own channel')
  expect(line([490, 6000], [630, 5000])).toMatch('increase')
})

test('energy ticks are round and fit the view', () => {
  const line = { offset_kev: 100, kev_per_channel: 12 }
  expect(energyTicks(line, 0, 1024, 13)).toEqual({ ticks: Array.from({ length: 12 }, (_, i) => 1000 * (i + 1)), digits: 0 })
  const { ticks, digits } = energyTicks(line, 480, 500, 8)
  expect([ticks[0], ticks.at(-1), digits]).toEqual([5900, 6100, 2])
})

test('regions need room for both sidebands', () => {
  expect(validRegion({ first: 16, last: 1007 })).toBe(true)
  for (const [first, last] of [[15, 100], [100, 1008], [200, 100], [NaN, 100]] as const)
    expect(validRegion({ first, last })).toBe(false)
})

test('regions move as far as there is room', () => {
  const r = { first: 100, last: 200 }
  expect(moveRegion(r, 'first', 10.4)).toEqual({ first: 110, last: 200 })
  expect(moveRegion(r, 'first', 500)).toEqual({ first: 200, last: 200 })
  expect(moveRegion(r, 'last', -500)).toEqual({ first: 100, last: 100 })
  expect(moveRegion(r, 'last', 5000)).toEqual({ first: 100, last: 1007 })
  expect(moveRegion(r, 'both', -500)).toEqual({ first: 16, last: 116 })
  expect(moveRegion(r, 'both', 5000)).toEqual({ first: 907, last: 1007 })
})

test('peaks keep their numbers', () => {
  const [, second] = defaultPeaks
  const added = addPeak([second!], 420.7, 330.2)
  expect(added).toEqual([{ number: 1, first: 330, last: 420 }, second])
  expect(addPeak([], 5, 5)).toEqual([{ number: 1, first: 16, last: 45 }])
  let all = added
  for (let i = 0; i < 9; i++) all = addPeak(all, 100, 200)
  expect(all.map(p => p.number)).toEqual([1, 2, 3, 4, 5, 6])
})

test('stored peaks', () => {
  expect(restorePeaks([{ first: 451, last: 529 }, { first: 586, last: 676 }])).toEqual(defaultPeaks)
  expect(restorePeaks([])).toEqual([])
  for (const bad of [null, {}, [null], [{ first: 1, last: 5 }], [{ number: 7, first: 100, last: 200 }],
    [{ number: 1, first: 100, last: 200 }, { number: 1, first: 300, last: 400 }]]) expect(restorePeaks(bad)).toBeNull()
})

test('peak rates use the ranges in the order requested', () => {
  const regions = [{ first: 100, last: 131 }, { first: 200, last: 231 }]
  expect(historyRanges(regions)).toBe('100-131,84-99,132-147,200-231,184-199,232-247')
  const point: Point = { start_us: 0, end_us: 2e6, live_us: 2e6, total: 0, ranges: [50, 5, 5, 90, 10, 0] }
  expect(peakRates([point], regions, 0)).toEqual([20])
  expect(peakRates([point], regions, 1)).toEqual([40])
  expect(peakRates([{ ...point, live_us: 0 }], regions, 0)).toEqual([null])
})

test('durations', () => {
  expect(clock(90_061_900_000)).toBe('25:01:01')
  expect([0, 59, 60, 3600, 7500, 90000].map(span)).toEqual(['0 s', '59 s', '1 min', '1 h', '2 h 5 min', '1 d 1 h'])
})

test('progress towards each kind of preset', () => {
  expect(progress(run({}))).toBeNull()
  expect(progress(run({ preset: 'live', target: 3600, live_us: 900e6, elapsed_us: 1000e6 })))
    .toEqual({ fraction: .25, text: '25% of 1 h of live time, about 50 min left' })
  expect(progress(run({ preset: 'counts', target: 1000, accepted: 500, elapsed_us: 60e6 }))!.text)
    .toBe('50% of 1,000 counts, about 1 min left')
  expect(progress(run({ preset: 'real', target: 60, running: false, complete: true }))!.fraction).toBe(1)
})

test('search matches every word across labels', () => {
  const runs: Summary[] = [
    run({ id: '1', name: 'Granite slab', tags: ['rock'], notes: 'kitchen' }),
    run({ id: '2', name: 'Blank', tags: ['background'] }),
  ]
  const ids = (text: string, tag = '') => search(runs, text, tag).map(r => r.id)
  expect(ids('')).toEqual(['1', '2'])
  expect(ids('KITCHEN gran')).toEqual(['1'])
  expect(ids('granite', 'background')).toEqual([])
})

test('where and how a run was measured can be found and reused', () => {
  const runs = [
    run({ id: '1', location: 'Cellar', setup: '5 mm from the source' }),
    run({ id: '2', location: 'Attic', sample: 'Granite' }),
    run({ id: '3', location: 'Cellar' }),
  ]
  expect(search(runs, 'cellar', '').map(r => r.id)).toEqual(['1', '3'])
  expect(search(runs, 'granite attic', '').map(r => r.id)).toEqual(['2'])
  expect(search(runs, '5 mm', '').map(r => r.id)).toEqual(['1'])
  expect(used(runs, 'location')).toEqual(['Cellar', 'Attic'])
  expect(described(runs[1]!)).toEqual([['Location', 'Attic'], ['Sample', 'Granite']])
})

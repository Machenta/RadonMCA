<script lang="ts">
  import { CHAINS, CHANNELS, energyTicks, ISOTOPES, mev, stack, type Chain, type Line, type Peak } from '$lib/core'

  /** A still spectrum as vectors, for paper. `calibration` labels the axis and `line` places the isotopes. */
  let { bins, other, calibration, line, peaks, chains, log }: {
    bins: number[]; other: number[] | null; calibration: Line | null; line: Line | null; peaks: Peak[]; chains: Chain[]; log: boolean
  } = $props()

  let room = $state(0)
  // Not measured yet at first.
  const width = $derived(Math.max(280, room))
  const height = 290, left = 46, right = 8, top = 22, bottom = 40
  const x = (channel: number) => left + channel / CHANNELS * (width - left - right)

  const markers = $derived.by(() => {
    if (!line) return []
    const found = ISOTOPES.filter(i => chains.includes(i.chain))
      .sort((a, b) => CHAINS.indexOf(a.chain) - CHAINS.indexOf(b.chain))
      .map(({ name, kev }) => ({ name, at: x((kev - line.offset_kev) / line.kev_per_channel), width: 38 }))
      .filter(m => m.at >= left && m.at <= width - right)
    const rows = stack(found, 4, 3)
    return found.map((m, i) => ({ ...m, row: rows[i] ?? null }))
  })

  const bend = $derived(log ? Math.asinh : (n: number) => n)
  const range = $derived.by(() => {
    const all = other ? [...bins, ...other] : bins
    const max = Math.max(...all), min = Math.min(0, ...all)
    const decade = (n: number) => 10 ** Math.ceil(Math.log10(Math.max(10, n)))
    return log ? { min: min < 0 ? -decade(-min) : 0, max: decade(max) } : { min: min * 1.05, max: Math.max(4, max * (markers.length ? 1.2 : 1.05)) }
  })
  const y = $derived((n: number) => {
    const a = bend(range.min), b = bend(range.max)
    return top + (b - bend(n)) / (b - a) * (height - top - bottom)
  })
  const levels = $derived.by(() => {
    if (log) {
      const powers = (end: number) => end > 0 ? Array.from({ length: Math.round(Math.log10(end)) + 1 }, (_, i) => 10 ** i) : []
      return [...powers(-range.min).map(n => -n), 0, ...powers(range.max)]
    }
    const rough = (range.max - range.min) / 6, unit = 10 ** Math.floor(Math.log10(rough))
    const step = Math.max(1, [1, 2, 5, 10].map(m => m * unit).find(s => s >= rough)!)
    const from = Math.ceil(range.min / step)
    return Array.from({ length: Math.floor(range.max / step) - from + 1 }, (_, i) => (from + i) * step)
  })
  const ticks = $derived.by(() => {
    if (!calibration) return Array.from({ length: 11 }, (_, i) => ({ at: x(i * 100), text: String(i * 100) })).filter((_, i) => width > 500 || i % 2 === 0)
    const { ticks, digits } = energyTicks(calibration, 0, CHANNELS, width / 55)
    return ticks.map(kev => ({ at: x((kev - calibration.offset_kev) / calibration.kev_per_channel), text: mev(kev, digits) }))
  })

  const steps = $derived((values: number[]) => values.map((n, i) => `${i ? 'V' : `M${left} `}${y(n).toFixed(1)}H${x(i + 1).toFixed(1)}`).join(''))
</script>

<div class="mt-2" bind:clientWidth={room}>
  <svg viewBox="0 0 {width} {height}" class="block w-full" role="img" aria-label="Counts by {calibration ? 'energy' : 'channel'}" font-size="11">
    {#each levels as n (n)}
      <line x1={left} x2={width - right} y1={y(n)} y2={y(n)} stroke="var(--grid)" />
      <text x={left - 6} y={y(n) + 4} text-anchor="end" fill="var(--muted-foreground)">{Math.abs(n) >= 1e4 ? `${n / 1000}k` : n}</text>
    {/each}
    {#each peaks as { number, first, last } (number)}
      <rect x={x(first)} y={top} width={x(last + 1) - x(first)} height={height - top - bottom} fill="var(--peak-{number})" opacity=".13" />
      <rect x={x(first)} y={top - 3} width={x(last + 1) - x(first)} height="3" fill="var(--peak-{number})" />
      <text x={(x(first) + x(last + 1)) / 2} y={top - 8} text-anchor="middle" font-weight="500" fill="var(--foreground)">{width > 500 ? `Peak ${number}` : number}</text>
    {/each}
    {#each markers as { name, at, row } (name)}
      <line x1={at} x2={at} y1={row === null ? top : top + 18 + 14 * row} y2={height - bottom} stroke="var(--muted-foreground)" stroke-dasharray="4 3" />
    {/each}
    <path d="{steps(bins)}V{y(0)}H{left}Z" fill="var(--spectrum)" opacity=".18" />
    <path d={steps(bins)} fill="none" stroke="var(--spectrum)" />
    {#if other}<path d={steps(other)} fill="none" stroke="var(--foreground)" />{/if}
    {#each markers as { name, at, row } (name)}
      {#if row !== null}
        <text x={at} y={top + 14 + 14 * row} text-anchor="middle" font-weight="500" fill="var(--foreground)" stroke="var(--background)" stroke-width="4" stroke-linejoin="round" paint-order="stroke">{name}</text>
      {/if}
    {/each}
    {#each ticks as { at, text } (text)}<text x={at} y={height - bottom + 15} text-anchor="middle" fill="var(--muted-foreground)">{text}</text>{/each}
    <text x={left - 6} y={top - 8} text-anchor="end" fill="var(--muted-foreground)">Counts</text>
    <text x={(left + width - right) / 2} y={height - 5} text-anchor="middle" fill="var(--muted-foreground)">{calibration ? 'Energy (MeV)' : 'Channel'}</text>
  </svg>
</div>

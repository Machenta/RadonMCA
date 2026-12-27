<script lang="ts">
  import { mode } from 'mode-watcher'
  import { untrack } from 'svelte'
  import uPlot from 'uplot'
  import { measured, title, type Measured, type Summary } from '$lib/core'

  export interface Entry { run: Summary; peaks: (Measured | null)[] }
  /** `entries` are ordered by start time, with one value for each of the `numbers`. */
  let { entries, numbers, class: size = '' }: { entries: Entry[]; numbers: number[]; class?: string } = $props()

  let box: HTMLDivElement
  let hover = $state<number | null>(null)
  let plot: uPlot | undefined
  const shown = $derived(hover === null ? undefined : entries[hover])
  const names = $derived(numbers.join())
  const data = $derived([
    entries.map(e => e.run.started_ms / 1000), ...numbers.map((_, i) => entries.map(e => e.peaks[i]?.value ?? null)),
  ] as uPlot.AlignedData)

  /** The time of a tick, with its date below wherever a new day begins. */
  function dates(at: number, before: number | undefined, step: number): string {
    const date = (s: number) => new Date(s * 1000).toLocaleDateString(undefined, { day: 'numeric', month: 'short' })
    if (step >= 86400) return date(at)
    const time = new Date(at * 1000).toLocaleTimeString(undefined, { hour: 'numeric', minute: '2-digit' })
    return before === undefined || date(before) !== date(at) ? `${time}\n${date(at)}` : time
  }

  $effect(() => {
    void mode.current
    const css = (name: string) => getComputedStyle(document.documentElement).getPropertyValue(name).trim()
    const colors = names.split(',').map(n => css(`--peak-${n}`))
    const axis: uPlot.Axis = {
      stroke: css('--muted-foreground'),
      font: '12px "IBM Plex Sans Variable", sans-serif',
      grid: { stroke: css('--grid'), width: 1 },
      ticks: { show: false },
    }
    const ends = (sign: number) => entries.flatMap(e => e.peaks.flatMap(p => p ? [p.value + sign * p.error] : []))
    const u = untrack(() => new uPlot({
      width: box.clientWidth,
      height: box.clientHeight,
      padding: [10, 16, 0, 0],
      legend: { show: false },
      cursor: { y: false, points: { show: false }, drag: { x: false, y: false } },
      scales: {
        x: { range: (_, min, max) => { const room = Math.max(60, (max - min) * .04); return [min - room, max + room] } },
        // Leaves room for the error bars too.
        y: { range: () => [Math.min(0, ...ends(-1)) * 1.1, Math.max(1e-6, ...ends(1)) * 1.1] },
      },
      series: [{}, ...colors.map(c => ({ stroke: c, width: 1.5, points: { show: true, size: 8, fill: c, stroke: c } }))],
      axes: [{
        ...axis, size: 44, space: 80, grid: { show: false },
        incrs: [1, 2, 5, 10, 15, 30, 60, 120, 180, 360, 720, 1440, 2880, 10080, 20160, 43200, 129600, 525600].map(m => m * 60),
        values: (_, splits) => splits.map((at, i) => dates(at, splits[i - 1], splits[1]! - splits[0]!)),
      }, { ...axis, size: 56, space: 34 }],
      hooks: {
        setCursor: [u => { hover = u.cursor.idx ?? null }],
        draw: [u => {
          const { ctx } = u, px = uPlot.pxRatio
          ctx.save()
          ctx.lineWidth = 1.5 * px
          for (const { run, peaks } of entries) peaks.forEach((p, i) => {
            if (!p) return
            const x = u.valToPos(run.started_ms / 1000, 'x', true)
            const a = u.valToPos(p.value - p.error, 'y', true), b = u.valToPos(p.value + p.error, 'y', true)
            ctx.strokeStyle = colors[i]!
            ctx.beginPath()
            ctx.moveTo(x, a)
            ctx.lineTo(x, b)
            for (const y of [a, b]) { ctx.moveTo(x - 4 * px, y); ctx.lineTo(x + 4 * px, y) }
            ctx.stroke()
          })
          ctx.restore()
        }],
      },
    }, data, box))
    u.over.style.touchAction = 'pan-y'
    plot = u
    const resize = new ResizeObserver(() => u.setSize({ width: box.clientWidth, height: box.clientHeight }))
    resize.observe(box)
    document.fonts.ready.then(() => { if (plot === u) u.redraw(false) })
    return () => { resize.disconnect(); plot = undefined; u.destroy() }
  })
  $effect(() => plot?.setData(data))
</script>

<div class="flex min-h-6 flex-wrap items-center gap-x-5 text-sm">
  {#each numbers as number, i (number)}
    <span class="flex items-center gap-2">
      <i class="size-2.5 rounded-full" style:background="var(--peak-{number})"></i>Peak {number}
      {#if shown?.peaks[i]}<strong class="font-semibold">{measured(shown.peaks[i])}</strong>{/if}
    </span>
  {/each}
  {#if shown}<span class="text-muted-foreground truncate">{title(shown.run)}</span>{/if}
</div>
<div bind:this={box} class={['mt-1 w-full overflow-hidden', size]} role="img"
  aria-label="Net counts per second of each peak in {entries.length} runs, also listed in the table below"></div>

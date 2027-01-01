<script lang="ts">
  import { mode } from 'mode-watcher'
  import { untrack } from 'svelte'
  import uPlot from 'uplot'
  import { span, type Point } from '$lib/core'

  interface Line { label: string; color: string; values: (number | null)[] }
  let { points, lines, class: size = '' }: { points: Point[]; lines: Line[]; class?: string } = $props()

  let box = $state<HTMLDivElement>()
  let hover = $state<number | null>(null)
  // Each value holds from its start until the next one, so the last needs an end.
  const data = $derived([
    [...points.map(p => p.start_us / 1e6), (points.at(-1)?.end_us ?? 0) / 1e6],
    ...lines.map(l => [...l.values, l.values.at(-1) ?? null]),
  ] as uPlot.AlignedData)
  const enough = $derived(points.length > 1)
  const colors = $derived(lines.map(l => l.color).join())
  const shown = $derived(hover === null ? null : points[Math.min(hover, points.length - 1)])
  let plot = $state.raw<uPlot>()

  $effect(() => {
    void mode.current
    const target = box
    const palette = colors.split(',')
    if (!target || !enough) return
    const css = (name: string) => getComputedStyle(document.documentElement).getPropertyValue(name).trim()
    const axis: uPlot.Axis = {
      stroke: css('--muted-foreground'),
      font: '12px "IBM Plex Sans Variable", sans-serif',
      grid: { stroke: css('--grid'), width: 1 },
      ticks: { show: false },
    }
    const u = untrack(() => new uPlot({
      width: target.clientWidth,
      height: target.clientHeight,
      padding: [10, 26, 0, 0],
      legend: { show: false },
      cursor: { y: false, points: { show: false }, drag: { x: false, y: false } },
      scales: {
        x: { time: false, range: (_, min, max) => [min, max] },
        y: { range: (_, min, max) => [Math.min(0, min * 1.1), Math.max(max * 1.1, .01)] },
      },
      series: [{}, ...palette.map(c => ({
        stroke: css(c), width: 2, points: { show: false }, paths: uPlot.paths.stepped!({ align: 1 }),
      }))],
      axes: [
        {
          ...axis, size: 34, space: 90, grid: { show: false },
          incrs: [60, 120, 300, 600, 1200, 1800, 3600, 7200, 14400, 21600, 43200, 86400, 172800, 604800, 2592000],
          values: (_, splits) => splits.map(span),
        },
        { ...axis, size: 52, space: 34 },
      ],
      hooks: { setCursor: [u => { hover = u.cursor.idx ?? null }] },
    }, data, target))
    u.over.style.touchAction = 'pan-y'
    plot = u
    const resize = new ResizeObserver(() => u.setSize({ width: target.clientWidth, height: target.clientHeight }))
    resize.observe(target)
    document.fonts.ready.then(() => { if (plot === u) u.redraw(false) })
    return () => { resize.disconnect(); plot = undefined; u.destroy() }
  })
  $effect(() => plot?.setData(data))
</script>

{#if enough}
  <div class="flex min-h-6 flex-wrap gap-x-5 text-sm">
    {#each lines as line, i (line.label)}
      {@render key(line, i)}
    {/each}
    {#if shown}<span class="text-muted-foreground">{span(shown.start_us / 1e6)} to {span(shown.end_us / 1e6)}</span>{/if}
  </div>
  <div bind:this={box} class={['mt-1 w-full overflow-hidden', size]} role="img"
    aria-label="Counts per second over the run: {lines.map(l => l.label).join(', ')}"></div>
{:else}
  <p class="text-muted-foreground text-sm">The graph starts after the first two minutes. Each point covers at least one minute.</p>
{/if}

{#snippet key(line: Line, i: number)}
  <span class="flex items-center gap-2">
    <i class="h-0.5 w-4 rounded" style:background="var({line.color})"></i>
    {line.label}
    {#if shown && hover !== null}
      <strong class="font-semibold">{lines[i]!.values[Math.min(hover, points.length - 1)]?.toFixed(2) ?? 'no data'}</strong>
    {/if}
  </span>
{/snippet}

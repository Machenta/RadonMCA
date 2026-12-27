<script lang="ts">
  import ZoomIn from '@lucide/svelte/icons/zoom-in'
  import ZoomOut from '@lucide/svelte/icons/zoom-out'
  import { mode } from 'mode-watcher'
  import { untrack } from 'svelte'
  import uPlot from 'uplot'
  import { Button } from '$lib/components/ui/button'
  import * as ToggleGroup from '$lib/components/ui/toggle-group'
  import { analyze, CHANNELS, count, energy, energyTicks, mev, validRegion, type Line, type Region } from '$lib/core'
  import { app, store } from '$lib/state.svelte'

  let { bins, regions, calibration, class: size = '' }:
    { bins: number[]; regions: Region[]; calibration: Line | null; class?: string } = $props()

  let box: HTMLDivElement
  let plot = $state.raw<uPlot>()
  let scale = $state('linear')
  let hover = $state<number | null>(null)
  let view = $state({ min: 0, max: CHANNELS })
  // Plain numbers, because every update from the host brings a new object.
  const offset = $derived(calibration?.offset_kev)
  const slope = $derived(calibration?.kev_per_channel)
  const inEnergy = $derived(slope !== undefined && app.axis === 'energy')
  const zoomed = $derived(view.min > 0 || view.max < CHANNELS)
  const channels = Array.from({ length: CHANNELS + 1 }, (_, i) => i)
  // Each step covers [channel, channel + 1), so the last needs a right edge.
  const data = $derived([channels, [...bins, bins.at(-1) ?? 0]] as uPlot.AlignedData)

  const css = (name: string) => getComputedStyle(document.documentElement).getPropertyValue(name).trim()

  const compact = new Intl.NumberFormat('en-US', { notation: 'compact', maximumFractionDigits: 1 })
  function drawRegions(u: uPlot) {
    const { ctx, bbox } = u
    const px = uPlot.pxRatio
    ctx.save()
    ctx.font = `500 ${12 * px}px "IBM Plex Sans Variable", sans-serif`
    ctx.textAlign = 'center'
    regions.forEach((r, i) => {
      if (!validRegion(r)) return
      const clamp = (x: number) => Math.max(bbox.left, Math.min(bbox.left + bbox.width, x))
      const a = clamp(u.valToPos(r.first, 'x', true)), b = clamp(u.valToPos(r.last + 1, 'x', true))
      if (b - a < 1) return
      const color = css(`--peak-${i + 1}`)
      ctx.globalAlpha = .13
      ctx.fillStyle = color
      ctx.fillRect(a, bbox.top, b - a, bbox.height)
      ctx.globalAlpha = 1
      ctx.fillRect(a, bbox.top - 3 * px, b - a, 3 * px)
      ctx.fillStyle = css('--foreground')
      ctx.fillText(u.width < 560 ? String(i + 1) : `Peak ${i + 1}`, (a + b) / 2, bbox.top - 25 * px)
      ctx.fillText(u.width < 560 ? compact.format(analyze(bins, r).net) : count(analyze(bins, r).net), (a + b) / 2, bbox.top - 10 * px)
    })
    ctx.restore()
  }

  // uPlot handles the mouse. This gives touch the same drag to zoom, while
  // vertical swipes still scroll the page.
  function touch(u: uPlot) {
    let from: number | null = null
    const at = (e: PointerEvent) => Math.max(0, Math.min(u.over.clientWidth, e.clientX - u.over.getBoundingClientRect().left))
    u.over.style.touchAction = 'pan-y'
    u.over.addEventListener('pointerdown', e => {
      if (e.pointerType !== 'touch') return
      from = at(e)
      u.over.setPointerCapture(e.pointerId)
      u.setCursor({ left: from, top: 0 })
    })
    u.over.addEventListener('pointermove', e => {
      if (from === null) return
      const to = at(e)
      u.setCursor({ left: to, top: 0 })
      u.setSelect({ left: Math.min(from, to), top: 0, width: Math.abs(to - from), height: u.over.clientHeight }, false)
    })
    const end = (zoom: boolean) => (e: PointerEvent) => {
      if (from === null) return
      const [a, b] = [from, at(e)].sort((x, y) => x - y) as [number, number]
      from = null
      u.setSelect({ left: 0, top: 0, width: 0, height: 0 }, false)
      if (zoom && b - a > 20) show(u.posToVal(a, 'x'), u.posToVal(b, 'x'))
    }
    u.over.addEventListener('pointerup', end(true))
    u.over.addEventListener('pointercancel', end(false))
  }

  function show(min: number, max: number) {
    if (max - min >= 8) plot?.setScale('x', { min: Math.max(0, min), max: Math.min(CHANNELS, max) })
  }
  function showPeaks() {
    const valid = regions.filter(validRegion)
    if (valid.length) show(Math.min(...valid.map(r => r.first)) - 60, Math.max(...valid.map(r => r.last)) + 60)
  }
  function key(e: KeyboardEvent) {
    const step = { ArrowLeft: -1, ArrowRight: 1 }[e.key]
    if (e.key === 'Escape') show(0, CHANNELS)
    if (!step || !plot) return
    e.preventDefault()
    const from = hover ?? Math.floor((view.min + view.max) / 2)
    const next = Math.max(Math.ceil(view.min), Math.min(Math.ceil(view.max) - 1, from + step * (e.shiftKey ? 10 : 1)))
    plot.setCursor({ left: plot.valToPos(next + .5, 'x'), top: 0 })
  }

  $effect(() => {
    void mode.current // colors are read when the chart is built
    const log = scale === 'log'
    const line = inEnergy ? { offset_kev: offset!, kev_per_channel: slope! } : null
    const color = css('--spectrum')
    const axis: uPlot.Axis = {
      stroke: css('--muted-foreground'),
      font: '12px "IBM Plex Sans Variable", sans-serif',
      grid: { stroke: css('--grid'), width: 1 },
      ticks: { show: false },
    }
    const u = untrack(() => new uPlot({
      width: box.clientWidth,
      height: box.clientHeight,
      padding: [42, 12, 0, 0],
      legend: { show: false },
      cursor: { y: false, points: { show: false }, drag: { x: true, y: false, dist: 8 }, bind: { dblclick: () => () => { show(0, CHANNELS); return null } } },
      scales: {
        x: { time: false, min: view.min, max: view.max, auto: false },
        y: log
          ? { distr: 4, asinh: 1, range: (_, __, max) => [0, 10 ** Math.ceil(Math.log10(Math.max(10, max)))] }
          : { range: (_, __, max) => [0, Math.max(4, max * 1.05)] },
      },
      series: [{}, {
        stroke: color, width: 1.5, fill: color + '30', points: { show: false },
        paths: uPlot.paths.stepped!({ align: 1 }),
      }],
      axes: [
        {
          ...axis, size: 30, label: line ? 'Energy (MeV)' : 'Channel', labelSize: 20, labelFont: axis.font, grid: { show: false },
          // The scale itself stays in channels, so zoom and regions work the same.
          ...(line && {
            splits: (u: uPlot, _: number, min: number, max: number) =>
              energyTicks(line, min, max, u.over.clientWidth / 65).ticks.map(e => (e - line.offset_kev) / line.kev_per_channel),
            filter: (_: uPlot, splits: number[]) => splits,
            values: (u: uPlot, splits: number[]) => {
              const { digits } = energyTicks(line, u.scales.x!.min!, u.scales.x!.max!, u.over.clientWidth / 65)
              return splits.map(x => mev(energy(line, x), digits))
            },
          }),
        },
        {
          ...axis,
          size: 48,
          label: 'Counts',
          labelSize: 20,
          labelFont: axis.font,
          incrs: [1, 2, 5, 10, 20, 50, 100, 200, 500, 1e3, 2e3, 5e3, 1e4, 2e4, 5e4, 1e5, 2e5, 5e5, 1e6, 1e7, 1e8, 1e9],
          ...(log && { splits: (u: uPlot) => {
            const top = u.scales.y!.max!
            return [0, ...Array.from({ length: Math.round(Math.log10(top)) + 1 }, (_, i) => 10 ** i)]
          }, filter: (_: uPlot, splits: number[]) => splits }),
          values: (_, splits) => splits.map(v => v === null ? '' : v >= 1e4 ? v / 1000 + 'k' : String(v)),
        },
      ],
      hooks: {
        init: [touch],
        drawAxes: [drawRegions],
        setCursor: [u => {
          const { left } = u.cursor
          hover = left === undefined || left < 0 ? null : Math.min(CHANNELS - 1, Math.floor(u.posToVal(left, 'x')))
        }],
        setScale: [(u, name) => {
          if (name === 'x') view = { min: u.scales.x!.min!, max: u.scales.x!.max! }
        }],
      },
    }, data, box))
    plot = u
    const resize = new ResizeObserver(() => u.setSize({ width: box.clientWidth, height: box.clientHeight }))
    resize.observe(box)
    // The canvas does not wait for web fonts by itself.
    document.fonts.ready.then(() => { if (plot === u) u.redraw(false) })
    return () => { resize.disconnect(); u.destroy() }
  })

  $effect(() => {
    void JSON.stringify(regions)
    const next = data
    untrack(() => {
      // Keep the zoom, but fit the height to the new counts.
      plot?.batch(() => { plot!.setData(next, false); plot!.setScale('x', { ...view }) })
    })
  })
</script>

<div>
  <div class="flex flex-wrap items-center gap-2">
    <output class="text-muted-foreground w-full text-sm sm:mr-auto sm:w-auto">
      {#if hover !== null}<strong class="text-foreground font-semibold">{count(bins[hover] ?? 0)}</strong> counts in channel {hover}{calibration ? `, ${mev(energy(calibration, hover + .5))} MeV` : ''}
      {:else if zoomed}Double-click the spectrum to reset the zoom
      {:else}Drag across the spectrum to zoom{/if}
    </output>
    <Button class="max-sm:mr-auto" variant={zoomed ? 'default' : 'outline'} size="sm" onclick={() => (zoomed ? show(0, CHANNELS) : showPeaks())}>
      {#if zoomed}<ZoomOut />Reset zoom{:else}<ZoomIn /><span>Zoom<span class="max-sm:sr-only">{' '}to peaks</span></span>{/if}
    </Button>
    {#if calibration}
      <ToggleGroup.Root type="single" variant="outline" size="sm" class="overflow-hidden rounded-md" aria-label="Horizontal axis"
        bind:value={() => app.axis, v => { if (v) { app.axis = v; store('axis', v) } }}>
        <ToggleGroup.Item class="max-sm:px-2" value="energy">MeV</ToggleGroup.Item>
        <ToggleGroup.Item class="max-sm:px-2" value="channel">Channel</ToggleGroup.Item>
      </ToggleGroup.Root>
    {/if}
    <ToggleGroup.Root type="single" variant="outline" size="sm" class="overflow-hidden rounded-md" aria-label="Count scale"
      bind:value={() => scale, v => { if (v) scale = v }}>
      <ToggleGroup.Item class="max-sm:px-2" value="linear">Linear</ToggleGroup.Item>
      <ToggleGroup.Item class="max-sm:px-2" value="log">Log</ToggleGroup.Item>
    </ToggleGroup.Root>
  </div>
  <div
    bind:this={box}
    class={['focus-visible:ring-ring/50 mt-1 w-full overflow-hidden rounded-md outline-none focus-visible:ring-3', size]}
    tabindex="0"
    role="slider"
    aria-label="Spectrum channel"
    aria-valuemin={Math.floor(view.min)}
    aria-valuemax={Math.ceil(view.max) - 1}
    aria-valuenow={hover ?? Math.floor(view.min)}
    aria-valuetext={hover === null ? 'No channel selected' : `Channel ${hover}, ${bins[hover]} counts`}
    onkeydown={key}
  ></div>
</div>

<script lang="ts">
  import ZoomIn from '@lucide/svelte/icons/zoom-in'
  import ZoomOut from '@lucide/svelte/icons/zoom-out'
  import { mode } from 'mode-watcher'
  import { untrack } from 'svelte'
  import uPlot from 'uplot'
  import { Button } from '$lib/components/ui/button'
  import * as ToggleGroup from '$lib/components/ui/toggle-group'
  import { addPeak, analyze, CHAINS, CHANNELS, count, energy, energyTicks, ISOTOPES, mev, moveRegion, stack, validRegion, type Line } from '$lib/core'
  import { app, store } from '$lib/state.svelte'

  /**
   * `bins` can be negative after a subtraction. `other` is drawn as a line on top.
   * While `adding`, the next drag or click on the spectrum marks a new peak.
   */
  let { bins, other = null, calibration, adding = $bindable(false), class: size = '' }:
    { bins: number[]; other?: { name: string; bins: number[] } | null; calibration: Line | null; adding?: boolean; class?: string } = $props()

  let box: HTMLDivElement
  let plot = $state.raw<uPlot>()
  let scale = $state('linear')
  let hover = $state<number | null>(null)
  let view = $state({ min: 0, max: CHANNELS })
  // Where uPlot placed the plotting area, for the controls laid over it.
  let frame = $state.raw({ left: 0, top: 0, width: 0, height: 0 })
  const toPixel = (x: number) => (x - view.min) / (view.max - view.min) * frame.width
  const handles = $derived(app.peaks.filter(validRegion).flatMap(peak => {
    const a = Math.max(0, toPixel(peak.first)), b = Math.min(frame.width, toPixel(peak.last + 1))
    return b > a ? [{ peak, a, b, first: peak.first >= view.min, last: peak.last < view.max }] : []
  }))
  // Plain numbers, because every update from the host brings a new object.
  const offset = $derived(calibration?.offset_kev)
  const slope = $derived(calibration?.kev_per_channel)
  const inEnergy = $derived(slope !== undefined && app.axis === 'energy')
  const zoomed = $derived(view.min > 0 || view.max < CHANNELS)
  const markers = $derived(offset === undefined || slope === undefined ? [] : ISOTOPES
    .filter(i => app.marks.includes(i.chain))
    // Names are placed in this order, and those left without room are skipped.
    .sort((a, b) => CHAINS.indexOf(a.chain) - CHAINS.indexOf(b.chain))
    .map(({ name, kev }) => ({ name, at: (kev - offset) / slope }))
    .filter(({ at }) => at >= 0 && at <= CHANNELS))
  const channels = Array.from({ length: CHANNELS + 1 }, (_, i) => i)
  // Each step covers [channel, channel + 1), so the last needs a right edge.
  const data = $derived([
    channels, [...bins, bins.at(-1) ?? 0], other ? [...other.bins, other.bins.at(-1) ?? 0] : channels.map(() => null),
  ] as uPlot.AlignedData)

  const css = (name: string) => getComputedStyle(document.documentElement).getPropertyValue(name).trim()

  const short = (digits: number) => new Intl.NumberFormat('en-US', { notation: 'compact', maximumFractionDigits: digits }).format
  const formats = [count, short(1), short(0)]
  /** The power of ten that a value fits under, for the ends of the log scale. */
  const decade = (n: number) => 10 ** Math.ceil(Math.log10(Math.max(10, n)))
  function drawRegions(u: uPlot) {
    const { ctx, bbox } = u
    const px = uPlot.pxRatio
    ctx.save()
    ctx.font = `500 ${12 * px}px "IBM Plex Sans Variable", sans-serif`
    ctx.textAlign = 'center'
    const narrow = u.width < 560, labels: { middle: number; name: string; net: number }[] = []
    const peaks = app.peaks.filter(validRegion).sort((p, q) => p.first - q.first)
    for (const r of peaks) {
      const clamp = (x: number) => Math.max(bbox.left, Math.min(bbox.left + bbox.width, x))
      const a = clamp(u.valToPos(r.first, 'x', true)), b = clamp(u.valToPos(r.last + 1, 'x', true))
      if (b - a < 1) continue
      const color = css(`--peak-${r.number}`)
      ctx.globalAlpha = .13
      ctx.fillStyle = color
      ctx.fillRect(a, bbox.top, b - a, bbox.height)
      ctx.globalAlpha = 1
      ctx.fillRect(a, bbox.top - 3 * px, b - a, 3 * px)
      labels.push({ middle: (a + b) / 2, name: narrow ? String(r.number) : `Peak ${r.number}`, net: analyze(bins, r, peaks).net })
    }
    // Leaves out a text that would touch the one before it. The table has them all.
    const place = (texts: string[]) => {
      let free = -Infinity
      return texts.map((text, i) => {
        const half = ctx.measureText(text).width / 2, { middle } = labels[i]!
        if (middle - half < free) return ''
        free = middle + half + 4 * px
        return text
      })
    }
    // Counts take the longest form in which all of them fit.
    const options = formats.slice(narrow ? 1 : 0).map(format => place(labels.map(l => format(l.net))))
    const values = options.find(o => o.every(Boolean)) ?? options.at(-1)!
    const names = place(labels.map(l => l.name))
    ctx.fillStyle = css('--foreground')
    labels.forEach(({ middle }, i) => {
      ctx.fillText(names[i]!, middle, bbox.top - 25 * px)
      ctx.fillText(values[i]!, middle, bbox.top - 10 * px)
    })
    ctx.restore()
  }

  /** Lines go under the spectrum and names over it, so both stay readable. */
  function drawMarkers(u: uPlot, names: boolean) {
    const { ctx, bbox } = u
    const px = uPlot.pxRatio
    ctx.save()
    ctx.font = `500 ${11 * px}px "IBM Plex Sans Variable", sans-serif`
    ctx.textAlign = 'center'
    ctx.textBaseline = 'middle'
    const shown = markers.filter(({ at }) => at >= u.scales.x!.min! && at <= u.scales.x!.max!).map(({ name, at }) => {
      const line = u.valToPos(at, 'x', true), width = ctx.measureText(name).width
      return { name, line, width, at: Math.max(bbox.left + width / 2, Math.min(bbox.left + bbox.width - width / 2, line)) }
    })
    const rows = stack(shown, 6 * px, 3)
    shown.forEach(({ name, line, at }, i) => {
      const row = rows[i] ?? null
      const y = bbox.top + (row === null ? 0 : 10 + 15 * row) * px
      if (names) {
        if (row === null) return
        ctx.lineJoin = 'round'
        ctx.lineWidth = 4 * px
        ctx.strokeStyle = css('--background')
        ctx.strokeText(name, at, y)
        ctx.fillStyle = css('--foreground')
        ctx.fillText(name, at, y)
      } else {
        ctx.lineWidth = px
        ctx.strokeStyle = css('--muted-foreground')
        ctx.setLineDash([4 * px, 3 * px])
        ctx.beginPath()
        ctx.moveTo(line, row === null ? y : y + 8 * px)
        ctx.lineTo(line, bbox.top + bbox.height)
        ctx.stroke()
      }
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
    const valid = app.peaks.filter(validRegion)
    if (valid.length) show(Math.min(...valid.map(r => r.first)) - 60, Math.max(...valid.map(r => r.last)) + 60)
  }
  function key(e: KeyboardEvent) {
    const step = { ArrowLeft: -1, ArrowRight: 1 }[e.key]
    if (e.key === 'Escape') { if (adding) adding = false; else show(0, CHANNELS) }
    if (!step || !plot) return
    e.preventDefault()
    const from = hover ?? Math.floor((view.min + view.max) / 2)
    const next = Math.max(Math.ceil(view.min), Math.min(Math.ceil(view.max) - 1, from + step * (e.shiftKey ? 10 : 1)))
    plot.setCursor({ left: plot.valToPos(next + .5, 'x'), top: 0 })
  }

  /** Follows a pointer until release, reporting its position in channels. */
  function drag(e: PointerEvent, move: (at: number) => void, done?: (at: number) => void) {
    if (e.button || !e.isPrimary) return
    e.preventDefault()
    const target = e.currentTarget as HTMLElement
    target.focus({ preventScroll: true })
    target.setPointerCapture(e.pointerId)
    const at = (e: PointerEvent) => {
      const { left } = plot!.over.getBoundingClientRect()
      return view.min + Math.max(0, Math.min(frame.width, e.clientX - left)) / frame.width * (view.max - view.min)
    }
    const listen = new AbortController(), { signal } = listen
    target.addEventListener('pointermove', e => move(at(e)), { signal })
    target.addEventListener('pointerup', e => { listen.abort(); done?.(at(e)) }, { signal })
    target.addEventListener('lostpointercapture', () => listen.abort(), { signal })
    target.addEventListener('pointercancel', () => { listen.abort(); marked = null }, { signal })
    move(at(e))
  }

  type Part = 'first' | 'last' | 'both'
  function change(number: number, part: Part, from: { first: number; last: number }, by: number) {
    const peak = app.peaks.find(p => p.number === number)
    if (peak) Object.assign(peak, moveRegion(from, part, by))
  }
  function grab(e: PointerEvent, number: number, part: Part) {
    const { first, last } = app.peaks.find(p => p.number === number)!
    let start: number | undefined
    drag(e, at => { start ??= at; change(number, part, { first, last }, at - start) })
  }
  function nudge(e: KeyboardEvent, number: number, part: Part) {
    const step = { ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1 }[e.key]
    if (!step) return
    e.preventDefault()
    e.stopPropagation()
    change(number, part, app.peaks.find(p => p.number === number)!, step * (e.shiftKey ? 10 : 1))
  }

  let marked = $state<{ from: number; to: number } | null>(null)
  function mark(e: PointerEvent) {
    drag(e, at => (marked = { from: marked?.from ?? at, to: at }), at => {
      app.peaks = addPeak(app.peaks, marked?.from ?? at, at)
      marked = null
      adding = false
    })
  }
  $effect(() => { if (adding) box.parentElement?.scrollIntoView({ block: 'nearest', behavior: 'smooth' }) })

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
          ? { distr: 4, asinh: 1, range: (_, min, max) => [min < 0 ? -decade(-min) : 0, decade(max)] }
          : { range: (_, min, max) => [Math.min(0, min * 1.05), Math.max(4, max * (markers.length ? 1.18 : 1.05))] },
      },
      series: [{}, {
        stroke: color, width: 1.5, fill: color + '30', points: { show: false },
        paths: uPlot.paths.stepped!({ align: 1 }),
      }, {
        stroke: css('--foreground'), width: 1.25, points: { show: false },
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
            const powers = (top: number) => top > 0 ? Array.from({ length: Math.round(Math.log10(top)) + 1 }, (_, i) => 10 ** i) : []
            return [...powers(-u.scales.y!.min!).map(n => -n).reverse(), 0, ...powers(u.scales.y!.max!)]
          }, filter: (_: uPlot, splits: number[]) => splits }),
          values: (_, splits) => splits.map(v => v === null ? '' : Math.abs(v) >= 1e4 ? v / 1000 + 'k' : String(v)),
        },
      ],
      hooks: {
        init: [touch],
        drawAxes: [drawRegions, u => drawMarkers(u, false)],
        draw: [u => drawMarkers(u, true), u => {
          const { offsetLeft: left, offsetTop: top, clientWidth: width, clientHeight: height } = u.over
          if (left !== frame.left || top !== frame.top || width !== frame.width || height !== frame.height)
            frame = { left, top, width, height }
        }],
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
    void JSON.stringify(app.peaks)
    void markers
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
      {#if adding}Drag across a peak, or click its middle
      {:else if hover !== null}<strong class="text-foreground font-semibold">{count(bins[hover] ?? 0)}</strong> counts{other ? `, ${count(other.bins[hover] ?? 0)} in the other run,` : ''} in channel {hover}{calibration ? `, ${mev(energy(calibration, hover + .5))} MeV` : ''}
      {:else if zoomed}Double-click the spectrum to reset the zoom
      {:else}Drag across the spectrum to zoom{/if}
    </output>
    {#if adding}<Button class="max-sm:mr-auto" size="sm" onclick={() => (adding = false)}>Cancel</Button>
    {:else}<Button class="max-sm:mr-auto" variant={zoomed ? 'default' : 'outline'} size="sm" onclick={() => (zoomed ? show(0, CHANNELS) : showPeaks())}>
      {#if zoomed}<ZoomOut />Reset zoom{:else}<ZoomIn /><span>Zoom<span class="max-sm:sr-only">{' '}to peaks</span></span>{/if}
    </Button>{/if}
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
  <div class="relative mt-1">
  <div
    bind:this={box}
    class={['focus-visible:ring-ring/50 w-full overflow-hidden rounded-md outline-none focus-visible:ring-3', size]}
    tabindex="0"
    role="slider"
    aria-label="Spectrum channel"
    aria-valuemin={Math.floor(view.min)}
    aria-valuemax={Math.ceil(view.max) - 1}
    aria-valuenow={hover ?? Math.floor(view.min)}
    aria-valuetext={hover === null ? 'No channel selected' : `Channel ${hover}, ${count(bins[hover] ?? 0)} counts`}
    onkeydown={key}
  ></div>
  <div class="pointer-events-none absolute" style:left="{frame.left}px" style:top="{frame.top}px" style:width="{frame.width}px" style:height="{frame.height}px">
    {#if adding}
      <div class="pointer-events-auto absolute inset-0 cursor-crosshair touch-none" role="presentation" onpointerdown={mark}></div>
      {#if marked}
        <div class="bg-foreground/15 absolute inset-y-0" style:left="{toPixel(Math.min(marked.from, marked.to))}px"
          style:width="{Math.abs(toPixel(marked.to) - toPixel(marked.from))}px"></div>
      {/if}
    {:else}
      {#each handles as { peak, a, b, first, last } (peak.number)}
        {@render handle(peak.number, 'both', a, b, `Peak ${peak.number} position`, peak.first)}
        {#if first}{@render handle(peak.number, 'first', a, a, `Peak ${peak.number} left edge`, peak.first)}{/if}
        {#if last}{@render handle(peak.number, 'last', b, b, `Peak ${peak.number} right edge`, peak.last)}{/if}
      {/each}
    {/if}
  </div>
  </div>
  {#if other}
    <div class="mt-2 flex flex-wrap gap-x-5 gap-y-1 text-sm">
      <span class="flex items-center gap-2"><i class="h-0.5 w-4 rounded" style:background="var(--spectrum)"></i>This run</span>
      <span class="flex min-w-0 items-center gap-2"><i class="bg-foreground h-0.5 w-4 shrink-0 rounded"></i><span class="truncate">{other.name}</span></span>
    </div>
  {/if}
  {#if calibration}
    <div class="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1.5">
      <span id="marks" class="text-muted-foreground text-sm">Mark isotopes</span>
      <ToggleGroup.Root type="multiple" variant="outline" size="sm" class="overflow-hidden rounded-md" aria-labelledby="marks"
        bind:value={() => [...app.marks], v => { app.marks = CHAINS.filter(c => v.includes(c)); store('marks', app.marks) }}>
        {#each CHAINS as chain (chain)}<ToggleGroup.Item value={chain}>{chain}</ToggleGroup.Item>{/each}
      </ToggleGroup.Root>
    </div>
  {/if}
</div>

{#snippet handle(number: number, part: Part, a: number, b: number, label: string, value: number)}
  <div
    class={['group pointer-events-auto absolute touch-none outline-none select-none', part === 'both'
      ? 'hover:bg-foreground/8 focus-visible:ring-ring/50 -top-10 h-10 cursor-grab rounded-t-md focus-visible:ring-3 active:cursor-grabbing'
      : 'inset-y-0 w-3 -translate-x-1/2 cursor-ew-resize pointer-coarse:w-7']}
    style:left="{a}px"
    style:width={part === 'both' ? `${b - a}px` : undefined}
    role="slider"
    tabindex="0"
    aria-label={label}
    aria-valuemin="16"
    aria-valuemax="1007"
    aria-valuenow={value}
    onpointerdown={e => grab(e, number, part)}
    onkeydown={e => nudge(e, number, part)}
  >
    {#if part !== 'both'}
      <i class="absolute inset-y-0 left-1/2 w-0.5 -translate-x-1/2 opacity-40 group-hover:opacity-100 group-focus-visible:opacity-100 group-active:opacity-100" style:background="var(--peak-{number})"></i>
      <i class="group-focus-visible:ring-ring/50 border-background absolute top-1/2 left-1/2 h-7 w-2 -translate-1/2 rounded-full border group-focus-visible:ring-3" style:background="var(--peak-{number})"></i>
    {/if}
  </div>
{/snippet}

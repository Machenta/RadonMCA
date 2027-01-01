<script lang="ts">
  import ArrowLeft from '@lucide/svelte/icons/arrow-left'
  import Printer from '@lucide/svelte/icons/printer'
  import { Button } from '$lib/components/ui/button'
  import * as ToggleGroup from '$lib/components/ui/toggle-group'
  import {
    analyze, centre, compare, count, described, energy, measured, mev, near, rangeSums, rate, runRates, span, title, validRegion, when, type Run,
  } from '$lib/core'
  import { app, read, runLink } from '$lib/state.svelte'
  import Files from '../parts/Files.svelte'
  import ReportChart from '../parts/ReportChart.svelte'

  // Loaded once, so the numbers do not change while the page is read or printed.
  let loaded = $state.raw<{ run: Run; other: Run | null; at: number } | null>(null)
  let missing = $state(false)
  let scale = $state('linear')
  $effect(() => {
    const id = app.chosen, reference = app.reference
    let active = true
    loaded = null
    missing = false
    ;(async () => {
      try {
        const run = await read<Run>('/runs/' + id)
        const other = reference && reference !== id ? await read<Run>('/runs/' + reference).catch(() => null) : null
        if (active) loaded = { run, other: other?.gain === run.gain && other.live_us && run.live_us ? other : null, at: Date.now() }
      } catch { if (active) missing = true }
    })()
    return () => { active = false }
  })

  const run = $derived(loaded?.run)
  const other = $derived(loaded?.other)
  const factor = $derived(run && other ? run.live_us / other.live_us : 0)
  const scaled = $derived(other?.bins.map(n => n * factor))
  const subtracting = $derived(app.comparison === 'subtract')
  const peaks = $derived(app.peaks.filter(validRegion))
  const rows = $derived.by(() => {
    if (!run) return []
    const rates = runRates(rangeSums(run.bins, peaks), run.live_us, peaks)
    return peaks.map((peak, i) => {
      const at = centre(run.bins, peak, peaks)
      return {
        ...peak, ...analyze(run.bins, peak, peaks), at, rate: rates[i],
        kev: at !== null && run.calibration ? energy(run.calibration, at) : null,
        compared: other ? compare(run.bins, other.bins, factor, peak, peaks) : null,
      }
    })
  })
  const details = $derived.by((): [string, string][] => {
    if (!run) return []
    const line = run.calibration
    return [
      ['Started', when(run.started_ms)],
      ['Instrument', `${run.source}, gain ×${run.gain}`],
      ['Live time', span(run.live_us / 1e6)],
      ['Real time', span(run.elapsed_us / 1e6)],
      ['Counts', count(run.accepted)],
      ['Count rate', `${rate(run)} per second`],
      ['Energy calibration', line
        ? `${line.kev_per_channel.toFixed(3)} keV per channel, ${line.offset_kev.toFixed(1)} keV at channel 0, from ${line.points.length === 1 ? '1 point' : `${line.points.length} points`}`
        : 'None'],
      ...described(run),
      ...(run.tags.length ? [['Tags', run.tags.join(', ')] as [string, string]] : []),
      ['Run ID', run.id],
    ]
  })
</script>

<svelte:head><title>{run ? `RadonMCA ${title(run)}` : 'RadonMCA'}</title></svelte:head>

<div class="mx-auto max-w-3xl">
  <div class="mb-5 flex flex-wrap items-center gap-2 print:hidden">
    <Button variant="outline" class="mr-auto" href={runLink({ id: app.chosen })}><ArrowLeft />Analysis</Button>
    <ToggleGroup.Root type="single" variant="outline" class="overflow-hidden rounded-md" aria-label="Count scale" bind:value={() => scale, v => { if (v) scale = v }}>
      <ToggleGroup.Item value="linear">Linear</ToggleGroup.Item>
      <ToggleGroup.Item value="log">Log</ToggleGroup.Item>
    </ToggleGroup.Root>
    <Button disabled={!run} onclick={() => print()}><Printer />Print or save PDF</Button>
  </div>

  {#if run}
    <article class="paper bg-background text-foreground rounded-md border p-4 sm:p-8 print:rounded-none print:border-0 print:p-0">
      <h1 class="break-words">{title(run)}</h1>
      {#if run.running}<p class="text-muted-foreground mt-1 text-sm">Still acquiring. These are the counts at {when(loaded!.at)}.</p>{/if}
      {#if run.notes}<p class="mt-2 text-sm whitespace-pre-wrap">{run.notes}</p>{/if}
      <dl class="mt-4 grid grid-cols-[auto_minmax(0,1fr)] gap-x-6 gap-y-1 text-sm sm:grid-cols-[auto_minmax(0,1fr)_auto_minmax(0,1fr)]">
        {#each details as [label, value] (label)}<dt class="text-muted-foreground">{label}</dt><dd class={['break-words', label === 'Energy calibration' && 'sm:col-span-3']}>{value}</dd>{/each}
      </dl>

      <section class="mt-6 break-inside-avoid">
        <h2>Spectrum</h2>
        {#if scaled}<p class="text-muted-foreground text-sm">{title(other!)} is {subtracting ? 'subtracted' : 'the black line'}, scaled by {+factor.toPrecision(3)} to the same live time.</p>{/if}
        <ReportChart bins={scaled && subtracting ? run.bins.map((n, i) => n - scaled[i]!) : run.bins} other={scaled && !subtracting ? scaled : null}
          calibration={app.axis === 'energy' ? run.calibration : null} line={run.calibration} {peaks} chains={app.marks} log={scale === 'log'} />
      </section>

      {#if peaks.length}
        <section class="mt-6 break-inside-avoid">
          <h2>Peaks</h2>
          <div class="relative overflow-x-auto">
            <table>
              <thead><tr><th>Peak</th><th class="max-sm:hidden">Channels</th><th>Center</th><th class="max-sm:hidden">Gross</th><th class="max-sm:hidden">Baseline</th><th>Net counts</th><th>Net per second</th></tr></thead>
              <tbody>
                {#each rows as r (r.number)}
                  <tr>
                    {@render name(r.number)}<td class="max-sm:hidden">{r.first} to {r.last}</td>
                    <td>{#if r.at === null}No clear peak{:else if r.kev === null}{r.at.toFixed(1)}{:else}{mev(r.kev)} MeV
                      {#each near(r.kev, app.marks) as isotope, j (isotope)}<span class="text-muted-foreground block">{j ? 'or' : 'near'} {isotope}</span>{/each}{/if}</td>
                    <td class="max-sm:hidden">{count(r.gross)}</td><td class="max-sm:hidden">{count(r.background)}</td><td>{count(r.net)} ± {count(r.error)}</td>
                    <td>{r.rate ? measured(r.rate) : 'No live time'}</td>
                  </tr>
                {/each}
              </tbody>
            </table>
          </div>
        </section>
      {/if}

      {#if other && peaks.length}
        <section class="mt-6 break-inside-avoid">
          <h2 class="break-words">Compared with {title(other)}</h2>
          <div class="relative overflow-x-auto">
            <table>
              <thead><tr><th>Peak</th><th>This run</th><th>Other, scaled</th><th>Difference</th></tr></thead>
              <tbody>
                {#each rows as { number, compared: c } (number)}
                  <tr>{@render name(number)}{#each c ? [c.own, c.other, c.difference] : [] as { net, error }, i (i)}<td>{count(net)} ± {count(error)}</td>{/each}</tr>
                {/each}
              </tbody>
            </table>
          </div>
        </section>
      {/if}

      <Files run={run.id} report class="mt-6" />

      <p class="text-muted-foreground mt-6 text-xs">
        Net counts are what is above a straight baseline through 16 channels on each side of a peak. Peaks less than 16 channels apart share one baseline, taken outside the whole group. The ± is one standard deviation from counting statistics.
        Nearby isotopes are a hint from energy alone. Results are not calibrated to activity or concentration.
        Made with RadonMCA{app.info ? ` ${app.info.version}` : ''} on {when(loaded!.at)}.
      </p>
    </article>
  {:else if missing}
    <p class="text-muted-foreground">This run could not be loaded. It may have been deleted.</p>
  {/if}
</div>

{#snippet name(number: number)}
  <th scope="row"><i class="mr-2 inline-block size-3 rounded-sm align-[-1px]" style:background="var(--peak-{number})"></i>{number}</th>
{/snippet}

<style>
  table { margin-top: .5rem; width: 100%; font-size: .8125rem; text-align: right }
  tr { border-bottom: 1px solid var(--border) }
  th, td { padding: .4rem 0 .4rem .75rem; white-space: nowrap; vertical-align: top }
  th:first-child { padding-left: 0; text-align: left }
  thead th { color: var(--muted-foreground); font-weight: 400 }
</style>

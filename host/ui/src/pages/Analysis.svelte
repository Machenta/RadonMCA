<script lang="ts">
  import Download from '@lucide/svelte/icons/download'
  import Trash from '@lucide/svelte/icons/trash-2'
  import * as Alert from '$lib/components/ui/alert-dialog'
  import { Badge } from '$lib/components/ui/badge'
  import { Button, buttonVariants } from '$lib/components/ui/button'
  import { Input } from '$lib/components/ui/input'
  import * as Select from '$lib/components/ui/native-select'
  import { analyze, centre, count, energy, mev, historyRanges, peakRates, title, validRegion, when, type Region, type Run } from '$lib/core'
  import { app, read, runLink, store } from '$lib/state.svelte'
  import Calibrate from '../parts/Calibrate.svelte'
  import EditRun from '../parts/EditRun.svelte'
  import { history } from '../parts/history.svelte'
  import Readings from '../parts/Readings.svelte'
  import Spectrum from '../parts/Spectrum.svelte'
  import TimeChart from '../parts/TimeChart.svelte'

  let saved = $state.raw<Run | null>(null)
  let missing = $state(false)
  const id = $derived(app.chosen || app.current?.id || '')
  const live = $derived(id === app.current?.id)
  const run = $derived(live ? app.current : saved?.id === id ? saved : null)
  const others = $derived(app.runs.filter(r => r.id !== app.current?.id))

  async function load(wanted: string) {
    missing = false
    try {
      const next = await read<Run>('/runs/' + wanted)
      if (wanted === id) saved = next
    } catch { if (wanted === id) missing = true }
  }
  $effect(() => { if (id && !live) load(id) })

  const peaks = $derived(app.regions.map(r => run && validRegion(r) ? { ...analyze(run.bins, r), centre: centre(run.bins, r) } : null))
  // The graph follows the last valid regions while a number is being typed.
  let regions = $state.raw<Region[]>([])
  $effect(() => {
    const next = $state.snapshot(app.regions)
    if (!next.every(validRegion)) return
    store('regions', next)
    const timer = setTimeout(() => (regions = next), regions.length ? 400 : 0)
    return () => clearTimeout(timer)
  })
  const over = history(() => run && regions.length ? { id: run.id, growing: live && run.running, ranges: historyRanges(regions) } : null)
  const lines = $derived(regions.map((_, i) => ({
    label: `Peak ${i + 1}`,
    color: `--peak-${i + 1}`,
    values: peakRates(over.points, regions, i),
  })))

  async function remove(r: Run) {
    if (await app.change('/runs/' + r.id, 'DELETE', undefined, 'Run deleted')) {
      app.refresh()
      location.hash = '#/runs'
    }
  }
</script>

<header class="flex flex-wrap items-center gap-2">
  <h1 class="sr-only">Analysis</h1>
  <Select.Root class="mr-auto w-full max-w-md font-medium" aria-label="Run to analyze" value={id}
    onchange={e => (location.hash = runLink({ id: e.currentTarget.value }))}>
    {#if app.current}<option value={app.current.id}>{title(app.current)} (on the detector)</option>{/if}
    {#each others as r (r.id)}<option value={r.id}>{title(r)}</option>{/each}
    {#if !run}<option value={id} disabled>{id ? 'Unknown run' : 'No runs yet'}</option>{/if}
  </Select.Root>
  {#if run}
    <EditRun {run} onsaved={() => { if (!live) load(id) }} />
    <Calibrate {run} centres={peaks.map(p => p?.centre ?? null)} onsaved={() => { if (!live) load(id) }} />
    <Button variant="outline" href="/api/runs/{run.id}/csv" download><Download />Export CSV</Button>
    {#if !live}
      <Alert.Root>
        <Alert.Trigger class={buttonVariants({ variant: 'outline', size: 'icon' })} aria-label="Delete run"><Trash /></Alert.Trigger>
        <Alert.Content>
          <Alert.Header>
            <Alert.Title>Delete this run?</Alert.Title>
            <Alert.Description>{title(run)} has {count(run.accepted)} counts. Deleting it can't be undone.</Alert.Description>
          </Alert.Header>
          <Alert.Footer>
            <Alert.Cancel>Keep run</Alert.Cancel>
            <Alert.Action onclick={() => remove(run)}>Delete run</Alert.Action>
          </Alert.Footer>
        </Alert.Content>
      </Alert.Root>
    {/if}
  {/if}
</header>

{#if run}
  <div class="text-muted-foreground mt-3 flex flex-wrap items-center gap-2 text-sm">
    <span>Started {when(run.started_ms)} on {run.source} at gain ×{run.gain}.
      {#if run.calibration}Calibrated at {run.calibration.kev_per_channel.toFixed(2)} keV per channel.{:else}Not energy calibrated.{/if}</span>
    {#each run.tags as t (t)}<Badge variant="secondary">{t}</Badge>{/each}
  </div>
  {#if run.notes}<p class="mt-2 max-w-prose text-sm whitespace-pre-wrap">{run.notes}</p>{/if}

  <div class="mt-5"><Spectrum bins={run.bins} regions={app.regions} calibration={run.calibration} class="h-[clamp(280px,42vh,520px)]" /></div>

  <section class="mt-6">
    <h2>Peaks</h2>
    <div class="-mx-1 overflow-x-auto px-1">
      <table class="mt-2 w-full text-right text-sm [&_td]:py-2 [&_td]:pl-3 [&_th]:py-2 [&_th]:pl-3 [&_th:first-child]:pl-0 [&_tr]:border-b">
        <thead class="text-muted-foreground"><tr>
          <th class="text-left font-normal">Peak</th><th class="font-normal">First channel</th><th class="font-normal">Last channel</th>
          <th class="font-normal">Center</th>
          <th class="font-normal">Gross</th><th class="font-normal">Background</th><th class="font-normal">Net counts</th>
        </tr></thead>
        <tbody>
          {#each peaks as peak, i (i)}
            <tr>
              <th scope="row" class="text-left font-medium whitespace-nowrap">
                <i class="mr-2 inline-block size-3 rounded-sm" style:background="var(--peak-{i + 1})"></i>{i + 1}
              </th>
              {#each ['first', 'last'] as const as edge (edge)}
                <td><Input class="ml-auto w-20 text-right" type="number" min="16" max="1007" aria-invalid={!peak}
                  aria-label="Peak {i + 1} {edge} channel" bind:value={app.regions[i]![edge]} /></td>
              {/each}
              {#if peak}
                <td class="whitespace-nowrap">
                  {#if peak.centre === null}<span class="text-muted-foreground">No clear peak</span>
                  {:else if run.calibration}{mev(energy(run.calibration, peak.centre))} MeV
                  {:else}{peak.centre.toFixed(1)}{/if}
                </td>
                <td>{count(peak.gross)}</td><td>{count(peak.background)}</td>
                <td class="font-semibold whitespace-nowrap">{count(peak.net)} <span class="text-muted-foreground font-normal">± {count(peak.error)}</span></td>
              {:else}
                <td colspan="4" class="text-destructive">Use channels 16 to 1007, first before last</td>
              {/if}
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
    <p class="text-muted-foreground mt-2 text-sm">
      Background is a straight line fitted to 16 channels on each side. The ± is one standard deviation. Results are not calibrated to activity or concentration.
    </p>
  </section>

  <section class="mt-8">
    <h2 class="mb-2">Net counts per second over time</h2>
    <TimeChart points={over.points} {lines} class="h-56" />
  </section>
  <div class="mt-8"><Readings {run} /></div>
{:else if missing}
  <p class="text-muted-foreground mt-8">This run no longer exists. Choose another one above.</p>
{:else if !id}
  <p class="text-muted-foreground mt-8">Runs appear here once the detector has recorded some counts.</p>
{/if}

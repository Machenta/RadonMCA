<script lang="ts">
  import Square from '@lucide/svelte/icons/square'
  import { Button } from '$lib/components/ui/button'
  import { count, part, progress, title } from '$lib/core'
  import { app, runLink } from '$lib/state.svelte'
  import EditRun from '../parts/EditRun.svelte'
  import { history } from '../parts/history.svelte'
  import NewRun from '../parts/NewRun.svelte'
  import Readings from '../parts/Readings.svelte'
  import Spectrum from '../parts/Spectrum.svelte'
  import TimeChart from '../parts/TimeChart.svelte'

  const run = $derived(app.current)
  const series = $derived(app.live?.series ?? null)
  const goal = $derived(run && progress(run))
  const over = history(() => run && { id: run.id, growing: run.running, ranges: '' })
  const lines = $derived([{
    label: 'Counts per second',
    color: '--spectrum',
    values: over.points.map(p => p.live_us ? p.total / p.live_us * 1e6 : null),
  }])
</script>

{#if run}
  <header class="flex flex-wrap items-center gap-2">
    <h1 class="mr-auto min-w-0 break-words">{title(run)}</h1>
    <EditRun {run} />
    {#if (app.ready && run.running) || series}
      <Button variant="outline" onclick={app.stop}><Square />{series && series.total !== 1 ? 'Stop all runs' : 'Stop'}</Button>
    {/if}
    <NewRun />
  </header>

  {#if series && !series.run}
    <p class="text-muted-foreground mt-3 text-sm" role="status">
      {app.ready ? 'Starting' : 'Waiting for the detector to start'} run {part({ ...series, index: series.index + 1 })}
    </p>
  {:else if goal}
    <div class="mt-3">
      <div class="bg-muted h-1.5 overflow-hidden rounded-full" role="progressbar" aria-label="Run progress"
        aria-valuemin="0" aria-valuemax="100" aria-valuenow={Math.floor(goal.fraction * 100)}>
        <div class="bg-primary h-full" style:width="{goal.fraction * 100}%"></div>
      </div>
      <p class="text-muted-foreground mt-1.5 text-sm">{goal.text}</p>
    </div>
  {/if}

  <div class="mt-5"><Spectrum bins={run.bins} regions={app.regions} calibration={run.calibration} class="h-[clamp(300px,52vh,620px)]" /></div>
  <div class="mt-5"><Readings {run} /></div>

  <section class="mt-8">
    <h2 class="mb-2">Count rate over time</h2>
    <TimeChart points={over.points} {lines} class="h-44" />
  </section>

  <p class="text-muted-foreground mt-6 text-sm">
    {count(run.rejected)} pulses were rejected as clipped or too long.
    {#if run.restarts}<strong class="text-warning font-medium">Sampling was interrupted {count(run.restarts)} times.</strong>{/if}
    <a class="text-primary underline-offset-4 hover:underline" href={runLink(run)}>Analyze this run</a>
  </p>
{:else}
  <div class="grid min-h-[70vh] place-content-center text-center">
    <h1>{app.online ? 'Connect the detector' : 'Connecting to the host'}</h1>
    <p class="text-muted-foreground mt-2 max-w-sm">
      {app.online ? 'Plug the Pico into this host by USB. Its spectrum appears here by itself.' : 'This page reconnects by itself once the RadonMCA program is running.'}
    </p>
  </div>
{/if}

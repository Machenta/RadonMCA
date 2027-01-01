<script lang="ts">
  import ChevronDown from '@lucide/svelte/icons/chevron-down'
  import Download from '@lucide/svelte/icons/download'
  import FileText from '@lucide/svelte/icons/file-text'
  import Plus from '@lucide/svelte/icons/plus'
  import Trash from '@lucide/svelte/icons/trash-2'
  import X from '@lucide/svelte/icons/x'
  import * as Alert from '$lib/components/ui/alert-dialog'
  import { Badge } from '$lib/components/ui/badge'
  import { Button, buttonVariants } from '$lib/components/ui/button'
  import * as Menu from '$lib/components/ui/dropdown-menu'
  import { Input } from '$lib/components/ui/input'
  import { Label } from '$lib/components/ui/label'
  import * as Select from '$lib/components/ui/native-select'
  import * as ToggleGroup from '$lib/components/ui/toggle-group'
  import { analyze, centre, compare, count, described, energy, MAX_PEAKS, mev, near, peakRates, title, validRegion, when, type Peak, type Run } from '$lib/core'
  import { app, read, runLink, store } from '$lib/state.svelte'
  import Calibrate from '../parts/Calibrate.svelte'
  import EditRun from '../parts/EditRun.svelte'
  import Files from '../parts/Files.svelte'
  import { history } from '../parts/history.svelte'
  import Readings from '../parts/Readings.svelte'
  import Spectrum from '../parts/Spectrum.svelte'
  import TimeChart from '../parts/TimeChart.svelte'

  let saved = $state.raw<Run | null>(null)
  let missing = $state(false)
  let adding = $state(false)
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

  // Channels only line up between runs at the same gain.
  const comparable = $derived(app.runs.filter(r => r.id !== id && r.gain === run?.gain))
  const reference = $derived(comparable.some(r => r.id === app.reference) ? app.reference : '')
  const mismatch = $derived(app.runs.find(r => r.id === app.reference && r.id !== id && r.gain !== run?.gain))
  const onDetector = $derived(reference !== '' && reference === app.current?.id)
  let loaded = $state.raw<Run | null>(null)
  $effect(() => {
    const wanted = reference
    if (!wanted || onDetector || !app.online) return
    read<Run>('/runs/' + wanted).then(r => { if (wanted === reference) loaded = r }, () => { /* retried on reconnect */ })
  })
  const other = $derived(onDetector ? app.current : loaded?.id === reference ? loaded : null)
  const factor = $derived(run && other?.live_us ? run.live_us / other.live_us : 0)
  const scaled = $derived(other && factor ? { name: title(other), bins: other.bins.map(n => n * factor) } : null)
  const subtracting = $derived(scaled !== null && app.comparison === 'subtract')
  const shownBins = $derived(run && scaled && subtracting ? run.bins.map((n, i) => n - scaled.bins[i]!) : run?.bins ?? [])
  const valid = $derived(app.peaks.filter(validRegion))
  const compared = $derived(run && other && factor
    ? valid.map(r => ({ number: r.number, ...compare(run.bins, other.bins, factor, r, valid) })) : [])

  const results = $derived(app.peaks.map(r => run && validRegion(r) ? { ...analyze(run.bins, r, valid), centre: centre(run.bins, r, valid) } : null))
  const rows = $derived(app.peaks.map(({ number }, i) => ({ number, peak: results[i] })))
  // The graph waits for a pause in dragging or typing.
  let settled = $state.raw<Peak[]>([])
  $effect(() => {
    const next = $state.snapshot(app.peaks)
    if (!next.every(validRegion)) return
    const timer = setTimeout(() => (settled = next), settled.length ? 400 : 0)
    return () => clearTimeout(timer)
  })
  const over = history(() => run && settled.length ? { id: run.id, growing: live && run.running, peaks: settled } : null)
  const lines = $derived(over.peaks.map(({ number }, i) => ({
    label: `Peak ${number}`,
    color: `--peak-${number}`,
    values: peakRates(over.points, over.peaks, i),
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
    <Calibrate {run} centres={results.map(p => p?.centre ?? null)} onsaved={() => { if (!live) load(id) }} />
    <Button variant="outline" href="#/report/{run.id}"><FileText />Report</Button>
    <Menu.Root>
      <Menu.Trigger class={buttonVariants({ variant: 'outline' })}><Download />Export<ChevronDown /></Menu.Trigger>
      <Menu.Content align="end" collisionPadding={16} class="w-72">
        {@render file('csv', 'CSV', 'Counts per channel, for spreadsheets')}
        {@render file('spe', 'SPE', 'For most spectrum software')}
        {@render file('n42', 'N42', run.calibration ? 'The ANSI/IEEE standard, as XML' : 'Needs an energy calibration first', !run.calibration)}
      </Menu.Content>
    </Menu.Root>
    {#if !live}
      <Alert.Root>
        <Alert.Trigger class={buttonVariants({ variant: 'outline', size: 'icon' })} aria-label="Delete run"><Trash /></Alert.Trigger>
        <Alert.Content>
          <Alert.Header>
            <Alert.Title>Delete this run?</Alert.Title>
            <Alert.Description>{title(run)} has {count(run.accepted)} counts. Its photos and files are deleted too. This can't be undone.</Alert.Description>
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
  {#if described(run).length}
    <dl class="mt-2 flex flex-wrap gap-x-6 gap-y-1 text-sm">
      {#each described(run) as [label, text] (label)}<div class="min-w-0 break-words"><dt class="text-muted-foreground inline">{label}</dt> <dd class="inline">{text}</dd></div>{/each}
    </dl>
  {/if}
  {#if run.notes}<p class="mt-2 max-w-prose text-sm whitespace-pre-wrap">{run.notes}</p>{/if}
  <Files run={run.id} class="mt-3" />

  <div class="mt-5 flex flex-wrap items-center gap-2">
    <Label for="reference">Compare with</Label>
    <Select.Root id="reference" class="w-full max-w-xs" bind:value={() => reference, v => { app.reference = v; store('reference', v) }}>
      <option value="">No other run</option>
      {#each comparable as r (r.id)}<option value={r.id}>{title(r)}{r.id === app.current?.id ? ' (on the detector)' : ''}</option>{/each}
    </Select.Root>
    {#if scaled}
      <ToggleGroup.Root type="single" variant="outline" size="sm" class="overflow-hidden rounded-md" aria-label="Show the other run as"
        bind:value={() => app.comparison, v => { if (v) { app.comparison = v; store('comparison', v) } }}>
        <ToggleGroup.Item value="overlay">Overlay</ToggleGroup.Item>
        <ToggleGroup.Item value="subtract">Subtract</ToggleGroup.Item>
      </ToggleGroup.Root>
      <span class="text-muted-foreground text-sm">{subtracting ? 'Subtracted after scaling' : 'Scaled'} by {+factor.toPrecision(3)} to match live time</span>
    {:else if mismatch}
      <span class="text-muted-foreground text-sm">{title(mismatch)} is not compared because it used gain ×{mismatch.gain}</span>
    {/if}
  </div>

  <div class="mt-4"><Spectrum bins={shownBins} other={subtracting ? null : scaled} bind:adding calibration={run.calibration} class="h-[clamp(280px,42vh,520px)]" /></div>

  <section class="mt-6">
    <div class="flex items-center justify-between">
      <h2>Peaks</h2>
      <Button variant="outline" size="sm" disabled={adding || app.peaks.length >= MAX_PEAKS} onclick={() => (adding = true)}><Plus />Add peak</Button>
    </div>
    {#if app.peaks.length}
    <div class="relative -mx-1 overflow-x-auto px-1">
      <table class="mt-2 w-full text-right text-sm [&_td]:py-2 [&_td]:pl-1.5 sm:[&_td]:pl-3 [&_th]:py-2 [&_th]:pl-1.5 sm:[&_th]:pl-3 [&_th:first-child]:pl-0 [&_tr]:border-b">
        <thead class="text-muted-foreground"><tr>
          <th class="text-left font-normal">Peak</th><th class="font-normal">First<span class="max-sm:sr-only">{' '}channel</span></th><th class="font-normal">Last<span class="max-sm:sr-only">{' '}channel</span></th>
          <th class="font-normal">Center</th>
          <th class="font-normal max-sm:hidden">Gross</th><th class="font-normal max-sm:hidden">Baseline</th><th class="font-normal">Net<span class="max-sm:sr-only">{' '}counts</span></th><th><span class="sr-only">Remove</span></th>
        </tr></thead>
        <tbody>
          {#each rows as { number, peak }, i (number)}
            <tr>
              <th scope="row" class="text-left font-medium whitespace-nowrap">
                <i class="mr-1.5 inline-block size-3 sm:mr-2 rounded-sm" style:background="var(--peak-{number})"></i>{number}
              </th>
              {#each ['first', 'last'] as const as edge (edge)}
                <td><Input class="ml-auto w-20 text-right max-sm:w-14 max-sm:[appearance:textfield] max-sm:px-1.5" type="number" min="16" max="1007" aria-invalid={!peak}
                  aria-label="Peak {number} {edge} channel" bind:value={app.peaks[i]![edge]} /></td>
              {/each}
              {#if peak}
                <td class="whitespace-nowrap">
                  {#if peak.centre === null}<span class="text-muted-foreground">No clear peak</span>
                  {:else if run.calibration}{@render position(energy(run.calibration, peak.centre))}
                  {:else}{peak.centre.toFixed(1)}{/if}
                </td>
                <td class="max-sm:hidden">{count(peak.gross)}</td><td class="max-sm:hidden">{count(peak.background)}</td>
                <td class="font-semibold whitespace-nowrap">{count(peak.net)} <span class="text-muted-foreground font-normal max-sm:block">± {count(peak.error)}</span></td>
              {:else}
                <td colspan="4" class="text-destructive">Use channels 16 to 1007, first before last</td>
              {/if}
              <td class="w-9"><Button variant="ghost" size="icon-sm" aria-label="Remove peak {number}"
                onclick={() => (app.peaks = app.peaks.filter(p => p.number !== number))}><X /></Button></td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
    <p class="text-muted-foreground mt-2 text-sm">
      The baseline is a straight line through 16 channels on each side. Peaks less than 16 channels apart share one baseline, taken outside the whole group. The ± is one standard deviation. Results are not calibrated to activity or concentration.
    </p>
    {:else}
      <p class="text-muted-foreground mt-2 text-sm">No peaks marked. Add one to count what is above its baseline.</p>
    {/if}
  </section>

  {#if scaled && compared.length}
    <section class="mt-8">
      <h2 class="break-words">Compared with {scaled.name}</h2>
      <table class="mt-2 w-full text-right text-sm [&_td]:py-2 [&_td]:pl-3 [&_th]:py-2 [&_th]:pl-3 [&_th:first-child]:pl-0 [&_tr]:border-b">
        <thead class="text-muted-foreground"><tr>
          <th class="text-left font-normal">Peak</th><th class="font-normal">This run</th><th class="font-normal">Other, scaled</th><th class="font-normal">Difference</th>
        </tr></thead>
        <tbody>
          {#each compared as { number, own, other, difference } (number)}
            <tr>
              <th scope="row" class="text-left font-medium whitespace-nowrap">
                <i class="mr-2 inline-block size-3 rounded-sm" style:background="var(--peak-{number})"></i>{number}
              </th>
              {@render counts(own)}{@render counts(other)}{@render counts(difference, true)}
            </tr>
          {/each}
        </tbody>
      </table>
      <p class="text-muted-foreground mt-2 text-sm">Net counts over this run's live time. A difference under about twice its ± can easily be chance.</p>
    </section>
  {/if}

  {#if app.peaks.length}
    <section class="mt-8">
      <h2 class="mb-2">Net counts per second over time</h2>
      <TimeChart points={over.points} {lines} class="h-56" />
    </section>
  {/if}
  <div class="mt-8"><Readings {run} /></div>
{:else if missing}
  <p class="text-muted-foreground mt-8">This run no longer exists. Choose another one above.</p>
{:else if !id}
  <p class="text-muted-foreground mt-8">Runs appear here once the detector has recorded some counts.</p>
{/if}

{#snippet counts({ net, error }: { net: number; error: number }, strong = false)}
  <td class="whitespace-nowrap"><span class={strong ? 'font-semibold' : ''}>{count(net)}</span> <span class="text-muted-foreground max-sm:block">± {count(error)}</span></td>
{/snippet}

{#snippet position(kev: number)}
  {mev(kev)} MeV
  {#each near(kev, app.marks) as name, i (name)}<span class="text-muted-foreground max-sm:block">{' '}{i ? 'or' : 'near'} {name}</span>{/each}
{/snippet}

{#snippet file(kind: string, name: string, description: string, disabled = false)}
  <Menu.Item {disabled}>
    {#snippet child({ props })}
      <a {...props} href={disabled ? undefined : `/api/runs/${run!.id}/${kind}`} download>
        <span><span class="font-medium">{name}</span><span class="text-muted-foreground block">{description}</span></span>
      </a>
    {/snippet}
  </Menu.Item>
{/snippet}

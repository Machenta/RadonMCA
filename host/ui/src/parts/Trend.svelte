<script lang="ts">
  import * as ToggleGroup from '$lib/components/ui/toggle-group'
  import { historyRanges, measured, rangeSums, runRates, span, title, validRegion, type Peak, type Summary } from '$lib/core'
  import { app, read, runLink } from '$lib/state.svelte'
  import TrendChart, { type Entry } from './TrendChart.svelte'

  /** `runs` are newest first. */
  let { runs }: { runs: Summary[] } = $props()

  // Peaks are channel ranges, which mean something else at another gain.
  const gains = $derived([...new Set(runs.map(r => r.gain))].sort((a, b) => a - b))
  let wanted = $state(0)
  const gain = $derived(gains.includes(wanted) ? wanted : runs[0]?.gain)

  // The peaks travel with their counts, so the two always match.
  let loaded = $state.raw({ peaks: [] as Peak[], sums: new Map<string, number[]>() })
  let failed = $state(false)
  const key = $derived(JSON.stringify([app.peaks.filter(validRegion), app.runs.map(r => r.id), app.online]))
  $effect(() => {
    const [peaks]: [Peak[]] = JSON.parse(key)
    if (!peaks.length) return
    let active = true
    read<(Summary & { ranges: number[] })[]>('/runs?ranges=' + historyRanges(peaks)).then(list => {
      if (!active) return
      loaded = { peaks, sums: new Map(list.map(r => [r.id, r.ranges])) }
      failed = false
    }, () => { if (active) failed = true })
    return () => { active = false }
  })

  const entries = $derived(runs.filter(r => r.gain === gain).flatMap((run): Entry[] => {
    const sums = run.id === app.current?.id ? rangeSums(app.current.bins, loaded.peaks) : loaded.sums.get(run.id)
    return sums && loaded.peaks.length ? [{ run, peaks: runRates(sums, run.live_us, loaded.peaks) }] : []
  }))
  const numbers = $derived(loaded.peaks.map(p => p.number))
</script>

{#if gains.length > 1}
  <ToggleGroup.Root type="single" variant="outline" size="sm" class="mt-4 overflow-hidden rounded-md" aria-label="Gain"
    bind:value={() => String(gain), v => { if (v) wanted = +v }}>
    {#each gains as g (g)}<ToggleGroup.Item value={String(g)}>Gain ×{g}</ToggleGroup.Item>{/each}
  </ToggleGroup.Root>
{/if}

{#if !app.peaks.some(validRegion)}
  <p class="text-muted-foreground mt-6">Add a peak in <a class="text-primary underline" href="#/analysis">Analysis</a> to follow it from run to run.</p>
{:else if failed && !entries.length}
  <p class="text-muted-foreground mt-6">The counts could not be loaded. They will be tried again when the host is back.</p>
{:else if entries.length}
  <h2 class="mt-6 mb-2">Net counts per second in each run</h2>
  {#if entries.length > 1}<TrendChart entries={[...entries].reverse()} {numbers} class="h-[clamp(240px,38vh,420px)]" />
  {:else}<p class="text-muted-foreground text-sm">The graph needs at least two of these runs.</p>{/if}
  <p class="text-muted-foreground mt-2 text-sm">
    Each run is placed at its start. Bars and ± are one standard deviation. Change the peaks in <a class="text-primary underline" href="#/analysis">Analysis</a>.
  </p>
  <div class="relative mt-4 overflow-x-auto">
    <table class="w-full text-right text-sm [&_td]:py-2.5 [&_td]:pl-4 [&_th]:py-2.5 [&_th]:pl-4 [&_th:first-child]:pl-0 [&_tr]:border-b">
      <thead class="text-muted-foreground"><tr>
        <th class="text-left font-normal">Run</th><th class="font-normal max-sm:hidden">Live time</th>
        {#each numbers as n (n)}
          <th class="font-normal whitespace-nowrap"><i class="mr-1.5 inline-block size-2.5 rounded-full" style:background="var(--peak-{n})"></i>Peak {n}</th>
        {/each}
      </tr></thead>
      <tbody>
        {#each entries as { run, peaks } (run.id)}
          <tr>
            <th scope="row" class="min-w-32 text-left font-medium break-words"><a class="hover:underline" href={runLink(run)}>{title(run)}</a></th>
            <td class="text-muted-foreground whitespace-nowrap max-sm:hidden">{span(run.live_us / 1e6)}</td>
            {#each peaks as p, i (i)}<td class="whitespace-nowrap">{p ? measured(p) : 'No live time'}</td>{/each}
          </tr>
        {/each}
      </tbody>
    </table>
  </div>
{/if}

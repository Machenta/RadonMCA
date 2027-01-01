<script lang="ts">
  import { Badge } from '$lib/components/ui/badge'
  import { Button } from '$lib/components/ui/button'
  import { Input } from '$lib/components/ui/input'
  import { count, rate, search, span, title, when } from '$lib/core'
  import * as ToggleGroup from '$lib/components/ui/toggle-group'
  import { app, runLink, store, stored } from '$lib/state.svelte'
  import Trend from '../parts/Trend.svelte'

  let text = $state(''), tag = $state('')
  let view = $state(stored('runs', (v): v is string => v === 'list' || v === 'trend', 'list'))
  const tags = $derived([...new Set(app.runs.flatMap(r => r.tags))].sort())
  const found = $derived(search(app.runs, text, tags.includes(tag) ? tag : ''))
  // Long lists are slow to build, above all on phones.
  const STEP = 100
  let limit = $state(STEP)
  $effect(() => { app.refresh() })
</script>

<div class="flex min-h-8 items-center justify-between">
  <h1>Runs</h1>
  {#if app.runs.length}
    <ToggleGroup.Root type="single" variant="outline" size="sm" class="overflow-hidden rounded-md" aria-label="Show runs as"
      bind:value={() => view, v => { if (v) { view = v; store('runs', v) } }}>
      <ToggleGroup.Item value="list">List</ToggleGroup.Item>
      <ToggleGroup.Item value="trend">Trend</ToggleGroup.Item>
    </ToggleGroup.Root>
  {/if}
</div>
{#if app.runs.length}
  <div class="mt-4 flex flex-wrap items-center gap-2">
    <Input type="search" class="w-full sm:w-72" aria-label="Search runs" placeholder="Search all details" bind:value={text} />
    {#each tags as t (t)}
      <Button size="sm" variant={tag === t ? 'default' : 'outline'} aria-pressed={tag === t} onclick={() => (tag = tag === t ? '' : t)}>{t}</Button>
    {/each}
  </div>
  {#if view === 'trend' && found.length}
    <Trend runs={found} />
  {:else}
  <ul class="mt-4 border-t">
    {#each found.slice(0, limit) as r (r.id)}
      <li class="border-b">
        <a href={runLink(r)} class="hover:bg-muted focus-visible:ring-ring/50 -mx-3 grid gap-x-6 gap-y-1 rounded-md px-3 py-3 outline-none focus-visible:ring-3 sm:grid-cols-[minmax(0,1fr)_7rem_8rem_7rem] sm:items-center">
          <span class="min-w-0">
            <span class="flex flex-wrap items-center gap-2 font-medium break-words">
              {title(r)}
              {#if r.id === app.current?.id && app.current.running}<span class="text-good text-sm font-normal">Acquiring</span>{/if}
              {#each r.tags as t (t)}<Badge variant="secondary">{t}</Badge>{/each}
            </span>
            <span class="text-muted-foreground block truncate text-sm">{[r.name ? when(r.started_ms) : r.source, r.location, r.sample, r.notes].filter(Boolean).join(' · ')}</span>
          </span>
          <span class="text-muted-foreground flex gap-4 text-sm sm:contents sm:text-right">
            <span>{span(r.elapsed_us / 1e6)}</span>
            <span class="text-foreground">{count(r.accepted)} counts</span>
            <span>{rate(r)} per s</span>
          </span>
        </a>
      </li>
    {:else}
      <li class="text-muted-foreground py-10 text-center">No runs match. Try fewer words or another tag.</li>
    {/each}
  </ul>
  {#if found.length > limit}
    <div class="mt-4 flex items-center justify-between gap-4">
      <p class="text-muted-foreground text-sm">Showing {count(limit)} of {count(found.length)} runs</p>
      <Button variant="outline" onclick={() => (limit += STEP)}>Show more</Button>
    </div>
  {/if}
  {/if}
{:else}
  <p class="text-muted-foreground mt-3">Every run is saved here as soon as it has counts.</p>
{/if}

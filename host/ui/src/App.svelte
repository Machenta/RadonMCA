<script lang="ts">
  import Activity from '@lucide/svelte/icons/activity'
  import ChartArea from '@lucide/svelte/icons/chart-area'
  import FolderOpen from '@lucide/svelte/icons/folder-open'
  import Settings from '@lucide/svelte/icons/settings-2'
  import { ModeWatcher } from 'mode-watcher'
  import { onMount } from 'svelte'
  import { Toaster } from '$lib/components/ui/sonner'
  import { validRegion } from '$lib/core'
  import { app, store, type Page } from '$lib/state.svelte'
  import Analysis from './pages/Analysis.svelte'
  import Live from './pages/Live.svelte'
  import Report from './pages/Report.svelte'
  import Runs from './pages/Runs.svelte'
  import Setup from './pages/Setup.svelte'

  const nav: { page: Page; label: string; icon: typeof Activity }[] = [
    { page: 'live', label: 'Live', icon: Activity },
    { page: 'runs', label: 'Runs', icon: FolderOpen },
    { page: 'analysis', label: 'Analysis', icon: ChartArea },
    { page: 'setup', label: 'Setup', icon: Settings },
  ]
  // Half-typed channel numbers are not worth remembering.
  $effect(() => { if (app.peaks.every(validRegion)) store('regions', app.peaks) })
  onMount(() => { app.route(); return app.connect() })
</script>

<svelte:window onhashchange={app.route} />
<ModeWatcher />
<Toaster position="top-center" />

<div class="print:block md:grid md:min-h-dvh md:grid-cols-[13rem_minmax(0,1fr)]">
  <aside class="bg-sidebar flex print:hidden items-center justify-between px-4 py-3 md:sticky md:top-0 md:h-dvh md:flex-col md:items-stretch md:justify-start md:border-r md:p-4">
    <a href="#/live" class="flex items-center gap-2.5 text-lg font-semibold tracking-tight md:px-2 md:py-1">
      <img src="/icon.svg" alt="" class="size-7" />RadonMCA
    </a>
    <nav aria-label="Main" class="bg-sidebar fixed inset-x-0 bottom-0 z-20 flex border-t pb-[env(safe-area-inset-bottom)] md:static md:mt-6 md:flex-col md:gap-1 md:border-0 md:p-0">
      {#each nav as { page, label, icon: Icon } (page)}
        <a href="#/{page}" aria-current={app.page === page || (page === 'analysis' && app.page === 'report') ? 'page' : undefined}
          class="text-muted-foreground hover:text-foreground focus-visible:ring-ring/50 aria-[current]:text-primary md:aria-[current]:bg-background md:aria-[current]:text-foreground flex flex-1 flex-col items-center gap-1 rounded-md py-2.5 text-xs font-medium outline-none focus-visible:ring-3 md:flex-row md:gap-3 md:px-3 md:py-2 md:text-sm md:aria-[current]:shadow-xs">
          <Icon class="size-5 md:size-4.5" />{label}
        </a>
      {/each}
    </nav>
    <p role="status" class={['flex items-center gap-2 text-sm font-medium md:mt-auto md:px-2',
      { good: 'text-good', idle: 'text-muted-foreground', bad: 'text-warning' }[app.status.tone]]}>
      <i class={['size-2 rounded-full border-2 border-current', app.status.tone === 'good' && 'bg-current']}></i>{app.status.text}
    </p>
  </aside>
  <main class="mx-auto w-full max-w-[1500px] px-4 pt-5 pb-28 md:px-8 md:py-7 print:max-w-none print:p-0">
    {#if app.live?.storage_error}
      <p role="alert" class="print:hidden border-warning text-warning mb-5 rounded-md border px-4 py-2.5">Runs are not being saved: {app.live.storage_error}</p>
    {/if}
    {#if app.page === 'live'}<Live />
    {:else if app.page === 'runs'}<Runs />
    {:else if app.page === 'analysis'}<Analysis />
    {:else if app.page === 'report'}<Report />
    {:else}<Setup />{/if}
  </main>
</div>

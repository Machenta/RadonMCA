<script lang="ts">
  import Flask from '@lucide/svelte/icons/flask-conical'
  import Bench from './pages/Bench.svelte'
  import Activity from '@lucide/svelte/icons/activity'
  import ChartArea from '@lucide/svelte/icons/chart-area'
  import FolderOpen from '@lucide/svelte/icons/folder-open'
  import PanelClose from '@lucide/svelte/icons/panel-left-close'
  import PanelOpen from '@lucide/svelte/icons/panel-left-open'
  import Settings from '@lucide/svelte/icons/settings-2'
  import { ModeWatcher } from 'mode-watcher'
  import { onMount, untrack } from 'svelte'
  import { Toaster } from '$lib/components/ui/sonner'
  import { journal } from '$lib/journal.svelte'
  import { app, store, stored, type Page } from '$lib/state.svelte'
  import Analysis from './pages/Analysis.svelte'
  import Live from './pages/Live.svelte'
  import Report from './pages/Report.svelte'
  import Runs from './pages/Runs.svelte'
  import Setup from './pages/Setup.svelte'

  const nav: { page: Page; label: string; icon: typeof Activity }[] = [
    { page: 'live', label: 'Live', icon: Activity },
    { page: 'runs', label: 'Runs', icon: FolderOpen },
    { page: 'analysis', label: 'Analysis', icon: ChartArea },
    { page: 'bench', label: 'Bench', icon: Flask },
    { page: 'setup', label: 'Setup', icon: Settings },
  ]
  /** Only wide screens have the sidebar. Phones show its links along the bottom. */
  let collapsed = $state(stored('sidebar', (v): v is boolean => typeof v === 'boolean', false))
  $effect(app.keepPeaks)
  $effect(() => { if (app.online) untrack(journal.moveOld) })
  onMount(() => { app.route(); return app.connect() })
</script>

<svelte:window onhashchange={app.route} onpagehide={app.flushPeaks} />
<ModeWatcher />
<Toaster position="top-center" />

<div class={['print:block md:grid md:min-h-dvh', collapsed ? 'md:grid-cols-[4rem_minmax(0,1fr)]' : 'md:grid-cols-[13rem_minmax(0,1fr)]']}>
  <aside class={['bg-sidebar flex print:hidden items-center justify-between px-4 py-3 md:sticky md:top-0 md:h-dvh md:flex-col md:items-stretch md:justify-start md:border-r md:py-4', collapsed ? 'md:px-2' : 'md:px-4']}>
    <div class={['flex items-center justify-between', collapsed && 'md:flex-col md:gap-3']}>
      <a href="#/live" title={collapsed ? 'RadonMCA' : undefined} class={['flex items-center gap-2.5 text-lg font-semibold tracking-tight md:py-1', !collapsed && 'md:pl-2']}>
        <img src="/icon.svg" alt="" class="size-7" /><span class={[collapsed && 'md:sr-only']}>RadonMCA</span>
      </a>
      <button type="button" aria-expanded={!collapsed} aria-controls="sidebar-links" aria-label="Sidebar" title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        onclick={() => { collapsed = !collapsed; store('sidebar', collapsed) }}
        class="text-muted-foreground hover:text-foreground focus-visible:ring-ring/50 hidden rounded-md p-1.5 outline-none focus-visible:ring-3 md:block">
        {#if collapsed}<PanelOpen class="size-4.5" />{:else}<PanelClose class="size-4.5" />{/if}
      </button>
    </div>
    <nav id="sidebar-links" aria-label="Main" class="bg-sidebar fixed inset-x-0 bottom-0 z-20 flex border-t pb-[env(safe-area-inset-bottom)] md:static md:mt-6 md:flex-col md:gap-1 md:border-0 md:p-0">
      {#each nav as { page, label, icon: Icon } (page)}
        <a href="#/{page}" title={collapsed ? label : undefined} aria-current={app.page === page || (page === 'analysis' && app.page === 'report') ? 'page' : undefined}
          class={[collapsed && 'md:justify-center', 'text-muted-foreground hover:text-foreground focus-visible:ring-ring/50 aria-[current]:text-primary md:aria-[current]:bg-background md:aria-[current]:text-foreground flex flex-1 flex-col items-center gap-1 rounded-md py-2.5 text-xs font-medium outline-none focus-visible:ring-3 md:flex-row md:gap-3 md:px-3 md:py-2 md:text-sm md:aria-[current]:shadow-xs']}>
          <Icon class="size-5 md:size-4.5" /><span class={[collapsed && 'md:sr-only']}>{label}</span>
        </a>
      {/each}
    </nav>
    <p role="status" title={collapsed ? app.status.text : undefined} class={[collapsed && 'md:justify-center', 'flex items-center gap-2 text-sm font-medium md:mt-auto md:px-2',
      { good: 'text-good', idle: 'text-muted-foreground', bad: 'text-warning' }[app.status.tone]]}>
      <i class={['size-2 rounded-full border-2 border-current', app.status.tone === 'good' && 'bg-current']}></i><span class={[collapsed && 'md:sr-only']}>{app.status.text}</span>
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
    {:else if app.page === 'bench'}<Bench />
    {:else}<Setup />{/if}
  </main>
</div>

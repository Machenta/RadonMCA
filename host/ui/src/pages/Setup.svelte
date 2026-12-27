<script lang="ts">
  import { setMode, userPrefersMode } from 'mode-watcher'
  import * as ToggleGroup from '$lib/components/ui/toggle-group'
  import { Button } from '$lib/components/ui/button'
  import { when } from '$lib/core'
  import { app } from '$lib/state.svelte'
  const saved = $derived(Object.entries(app.calibrations))
  const forget = async (gain: string) => {
    if (await app.change('/calibrations/' + gain, 'DELETE', undefined, 'Calibration removed')) app.loadCalibrations()
  }
  const advice = $derived.by(() => {
    if (!app.online) return 'Start the RadonMCA program on the host. This page reconnects by itself.'
    switch (app.live?.link) {
      case 'incompatible': return 'The device sends data this program can’t read. Flash the firmware from the acquisition folder.'
      case 'waiting': return 'The port is open but nothing arrives. Unplug the Pico and plug it in again.'
      case 'disconnected': return 'Plug the Pico into the host by USB. On Linux, the user running RadonMCA must be in the dialout group.'
    }
  })
</script>

<h1>Setup</h1>
<div class="mt-6 grid max-w-2xl gap-8">
  <section>
    <h2>Detector</h2>
    <dl class="mt-2 grid grid-cols-[8rem_minmax(0,1fr)] gap-y-1.5 [&_dt]:text-muted-foreground">
      <dt>Status</dt><dd>{app.status.text}</dd>
      {#if app.current}
        <dt>Connected to</dt><dd class="break-words">{app.current.source}</dd>
        <dt>Gain</dt><dd>×{app.current.gain}. Choose another when starting a run.</dd>
      {/if}
    </dl>
    {#if advice}<p class="mt-3">{advice}</p>{/if}
  </section>
  <section>
    <h2>Energy calibration</h2>
    {#if saved.length}
      <p class="text-muted-foreground mt-1 text-sm">New runs use the calibration saved for their gain. Removing one here leaves existing runs as they are.</p>
      <ul class="mt-2 border-t">
        {#each saved as [gain, c] (gain)}
          <li class="flex items-center gap-4 border-b py-2">
            <span class="w-24 font-medium">Gain ×{gain}</span>
            <span class="mr-auto">{c.kev_per_channel.toFixed(2)} keV per channel <span class="text-muted-foreground block text-sm">Saved {when(c.created_ms)}</span></span>
            <Button variant="outline" size="sm" aria-label="Remove calibration for gain {gain}" onclick={() => forget(gain)}>Remove</Button>
          </li>
        {/each}
      </ul>
    {:else}
      <p class="mt-2">None saved. Open a run with known peaks in <a class="text-primary underline-offset-4 hover:underline" href="#/analysis">Analysis</a> and choose Calibrate.</p>
    {/if}
  </section>
  <section>
    <h2>Phones and other computers</h2>
    {#if app.info?.network}
      <p class="mt-2">Open <a class="text-primary font-medium underline-offset-4 hover:underline" href={app.info.network}>{app.info.network}</a> on a device in the same network.</p>
      <p class="text-muted-foreground mt-1">There is no login, so anyone on that network can control the detector and delete runs.</p>
    {:else}
      <p class="mt-2">Only this computer can connect. To allow others, restart the program with <code class="bg-muted rounded px-1.5 py-0.5 text-sm">--listen 0.0.0.0:8472</code>.</p>
    {/if}
  </section>
  <section>
    <h2 class="mb-3">Appearance</h2>
    <ToggleGroup.Root type="single" variant="outline" class="overflow-hidden rounded-md" aria-label="Appearance"
      bind:value={() => userPrefersMode.current, v => { if (v) setMode(v as 'system') }}>
      <ToggleGroup.Item value="system">Match device</ToggleGroup.Item>
      <ToggleGroup.Item value="light">Light</ToggleGroup.Item>
      <ToggleGroup.Item value="dark">Dark</ToggleGroup.Item>
    </ToggleGroup.Root>
  </section>
  {#if app.info}
    <section>
      <h2>Storage</h2>
      <p class="mt-2">Runs are saved on the host in <code class="bg-muted rounded px-1.5 py-0.5 text-sm break-all">{app.info.data}</code>.</p>
      <p class="text-muted-foreground mt-3 text-sm">RadonMCA {app.info.version}</p>
    </section>
  {/if}
</div>

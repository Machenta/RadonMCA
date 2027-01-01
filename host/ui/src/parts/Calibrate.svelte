<script lang="ts">
  import Plus from '@lucide/svelte/icons/plus'
  import Ruler from '@lucide/svelte/icons/ruler'
  import X from '@lucide/svelte/icons/x'
  import { Button } from '$lib/components/ui/button'
  import * as Dialog from '$lib/components/ui/dialog'
  import { Input } from '$lib/components/ui/input'
  import { Label } from '$lib/components/ui/label'
  import * as Select from '$lib/components/ui/native-select'
  import { energy, fit, ISOTOPES, mev, type Reference, type Run } from '$lib/core'
  import { app } from '$lib/state.svelte'

  /** `centres` are the measured peak positions offered as starting points. */
  let { run, centres, onsaved }: { run: Run; centres: (number | null)[]; onsaved?: () => void } = $props()

  interface Row { channel: number | null; mev: number | null; isotope: string }
  let open = $state(false)
  let rows = $state<Row[]>([])
  let keep = $state(true)

  const usual = $derived(app.calibrations[run.gain])
  const points = $derived(rows.map(r => ({ channel: r.channel ?? NaN, energy_kev: (r.mev ?? NaN) * 1000 })))
  const line = $derived(fit(points))

  const row = (p: Reference): Row => ({
    channel: +p.channel.toFixed(2),
    mev: +(p.energy_kev / 1000).toFixed(4),
    isotope: ISOTOPES.find(i => i.kev === Math.round(p.energy_kev))?.name ?? '',
  })
  function toggle(next: boolean) {
    if (!next) return
    keep = true
    const found = centres.filter(c => c !== null)
    rows = run.calibration ? run.calibration.points.map(row)
      : found.length ? found.map(c => ({ channel: +c.toFixed(1), mev: null, isotope: '' }))
      : [{ channel: null, mev: null, isotope: '' }]
  }
  async function save(points: Reference[], message: string) {
    if (!await app.change(`/runs/${run.id}/calibration`, 'PUT', { points, keep }, message)) return
    open = false
    app.loadCalibrations()
    onsaved?.()
  }
</script>

<Dialog.Root bind:open onOpenChange={toggle}>
  <Dialog.Trigger>
    {#snippet child({ props })}<Button {...props} variant="outline"><Ruler />Calibrate</Button>{/snippet}
  </Dialog.Trigger>
  <Dialog.Content class="max-h-[90dvh] overflow-y-auto sm:max-w-lg">
    <form class="grid gap-5" onsubmit={e => { e.preventDefault(); if (typeof line !== 'string') save(points, 'Calibration saved') }}>
      <Dialog.Header>
        <Dialog.Title>Calibrate energy</Dialog.Title>
        <Dialog.Description>
          Match channels to known energies. {run.calibration ? '' : 'The channels below are the centers of your peaks.'}
        </Dialog.Description>
      </Dialog.Header>
      <div class="grid gap-3">
        {#each rows as r, i (r)}
          <fieldset class="grid grid-cols-[1fr_7rem_1fr_auto] items-end gap-1.5 sm:gap-2">
            <legend class="sr-only">Point {i + 1}</legend>
            <div class="grid gap-1.5">
              <Label for="channel-{i}" class={i ? 'sr-only' : ''}>Channel</Label>
              <Input id="channel-{i}" class="max-sm:px-2" type="number" min="0" max="1024" step="any" bind:value={r.channel} />
            </div>
            <div class="grid gap-1.5">
              <Label for="isotope-{i}" class={i ? 'sr-only' : ''}>Isotope</Label>
              <Select.Root id="isotope-{i}" class="w-full" bind:value={() => r.isotope, v => {
                r.isotope = v
                const known = ISOTOPES.find(k => k.name === v)
                if (known) r.mev = known.kev / 1000
              }}>
                <option value="">Other</option>
                {#each ISOTOPES as { name } (name)}<option value={name}>{name}</option>{/each}
              </Select.Root>
            </div>
            <div class="grid gap-1.5">
              <Label for="energy-{i}" class={i ? 'sr-only' : ''}>MeV</Label>
              <Input id="energy-{i}" class="max-sm:px-2" type="number" min="0" max="20" step="any" bind:value={() => r.mev, v => { r.mev = v; r.isotope = '' }} />
            </div>
            <Button variant="ghost" size="icon" aria-label="Remove point {i + 1}" disabled={rows.length === 1}
              onclick={() => (rows = rows.filter(x => x !== r))}><X /></Button>
          </fieldset>
        {/each}
        <div class="flex flex-wrap gap-2">
          <Button variant="outline" size="sm" disabled={rows.length >= 20}
            onclick={() => rows.push({ channel: null, mev: null, isotope: '' })}><Plus />Add point</Button>
          {#if usual && usual.created_ms !== run.calibration?.created_ms}
            <Button variant="outline" size="sm" onclick={() => (rows = usual.points.map(row))}>Use saved points for gain ×{run.gain}</Button>
          {/if}
        </div>
      </div>
      <div class="bg-muted rounded-md px-3 py-2.5 text-sm" role="status">
        {#if typeof line === 'string'}{line}
        {:else}
          <strong class="font-semibold">{line.kev_per_channel.toFixed(2)} keV per channel</strong>, with channel 0 at {mev(line.offset_kev)} MeV.
          {#if points.length === 1}With one point, channel 0 is assumed to be zero energy. A second point is more accurate.
          {:else if points.length > 2}
            Largest difference from your points: {Math.max(...points.map(p => Math.abs(energy(line, p.channel) - p.energy_kev))).toFixed(0)} keV.
          {/if}
        {/if}
      </div>
      <Label class="font-normal">
        <input type="checkbox" class="accent-primary size-4" bind:checked={keep} /> Also use this for new runs at gain ×{run.gain}
      </Label>
      <Dialog.Footer>
        {#if run.calibration}
          <Button variant="outline" onclick={() => save([], 'Calibration removed from this run')}>Remove from this run</Button>
        {/if}
        <Button type="submit" disabled={typeof line === 'string'}>Save calibration</Button>
      </Dialog.Footer>
    </form>
  </Dialog.Content>
</Dialog.Root>

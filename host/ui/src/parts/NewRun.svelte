<script lang="ts">
  import Play from '@lucide/svelte/icons/play'
  import { Button } from '$lib/components/ui/button'
  import * as Dialog from '$lib/components/ui/dialog'
  import { Input } from '$lib/components/ui/input'
  import { Label } from '$lib/components/ui/label'
  import * as Select from '$lib/components/ui/native-select'
  import { GAINS, type Preset } from '$lib/core'
  import { app, store, stored } from '$lib/state.svelte'

  interface Form { gain: number; preset: Preset; hours: number; minutes: number; counts: number; repeats: number; forever: boolean }
  const usual: Form = { gain: 1, preset: 'none', hours: 1, minutes: 0, counts: 10000, repeats: 1, forever: false }
  let form = $state<Form>({ ...usual, ...stored('new-run', (v): v is Partial<Form> => !!v && typeof v === 'object', {}) })
  let name = $state('')
  let open = $state(false)
  let busy = $state(false)

  const target = $derived(
    form.preset === 'none' ? 0 : form.preset === 'counts' ? form.counts : (form.hours || 0) * 3600 + (form.minutes || 0) * 60)
  const valid = $derived(
    form.preset === 'none' || (Number.isInteger(target) && target > 0 && target <= 0xffffffff &&
      (form.forever || (Number.isInteger(form.repeats) && form.repeats > 0))))

  async function submit(e: SubmitEvent) {
    e.preventDefault()
    if (!valid || busy) return
    busy = true
    store('new-run', form)
    const { gain, preset } = form
    const repeats = preset === 'none' ? 1 : form.forever ? null : form.repeats
    if (await app.start({ name, gain, preset, target, repeats })) {
      open = false
      name = ''
    }
    busy = false
  }
</script>

<Dialog.Root bind:open>
  <Dialog.Trigger>
    {#snippet child({ props })}<Button {...props} disabled={!app.ready}><Play />New run</Button>{/snippet}
  </Dialog.Trigger>
  <Dialog.Content class="sm:max-w-md">
    <form onsubmit={submit} class="grid gap-5">
      <Dialog.Header>
        <Dialog.Title>New run</Dialog.Title>
        <Dialog.Description>
          {app.current?.running ? 'This ends the current run, which stays in your saved runs.' : 'The detector clears its counts and starts again.'}
        </Dialog.Description>
      </Dialog.Header>
      <div class="grid gap-2">
        <Label for="run-name">Name</Label>
        <Input id="run-name" maxlength={100} placeholder="Optional, such as Granite sample" bind:value={name} />
      </div>
      <div class="grid grid-cols-2 gap-4">
        <div class="grid gap-2">
          <Label for="run-preset">End the run</Label>
          <Select.Root id="run-preset" class="w-full" bind:value={form.preset}>
            <option value="none">When I stop it</option>
            <option value="live">After live time</option>
            <option value="real">After real time</option>
            <option value="counts">After a count total</option>
          </Select.Root>
        </div>
        <div class="grid gap-2">
          <Label for="run-gain">Gain</Label>
          <Select.Root id="run-gain" class="w-full" bind:value={form.gain}>
            {#each GAINS as g (g)}<option value={g}>×{g}</option>{/each}
          </Select.Root>
        </div>
        {#if form.preset === 'counts'}
          <div class="grid gap-2">
            <Label for="run-counts">Counts</Label>
            <Input id="run-counts" type="number" min="1" step="1" required bind:value={form.counts} />
          </div>
        {:else if form.preset !== 'none'}
          <div class="grid gap-2">
            <Label for="run-hours">Hours</Label>
            <Input id="run-hours" type="number" min="0" step="1" bind:value={form.hours} />
          </div>
          <div class="grid gap-2">
            <Label for="run-minutes">Minutes</Label>
            <Input id="run-minutes" type="number" min="0" step="1" bind:value={form.minutes} />
          </div>
        {/if}
        {#if form.preset !== 'none'}
          <div class="col-span-2 grid gap-2">
            <Label for="run-repeats">Number of runs</Label>
            <div class="flex items-center gap-4">
              <Input id="run-repeats" class="w-28" type="number" min="1" step="1" disabled={form.forever} bind:value={form.repeats} />
              <Label class="font-normal">
                <input type="checkbox" class="accent-primary size-4" bind:checked={form.forever} /> Repeat until stopped
              </Label>
            </div>
          </div>
        {/if}
      </div>
      <Dialog.Footer>
        <Button type="submit" disabled={!valid || busy || !app.ready}>Start run</Button>
      </Dialog.Footer>
    </form>
  </Dialog.Content>
</Dialog.Root>

<script lang="ts">
  import Pencil from '@lucide/svelte/icons/pencil'
  import { Button } from '$lib/components/ui/button'
  import * as Dialog from '$lib/components/ui/dialog'
  import { Input } from '$lib/components/ui/input'
  import { Label } from '$lib/components/ui/label'
  import { Textarea } from '$lib/components/ui/textarea'
  import { used, type Run } from '$lib/core'
  import { app } from '$lib/state.svelte'
  import Files from './Files.svelte'

  let { run, onsaved }: { run: Run; onsaved?: () => void } = $props()
  let open = $state(false)
  let name = $state(''), tags = $state(''), notes = $state('')
  let location = $state(''), sample = $state(''), setup = $state('')

  function toggle(next: boolean) {
    if (next) { name = run.name; tags = run.tags.join(', '); notes = run.notes; ({ location, sample, setup } = run) }
  }
  async function submit(e: SubmitEvent) {
    e.preventDefault()
    if (await app.change('/runs/' + run.id, 'PATCH', { name, notes, location, sample, setup, tags: tags.split(',') }, 'Details saved')) {
      open = false
      app.refresh()
      onsaved?.()
    }
  }
</script>

<Dialog.Root bind:open onOpenChange={toggle}>
  <Dialog.Trigger>
    {#snippet child({ props })}<Button {...props} variant="outline"><Pencil />Edit details</Button>{/snippet}
  </Dialog.Trigger>
  <Dialog.Content class="max-h-[calc(100dvh-2rem)] overflow-y-auto sm:max-w-md">
    <form onsubmit={submit} class="grid gap-5">
      <Dialog.Header><Dialog.Title>Edit details</Dialog.Title></Dialog.Header>
      <div class="grid gap-2"><Label for="edit-name">Name</Label><Input id="edit-name" maxlength={100} bind:value={name} /></div>
      <div class="grid gap-5 sm:grid-cols-2 sm:gap-4">
        <div class="grid gap-2">
          <Label for="edit-location">Location</Label>
          <Input id="edit-location" maxlength={200} placeholder="Cellar, north wall" list="used-location" bind:value={location} />
        </div>
        <div class="grid gap-2">
          <Label for="edit-sample">Sample or source</Label>
          <Input id="edit-sample" maxlength={200} placeholder="Granite, 200 g" list="used-sample" bind:value={sample} />
        </div>
      </div>
      <div class="grid gap-2">
        <Label for="edit-setup">Detector setup</Label>
        <Input id="edit-setup" maxlength={200} placeholder="Closed chamber, 5 mm from the source" list="used-setup" bind:value={setup} />
      </div>
      {#each ['location', 'sample', 'setup'] as const as field (field)}
        <datalist id="used-{field}">{#each used(app.runs, field) as value (value)}<option {value}></option>{/each}</datalist>
      {/each}
      <div class="grid gap-2">
        <Label for="edit-tags">Tags</Label>
        <Input id="edit-tags" placeholder="rock, basement" bind:value={tags} />
        <p class="text-muted-foreground text-sm">Separate tags with commas.</p>
      </div>
      <div class="grid gap-2"><Label for="edit-notes">Notes</Label><Textarea id="edit-notes" rows={4} bind:value={notes} /></div>
      <Files run={run.id} edit />
      <Dialog.Footer><Button type="submit">Save details</Button></Dialog.Footer>
    </form>
  </Dialog.Content>
</Dialog.Root>

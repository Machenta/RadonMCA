<script lang="ts">
  import Pencil from '@lucide/svelte/icons/pencil'
  import { Button } from '$lib/components/ui/button'
  import * as Dialog from '$lib/components/ui/dialog'
  import { Input } from '$lib/components/ui/input'
  import { Label } from '$lib/components/ui/label'
  import { Textarea } from '$lib/components/ui/textarea'
  import type { Run } from '$lib/core'
  import { app } from '$lib/state.svelte'

  let { run, onsaved }: { run: Run; onsaved?: () => void } = $props()
  let open = $state(false)
  let name = $state(''), tags = $state(''), notes = $state('')

  function toggle(next: boolean) {
    if (next) { name = run.name; tags = run.tags.join(', '); notes = run.notes }
  }
  async function submit(e: SubmitEvent) {
    e.preventDefault()
    if (await app.change('/runs/' + run.id, 'PATCH', { name, notes, tags: tags.split(',') }, 'Details saved')) {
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
  <Dialog.Content class="sm:max-w-md">
    <form onsubmit={submit} class="grid gap-5">
      <Dialog.Header><Dialog.Title>Edit details</Dialog.Title></Dialog.Header>
      <div class="grid gap-2"><Label for="edit-name">Name</Label><Input id="edit-name" maxlength={100} bind:value={name} /></div>
      <div class="grid gap-2">
        <Label for="edit-tags">Tags</Label>
        <Input id="edit-tags" placeholder="rock, basement" bind:value={tags} />
        <p class="text-muted-foreground text-sm">Separate tags with commas.</p>
      </div>
      <div class="grid gap-2"><Label for="edit-notes">Notes</Label><Textarea id="edit-notes" rows={5} bind:value={notes} /></div>
      <Dialog.Footer><Button type="submit">Save details</Button></Dialog.Footer>
    </form>
  </Dialog.Content>
</Dialog.Root>

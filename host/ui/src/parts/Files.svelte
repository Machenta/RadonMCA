<script lang="ts">
  import FileIcon from '@lucide/svelte/icons/file'
  import ImagePlus from '@lucide/svelte/icons/image-plus'
  import X from '@lucide/svelte/icons/x'
  import { toast } from 'svelte-sonner'
  import { Button } from '$lib/components/ui/button'
  import type { Attached } from '$lib/core'
  import { fileSize, isPhoto, MAX_SIZE, prepare } from '$lib/photo'
  import { app, read } from '$lib/state.svelte'

  /** Shows the files of a run. `edit` can change them, and `report` lays out the photos for paper. */
  let { run, edit = false, report = false, class: extra = '' }: { run: string; edit?: boolean; report?: boolean; class?: string } = $props()

  let loaded = $state.raw<{ run: string; list: Attached[] }>({ run: '', list: [] })
  let failed = $state(false)
  let sending = $state('')
  let confirming = $state('')
  let picker = $state<HTMLInputElement>()
  const list = $derived(loaded.run === run ? loaded.list : [])
  const photos = $derived(list.filter(f => isPhoto(f.name)))
  const others = $derived(list.filter(f => !isPhoto(f.name)))
  const link = (f: Attached) => `/api/runs/${run}/files/${encodeURIComponent(f.id)}`
  // A plain number, because every update from the host brings a new object.
  const revision = $derived(app.online ? app.live?.files : undefined)

  $effect(() => {
    void revision
    const wanted = run
    let active = true
    read<Attached[]>(`/runs/${wanted}/files`).then(
      list => { if (active) { loaded = { run: wanted, list }; failed = false } },
      () => { if (active) failed = true })
    return () => { active = false }
  })

  async function add(files: File[]) {
    const wanted = run
    for (const [i, file] of files.entries()) {
      sending = files.length > 1 ? `Adding ${i + 1} of ${files.length}` : 'Adding'
      try {
        const { name, body } = await prepare(file)
        if (body.size > MAX_SIZE) throw new Error('larger than 20 MB')
        const response = await fetch(`/api/runs/${wanted}/files?name=${encodeURIComponent(name)}`, { method: 'POST', body })
        if (!response.ok) throw new Error(await response.text() || response.statusText)
      } catch (e) {
        toast.error(`${file.name} was not added: ${e instanceof Error ? e.message : e}`)
      }
    }
    sending = ''
  }
  async function remove(f: Attached) {
    // The first press only asks.
    if (confirming !== f.id) { confirming = f.id; return }
    confirming = ''
    await app.change(`/runs/${run}/files/${encodeURIComponent(f.id)}`, 'DELETE')
  }
</script>

{#if report}
  {#if photos.length}
    <section class={extra}>
      <h2>Photos</h2>
      <div class="mt-2 grid grid-cols-2 gap-4">
        {#each photos as f (f.id)}
          <figure class="break-inside-avoid">
            <img src={link(f)} alt={f.name} class="max-h-96 w-full rounded-sm object-contain object-left" />
            <figcaption class="text-muted-foreground mt-1 text-xs break-words">{f.name}</figcaption>
          </figure>
        {/each}
      </div>
    </section>
  {/if}
{:else if edit || list.length}
  <div class={['grid gap-2', extra]} role="group" aria-label="Photos and files">
    {#if edit}<span class="text-sm leading-none font-medium">Photos and files</span>{/if}
    {#if failed && edit}<p class="text-warning text-sm">The files could not be loaded.</p>{/if}
    {#if photos.length}
      <ul class="flex flex-wrap gap-2">
        {#each photos as f (f.id)}
          <li class="relative">
            <a href={link(f)} target="_blank" title={f.name} class="focus-visible:ring-ring/50 block rounded-md outline-none focus-visible:ring-3">
              <img src={link(f)} alt={f.name} loading="lazy" class="bg-muted size-24 rounded-md border object-cover" />
            </a>
            {#if edit}<div class="absolute top-1 right-1">{@render removal(f)}</div>{/if}
          </li>
        {/each}
      </ul>
    {/if}
    {#if others.length}
      <ul class="grid gap-1 text-sm">
        {#each others as f (f.id)}
          <li class="flex min-h-8 items-center gap-2">
            <FileIcon class="text-muted-foreground size-4 shrink-0" />
            <a href={link(f)} download={f.name} class="min-w-0 truncate hover:underline">{f.name}</a>
            <span class="text-muted-foreground mr-auto shrink-0">{fileSize(f.size)}</span>
            {#if edit}{@render removal(f)}{/if}
          </li>
        {/each}
      </ul>
    {/if}
    {#if edit}
      <input bind:this={picker} type="file" multiple hidden aria-label="Choose photos or files"
        onchange={e => { const files = [...e.currentTarget.files ?? []]; e.currentTarget.value = ''; add(files) }} />
      <Button variant="outline" class="justify-self-start" disabled={sending !== ''} onclick={() => picker?.click()}><ImagePlus />{sending || 'Add photos or files'}</Button>
      <p class="text-muted-foreground text-sm">Up to 20 MB each. Added and deleted right away.</p>
    {/if}
  </div>
{/if}

{#snippet removal(f: Attached)}
  <Button variant="secondary" class={confirming === f.id ? 'bg-destructive text-background hover:bg-destructive' : ''} size={confirming === f.id ? 'sm' : 'icon-sm'}
    aria-label={confirming === f.id ? `Confirm deleting ${f.name}` : `Delete ${f.name}`} onclick={() => remove(f)}
    onblur={() => { if (confirming === f.id) confirming = '' }}>
    {#if confirming === f.id}Delete{:else}<X />{/if}
  </Button>
{/snippet}

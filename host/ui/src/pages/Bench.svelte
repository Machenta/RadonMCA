<script lang="ts">
  import Validation from '../parts/Validation.svelte'
  let guiding = $state(false)
  import { untrack } from 'svelte'
  import { app, read } from '$lib/state.svelte'
  import { journal, type Item, type Reading } from '$lib/journal.svelte'
  import { title, type Run } from '$lib/core'
  import { checks, fit, inspect, paths, type Settings } from '$lib/bench'
  import { Button } from '$lib/components/ui/button'
  import NewRun from '../parts/NewRun.svelte'

  // Read again after every change, in any browser, and after a lost connection.
  const revision = $derived(app.online ? app.live?.bench : undefined)
  $effect(() => { if (revision !== undefined) untrack(journal.load) })
  let s = $state<Settings>({ path:paths[0], rig:'Prototype 1', mv:300, expected:10000, tolerance:0, target:0, percent:5 })
  let selected = $state(''), saved = $state.raw<Run|null>(null), error = $state(''), saveError = $state(''), saving = $state(false), note = $state('')
  let point = $state(0), value = $state<number>(), probe = $state(372)
  const check = $derived(checks[point]!)
  const run = $derived(selected ? saved : app.current)
  const result = $derived(run && inspect(run,s))
  const line = $derived(run && fit(journal.entries, run.source, run.gain, s))
  const duplicate = $derived(journal.entries.some(e => e.run.id === run?.id))
  async function load(id:string) {
    selected = id
    saved = null
    error = ''
    if (!id) return
    try {
      const data = await read<Run>('/runs/'+encodeURIComponent(id))
      if (id === selected) saved = data
    } catch { if (id === selected) error = 'Could not load the saved run.' }
  }
  async function change(what:string, work:()=>Promise<void>) {
    if (saving) return false
    saving = true
    saveError = ''
    try { await work(); return true } catch (e) {
      saveError = what+': '+(e instanceof Error ? e.message : String(e))
      return false
    } finally { saving = false }
  }
  async function commit(item:Item) {
    if (!await change('Not saved. Your entry is still here, so you can try again', () => journal.add(item))) return
    note = ''
    value = undefined
  }
  function passed(item:Item) { return 'run' in item ? item.result.pass : item.pass }
  /** Old records can be incomplete, so nothing here may fail. */
  function describe(item:Item) {
    if (!item || typeof item !== 'object' || !('run' in item ? item.run?.id : item.point)) return 'Damaged record'
    return 'run' in item ? `${item.settings?.rig} · ${item.settings?.path} · ${item.settings?.mv} mV · run ${item.run?.id}` : `${item?.rig} · ${item?.point} · ${item?.value} ${item?.unit}`
  }
  function record() {
    if (saving || !run || run.running || !result?.valid || duplicate) return
    const entry = {run, settings:{...s}, result, note, date:new Date().toISOString()}
    commit(entry)
  }
  function measure() {
    if (saving || value === undefined || !Number.isFinite(value) || !s.rig.trim()) return
    const [point,unit,limit,test] = check
    const item = {rig:s.rig, point, unit, limit, value, pass:test(value), note, date:new Date().toISOString()}
    commit(item)
  }
  function download() {
    const { entries, readings, left } = journal
    const data = {version:1, entries, readings, ...left.length && {onlyInThisBrowser:left}, selectedFit:line && {rig:s.rig,path:s.path,source:run?.source,gain:run?.gain,...line}}
    const a = document.createElement('a')
    a.href = URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}))
    a.download = 'RadonMCA-bench-'+Date.now()+'.json'
    a.click()
    setTimeout(()=>URL.revokeObjectURL(a.href),1000)
  }
</script>

<header class="mb-5 flex flex-wrap items-center gap-2">
  <h1 class="mr-auto">Bench</h1>
  {#if app.current?.running && app.ready}<Button variant="outline" onclick={app.stop}>Stop current run</Button>{/if}
  {#if !guiding}<NewRun />{/if}
  <Button variant="outline" onclick={download} disabled={!journal.loaded && !journal.left.length}>Export JSON</Button>
</header>
<div class="grid gap-4 text-sm tabular-nums">
  <section class="grid gap-3 md:grid-cols-[1fr_2fr]">
    <label>Rig / board serial<input disabled={guiding} bind:value={s.rig} /></label>
    <label>Note for next record<input disabled={guiding} bind:value={note} placeholder="Instrument, load, setup or anomaly" /></label>
    {#if error}<p role="alert" class="text-warning">{error}</p>{/if}
    {#if saveError}<p role="alert" class="text-warning md:col-span-2">{saveError}</p>{/if}
  </section>
  <Validation rig={s.rig} {note} bind:busy={guiding} />
  <details class="rounded-xl border bg-card p-5">
    <summary class="cursor-pointer font-semibold">Power and scope checks · F6.10 and A19.4</summary>
    <p class="my-3 text-muted-foreground">Measure each board separately before connecting the Pico. For shutdown, trigger on TP12 falling. For injection, leave the detector disconnected and bias off. These engineering limits screen individual readings only.</p>
    <div class="flex flex-wrap items-end gap-3">
      <label class="min-w-0 flex-1">Test point<select bind:value={point} onchange={()=>value=undefined}>{#each checks as c,i}<option value={i}>{c[0]}</option>{/each}</select></label>
      <label>Reading ({check[1]})<input type="number" step="any" bind:value /></label>
      <Button onclick={measure} disabled={guiding || saving || !s.rig.trim() || !Number.isFinite(value)}>Log reading</Button>
    </div>
    <p class="mt-2">Limit {check[2]} {check[1]} {value === undefined ? '' : check[3](value) ? ' · Pass' : ' · Fail'}</p>
  </details>
  <div class="grid gap-4 xl:grid-cols-2">
    <section>
      <h2>Pulse test</h2>
      <label>Acquisition<select value={selected} onchange={e=>load(e.currentTarget.value)}>
        <option value="">Current run · follows detector</option>
        {#each app.runs as r}{#if r.id !== app.current?.id}<option value={r.id}>{title(r)} · {new Date(r.started_ms).toLocaleString()}</option>{/if}{/each}
      </select></label>
      <div class="grid grid-cols-2 gap-3">
        <label>Signal path<select bind:value={s.path}>{#each paths as path}<option>{path}</option>{/each}</select></label>
        <label>Measured step (mV)<input type="number" bind:value={s.mv} /></label>
        <label>Expected counts<input type="number" bind:value={s.expected} oninput={()=>s.seconds=undefined} /></label>
        <label>Count tolerance (±)<input type="number" bind:value={s.tolerance} /></label>
        <label>Peak tolerance (±%)<input type="number" bind:value={s.percent} /></label>
        {#if s.path===paths[2]}<label>Reference channel<input type="number" bind:value={s.target} /></label>{/if}
      </div>
      <div class="flex flex-wrap gap-2">
        {#each [[10000,0,'10k burst',0],[60000,10,'1 kHz · 60 s',60],[600000,60,'10 kHz · 60 s',60],[1800000,200,'1 kHz · 30 min',1800]] as preset}
          <Button size="sm" variant="outline" onclick={()=>{s.expected=Number(preset[0]);s.tolerance=Number(preset[1]);s.seconds=Number(preset[3])}}>{preset[2]}</Button>
        {/each}
      </div>
      <p class="text-muted-foreground">{s.seconds ? 'Requires '+s.seconds+' s real time.' : 'Count check without a time limit.'} Presets set limits only. Start a fresh manual run for one burst or use real time for a continuous train.</p>
      {#if s.path===paths[0]}<p>Measure above the 1.65 V baseline. Try 300, 600 and 900 mV with 10 µs pulses. Direct injection bypasses gain.</p>
      {:else if s.path===paths[1]}<p>Use settled pulses at J7. Prediction assumes nominal gain. Check J2 on the scope before connecting the Pico.</p>
      {:else}<p>Enter the measured AFE J7 step and an independent predicted channel for this gain and load. Nominal charge {((s.mv||0)*0.5).toFixed(1)} fC. Use the same dummy load throughout.</p>{/if}
    </section>
    <section aria-label="Test result">
      {#if run && result}
        <h2>{run.running ? 'Live estimate' : !result.valid ? 'Check settings' : result.pass ? 'Pass' : 'Fail'} · {run.source} · ×{run.gain}</h2>
        <p>{title(run)} · {(run.elapsed_us/1e6).toFixed(2)} s · {run.preset}</p>
        {#if run.source === 'Simulator'}<strong class="text-warning">Simulation only · synthetic spectrum</strong>{/if}
        <div class="grid grid-cols-2 gap-2">
          {#each [['Accepted',run.accepted.toLocaleString()],['Count error',run.accepted-s.expected],['Peak channel',run.accepted?result.channel.toFixed(2):'—'],['Predicted',result.valid?result.nominal.toFixed(2):'—'],['Peak σ (channels)',run.accepted?result.sigma.toFixed(2):'—'],['Within ±8 bins',(100*result.fraction).toFixed(2)+'%']] as pair}
            <div class="rounded-lg bg-muted p-3">{pair[0]}<div class="text-xl font-semibold">{pair[1]}</div></div>
          {/each}
        </div>
        <p>{run.rejected} rejected · {run.restarts} sampling interruptions</p>
        {#each result.issues as issue}<p class="text-warning">{issue}</p>{/each}
        <Button disabled={saving || !journal.loaded || run.running || !result.valid || duplicate} onclick={record}>{duplicate?'Already logged':run.running?'Stop to record':'Log pulse test'}</Button>
      {:else}<h2>Waiting for a spectrum</h2><p>Choose a saved run or start an acquisition.</p>{/if}
    </section>
  </div>
  <section>
    <h2>Electrical calibration · {s.path} · {run?.source ?? 'Select a run'} · ×{run?.gain ?? '—'}</h2>
    {#if line}
      <p class="text-lg">Input mV = {line.slope.toFixed(5)} × channel {line.offset<0?'−':'+'} {Math.abs(line.offset).toFixed(3)}</p>
      <p>Largest absolute residual {line.worst.toFixed(3)} mV</p>
      <div class="flex flex-wrap gap-3">{#each line.residuals as p}<div class="rounded-lg bg-muted p-3">{p.y} mV · ch {p.x.toFixed(2)} · residual {p.error.toFixed(3)} mV</div>{/each}</div>
      <label class="max-w-48">Convert channel<input type="number" bind:value={probe}/></label>
      {#if probe>=line.residuals[0]!.x && probe<=line.residuals.at(-1)!.x}<strong>{(probe*line.slope+line.offset).toFixed(2)} mV</strong>{:else}Outside measured span{/if}
    {:else}<p>Log passing tests at three distinct heights with the same rig, path, source and gain. Use a separate rig name after changing the setup.</p>{/if}
    <p class="text-muted-foreground">This fit leaves the keV calibration in Analysis unchanged.</p>
  </section>
  <section>
    <h2>Journal{journal.loaded ? ` · ${journal.entries.length + journal.readings.length} records` : ''}</h2>
    <p class="text-muted-foreground">Saved by the host next to the runs{app.info ? `, in ${app.info.data}` : ''}, and shown in every browser. Deleting a run keeps its journal record.</p>
    {#if !app.online && journal.loaded}<p class="text-warning">The host is offline, so this list may be out of date.</p>{/if}
    {#if journal.error}<p role="alert" class="text-warning">{journal.error} <Button size="sm" variant="outline" onclick={journal.load}>Try again</Button></p>{/if}
    {#if journal.damaged.length}<p role="alert" class="text-warning break-all">These files could not be read and are not in the list: {journal.damaged.join(', ')}</p>{/if}
    {#if journal.leftError}<p role="alert" class="text-warning">{journal.leftError}</p>{/if}
    {#if journal.left.length}
      <div role="alert" class="border-warning grid gap-3 rounded-lg border p-4">
        <p>{journal.left.length} older {journal.left.length === 1 ? 'record is' : 'records are'} still only in this browser and not used in fits. Export JSON includes them.</p>
        {#each journal.left as {item,reason}}
          <div class="flex flex-wrap items-center gap-3">
            <span class="min-w-0 flex-1 break-words">{describe(item)} · {item?.date} · <span class="text-warning">{reason}</span></span>
            <Button size="sm" variant="outline" onclick={()=>{if(confirm('Discard this record from this browser?')) journal.discard(item)}}>Discard</Button>
          </div>
        {/each}
        <Button size="sm" variant="outline" class="justify-self-start" onclick={journal.moveOld}>Try again</Button>
      </div>
    {/if}
    {#each [...journal.entries,...journal.readings].sort((a,b)=>b.date.localeCompare(a.date)) as item (item.id)}
      <div class="flex flex-wrap items-center gap-3 border-t pt-3">
        <strong class={passed(item)?'text-good':'text-warning'}>{passed(item)?'Pass':'Fail'}</strong>
        <div class="min-w-0 flex-1 break-words">
          {#if 'run' in item}
            {item.settings.rig} · {item.run.source} · {item.settings.path} ×{item.run.gain} · {item.settings.mv} mV → ch {item.result.channel.toFixed(2)} · {item.run.accepted} counts
            {item.result.issues.join(' ')}
          {:else}{item.rig} · {item.point} · {item.value} {item.unit} · limit {item.limit}{/if}
          <p class="text-muted-foreground">{new Date(item.date).toLocaleString()} · {item.note}</p>
        </div>
        <Button size="sm" variant="outline" disabled={saving} onclick={()=>{if(confirm('Remove this record from the journal, for every browser?')) change('Not removed', () => journal.remove(item.id))}}>Remove</Button>
      </div>
    {/each}
  </section>
</div>

<style>
  section { background:var(--card); padding:1.25rem; border:1px solid var(--border); border-radius:.8rem; display:grid; gap:.9rem; align-content:start; min-width:0 }
  h2 { font-size:1.1rem; font-weight:600 }
  label { display:grid; gap:.35rem; min-width:0; font-weight:500 }
  input, select { background:var(--background); padding:.5rem; border:1px solid var(--border); border-radius:.4rem; width:100%; min-width:0 }
</style>

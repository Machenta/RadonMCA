<script lang="ts">
  import { onDestroy } from 'svelte'
  import { app, request } from '$lib/state.svelte'
  import { journal } from '$lib/journal.svelte'
  import { checks, type Entry } from '$lib/bench'
  import { groups, plan, sweep } from '$lib/sweep'
  import { Button } from '$lib/components/ui/button'

  let {rig,note,busy=$bindable(false)}: {rig:string;note:string;busy:boolean} = $props()
  const labels = ['Connect','Pico calibration','MCA power','Low gains','High gains','AFE','Carrier']
  const instructions = [
    ['Leave both analogue boards and the generator disconnected. Flash radon_acquisition.uf2 on the original Pico using BOOTSEL, then connect it by USB.',
     'Wait for Pico status. Stop the startup run before testing. Use one browser for control and keep this tab open.'],
    ['Disconnect the MCA. Scope the generator in High-Z mode with a 1.65 V low level, 10 µs positive pulses, 1 µs edges and 1 kHz repetition. Verify the entire waveform stays within 0–3.3 V.',
     'With the Pico powered, connect return to AGND (33) and signal through 1 kΩ to GP26 (31). Run once each at 300, 600 and 900 mV above baseline. Enter each measured step. Inspect the fit below after all three.'],
    ['Disconnect the Pico, AFE and generator. Start with C32 fitted and PGAs omitted. Ramp a current-limited 5 V at J4. Verify startup, charging and no reset cycling.',
     'Trigger on TP12 falling through 1 V. Verify both banks and SIG below 150 mV by 150 ms without rebound. Check VDD above 3.2 V and RAW above 3.7 V for 150 ms. Follow validation.md for transients and repeat with PGAs before connecting the Pico.'],
    ['Full Active only. Remove direct injection and disconnect the AFE. With outputs off, connect J3.1 to Pico GND and J3.2–5 to GP2–5 in order. Supply J4 separately. Verify J2 rests near 1.65 V and remains within 0–3.3 V before connecting J2.2 to AGND and J2.1 to GP26.',
     'Start at unity with the generator OFF. Feed J7 positive 10 µs pulses, 1 µs edges, 100 Hz, 100 mV above zero. Scope the loaded input and check headroom at every planned gain before automation.'],
    ['Turn the generator off before changing the level. Keep the same F6.10 wiring. Use a calibrated attenuator if necessary to get 6.25 mV at J7. Keep 100 Hz, 10 µs positive pulses and 1 µs edges.',
     'Verify the actual step and the output range through ×128. After testing, disable the generator and start a ×1 run before increasing the input again.'],
    ['Test A19.4 H separately with the MCA disconnected, J5 and JP4 open, no photodiode and a 470 pF dummy across J6. Use current-limited 15 V. Ground probes at board ground, never at J6.',
     'After the DC checks, drive J7 from zero with a 267 mV step, 100 ns rise, 1 ms high and 2 ms period. Inspect both edges at TP6 and TP8 before increasing to 534 mV. Expect about +219 mV at TP8.'],
    ['Power down and verify discharge. With a dummy carrier, check X1 → J1.1 → A19.4 J6.1 and X2 → J1.2 → J6.2. Check isolation, orientation and strain relief.',
     'Keep the real die off until the attachment process is confirmed. Leave chamber high voltage disconnected. Export the journal and retain the three continuity sheets.'],
  ]
  let step = $state(0), mv = $state(300), armed = $state(false), message = $state(''), problem = $state('')
  let active = $state(0), elapsed = $state(0), rows = $state<Entry[]>([])
  // Keep the confirmation tied to one setup and stopped run.
  let confirmed = $state('')
  const setup = $derived(JSON.stringify([rig,step,mv,app.current?.id,app.current?.gain,app.current?.source]))
  let reading = $state<number>(), point = $state(0), cancelled = false
  const index = $derived(step===1 ? 0 : step===3 ? 1 : step===4 ? 2 : -1)
  const group = $derived(groups[index])
  const config = $derived.by(()=>{
    try { return plan(index,mv,rig) } catch { return [] }
  })
  const check = $derived(checks[point]!)
  const connected = $derived(app.ready && !!app.current && app.current.source !== 'Simulator')
  const canStart = $derived(connected && !app.current?.running && !app.live?.series && journal.loaded &&
    !journal.error && !app.live?.storage_error && armed && confirmed===setup && config.length > 0 && !busy)
  const recent = $derived(journal.readings.filter(r=>r.rig===rig && r.point===check[0])
    .sort((a,b)=>b.date.localeCompare(a.date))[0])
  function move(n:number) {
    if (busy) return
    step=n
    point=n===5?7:0
    mv=groups[n===3?1:n===4?2:0]!.mv
    reading=undefined
    clear()
  }
  function clear() {
    armed=false
    message=problem=''
    rows=[]
    active=elapsed=0
  }
  function current() {
    if (cancelled) throw Error('Sequence cancelled. Any active timed run can finish. No further gains will start.')
    if (!app.ready || !app.current || app.live?.series || app.live?.storage_error || journal.error)
      throw Error('Connection, series or storage changed. Check the detector and journal.')
    return app.current
  }
  $effect(() => {
    if (busy && group && (!connected || app.live?.series || app.live?.storage_error)) cancelled=true
  })
  onDestroy(()=>{cancelled=true})
  async function begin() {
    if (!canStart) return
    clear()
    busy=true
    cancelled=false
    const token = Date.now().toString(36)+'-'+Math.random().toString(36).slice(2,8)
    try {
      await sweep(config,{
        current,
        send: body=>request('/start','POST',body),
        progress: (gain,t)=>{ active=gain; elapsed=t },
        wait: ()=>new Promise(resolve=>setTimeout(resolve,150)),
        save: async entry=>{
          await journal.add(entry)
          rows.push(entry)
        },
      },note,token)
      message=index===0?'Point saved. Set the next height or inspect the calibration below.':
        'Group passed. Turn off the generator. Gain remains at ×'+active+'.'
    } catch (e) {
      problem=(e instanceof Error?e.message:String(e))+' Disable the generator and verify gain before retrying.'
    } finally {busy=false;active=0;armed=false}
  }
  async function log() {
    if (busy || !rig.trim() || reading===undefined || !Number.isFinite(reading)) return
    busy=true
    problem=message=''
    const [name,unit,limit,test]=check
    const pass=test(reading)
    try {
      await journal.add({rig,point:name,value:reading,unit,limit,pass,note,date:new Date().toISOString()})
      if (!pass) problem='Outside the screening limit. Stop and investigate before continuing.'
      else {
        message='Saved '+name+' · '+reading+' '+unit
        if(point!==(step===2?6:9)) point++
        reading=undefined
      }
    } catch(e) {problem=String(e)} finally {busy=false}
  }
</script>

<section class="rounded-xl border bg-card p-5 grid gap-4 min-w-0">
  <div class="flex flex-wrap gap-2 items-center justify-between">
    <h2 class="text-lg font-semibold">Guided validation</h2>
    <span class="text-muted-foreground">Step {step+1} of {labels.length} · {rig}</span>
  </div>
  <div class="flex flex-wrap gap-1">
    {#each labels as label,i}
      <Button size="sm" disabled={busy} variant={step===i?'default':'outline'} onclick={()=>move(i)}>{i+1} {label}</Button>
    {/each}
  </div>
  <div class="grid lg:grid-cols-2 gap-5">
    <ol class="list-decimal pl-5 space-y-3 leading-relaxed">
      {#each instructions[step]! as line}<li>{line}</li>{/each}
    </ol>
    <div class="bg-muted rounded-lg p-4 grid content-start gap-3 min-w-0">
      {#if group}
        <div class="flex flex-wrap items-center justify-between gap-2">
          <strong>{group.title}</strong><span>{group.hz} Hz · {group.seconds} s per gain</span>
        </div>
        <label>Measured input step (mV)
          <input disabled={busy} type="number" step="any" bind:value={mv} oninput={clear}/>
        </label>
        {#if !config.length}
          <p class="text-warning">Enter a rig ID and a step giving 75–1100 mV at every planned gain.</p>
        {:else}
          <table class="text-left text-xs tabular-nums">
            <thead><tr><th>Gain</th><th>Target ch</th><th>Peak ch</th><th>Error</th><th>Counts</th></tr></thead>
            <tbody>
              {#each config as item,i}
                <tr class={active===item.gain?'text-primary':''}>
                  <td>×{item.gain}</td><td>{item.predicted.toFixed(1)}</td>
                  {#if rows[i]}
                    <td>{rows[i]!.result.channel.toFixed(2)}</td>
                    <td>{((rows[i]!.result.channel/item.predicted-1)*100).toFixed(2)}%</td>
                    <td>{rows[i]!.run.accepted} · {rows[i]!.result.pass?'Pass':'Fail'}</td>
                  {:else}<td colspan="3">{active===item.gain?elapsed.toFixed(1)+' s':'Pending'}</td>{/if}
                </tr>
              {/each}
            </tbody>
          </table>
          <p class="text-xs">Peak ±5% · {config[0]!.settings.expected} ±{config[0]!.settings.tolerance} counts · Stops on first failed test</p>
        {/if}
        {#if busy}
          <progress class="w-full" max={config.length} value={Math.min(config.length,config.findIndex(p=>p.gain===active)+elapsed/group.seconds)}></progress>
          <Button variant="outline" onclick={()=>{cancelled=true;message='Cancelling after the current command…'}}>Cancel sequence</Button>
        {:else}
          {#if index===0}
            <p class="text-xs">Passing heights for this rig and source · {[...new Set(journal.entries.filter(e=>e.result.pass && e.settings.rig===rig && e.run.source===app.current?.source && e.run.gain===1 && e.settings.path==='Pico direct').map(e=>e.settings.mv))].sort((a,b)=>a-b).join(', ') || 'None yet'} mV</p>
          {/if}
          {#if !connected}<p>Connect a Pico with normal acquisition firmware. Simulator runs are excluded.</p>
          {:else if app.current?.running || app.live?.series}<p>Stop the current acquisition first.</p>
          {:else if index===1 && app.current?.gain!==1}<p>With the generator off, start and stop a ×1 run first.</p>{/if}
          <label class="flex items-start gap-2"><input type="checkbox" checked={armed && confirmed===setup} onchange={e=>{armed=e.currentTarget.checked;confirmed=setup}}/>
            I verified the wiring, measured input and safe output range for this entire group.</label>
          <Button disabled={!canStart || (index===1 && app.current?.gain!==1)} onclick={begin}>{index===0?'Acquire calibration point':'Start automatic sweep'}</Button>
        {/if}
      {:else if step===2 || step===5}
        <label>Measurement
          <select disabled={busy} bind:value={point} onchange={()=>{reading=undefined;clear()}}>
            {#each checks as item,i}{#if (i<7)===(step===2)}<option value={i}>{item[0]}</option>{/if}{/each}
          </select>
        </label>
        <label>Reading ({check[1]}) · limit {check[2]} {check[1]}<input disabled={busy} type="number" step="any" bind:value={reading}/></label>
        {#if recent}<p>Latest for this rig · {recent.value} {recent.unit} · {recent.pass?'Pass':'Fail'}</p>{/if}
        <Button disabled={busy || !rig.trim() || !Number.isFinite(reading)} onclick={log}>Save and check</Button>
      {:else if step===0}
        <strong>{app.current?.source??'No detector'} · {app.status.text}</strong>
        <p>Use a unique rig ID above. Each sweep saves its measurements to the shared journal. Steps can be revisited independently.</p>
        <p>For the optional Mega burst, use the manual pulse test below with the divider in validation.md. Never wire D11 directly to GP26.</p>
      {:else}
        <strong>Independent checks</strong>
        <p>Continuity sheets and scope traces remain manual. A passing pulse test covers the measured signal path only.</p>
      {/if}
    </div>
  </div>
  {#if message}<p role="status">{message}</p>{/if}
  {#if problem}<p role="alert" class="text-warning">{problem}</p>{/if}
  <div class="flex justify-between">
    <Button size="sm" variant="outline" disabled={busy || step===0} onclick={()=>move(step-1)}>Back</Button>
    {#if step<labels.length-1}<Button size="sm" disabled={busy} onclick={()=>move(step+1)}>Next · {labels[step+1]}</Button>{/if}
  </div>
</section>
<style>
  input[type=number],select { display:block; width:100%; min-width:0; margin-top:.3rem; padding:.45rem; border:1px solid var(--border); background:var(--background); border-radius:.4rem }
  th,td {padding:.4rem .1rem; border-bottom:1px solid var(--border)}
</style>

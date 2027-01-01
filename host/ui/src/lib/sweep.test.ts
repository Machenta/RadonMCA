import { expect, it } from 'vitest'
import type { Run } from './core'
import type { Entry } from './bench'
import { plan, sweep } from './sweep'

function fixture() {
  let run: Run = {id:'initial',name:'',source:'Pico (COM5)',running:false,complete:false,preset:'none',
    target:0,started_ms:0,gain:1,elapsed_us:0,live_us:0,accepted:0,rejected:0,restarts:0,
    tags:[],location:'',sample:'',setup:'',series:null,notes:'',calibration:null,bins:[]}
  const commands: number[] = [], records: Entry[] = []
  const io: Parameters<typeof sweep>[1] = {
    current:()=>run,
    send:async body=>{
      expect(body.bench_after).toBe(run.id)
      commands.push(body.gain)
      run={...run,...body,id:String(commands.length),running:true,complete:false,elapsed_us:0}
    },
    progress:()=>{},
    wait:async()=>{
      const bins=Array(1024).fill(0)
      const mv=run.target===60?300:run.gain<16?100:6.25
      const accepted=run.target===60?60000:1000
      bins[Math.round(mv*run.gain*2048/3300)]=accepted
      run={...run,bins,accepted,elapsed_us:run.target*1e6,running:false,complete:true}
    },
    save:async item=>{records.push(item)},
  }
  return {io,commands,records}
}
const low=plan(1,100,'bench')
it('captures one direct point and both distinct ranges with independent settings',async()=>{
  const {io,commands,records}=fixture()
  await sweep(plan(0,300,'bench'),io,'','cal')
  await sweep(low,io,'','low')
  expect(commands).toEqual([1,1,2,4,8])
  await sweep(plan(2,6.25,'bench'),io,'scope','high')
  expect(commands).toEqual([1,1,2,4,8,16,32,64,128])
  expect(records).toHaveLength(9)
  expect(records.every(r=>r.result.pass)).toBe(true)
  expect(records.at(-1)?.settings.mv).toBe(6.25)
})
it.each([0,NaN,100,10,-1])('rejects invalid high-group drive %d',mv=>{
  expect(()=>plan(2,mv,'bench')).toThrow()
})
it.each(['rejection','interrupted','wrong gain','source','foreign run','writing','cancelled'])('stops on %s',async reason=>{
  const {io,commands,records}=fixture()
  const wait=io.wait
  io.wait=async()=>{
    await wait()
    if(commands.length!==2)return
    const run=io.current()
    if(reason==='rejection')run.rejected++
    if(reason==='interrupted')run.complete=false
    if(reason==='wrong gain')run.gain=4
    if(reason==='source')run.source='Simulator'
    if(reason==='foreign run')run.name='other'
    if(reason==='writing')io.save=async()=>{throw Error('offline')}
    if(reason==='cancelled')io.current=()=>{throw Error('cancelled')}
  }
  await expect(sweep(low,io,'','run')).rejects.toThrow()
  expect(commands).toEqual([1,2])
  expect(records).toHaveLength(['rejection','interrupted'].includes(reason)?2:1)
})
it('refuses to take over a running acquisition',async()=>{
  const {io,commands}=fixture()
  io.current().running=true
  await expect(sweep(low,io,'','run')).rejects.toThrow()
  expect(commands).toEqual([])
})

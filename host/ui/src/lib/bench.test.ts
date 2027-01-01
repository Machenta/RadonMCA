import { describe, expect, it } from 'vitest'
import { checks, fit, inspect, paths, type Capture, type Settings } from './bench'

const config: Settings = {rig:'A', path:paths[0], expected:10000, tolerance:0, mv:300, percent:5, target:0}
function spectrum(channel=186): Capture {
  const bins = Array(1024).fill(0)
  bins[channel-1]=2000
  bins[channel]=6000
  bins[channel+1]=2000
  return {bins, accepted:10000, rejected:0, restarts:0, running:false, complete:false, preset:'none',
    id:String(channel), name:'burst', started_ms:0, source:'COM1', gain:1, elapsed_us:12000000}
}
describe('bench screening',()=>{
  it('measures a known peak',()=>{
    const r=inspect(spectrum(),config)
    expect(r.pass).toBe(true)
    expect(r.sigma).toBeCloseTo(Math.sqrt(.4))
    expect(r.channel).toBe(186)
    expect(r.fraction).toBe(1)
  })
  it('uses the right transfer function',()=>{
    const run={...spectrum(372),gain:2}
    expect(inspect(run,config).pass).toBe(false)
    expect(inspect(run,{...config,path:paths[1]}).pass).toBe(true)
    expect(inspect(run,{...config,path:paths[2]}).valid).toBe(false)
    expect(inspect(run,{...config,path:paths[2],target:372}).pass).toBe(true)
  })
  it.each<Partial<Capture>>([{running:true},{preset:'counts',complete:true},{preset:'real'}, {restarts:1},{rejected:1},{accepted:0},{bins:[]}])('blocks %j',change=>{
    expect(inspect({...spectrum(),...change},config).pass).toBe(false)
  })
  it('detects missed counts, broad spectra and clipping',()=>{
    const run=spectrum()
    expect(inspect(run,{...config,expected:10001}).pass).toBe(false)
    expect(inspect(run,{...config,expected:10001,tolerance:1}).pass).toBe(true)
    run.bins[186]=5000
    run.bins[340]=1000
    expect(inspect(run,config).pass).toBe(false)
    run.bins[186]=5999
    run.bins[340]=0
    run.bins[1023]=1
    expect(inspect(run,config).pass).toBe(false)
  })
  it('keeps fits independent by source, rig, path and gain',()=>{
    const entries=[186,372,559].map((c,i)=>{
      const run=spectrum(c), settings={...config,mv:300*(i+1)}
      return {run,settings,result:inspect(run,settings),note:'',date:''}
    })
    const line=fit(entries,'COM1',1,config)!
    expect(line.slope).toBeCloseTo(1.6086,3)
    expect(line.worst).toBeLessThan(.6)
    expect(fit(entries,'COM1',2,config)).toBeNull()
    expect(fit(entries,'COM1',1,{...config,rig:'B'})).toBeNull()
    expect(fit(entries,'COM1',1,{...config,path:paths[1]})).toBeNull()
    entries[0]!.run.source='Simulator'
    expect(fit(entries,'COM1',1,config)).toBeNull()
  })
  it('requires actual timed completion for rate presets',()=>{
    const s={...config, seconds:60}
    expect(inspect(spectrum(),s).pass).toBe(false)
    expect(inspect({...spectrum(),preset:'real',complete:true,elapsed_us:60000020},s).pass).toBe(true)
  })
  it('checks sustained shutdown boundaries',()=>{
    expect(checks[4][3](150)).toBe(true)
    expect(checks[5][3](150)).toBe(false)
    expect(checks[6][3](149)).toBe(true)
  })
})

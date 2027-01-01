import { GAINS, type Run } from './core'
import { inspect, paths, type Entry, type Settings } from './bench'

export const groups = [
  { title: 'Pico direct', gains: [1], mv: 300, hz: 1000, seconds: 60 },
  { title: 'F6.10 · ×1 to ×8', gains: GAINS.slice(0,4), mv: 100, hz: 100, seconds: 10 },
  { title: 'F6.10 · ×16 to ×128', gains: GAINS.slice(4), mv: 6.25, hz: 100, seconds: 10 },
]
export function plan(index: number, mv: number, rig: string) {
  const group = groups[index]
  if (!group || !rig.trim() || !Number.isFinite(mv) ||
      mv * group.gains[0]! < 75 || mv * group.gains.at(-1)! > 1100)
    throw Error('Enter a rig and a measured step giving 75–1100 mV across this group.')
  const settings: Settings = {
    rig, path: index ? paths[1] : paths[0], mv, target: 0, percent: 5,
    expected: group.hz * group.seconds, tolerance: index ? 3 : 10, seconds: group.seconds,
  }
  return group.gains.map(gain => ({gain, seconds:group.seconds, settings, predicted:mv*gain*2048/3300}))
}

interface Detector {
  current(): Run
  send(body: {bench_after:string; name:string; gain:number; preset:'real'; target:number; repeats:1}): Promise<unknown>
  save(entry: Entry): Promise<void>
  progress(gain:number, elapsed:number): void
  wait(): Promise<void>
}

// Each step is armed separately. No repeating series is left on the host.
export async function sweep(steps: ReturnType<typeof plan>, io: Detector, note: string, token: string) {
  let previous = io.current()
  const source = previous.source
  for (const {gain, seconds, settings} of steps) {
    const current = io.current()
    if (current.running || current.id !== previous.id || current.source !== source)
      throw Error('Detector busy or changed. Check the current run.')
    const name = 'Bench '+token+' ×'+gain
    io.progress(gain,0)
    const start = Date.now()
    await io.send({bench_after:previous.id, name, gain, preset:'real', target:seconds, repeats:1})
    let id = ''
    while (true) {
      await io.wait()
      const run = io.current()
      if (Date.now()-start > (seconds+10)*1000) throw Error('Detector timed out.')
      if (run.source !== source) throw Error('Detector source changed.')
      if (!id && run.id === previous.id && Date.now()-start < 8000) continue
      if (run.name !== name || run.gain !== gain || run.preset !== 'real' || run.target !== seconds ||
          (id && run.id !== id)) throw Error('Unexpected run. Check the detector before retrying.')
      id = run.id
      io.progress(gain,run.elapsed_us/1e6)
      if (run.running) continue
      const result = inspect(run,settings)
      await io.save({run,settings,result,note,date:new Date().toISOString()})
      if (!result.pass) throw Error('×'+gain+' failed. '+result.issues.join(' '))
      previous = run
      break
    }
  }
}

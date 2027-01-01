import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'

// Exercise the exact embedded model while keeping the preview usable via file://.
const html = readFileSync(new URL('./index.html', import.meta.url), 'utf8')
const script = html.split('<script id="detector">')[1].split('</script>')[0]
const { MockDetector, analyze, regions } = runInNewContext(script + '\n;({MockDetector, analyze, regions})')

test('each event appears once in the exported 1024-channel histogram', () => {
  for (const sample of [true, false]) {
    const run = new MockDetector(sample)
    run.advance(1)
    const first = run.total
    run.advance(600)
    assert.equal(run.elapsed, 601)
    assert.ok(run.total > first)
    const lines = run.csv('mock').split('\n')
    assert.equal(lines[2], 'Total counts of samples: ' + run.total)
    const counts = lines.slice(6).map(Number)
    assert.equal(counts.length, 1024)
    assert.equal(counts[0], 0)
    assert.equal(counts.reduce((a,b) => a+b), run.total)
  }
})

test('linear background is removed independently for each peak', () => {
  const bins = Float64Array.from({length:1024}, (_,i) => 3*i+2)
  bins[regions[0].center] += 350
  bins[regions[1].center] += 510
  assert.equal(analyze(bins,regions[0]).net, 350)
  assert.equal(analyze(bins,regions[1]).net, 510)
})

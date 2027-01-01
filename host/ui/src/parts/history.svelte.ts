import { historyRanges, type Peak, type Point } from '$lib/core'
import { read } from '$lib/state.svelte'

/** Counts over time for a run, reloaded every ten seconds while it is growing. */
export function history(source: () => { id: string; growing: boolean; peaks: Peak[] } | null) {
  // The peaks travel with their points, so the two always match.
  const none = { id: '', points: [] as Point[], peaks: [] as Peak[] }
  let loaded = $state.raw(none)
  const key = $derived(JSON.stringify(source()))
  $effect(() => {
    const query: ReturnType<typeof source> = JSON.parse(key)
    if (!query) { loaded = none; return }
    const { id, growing, peaks } = query
    let active = true
    const load = async () => {
      if (document.hidden) return
      try {
        const points = await read<Point[]>(`/runs/${id}/history?ranges=${historyRanges(peaks)}`)
        if (active) loaded = { id, points, peaks }
      } catch {
        // Not saved yet, or briefly offline: keep what is there for the same run.
        if (active && loaded.id !== id) loaded = none
      }
    }
    load()
    const timer = growing ? setInterval(load, 10_000) : undefined
    return () => { active = false; clearInterval(timer) }
  })
  return { get points() { return loaded.points }, get peaks() { return loaded.peaks } }
}

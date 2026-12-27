import type { Point } from '$lib/core'
import { read } from '$lib/state.svelte'

/** Counts over time for a run, reloaded every ten seconds while it is growing. */
export function history(source: () => { id: string; growing: boolean; ranges: string } | null) {
  let points = $state.raw<Point[]>([])
  let shown = ''
  const key = $derived(JSON.stringify(source()))
  $effect(() => {
    const query: ReturnType<typeof source> = JSON.parse(key)
    if (!query) { points = []; shown = ''; return }
    let active = true
    const load = async () => {
      if (document.hidden) return
      try {
        const next = await read<Point[]>(`/runs/${query.id}/history?ranges=${query.ranges}`)
        if (active) { points = next; shown = query.id }
      } catch {
        // Not saved yet, or briefly offline: keep what is there for the same run.
        if (active && shown !== query.id) points = []
      }
    }
    load()
    const timer = query.growing ? setInterval(load, 10_000) : undefined
    return () => { active = false; clearInterval(timer) }
  })
  return { get points() { return points } }
}

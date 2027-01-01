import { toast } from 'svelte-sonner'
import type { Entry } from './bench'
import { Failure, read, request } from './state.svelte'

export type Reading = { rig: string; point: string; value: number; unit: string; limit: string; pass: boolean; date: string; note: string }
export type Item = Entry | Reading
type Saved<T> = T & { id: string }
type Log = { entries: Entry[]; readings: Reading[] }

/** Where records were kept before the host stored them. */
const key = 'bench-v1'
const text = (e: unknown) => e instanceof Error ? e.message : String(e)
/** The same record, whatever the time it was logged at. */
const same = (a: Item, b: Item) => JSON.stringify({ ...a, date: '' }) === JSON.stringify({ ...b, date: '' })

function old(): Log | null {
  const raw = localStorage.getItem(key)
  if (raw === null) return null
  const log = JSON.parse(raw)
  if (!Array.isArray(log?.entries) || !Array.isArray(log?.readings)) throw new Error('unknown format')
  return log
}

class Journal {
  entries = $state.raw<Saved<Entry>[]>([])
  readings = $state.raw<Saved<Reading>[]>([])
  /** Files on the host that could not be read. */
  damaged = $state.raw<string[]>([])
  loaded = $state(false)
  /** Why the list may be out of date. */
  error = $state('')
  /** Old records that are still only in this browser, and why. */
  left = $state.raw<{ item: Item; reason: string }[]>([])
  leftError = $state('')
  #reads = 0
  #moving = false
  #failed: Item | null = null

  load = async () => {
    const turn = ++this.#reads
    try {
      const { entries, readings, damaged } = await read<Pick<Journal, 'entries' | 'readings' | 'damaged'>>('/bench')
      if (turn !== this.#reads) return
      Object.assign(this, { entries, readings, damaged, loaded: true, error: '' })
    } catch (e) {
      if (turn === this.#reads) this.error = `Could not read the journal: ${text(e)}`
    }
  }

  /** Throws if the host did not confirm that the record is saved. */
  async add(item: Item) {
    // The answer to an earlier try may have been lost, so repeat it exactly.
    if (this.#failed && same(this.#failed, item)) item = this.#failed
    this.#failed = item
    await request('/bench', 'POST', item)
    this.#failed = null
    await this.load()
  }

  async remove(id: string) {
    try { await request('/bench/' + encodeURIComponent(id), 'DELETE') } catch (e) {
      if (!(e instanceof Failure && e.status === 404)) throw e // already removed elsewhere
    }
    await this.load()
  }

  /** Hands old records to the host. Each leaves this browser only once the host has saved it. */
  moveOld = async () => {
    if (this.#moving) return
    this.#moving = true
    let moved = 0
    const left: { item: Item; reason: string }[] = []
    this.leftError = ''
    try {
      const log = old()
      const items: Item[] = log ? [...log.entries, ...log.readings] : []
      for (const [i, item] of items.entries()) {
        try {
          await request('/bench', 'POST', item)
          this.#forget(item)
          moved++
        } catch (e) {
          left.push({ item, reason: text(e) })
          if (e instanceof Failure && e.status < 500) continue // only this record is the problem
          left.push(...items.slice(i + 1).map(item => ({ item, reason: 'Not sent yet' })))
          break
        }
      }
    } catch (e) {
      this.leftError = `Older bench records in this browser could not be read and were left alone: ${text(e)}`
    }
    this.left = left
    this.#moving = false
    if (moved) {
      toast.success(`Moved ${moved} bench ${moved === 1 ? 'record' : 'records'} from this browser to the host`)
      this.load()
    }
  }

  discard(item: Item) {
    try {
      this.#forget(item)
      this.left = this.left.filter(l => l.item !== item)
    } catch (e) { this.leftError = `Could not change browser storage: ${text(e)}` }
  }

  /** Reads the storage again, because another tab may have changed it. */
  #forget(item: Item) {
    const log = old()
    if (!log) return
    const gone = JSON.stringify(item), keep = (x: Item) => JSON.stringify(x) !== gone
    const next = { ...log, entries: log.entries.filter(keep), readings: log.readings.filter(keep) }
    if (next.entries.length + next.readings.length) localStorage.setItem(key, JSON.stringify(next))
    else localStorage.removeItem(key)
  }
}
export const journal = new Journal()

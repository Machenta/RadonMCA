<script lang="ts">
  import { clock, count, rate, type Run } from '$lib/core'
  let { run }: { run: Run } = $props()
  const dead = $derived(run.elapsed_us ? Math.max(0, 100 - 100 * run.live_us / run.elapsed_us).toFixed(2) : '0.00')
  const readings = $derived([
    ['Counts', count(run.accepted), ''],
    ['Count rate', rate(run), 'per second'],
    ['Live time', clock(run.live_us), ''],
    ['Dead time', dead, '%'],
  ])
</script>

<dl class="grid grid-cols-2 gap-x-10 gap-y-3 sm:flex sm:flex-wrap">
  {#each readings as [label, value, unit] (label)}
    <div>
      <dt class="text-muted-foreground text-sm">{label}</dt>
      <dd class="text-2xl font-medium tracking-tight whitespace-nowrap">{value}
        {#if unit}<span class="text-muted-foreground text-sm font-normal tracking-normal">{unit}</span>{/if}</dd>
    </div>
  {/each}
</dl>

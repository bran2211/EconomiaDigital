<script lang="ts">
  export let is_status: boolean;
  export let size: 'sm' | 'md' | 'lg' = 'md';
  export let showIcon: boolean = true;

  $: statusLabel = is_status ? 'ACTIVO' : 'INACTIVO';
  $: statusClass = is_status 
    ? 'bg-green-100 text-green-800 border-green-200' 
    : 'bg-gray-100 text-gray-800 border-gray-200';
  
  $: sizeClass = {
    'sm': 'px-2 py-1 text-xs',
    'md': 'px-2.5 py-1.5 text-sm',
    'lg': 'px-3 py-2 text-base'
  }[size];
</script>

<span 
  class="inline-flex items-center gap-1.5 font-medium rounded-full border {statusClass} {sizeClass}"
  role="status"
  aria-label={`Estado del producto: ${statusLabel}`}
>
  {#if showIcon}
    {#if is_status}
      <div class="w-2 h-2 bg-green-500 rounded-full"></div>
    {:else}
      <div class="w-2 h-2 bg-gray-400 rounded-full"></div>
    {/if}
  {/if}
  {statusLabel}
</span>
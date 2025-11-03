<script lang="ts">
  import { onMount } from 'svelte';
  import { configStore, loadConfig } from '../../lib/stores/configStore';
  import type { Configuracion } from '../../lib/api/config';

  export let message: string = '';
  export let className: string = '';
  export let children: string = '';

  let config: Configuracion | null = null;
  let loading = true;

  // Subscribe to config store
  $: config = $configStore;

  onMount(async () => {
    if (!config) {
      await loadConfig();
    }
    loading = false;
  });

  // Generate WhatsApp URL with phone number and message
  $: whatsappUrl = config?.telefono
    ? `https://wa.me/${config.telefono.replace(/[^0-9]/g, '')}?text=${encodeURIComponent(message)}`
    : '#';

  $: displayPhone = config?.telefono || '+502 2222-3333';
</script>

{#if !loading && config}
  <a
    href={whatsappUrl}
    target="_blank"
    rel="noopener noreferrer"
    class={className}
  >
    {#if children}
      {@html children}
    {:else}
      💬 {displayPhone}
    {/if}
  </a>
{:else if loading}
  <span class="text-gray-400 animate-pulse">Cargando...</span>
{:else}
  <span class="text-gray-500">WhatsApp no disponible</span>
{/if}
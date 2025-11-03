<script lang="ts">
  import { onMount } from 'svelte';
  import { configStore, loadConfig } from '../../lib/stores/configStore';
  import type { Configuracion } from '../../lib/api/config';

  export let showPhone: boolean = true;
  export let showEmail: boolean = true;
  export let showAddress: boolean = false;
  export let format: 'inline' | 'block' | 'whatsapp-link' = 'inline';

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

  // Generate WhatsApp URL with phone number
  $: whatsappUrl = config?.telefono
    ? `https://wa.me/${config.telefono.replace(/[^0-9]/g, '')}`
    : '#';

  // Format phone for display (remove country code prefix for display)
  $: formattedPhone = config?.telefono || '+502 2222-3333';

  // Format company name
  $: companyName = config?.nombre_empresa || 'CompraFácil';

  // Function to generate WhatsApp URL with custom message
  export function generateWhatsAppUrl(message: string = '') {
    if (!config?.telefono) return '#';
    const phoneNumber = config.telefono.replace(/[^0-9]/g, '');
    const encodedMessage = encodeURIComponent(message);
    return `https://wa.me/${phoneNumber}?text=${encodedMessage}`;
  }
</script>

{#if !loading && config}
  {#if format === 'whatsapp-link'}
    <a
      href={whatsappUrl}
      target="_blank"
      rel="noopener noreferrer"
      class="inline-flex items-center space-x-2 text-green-600 hover:text-green-700 transition-colors"
    >
      <span>💬</span>
      <span>WhatsApp: {formattedPhone}</span>
    </a>
  {:else if format === 'block'}
    <div class="space-y-2">
      {#if showPhone}
        <div class="flex items-center space-x-2">
          <span class="text-lg">📞</span>
          <span class="font-medium">{formattedPhone}</span>
        </div>
      {/if}

      {#if showEmail && config.correo}
        <div class="flex items-center space-x-2">
          <span class="text-lg">📧</span>
          <span>{config.correo}</span>
        </div>
      {/if}

      {#if showAddress && config.direccion}
        <div class="flex items-center space-x-2">
          <span class="text-lg">📍</span>
          <span>{config.direccion}</span>
        </div>
      {/if}
    </div>
  {:else}
    <!-- Inline format -->
    <span class="inline-flex items-center space-x-4">
      {#if showPhone}
        <span class="flex items-center space-x-1">
          <span>📞</span>
          <span>{formattedPhone}</span>
        </span>
      {/if}

      {#if showEmail && config.correo}
        <span class="flex items-center space-x-1">
          <span>📧</span>
          <span>{config.correo}</span>
        </span>
      {/if}

      {#if showAddress && config.direccion}
        <span class="flex items-center space-x-1">
          <span>📍</span>
          <span>{config.direccion}</span>
        </span>
      {/if}
    </span>
  {/if}
{:else if loading}
  <span class="text-gray-400 animate-pulse">Cargando información de contacto...</span>
{:else}
  <!-- Fallback if no config loaded -->
  <span class="text-gray-500">Información de contacto no disponible</span>
{/if}
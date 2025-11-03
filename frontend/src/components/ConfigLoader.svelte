<script lang="ts">
  import { onMount } from 'svelte';
  import { loadConfig, configStore, configLoading, configError } from '../lib/stores/configStore';

  // Cargar configuración al montar el componente
  onMount(async () => {
    await loadConfig();
  });
</script>

<!-- Este componente carga la configuración en background -->
<!-- No renderiza nada visible, solo inicializa los stores -->
<div style="display: none;" data-config-loader></div>
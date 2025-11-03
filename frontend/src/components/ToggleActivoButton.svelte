<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { umbralesStockAPI, type ProductoConStock } from '../lib/api/umbralesStock';
  import { notifications } from '../lib/stores/notifications';

  export let producto: ProductoConStock;

  const dispatch = createEventDispatcher();

  let loading = false;
  let estadoActual: boolean | null = null;

  // Cargar estado inicial
  async function cargarEstado() {
    if (!producto.umbral_id) return;

    try {
      const umbral = await umbralesStockAPI.getUmbralByProducto(producto.producto_id);
      estadoActual = umbral?.activo ?? false;
    } catch (error) {
      console.error('Error cargando estado del umbral:', error);
      estadoActual = false;
    }
  }

  // Cargar al montar el componente
  cargarEstado();

  async function toggle() {
    if (!producto.umbral_id || loading) return;

    try {
      loading = true;

      if (estadoActual) {
        await umbralesStockAPI.desactivarUmbral(producto.umbral_id);
        estadoActual = false;
        notifications.add({
          type: 'success',
          title: 'Monitoreo Desactivado',
          message: `Monitoreo desactivado para ${producto.producto_nombre}`,
          duration: 3000
        });
      } else {
        await umbralesStockAPI.activarUmbral(producto.umbral_id);
        estadoActual = true;
        notifications.add({
          type: 'success',
          title: 'Monitoreo Activado',
          message: `Monitoreo activado para ${producto.producto_nombre}`,
          duration: 3000
        });
      }

      dispatch('toggle');
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'No se pudo cambiar el estado del monitoreo',
        duration: 5000
      });
      console.error('Error toggle activo:', error);
    } finally {
      loading = false;
    }
  }
</script>

<button
  class="btn btn-sm"
  class:btn-success={estadoActual}
  class:btn-secondary={!estadoActual}
  on:click={toggle}
  disabled={loading || estadoActual === null}
  title={estadoActual ? 'Click para desactivar monitoreo' : 'Click para activar monitoreo'}
>
  {#if loading}
    Cargando...
  {:else if estadoActual === null}
    ...
  {:else if estadoActual}
    ✓ Activo
  {:else}
    ✗ Inactivo
  {/if}
</button>

<style>
  .btn {
    min-width: 90px;
  }
</style>

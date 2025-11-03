<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { X, Building2, Trash2, Plus } from 'lucide-svelte';
  import { proveedoresAPI, type Proveedor } from '../lib/api/proveedores';
  import { notifications } from '../lib/stores/notifications';

  export let proveedor: Proveedor;
  export let sucursales: any[];

  const dispatch = createEventDispatcher();

  let loading = false;
  let selectedSucursalId = '';
  let condicionesEspeciales = '';
  let diasVisita = '';

  // Get available sucursales (not already linked)
  $: availableSucursales = sucursales.filter(sucursal => 
    !proveedor.sucursales?.some(ps => ps.sucursal_id === sucursal.id)
  );

  async function handleVincular() {
    if (!selectedSucursalId || loading) return;

    loading = true;
    try {
      await proveedoresAPI.linkSucursal(
        proveedor.id, 
        parseInt(selectedSucursalId), 
        {
          condiciones_especiales: condicionesEspeciales || undefined,
          dias_visita: diasVisita || undefined
        }
      );
      
      dispatch('linked');
      close();
    } catch (error) {
      notifications.add({
        type: 'error',
        message: error instanceof Error ? error.message : 'Error al vincular sucursal'
      });
    } finally {
      loading = false;
    }
  }

  async function handleDesvincular(sucursalId: number) {
    try {
      await proveedoresAPI.unlinkSucursal(proveedor.id, sucursalId);
      dispatch('linked');
      notifications.add({
        type: 'success',
        message: 'Sucursal desvinculada exitosamente'
      });
    } catch (error) {
      notifications.add({
        type: 'error',
        message: 'Error al desvincular sucursal'
      });
    }
  }

  function getSucursalNombre(sucursalId: number): string {
    return sucursales.find(s => s.id === sucursalId)?.name || 'Sucursal desconocida';
  }

  function close() {
    dispatch('close');
  }
</script>

<div class="fixed inset-0 bg-gray-500 bg-opacity-75 flex items-center justify-center p-4 z-50">
  <div class="bg-white rounded-lg shadow-xl max-w-2xl w-full max-h-[90vh] overflow-hidden flex flex-col">
    <!-- Header -->
    <div class="px-6 py-4 border-b border-gray-200 flex items-center justify-between">
      <div class="flex items-center">
        <Building2 class="h-6 w-6 text-blue-600 mr-2" />
        <div>
          <h3 class="text-lg font-medium text-gray-900">Gestionar Sucursales</h3>
          <p class="text-sm text-gray-500">{proveedor.nombre_legal}</p>
        </div>
      </div>
      <button
        on:click={close}
        class="text-gray-400 hover:text-gray-600"
      >
        <X class="h-6 w-6" />
      </button>
    </div>

    <!-- Content -->
    <div class="flex-1 overflow-y-auto p-6">
      <div class="space-y-6">
        <!-- Sucursales Vinculadas -->
        <div>
          <h4 class="text-lg font-medium text-gray-900 mb-4">
            Sucursales Vinculadas 
            {#if proveedor.sucursales?.length}
              ({proveedor.sucursales.length})
            {/if}
          </h4>
          
          {#if proveedor.sucursales && proveedor.sucursales.length > 0}
            <div class="space-y-3">
              {#each proveedor.sucursales as proveedorSucursal}
                <div class="border border-gray-200 rounded-lg p-4">
                  <div class="flex justify-between items-start">
                    <div class="flex-1">
                      <h5 class="font-medium text-gray-900">
                        {getSucursalNombre(proveedorSucursal.sucursal_id)}
                      </h5>
                      
                      {#if proveedorSucursal.condiciones_especiales}
                        <div class="mt-2">
                          <p class="text-sm font-medium text-gray-700">Condiciones Especiales:</p>
                          <p class="text-sm text-gray-600">{proveedorSucursal.condiciones_especiales}</p>
                        </div>
                      {/if}
                      
                      {#if proveedorSucursal.dias_visita}
                        <div class="mt-2">
                          <p class="text-sm font-medium text-gray-700">Días de Visita:</p>
                          <p class="text-sm text-gray-600">{proveedorSucursal.dias_visita}</p>
                        </div>
                      {/if}
                    </div>
                    
                    <button
                      on:click={() => handleDesvincular(proveedorSucursal.sucursal_id)}
                      class="ml-4 text-red-600 hover:text-red-900"
                      title="Desvincular sucursal"
                    >
                      <Trash2 class="h-4 w-4" />
                    </button>
                  </div>
                </div>
              {/each}
            </div>
          {:else}
            <div class="text-center py-6 border border-gray-200 rounded-lg bg-gray-50">
              <Building2 class="mx-auto h-8 w-8 text-gray-400" />
              <p class="mt-2 text-sm text-gray-500">No hay sucursales vinculadas</p>
            </div>
          {/if}
        </div>

        <!-- Vincular Nueva Sucursal -->
        {#if availableSucursales.length > 0}
          <div class="border-t border-gray-200 pt-6">
            <h4 class="text-lg font-medium text-gray-900 mb-4">
              <Plus class="h-5 w-5 inline mr-2" />
              Vincular Nueva Sucursal
            </h4>
            
            <div class="space-y-4">
              <!-- Selector de Sucursal -->
              <div>
                <label class="block text-sm font-medium text-gray-700 mb-1">
                  Sucursal <span class="text-red-500">*</span>
                </label>
                <select
                  bind:value={selectedSucursalId}
                  class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                >
                  <option value="">Seleccionar sucursal</option>
                  {#each availableSucursales as sucursal}
                    <option value={sucursal.id}>{sucursal.name}</option>
                  {/each}
                </select>
              </div>

              <!-- Condiciones Especiales -->
              <div>
                <label class="block text-sm font-medium text-gray-700 mb-1">
                  Condiciones Especiales
                </label>
                <textarea
                  bind:value={condicionesEspeciales}
                  rows="3"
                  class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                  placeholder="Descuentos especiales, términos de pago específicos, etc."
                ></textarea>
                <p class="mt-1 text-xs text-gray-500">Opcional: condiciones particulares para esta sucursal</p>
              </div>

              <!-- Días de Visita -->
              <div>
                <label class="block text-sm font-medium text-gray-700 mb-1">
                  Días de Visita
                </label>
                <input
                  type="text"
                  bind:value={diasVisita}
                  class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                  placeholder="Lunes y Miércoles, Cada 15 días, etc."
                />
                <p class="mt-1 text-xs text-gray-500">Opcional: frecuencia o días específicos de visita</p>
              </div>

              <!-- Button to add -->
              <div class="flex justify-end">
                <button
                  on:click={handleVincular}
                  disabled={!selectedSucursalId || loading}
                  class="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {#if loading}
                    <div class="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                  {:else}
                    <Plus class="h-4 w-4 mr-2" />
                  {/if}
                  Vincular Sucursal
                </button>
              </div>
            </div>
          </div>
        {:else}
          <div class="border-t border-gray-200 pt-6">
            <div class="text-center py-6 border border-gray-200 rounded-lg bg-yellow-50">
              <Building2 class="mx-auto h-8 w-8 text-yellow-400" />
              <p class="mt-2 text-sm text-yellow-700">
                Todas las sucursales disponibles ya están vinculadas
              </p>
            </div>
          </div>
        {/if}
      </div>
    </div>

    <!-- Footer -->
    <div class="px-6 py-4 bg-gray-50 border-t border-gray-200 flex justify-end">
      <button
        type="button"
        on:click={close}
        class="px-4 py-2 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
      >
        Cerrar
      </button>
    </div>
  </div>
</div>
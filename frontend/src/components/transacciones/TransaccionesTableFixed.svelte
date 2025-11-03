<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import {
    Eye, Edit, Trash2, RotateCcw, CheckCircle, XCircle,
    ArrowUpDown, ArrowUp, ArrowDown, MoreHorizontal, Clock
  } from 'lucide-svelte';
  import { formatPrecio } from '../../lib/utils/currency';
  import {
    type TransaccionListItem,
    type EstadoTransaccion,
    type TipoTransaccion,
    formatTransaccionNumber,
    canEdit,
    canConfirm,
    canCancel,
    canDelete
  } from '../../lib/api/transacciones';

  export let transacciones: TransaccionListItem[] = [];
  export let loading: boolean = false;
  export let sortBy: string = 'fecha';
  export let sortOrder: 'asc' | 'desc' = 'desc';

  const dispatch = createEventDispatcher<{
    view: { id: number };
    edit: { id: number };
    delete: { id: number };
    restore: { id: number };
    confirm: { id: number };
    cancel: { id: number };
    sort: { field: string };
  }>();

  // Simplified functions to avoid type issues
  function getEstadoBadgeColor(estado: EstadoTransaccion): string {
    switch (estado) {
      case 'registrado': return 'bg-yellow-100 text-yellow-800';
      case 'confirmado': return 'bg-green-100 text-green-800';
      case 'anulado': return 'bg-red-100 text-red-800';
      default: return 'bg-gray-100 text-gray-800';
    }
  }

  function getTipoBadgeColor(tipo: TipoTransaccion): string {
    switch (tipo) {
      case 'ingreso': return 'bg-green-100 text-green-800';
      case 'egreso': return 'bg-red-100 text-red-800';
      case 'transferencia': return 'bg-blue-100 text-blue-800';
      case 'venta': return 'bg-purple-100 text-purple-800';
      case 'compra': return 'bg-orange-100 text-orange-800';
      case 'ajuste_inventario': return 'bg-indigo-100 text-indigo-800';
      case 'devolucion': return 'bg-gray-100 text-gray-800';
      default: return 'bg-gray-100 text-gray-800';
    }
  }

  // Simplified permission checks based on estado
  // Funciones de validación simplificadas para la tabla
  // Solo basadas en estado ya que no tenemos acceso a la transacción completa
  function canEditTransaction(estado: EstadoTransaccion): boolean {
    return estado === 'registrado';
  }

  function canConfirmTransaction(estado: EstadoTransaccion): boolean {
    return estado === 'registrado';
  }

  function canCancelTransaction(estado: EstadoTransaccion): boolean {
    return ['registrado', 'confirmado'].includes(estado);
  }

  function canDeleteTransaction(estado: EstadoTransaccion): boolean {
    return estado === 'registrado';
  }

  function handleSort(field: string) {
    dispatch('sort', { field });
  }

  function handleView(id: number) {
    dispatch('view', { id });
  }

  function handleEdit(id: number) {
    dispatch('edit', { id });
  }

  function handleDelete(id: number) {
    dispatch('delete', { id });
  }

  function handleConfirm(id: number) {
    dispatch('confirm', { id });
  }

  function handleCancel(id: number) {
    dispatch('cancel', { id });
  }

  function getSortIcon(field: string) {
    if (sortBy !== field) return ArrowUpDown;
    return sortOrder === 'asc' ? ArrowUp : ArrowDown;
  }
</script>

<div class="bg-white shadow rounded-lg overflow-hidden">
  {#if loading}
    <div class="flex items-center justify-center py-12">
      <div class="flex items-center space-x-2">
        <div class="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-600"></div>
        <span class="text-gray-600">Cargando transacciones...</span>
      </div>
    </div>
  {:else}
    <div class="min-w-full overflow-x-auto">
      <table class="min-w-full divide-y divide-gray-200">
        <thead class="bg-gray-50">
          <tr>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              <button
                on:click={() => handleSort('numero_transaccion')}
                class="flex items-center space-x-1 hover:text-gray-700"
              >
                <span>Número</span>
                <svelte:component this={getSortIcon('numero_transaccion')} class="h-4 w-4" />
              </button>
            </th>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              <button
                on:click={() => handleSort('tipo')}
                class="flex items-center space-x-1 hover:text-gray-700"
              >
                <span>Tipo</span>
                <svelte:component this={getSortIcon('tipo')} class="h-4 w-4" />
              </button>
            </th>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              <button
                on:click={() => handleSort('estado')}
                class="flex items-center space-x-1 hover:text-gray-700"
              >
                <span>Estado</span>
                <svelte:component this={getSortIcon('estado')} class="h-4 w-4" />
              </button>
            </th>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              <button
                on:click={() => handleSort('monto_total')}
                class="flex items-center space-x-1 hover:text-gray-700"
              >
                <span>Monto</span>
                <svelte:component this={getSortIcon('monto_total')} class="h-4 w-4" />
              </button>
            </th>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              <button
                on:click={() => handleSort('fecha')}
                class="flex items-center space-x-1 hover:text-gray-700"
              >
                <span>Fecha</span>
                <svelte:component this={getSortIcon('fecha')} class="h-4 w-4" />
              </button>
            </th>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              Acciones
            </th>
          </tr>
        </thead>
        <tbody class="bg-white divide-y divide-gray-200">
          {#if transacciones.length === 0}
            <tr>
              <td colspan="6" class="px-6 py-12 text-center">
                <div class="flex flex-col items-center">
                  <Clock class="h-12 w-12 text-gray-400 mb-4" />
                  <h3 class="text-sm font-medium text-gray-900 mb-2">No hay transacciones</h3>
                  <p class="text-sm text-gray-500">No se encontraron transacciones con los filtros actuales.</p>
                </div>
              </td>
            </tr>
          {:else}
            {#each transacciones as transaccion}
              <tr class="hover:bg-gray-50">
                <td class="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                  {formatTransaccionNumber(transaccion.numero_transaccion)}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium {getTipoBadgeColor(transaccion.tipo)}">
                    {transaccion.tipo.charAt(0).toUpperCase() + transaccion.tipo.slice(1)}
                  </span>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium {getEstadoBadgeColor(transaccion.estado)}">
                    {transaccion.estado.charAt(0).toUpperCase() + transaccion.estado.slice(1)}
                  </span>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900 font-medium">
                  {formatPrecio(transaccion.monto_total)}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                  {new Date(transaccion.fecha).toLocaleDateString('es-GT')}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm font-medium">
                  <div class="flex items-center space-x-2">
                    <!-- Ver detalles -->
                    <button
                      on:click={() => handleView(transaccion.id)}
                      class="text-blue-600 hover:text-blue-900 p-1 rounded hover:bg-blue-50"
                      title="Ver detalles"
                    >
                      <Eye class="h-4 w-4" />
                    </button>

                    <!-- Editar (solo si está registrado) -->
                    {#if canEditTransaction(transaccion.estado)}
                      <button
                        on:click={() => handleEdit(transaccion.id)}
                        class="text-yellow-600 hover:text-yellow-900 p-1 rounded hover:bg-yellow-50"
                        title="Editar"
                      >
                        <Edit class="h-4 w-4" />
                      </button>
                    {/if}

                    <!-- Confirmar (solo si está registrado) -->
                    {#if canConfirmTransaction(transaccion.estado)}
                      <button
                        on:click={() => handleConfirm(transaccion.id)}
                        class="text-green-600 hover:text-green-900 p-1 rounded hover:bg-green-50"
                        title="Confirmar"
                      >
                        <CheckCircle class="h-4 w-4" />
                      </button>
                    {/if}

                    <!-- Anular (solo si está confirmado) -->
                    {#if canCancelTransaction(transaccion.estado)}
                      <button
                        on:click={() => handleCancel(transaccion.id)}
                        class="text-red-600 hover:text-red-900 p-1 rounded hover:bg-red-50"
                        title="Anular"
                      >
                        <XCircle class="h-4 w-4" />
                      </button>
                    {/if}

                    <!-- Eliminar (solo si está registrado) -->
                    {#if canDeleteTransaction(transaccion.estado)}
                      <button
                        on:click={() => handleDelete(transaccion.id)}
                        class="text-red-600 hover:text-red-900 p-1 rounded hover:bg-red-50"
                        title="Eliminar"
                      >
                        <Trash2 class="h-4 w-4" />
                      </button>
                    {/if}
                  </div>
                </td>
              </tr>
            {/each}
          {/if}
        </tbody>
      </table>
    </div>
  {/if}
</div>
<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import {
    Eye, Edit, Trash2, RotateCcw, CheckCircle, XCircle,
    ArrowUpDown, ArrowUp, ArrowDown, MoreHorizontal, Clock,
    Building2, Wallet, Users, Package
  } from 'lucide-svelte';
  import { formatPrecio } from '../../lib/utils/currency';
  import {
    type TransaccionListItem,
    getEstadoBadgeColor,
    getTipoBadgeColor,
    canEdit,
    canConfirm,
    canCancel,
    canDelete,
    canRestore,
    formatTransaccionNumber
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
    sort: { field: string; order: 'asc' | 'desc' };
  }>();

  interface Column {
    key: string;
    label: string;
    sortable: boolean;
    class?: string;
  }

  const columns: Column[] = [
    { key: 'numero_transaccion', label: 'N° Transacción', sortable: true },
    { key: 'tipo', label: 'Tipo', sortable: true },
    { key: 'estado', label: 'Estado', sortable: true },
    { key: 'sucursal_id', label: 'Sucursal', sortable: true },
    { key: 'cajas', label: 'Cajas', sortable: false },
    { key: 'cliente_proveedor', label: 'Cliente/Proveedor', sortable: false },
    { key: 'monto_total', label: 'Monto', sortable: true, class: 'text-right' },
    { key: 'fecha', label: 'Fecha', sortable: true },
    { key: 'actions', label: 'Acciones', sortable: false, class: 'text-center' }
  ];

  function handleSort(field: string) {
    if (!columns.find(c => c.key === field)?.sortable) return;

    const newOrder = sortBy === field && sortOrder === 'desc' ? 'asc' : 'desc';
    dispatch('sort', { field, order: newOrder });
  }

  function getSortIcon(field: string) {
    if (sortBy !== field) return ArrowUpDown;
    return sortOrder === 'desc' ? ArrowDown : ArrowUp;
  }

  function formatDate(dateStr: string): string {
    return new Date(dateStr).toLocaleDateString('es-GT', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  }

  function formatCajaInfo(transaccion: TransaccionListItem): string {
    const { caja_origen_id, caja_destino_id, tipo } = transaccion;

    if (tipo === 'transferencia' && caja_origen_id && caja_destino_id) {
      return `${caja_origen_id} → ${caja_destino_id}`;
    }

    if (caja_origen_id) {
      return `Caja ${caja_origen_id}`;
    }

    return '-';
  }

  function getClienteProveedorInfo(transaccion: TransaccionListItem): string {
    if (transaccion.cliente_id) {
      return `Cliente ${transaccion.cliente_id}`;
    }
    if (transaccion.proveedor_id) {
      return `Proveedor ${transaccion.proveedor_id}`;
    }
    return '-';
  }

  function getActionButtons(transaccion: TransaccionListItem) {
    // Create a mock transaccion object for the helper functions
    const mockTransaccion = {
      estado: transaccion.estado as any,
      deleted_at: undefined // Assuming list items don't show deleted status
    };

    return {
      canEdit: canEdit(mockTransaccion as any),
      canConfirm: canConfirm(mockTransaccion as any),
      canCancel: canCancel(mockTransaccion as any),
      canDelete: canDelete(mockTransaccion as any),
      canRestore: false // List view typically doesn't show deleted items
    };
  }

  function getRowClass(transaccion: TransaccionListItem): string {
    let baseClass = 'hover:bg-gray-50 transition-colors';

    if (transaccion.estado === 'anulado') {
      baseClass += ' opacity-75';
    }

    return baseClass;
  }
</script>

<div class="bg-white shadow-sm rounded-lg border border-gray-200 overflow-hidden">
  <!-- Table -->
  <div class="overflow-x-auto">
    <table class="min-w-full divide-y divide-gray-200">
      <!-- Header -->
      <thead class="bg-gray-50">
        <tr>
          {#each columns as column}
            <th
              scope="col"
              class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider {column.class || ''}"
              class:cursor-pointer={column.sortable}
              on:click={() => column.sortable && handleSort(column.key)}
            >
              <div class="flex items-center gap-2">
                <span>{column.label}</span>
                {#if column.sortable}
                  <svelte:component
                    this={getSortIcon(column.key)}
                    class="h-4 w-4 text-gray-400"
                  />
                {/if}
              </div>
            </th>
          {/each}
        </tr>
      </thead>

      <!-- Body -->
      <tbody class="bg-white divide-y divide-gray-200">
        {#if loading}
          <!-- Loading skeleton -->
          {#each Array(5) as _}
            <tr>
              <td colspan={columns.length} class="px-6 py-4">
                <div class="animate-pulse">
                  <div class="h-4 bg-gray-200 rounded w-3/4"></div>
                </div>
              </td>
            </tr>
          {/each}
        {:else if transacciones.length === 0}
          <!-- Empty state -->
          <tr>
            <td colspan={columns.length} class="px-6 py-12 text-center">
              <div class="flex flex-col items-center">
                <Package class="h-12 w-12 text-gray-400 mb-4" />
                <h3 class="text-sm font-medium text-gray-900 mb-2">No hay transacciones</h3>
                <p class="text-sm text-gray-500">No se encontraron transacciones con los filtros actuales.</p>
              </div>
            </td>
          </tr>
        {:else}
          {#each transacciones as transaccion (transaccion.id)}
            {@const actions = getActionButtons(transaccion)}
            <tr class={getRowClass(transaccion)}>
              <!-- Número de Transacción -->
              <td class="px-6 py-4 whitespace-nowrap">
                <div class="flex items-center">
                  <div class="text-sm font-medium text-gray-900">
                    {formatTransaccionNumber(transaccion.numero_transaccion)}
                  </div>
                </div>
              </td>

              <!-- Tipo -->
              <td class="px-6 py-4 whitespace-nowrap">
                <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium {getTipoBadgeColor(transaccion.tipo)}">
                  {transaccion.tipo}
                </span>
              </td>

              <!-- Estado -->
              <td class="px-6 py-4 whitespace-nowrap">
                <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium {getEstadoBadgeColor(transaccion.estado)}">
                  {#if transaccion.estado === 'registrado'}
                    <Clock class="h-3 w-3 mr-1" />
                  {:else if transaccion.estado === 'confirmado'}
                    <CheckCircle class="h-3 w-3 mr-1" />
                  {:else if transaccion.estado === 'anulado'}
                    <XCircle class="h-3 w-3 mr-1" />
                  {/if}
                  {transaccion.estado}
                </span>
              </td>

              <!-- Sucursal -->
              <td class="px-6 py-4 whitespace-nowrap">
                <div class="flex items-center text-sm text-gray-900">
                  <Building2 class="h-4 w-4 text-gray-400 mr-2" />
                  Sucursal {transaccion.sucursal_id}
                </div>
              </td>

              <!-- Cajas -->
              <td class="px-6 py-4 whitespace-nowrap">
                <div class="flex items-center text-sm text-gray-900">
                  <Wallet class="h-4 w-4 text-gray-400 mr-2" />
                  {formatCajaInfo(transaccion)}
                </div>
              </td>

              <!-- Cliente/Proveedor -->
              <td class="px-6 py-4 whitespace-nowrap">
                <div class="flex items-center text-sm text-gray-900">
                  <Users class="h-4 w-4 text-gray-400 mr-2" />
                  {getClienteProveedorInfo(transaccion)}
                </div>
              </td>

              <!-- Monto -->
              <td class="px-6 py-4 whitespace-nowrap text-right">
                <div class="text-sm font-medium text-gray-900">
                  {formatPrecio(transaccion.monto_total)} {transaccion.moneda}
                </div>
              </td>

              <!-- Fecha -->
              <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                {formatDate(transaccion.fecha)}
              </td>

              <!-- Actions -->
              <td class="px-6 py-4 whitespace-nowrap text-center text-sm font-medium">
                <div class="flex items-center justify-center gap-1">
                  <!-- View -->
                  <button
                    type="button"
                    on:click={() => dispatch('view', { id: transaccion.id })}
                    class="text-blue-600 hover:text-blue-900 p-1 rounded-md hover:bg-blue-50"
                    title="Ver detalles"
                  >
                    <Eye class="h-4 w-4" />
                  </button>

                  <!-- Edit -->
                  {#if actions.canEdit}
                    <button
                      type="button"
                      on:click={() => dispatch('edit', { id: transaccion.id })}
                      class="text-gray-600 hover:text-gray-900 p-1 rounded-md hover:bg-gray-50"
                      title="Editar"
                    >
                      <Edit class="h-4 w-4" />
                    </button>
                  {/if}

                  <!-- Confirm -->
                  {#if actions.canConfirm}
                    <button
                      type="button"
                      on:click={() => dispatch('confirm', { id: transaccion.id })}
                      class="text-green-600 hover:text-green-900 p-1 rounded-md hover:bg-green-50"
                      title="Confirmar"
                    >
                      <CheckCircle class="h-4 w-4" />
                    </button>
                  {/if}

                  <!-- Cancel -->
                  {#if actions.canCancel}
                    <button
                      type="button"
                      on:click={() => dispatch('cancel', { id: transaccion.id })}
                      class="text-red-600 hover:text-red-900 p-1 rounded-md hover:bg-red-50"
                      title="Anular"
                    >
                      <XCircle class="h-4 w-4" />
                    </button>
                  {/if}

                  <!-- Delete -->
                  {#if actions.canDelete}
                    <button
                      type="button"
                      on:click={() => dispatch('delete', { id: transaccion.id })}
                      class="text-red-600 hover:text-red-900 p-1 rounded-md hover:bg-red-50"
                      title="Eliminar"
                    >
                      <Trash2 class="h-4 w-4" />
                    </button>
                  {/if}

                  <!-- Restore -->
                  {#if actions.canRestore}
                    <button
                      type="button"
                      on:click={() => dispatch('restore', { id: transaccion.id })}
                      class="text-gray-600 hover:text-gray-900 p-1 rounded-md hover:bg-gray-50"
                      title="Restaurar"
                    >
                      <RotateCcw class="h-4 w-4" />
                    </button>
                  {/if}

                  <!-- More actions menu (optional) -->
                  <div class="relative">
                    <button
                      type="button"
                      class="text-gray-400 hover:text-gray-600 p-1 rounded-md hover:bg-gray-50"
                      title="Más opciones"
                    >
                      <MoreHorizontal class="h-4 w-4" />
                    </button>
                  </div>
                </div>
              </td>
            </tr>
          {/each}
        {/if}
      </tbody>
    </table>
  </div>

  <!-- Table Footer (optional summary) -->
  {#if !loading && transacciones.length > 0}
    <div class="bg-gray-50 px-6 py-3 border-t border-gray-200">
      <div class="flex justify-between items-center text-sm text-gray-700">
        <div>
          Mostrando {transacciones.length} transacciones
        </div>
        <div class="flex gap-4">
          {@const totalMonto = transacciones.reduce((sum, t) => sum + t.monto_total, 0)}
          <span>Total: {formatPrecio(totalMonto)}</span>
        </div>
      </div>
    </div>
  {/if}
</div>

<style>
  /* Ensure table rows have consistent height */
  tbody tr {
    height: 4rem;
  }

  /* Smooth hover transitions */
  tbody tr {
    transition: background-color 0.15s ease-in-out;
  }

  /* Action buttons hover effects */
  button {
    transition: all 0.15s ease-in-out;
  }
</style>
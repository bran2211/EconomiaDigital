<script lang="ts">
  import { onMount } from 'svelte';
  import { notifications } from '../lib/stores/notifications';
  import { currentUser } from '../lib/stores/auth';
  import { API_BASE_URL } from '../config/env';
  import ConfirmModal from './ConfirmModal.svelte';
  import { CheckCircle, Search } from 'lucide-svelte';

  interface Pedido {
    id: number;
    numero_pedido: string;
    cliente_id: number;
    estado: string;
    metodo_pago: string;
    fecha_pedido: string;
    subtotal: number;
    costo_envio: number;
    total: number;
    ruta_comprobante?: string;
    datos_entrega?: {
      nombre: string;
      telefono: string;
      direccion: string;
      comentarios?: string;
    };
    comentarios_cliente?: string;
    productos: Array<{
      id: number;
      nombre: string;
      codigo: string;
      precio_unitario: number;
      cantidad: number;
      subtotal: number;
      total: number;
    }>;
    total_productos: number;
  }

  let pedidos: Pedido[] = [];
  let loading = false;
  let currentPage = 1;
  let totalPages = 1;
  let total = 0;
  const limit = 20;
  let estadoFiltro: string = ''; // Filtro por estado (vacío = todos)
  let searchTerm: string = ''; // Término de búsqueda

  let selectedPedido: Pedido | null = null;
  let showViewModal = false;
  let showConfirmModal = false;
  let pedidoToConfirm: Pedido | null = null;
  let confirmingPedido = false;
  let showComprobanteModal = false;
  let comprobanteUrl: string | null = null;

  async function loadPedidos() {
    loading = true;
    try {
      // Construir URL con parámetros
      const params = new URLSearchParams({
        page: currentPage.toString(),
        limit: limit.toString()
      });

      if (estadoFiltro) {
        params.append('estado', estadoFiltro);
      }

      if (searchTerm.trim()) {
        params.append('search', searchTerm.trim());
      }

      const url = `${API_BASE_URL}/pedidos?${params.toString()}`;
      const response = await fetch(url);
      if (!response.ok) throw new Error('Error al cargar pedidos');

      const data = await response.json();
      pedidos = data.pedidos || [];
      total = data.pagination?.total || 0;
      totalPages = Math.ceil(total / limit);
    } catch (error) {
      console.error('Error loading pedidos:', error);
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'Error al cargar pedidos en línea',
        duration: 5000
      });
    } finally {
      loading = false;
    }
  }

  function handlePageChange(newPage: number) {
    if (newPage >= 1 && newPage <= totalPages) {
      currentPage = newPage;
      loadPedidos();
    }
  }

  function handleFiltroChange(estado: string) {
    estadoFiltro = estado;
    currentPage = 1;
    loadPedidos();
  }

  function handleSearch() {
    currentPage = 1;
    loadPedidos();
  }

  function viewPedido(pedido: Pedido) {
    selectedPedido = pedido;
    showViewModal = true;
  }

  async function cambiarEstadoPedido(pedidoId: number, nuevoEstado: string, numeroPedido: string) {
    if (!confirm(`¿Cambiar estado del pedido ${numeroPedido} a ${nuevoEstado}?`)) return;

    try {
      const response = await fetch(`${API_BASE_URL}/pedidos/${pedidoId}/cambiar-estado?nuevo_estado=${nuevoEstado}&usuario_id=6`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
      });

      if (!response.ok) throw new Error('Error al cambiar estado');

      notifications.add({
        type: 'success',
        title: 'Estado actualizado',
        message: `El pedido ${numeroPedido} ahora está en estado ${nuevoEstado}`,
        duration: 3000
      });

      loadPedidos();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al cambiar estado',
        duration: 5000
      });
    }
  }

  function confirmarPedido(pedido: Pedido) {
    pedidoToConfirm = pedido;
    showConfirmModal = true;
  }

  async function handleConfirmPedido() {
    if (!pedidoToConfirm) return;

    // Obtener el usuario actual
    const userId = $currentUser?.id || 1; // Fallback a admin si no hay usuario

    confirmingPedido = true;
    try {
      const response = await fetch(`${API_BASE_URL}/pedidos/${pedidoToConfirm.id}/confirmar?usuario_id=${userId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({ detail: 'Error desconocido' }));
        console.error('Error al confirmar pedido:', errorData);
        throw new Error(errorData.detail || `Error ${response.status}`);
      }

      const result = await response.json();
      console.log('Pedido confirmado exitosamente:', result);

      notifications.add({
        type: 'success',
        title: 'Pedido confirmado',
        message: `El pedido ${pedidoToConfirm.numero_pedido} ha sido confirmado y la venta creada`,
        duration: 3000
      });

      showConfirmModal = false;
      pedidoToConfirm = null;
      loadPedidos();
    } catch (error) {
      console.error('Error completo:', error);
      notifications.add({
        type: 'error',
        title: 'Error al confirmar pedido',
        message: error instanceof Error ? error.message : 'Error al confirmar pedido',
        duration: 5000
      });
    } finally {
      confirmingPedido = false;
    }
  }

  function getEstadoBadgeClass(estado: string): string {
    const classes: Record<string, string> = {
      'PENDIENTE': 'bg-yellow-100 text-yellow-800',
      'PENDIENTE_VALIDACION': 'bg-orange-100 text-orange-800',
      'CONFIRMADO': 'bg-green-100 text-green-800',
      'EN_PREPARACION': 'bg-blue-100 text-blue-800',
      'EN_CAMINO': 'bg-purple-100 text-purple-800',
      'ENTREGADO': 'bg-indigo-100 text-indigo-800',
      'CANCELADO': 'bg-red-100 text-red-800'
    };
    return classes[estado] || 'bg-gray-100 text-gray-800';
  }

  function formatCurrency(value: number): string {
    return `Q${(value / 100).toFixed(2)}`;
  }

  function formatDate(dateString: string): string {
    return new Date(dateString).toLocaleDateString('es-GT', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  }

  function verComprobante(url: string) {
    comprobanteUrl = url;
    showComprobanteModal = true;
  }

  onMount(() => {
    loadPedidos();
  });
</script>

<div class="container mx-auto px-4 py-8">
  <!-- Header -->
  <div class="mb-6">
    <div class="space-y-1">
      <h1 class="text-2xl font-bold bg-gradient-to-r from-slate-900 to-slate-700 bg-clip-text text-transparent">
        Pedidos en Línea
      </h1>
      <p class="text-slate-600 text-sm">Gestiona los pedidos generados desde la tienda online</p>
    </div>
  </div>

  <!-- Stats Cards -->
  <div class="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
    <div class="bg-white rounded-lg shadow p-6">
      <div class="flex items-center">
        <div class="flex-shrink-0 bg-blue-500 rounded-md p-3">
          <svg class="h-6 w-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
          </svg>
        </div>
        <div class="ml-4">
          <p class="text-sm font-medium text-gray-600">Total Pedidos Online</p>
          <p class="text-2xl font-bold text-gray-900">{total}</p>
        </div>
      </div>
    </div>

    <div class="bg-white rounded-lg shadow p-6">
      <div class="flex items-center">
        <div class="flex-shrink-0 bg-yellow-500 rounded-md p-3">
          <svg class="h-6 w-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
        </div>
        <div class="ml-4">
          <p class="text-sm font-medium text-gray-600">Pendientes</p>
          <p class="text-2xl font-bold text-gray-900">
            {pedidos.filter(p => p.estado === 'PENDIENTE' || p.estado === 'PENDIENTE_VALIDACION').length}
          </p>
        </div>
      </div>
    </div>

    <div class="bg-white rounded-lg shadow p-6">
      <div class="flex items-center">
        <div class="flex-shrink-0 bg-green-500 rounded-md p-3">
          <svg class="h-6 w-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
        </div>
        <div class="ml-4">
          <p class="text-sm font-medium text-gray-600">Confirmados</p>
          <p class="text-2xl font-bold text-gray-900">
            {pedidos.filter(p => p.estado === 'CONFIRMADO').length}
          </p>
        </div>
      </div>
    </div>
  </div>

  <!-- Buscador -->
  <div class="bg-white rounded-lg border border-gray-200 p-6 shadow-sm mb-6">
    <div class="max-w-xl">
      <label class="block text-sm font-medium text-slate-700 mb-2">Buscar pedidos</label>
      <div class="relative">
        <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
          <Search class="h-5 w-5 text-gray-400" />
        </div>
        <input
          type="text"
          bind:value={searchTerm}
          on:keyup={(e) => e.key === 'Enter' && handleSearch()}
          placeholder="Buscar por número de pedido, cliente, teléfono..."
          class="block w-full pl-10 pr-3 py-2.5 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 text-sm transition-all duration-200"
        />
        {#if searchTerm}
          <button
            type="button"
            on:click={() => { searchTerm = ''; handleSearch(); }}
            class="absolute inset-y-0 right-0 pr-3 flex items-center text-gray-400 hover:text-gray-600"
          >
            <svg class="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        {/if}
      </div>
      <p class="mt-2 text-xs text-slate-500">
        Presiona Enter para buscar o haz clic en la X para limpiar
      </p>
    </div>
  </div>

  <!-- Filtros por estado -->
  <div class="bg-white rounded-lg border border-gray-200 p-6 shadow-sm mb-6">
    <div class="flex flex-wrap items-center gap-3">
      <label class="block text-sm font-medium text-slate-700">Estado del pedido:</label>
      <div class="flex flex-wrap gap-2">
        <button
          on:click={() => handleFiltroChange('')}
          class="inline-flex items-center gap-2 px-4 py-2.5 border rounded-xl text-sm font-medium transition-all duration-200 {estadoFiltro === '' ? 'bg-gradient-to-r from-blue-600 to-blue-700 text-white border-blue-600 shadow-lg hover:shadow-xl transform hover:-translate-y-0.5' : 'border-slate-200 text-slate-700 bg-white/50 hover:bg-slate-50'} focus:outline-none focus:ring-2 focus:ring-primary-500/20"
        >
          <svg class="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16M4 18h16" />
          </svg>
          Todos
        </button>
        <button
          on:click={() => handleFiltroChange('PENDIENTE_VALIDACION')}
          class="inline-flex items-center gap-2 px-4 py-2.5 border rounded-xl text-sm font-medium transition-all duration-200 {estadoFiltro === 'PENDIENTE_VALIDACION' ? 'bg-gradient-to-r from-orange-600 to-orange-700 text-white border-orange-600 shadow-lg hover:shadow-xl transform hover:-translate-y-0.5' : 'border-orange-200 text-orange-700 bg-orange-50/50 hover:bg-orange-100'} focus:outline-none focus:ring-2 focus:ring-orange-500/20"
        >
          <svg class="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          Por Validar
        </button>
        <button
          on:click={() => handleFiltroChange('CONFIRMADO')}
          class="inline-flex items-center gap-2 px-4 py-2.5 border rounded-xl text-sm font-medium transition-all duration-200 {estadoFiltro === 'CONFIRMADO' ? 'bg-gradient-to-r from-green-600 to-green-700 text-white border-green-600 shadow-lg hover:shadow-xl transform hover:-translate-y-0.5' : 'border-green-200 text-green-700 bg-green-50/50 hover:bg-green-100'} focus:outline-none focus:ring-2 focus:ring-green-500/20"
        >
          <svg class="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          Confirmados
        </button>
      </div>
    </div>
  </div>

  <!-- Pedidos Table -->
  <div class="bg-white rounded-lg border border-gray-200 overflow-hidden shadow-sm">
    <div class="overflow-x-auto">
      <table class="min-w-full">
        <thead class="bg-gradient-to-r from-slate-50 to-slate-100/80 border-b border-slate-200/60">
          <tr>
            <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider">
              Número Pedido
            </th>
            <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider">
              Cliente
            </th>
            <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider">
              Método Pago
            </th>
            <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider">
              Fecha
            </th>
            <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider">
              Total
            </th>
            <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider">
              Estado
            </th>
            <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider">
              Acciones
            </th>
          </tr>
        </thead>
        <tbody class="bg-white divide-y divide-gray-200">
          {#if loading}
            <tr>
              <td colspan="7" class="px-6 py-4 text-center text-gray-500">
                <div class="flex justify-center items-center">
                  <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
                </div>
              </td>
            </tr>
          {:else if pedidos.length === 0}
            <tr>
              <td colspan="7" class="px-6 py-4 text-center text-gray-500">
                {#if searchTerm || estadoFiltro}
                  No se encontraron pedidos con los criterios de búsqueda
                {:else}
                  No hay pedidos en línea
                {/if}
              </td>
            </tr>
          {:else}
            {#each pedidos as pedido}
              <tr class="hover:bg-gray-50">
                <td class="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                  {pedido.numero_pedido}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                  {pedido.datos_entrega?.nombre || `Cliente #${pedido.cliente_id}`}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                  <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium {pedido.metodo_pago === 'contraentrega' ? 'bg-green-100 text-green-800' : 'bg-purple-100 text-purple-800'}">
                    {pedido.metodo_pago}
                  </span>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                  {formatDate(pedido.fecha_pedido)}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                  {formatCurrency(pedido.total)}
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                  <span class="px-2 inline-flex text-xs leading-5 font-semibold rounded-full {getEstadoBadgeClass(pedido.estado)}">
                    {pedido.estado.replace('_', ' ')}
                  </span>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm font-medium">
                  <div class="flex items-center gap-2">
                    <!-- Botón Ver Detalles -->
                    <button
                      on:click={() => viewPedido(pedido)}
                      class="p-2 text-blue-600 hover:bg-blue-50 rounded-lg transition-colors duration-200"
                      title="Ver detalle"
                    >
                      <svg class="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"/>
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"/>
                      </svg>
                    </button>

                    <!-- Botón Validar solo para pedidos pendientes de validación -->
                    {#if pedido.estado === 'PENDIENTE_VALIDACION'}
                      <button
                        on:click={() => confirmarPedido(pedido)}
                        class="p-2 text-green-600 hover:bg-green-50 rounded-lg transition-colors duration-200"
                        title="Validar comprobante y confirmar pedido"
                      >
                        <svg class="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/>
                        </svg>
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

    <!-- Pagination -->
    {#if totalPages > 1}
      <div class="bg-white px-4 py-3 flex items-center justify-between border-t border-gray-200 sm:px-6">
        <div class="flex-1 flex justify-between sm:hidden">
          <button
            on:click={() => handlePageChange(currentPage - 1)}
            disabled={currentPage === 1}
            class="relative inline-flex items-center px-4 py-2 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Anterior
          </button>
          <button
            on:click={() => handlePageChange(currentPage + 1)}
            disabled={currentPage === totalPages}
            class="ml-3 relative inline-flex items-center px-4 py-2 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Siguiente
          </button>
        </div>
        <div class="hidden sm:flex-1 sm:flex sm:items-center sm:justify-between">
          <div>
            <p class="text-sm text-gray-700">
              Mostrando <span class="font-medium">{(currentPage - 1) * limit + 1}</span> a
              <span class="font-medium">{Math.min(currentPage * limit, total)}</span> de
              <span class="font-medium">{total}</span> resultados
            </p>
          </div>
          <div>
            <nav class="relative z-0 inline-flex rounded-md shadow-sm -space-x-px" aria-label="Pagination">
              <button
                on:click={() => handlePageChange(currentPage - 1)}
                disabled={currentPage === 1}
                class="relative inline-flex items-center px-2 py-2 rounded-l-md border border-gray-300 bg-white text-sm font-medium text-gray-500 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <span class="sr-only">Anterior</span>
                <svg class="h-5 w-5" fill="currentColor" viewBox="0 0 20 20">
                  <path fill-rule="evenodd" d="M12.707 5.293a1 1 0 010 1.414L9.414 10l3.293 3.293a1 1 0 01-1.414 1.414l-4-4a1 1 0 010-1.414l4-4a1 1 0 011.414 0z" clip-rule="evenodd" />
                </svg>
              </button>

              {#each Array(totalPages) as _, i}
                {#if i + 1 === 1 || i + 1 === totalPages || (i + 1 >= currentPage - 1 && i + 1 <= currentPage + 1)}
                  <button
                    on:click={() => handlePageChange(i + 1)}
                    class="relative inline-flex items-center px-4 py-2 border border-gray-300 bg-white text-sm font-medium {i + 1 === currentPage ? 'text-blue-600 bg-blue-50' : 'text-gray-700 hover:bg-gray-50'}"
                  >
                    {i + 1}
                  </button>
                {:else if i + 1 === currentPage - 2 || i + 1 === currentPage + 2}
                  <span class="relative inline-flex items-center px-4 py-2 border border-gray-300 bg-white text-sm font-medium text-gray-700">
                    ...
                  </span>
                {/if}
              {/each}

              <button
                on:click={() => handlePageChange(currentPage + 1)}
                disabled={currentPage === totalPages}
                class="relative inline-flex items-center px-2 py-2 rounded-r-md border border-gray-300 bg-white text-sm font-medium text-gray-500 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <span class="sr-only">Siguiente</span>
                <svg class="h-5 w-5" fill="currentColor" viewBox="0 0 20 20">
                  <path fill-rule="evenodd" d="M7.293 14.707a1 1 0 010-1.414L10.586 10 7.293 6.707a1 1 0 011.414-1.414l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0z" clip-rule="evenodd" />
                </svg>
              </button>
            </nav>
          </div>
        </div>
      </div>
    {/if}
  </div>
</div>

<!-- View Pedido Modal -->
{#if showViewModal && selectedPedido}
  <div class="fixed inset-0 z-50 overflow-y-auto" role="dialog">
    <div class="flex items-end justify-center min-h-screen pt-4 px-4 pb-20 text-center sm:block sm:p-0">
      <div class="fixed inset-0 bg-gray-500 bg-opacity-75 transition-opacity" on:click={() => showViewModal = false}></div>

      <div class="inline-block align-bottom bg-white rounded-lg text-left overflow-hidden shadow-xl transform transition-all sm:my-8 sm:align-middle sm:max-w-2xl sm:w-full">
        <div class="bg-white px-4 pt-5 pb-4 sm:p-6 sm:pb-4">
          <h3 class="text-lg leading-6 font-medium text-gray-900 mb-4">
            Detalle del Pedido {selectedPedido.numero_pedido}
          </h3>

          <div class="space-y-4">
            <div>
              <p class="text-sm font-medium text-gray-500">Estado</p>
              <span class="px-2 inline-flex text-xs leading-5 font-semibold rounded-full {getEstadoBadgeClass(selectedPedido.estado)}">
                {selectedPedido.estado.replace('_', ' ')}
              </span>
            </div>

            {#if selectedPedido.datos_entrega}
              <div>
                <p class="text-sm font-medium text-gray-500">Datos de Entrega</p>
                <p class="text-sm text-gray-900">{selectedPedido.datos_entrega.nombre}</p>
                <p class="text-sm text-gray-600">{selectedPedido.datos_entrega.telefono}</p>
                <p class="text-sm text-gray-600">{selectedPedido.datos_entrega.direccion}</p>
                {#if selectedPedido.datos_entrega.comentarios}
                  <p class="text-sm text-gray-600 mt-1">{selectedPedido.datos_entrega.comentarios}</p>
                {/if}
              </div>
            {/if}

            {#if selectedPedido.metodo_pago === 'transferencia' && selectedPedido.ruta_comprobante}
              <div>
                <p class="text-sm font-medium text-gray-500 mb-2">Comprobante de Transferencia</p>
                <button
                  type="button"
                  on:click={() => verComprobante(selectedPedido.ruta_comprobante)}
                  class="inline-flex items-center px-3 py-2 border border-gray-300 shadow-sm text-sm leading-4 font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
                >
                  <svg class="h-4 w-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"/>
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"/>
                  </svg>
                  Ver Comprobante
                </button>
              </div>
            {/if}

            <div>
              <p class="text-sm font-medium text-gray-500">Productos ({selectedPedido.total_productos})</p>
              <ul class="mt-2 space-y-2">
                {#each selectedPedido.productos as producto}
                  <li class="flex justify-between text-sm">
                    <span>{producto.nombre} x{producto.cantidad}</span>
                    <span class="font-medium">{formatCurrency(producto.total)}</span>
                  </li>
                {/each}
              </ul>
            </div>

            <div class="border-t pt-4">
              <div class="flex justify-between text-sm">
                <span>Subtotal</span>
                <span>{formatCurrency(selectedPedido.subtotal)}</span>
              </div>
              <div class="flex justify-between text-sm">
                <span>Envío</span>
                <span>{formatCurrency(selectedPedido.costo_envio)}</span>
              </div>
              <div class="flex justify-between text-base font-bold mt-2">
                <span>Total</span>
                <span>{formatCurrency(selectedPedido.total)}</span>
              </div>
            </div>
          </div>
        </div>

        <div class="bg-gray-50 px-4 py-3 sm:px-6 sm:flex sm:flex-row-reverse">
          {#if selectedPedido.estado === 'PENDIENTE' || selectedPedido.estado === 'PENDIENTE_VALIDACION'}
            <button
              type="button"
              on:click={() => {
                showViewModal = false;
                confirmarPedido(selectedPedido);
              }}
              class="w-full inline-flex justify-center rounded-md border border-transparent shadow-sm px-4 py-2 bg-green-600 text-base font-medium text-white hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500 sm:ml-3 sm:w-auto sm:text-sm"
            >
              Confirmar Pedido
            </button>
          {/if}
          <button
            type="button"
            on:click={() => showViewModal = false}
            class="mt-3 w-full inline-flex justify-center rounded-md border border-gray-300 shadow-sm px-4 py-2 bg-white text-base font-medium text-gray-700 hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 sm:mt-0 sm:ml-3 sm:w-auto sm:text-sm"
          >
            Cerrar
          </button>
        </div>
      </div>
    </div>
  </div>
{/if}

<!-- Confirm Modal -->
{#if showConfirmModal && pedidoToConfirm}
  <div class="fixed inset-0 z-50 overflow-y-auto">
    <div class="flex items-center justify-center min-h-screen pt-4 px-4 pb-20 text-center sm:block sm:p-0">
      <div class="fixed inset-0 bg-gray-500 bg-opacity-75 transition-opacity" on:click={() => { showConfirmModal = false; pedidoToConfirm = null; }}></div>

      <span class="hidden sm:inline-block sm:align-middle sm:h-screen" aria-hidden="true">&#8203;</span>

      <div class="inline-block align-bottom bg-white rounded-lg px-4 pt-5 pb-4 text-left overflow-hidden shadow-xl transform transition-all sm:my-8 sm:align-middle sm:max-w-lg sm:w-full sm:p-6">
        <div>
          <div class="mx-auto flex items-center justify-center h-12 w-12 rounded-full bg-green-100 mb-4">
            <CheckCircle class="h-6 w-6 text-green-600" />
          </div>

          <div class="text-center">
            <h3 class="text-lg leading-6 font-medium text-gray-900">
              Confirmar Pedido
            </h3>
            <div class="mt-2">
              <p class="text-sm text-gray-500">
                ¿Estás seguro de que deseas confirmar el pedido <strong>{pedidoToConfirm.numero_pedido}</strong>? Esto creará la venta automáticamente.
              </p>
            </div>
          </div>
        </div>

        <div class="mt-5 sm:mt-6 sm:grid sm:grid-cols-2 sm:gap-3 sm:grid-flow-row-dense">
          <button
            type="button"
            disabled={confirmingPedido}
            on:click={handleConfirmPedido}
            class="w-full inline-flex justify-center rounded-md border border-transparent shadow-sm px-4 py-2 bg-green-600 text-base font-medium text-white hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500 sm:col-start-2 sm:text-sm disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {#if confirmingPedido}
              <svg class="animate-spin -ml-1 mr-2 h-4 w-4 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
              </svg>
            {/if}
            Confirmar Pedido
          </button>
          <button
            type="button"
            disabled={confirmingPedido}
            on:click={() => { showConfirmModal = false; pedidoToConfirm = null; }}
            class="mt-3 w-full inline-flex justify-center rounded-md border border-gray-300 shadow-sm px-4 py-2 bg-white text-base font-medium text-gray-700 hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 sm:mt-0 sm:col-start-1 sm:text-sm disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Cancelar
          </button>
        </div>
      </div>
    </div>
  </div>
{/if}

<!-- Modal de Comprobante -->
{#if showComprobanteModal && comprobanteUrl}
  <div class="fixed inset-0 z-50 overflow-y-auto" role="dialog">
    <div class="flex items-center justify-center min-h-screen pt-4 px-4 pb-20 text-center sm:p-0">
      <!-- Backdrop -->
      <div
        class="fixed inset-0 bg-gray-900 bg-opacity-75 transition-opacity"
        on:click={() => { showComprobanteModal = false; comprobanteUrl = null; }}
      ></div>

      <!-- Modal -->
      <div class="inline-block align-bottom bg-white rounded-lg text-left overflow-hidden shadow-xl transform transition-all sm:my-8 sm:align-middle sm:max-w-7xl sm:w-full">
        <!-- Header -->
        <div class="bg-white px-4 pt-5 pb-4 sm:p-6 border-b border-gray-200">
          <div class="flex items-center justify-between">
            <h3 class="text-lg leading-6 font-medium text-gray-900">
              Comprobante de Transferencia
            </h3>
            <button
              type="button"
              on:click={() => { showComprobanteModal = false; comprobanteUrl = null; }}
              class="rounded-md text-gray-400 hover:text-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <span class="sr-only">Cerrar</span>
              <svg class="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
              </svg>
            </button>
          </div>
        </div>

        <!-- Contenido -->
        <div class="bg-gray-50 px-4 py-6 sm:p-8">
          <div class="flex justify-center items-center">
            <img
              src={comprobanteUrl}
              alt="Comprobante de transferencia"
              class="w-full h-auto max-h-[85vh] object-contain rounded-lg shadow-lg"
              on:error={(e) => {
                e.target.src = '/placeholder-image.svg';
                e.target.alt = 'Error al cargar el comprobante';
              }}
            />
          </div>
        </div>

        <!-- Footer -->
        <div class="bg-gray-50 px-4 py-3 sm:px-6 sm:flex sm:flex-row-reverse border-t border-gray-200">
          <a
            href={comprobanteUrl}
            target="_blank"
            rel="noopener noreferrer"
            class="w-full inline-flex justify-center rounded-md border border-transparent shadow-sm px-4 py-2 bg-blue-600 text-base font-medium text-white hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 sm:ml-3 sm:w-auto sm:text-sm"
          >
            <svg class="h-4 w-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14"/>
            </svg>
            Abrir en nueva pestaña
          </a>
          <button
            type="button"
            on:click={() => { showComprobanteModal = false; comprobanteUrl = null; }}
            class="mt-3 w-full inline-flex justify-center rounded-md border border-gray-300 shadow-sm px-4 py-2 bg-white text-base font-medium text-gray-700 hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 sm:mt-0 sm:ml-3 sm:w-auto sm:text-sm"
          >
            Cerrar
          </button>
        </div>
      </div>
    </div>
  </div>
{/if}

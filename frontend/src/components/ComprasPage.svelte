<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Plus,
    Search,
    Edit,
    Eye,
    ShoppingBag,
    Calendar,
    User,
    CreditCard,
    CheckCircle,
    Clock,
    Package,
    XCircle,
    AlertTriangle,
    ChevronLeft,
    ChevronRight,
    Filter,
    Receipt
  } from 'lucide-svelte';
  import { comprasAPI, type Compra, type CompraPaginatedResponse, type CompraListParams } from '../lib/api/compras';
  import { notifications } from '../lib/stores/notifications';
  import { currentUser } from '../lib/stores/auth';
  import { canCreateVentas, userCaja, cajaError } from '../lib/stores/caja';
  import ViewCompraModal from './ViewCompraModal.svelte';
  import ConfirmCompraStatusChangeModal from './ConfirmCompraStatusChangeModal.svelte';
  import LoadingSpinner from './LoadingSpinner.svelte';

  let compras: Compra[] = [];
  let pagination = {
    page: 1,
    limit: 10,
    total: 0,
    total_pages: 1,
    has_next: false,
    has_prev: false
  };

  let loading = false;
  let searchTerm = '';
  let estadoFilter: 'CREADO' | 'VALIDADO' | 'AUTORIZADO' | 'RECIBIDO' | 'CERRADO' | 'ANULADO' | '' = '';
  let tipoCompraFilter: 'CONTADO' | 'CREDITO' | 'TRANSFERENCIA' | '' = '';
  let fechaDesde = '';
  let fechaHasta = '';

  // Modals
  let showViewModal = false;
  let viewingCompra: Compra | null = null;
  let showConfirmStatusChange = false;
  let statusChangeData: { compra: Compra; action: string; newStatus: string } | null = null;


  const tipoCompraLabels = {
    CONTADO: 'Contado',
    CREDITO: 'Crédito',
    TRANSFERENCIA: 'Transferencia'
  };

  const estadoLabels = {
    CREADO: 'Creado',
    VALIDADO: 'Validado',
    AUTORIZADO: 'Autorizado',
    RECIBIDO: 'Recibido',
    CERRADO: 'Cerrado',
    ANULADO: 'Anulado'
  };

  const getEstadoBadgeClass = (estado: string) => {
    switch (estado) {
      case 'CREADO': return 'bg-yellow-50 text-yellow-700 ring-yellow-600/20';
      case 'VALIDADO': return 'bg-blue-50 text-blue-700 ring-blue-600/20';
      case 'AUTORIZADO': return 'bg-green-50 text-green-700 ring-green-600/20';
      case 'RECIBIDO': return 'bg-purple-50 text-purple-700 ring-purple-600/20';
      case 'CERRADO': return 'bg-gray-50 text-gray-700 ring-gray-600/20';
      case 'ANULADO': return 'bg-red-50 text-red-700 ring-red-600/20';
      default: return 'bg-slate-50 text-slate-700 ring-slate-600/20';
    }
  };

  const getTipoCompraBadgeClass = (tipo: string) => {
    switch (tipo) {
      case 'CONTADO': return 'bg-emerald-50 text-emerald-700 ring-emerald-600/20';
      case 'CREDITO': return 'bg-amber-50 text-amber-700 ring-amber-600/20';
      case 'TRANSFERENCIA': return 'bg-indigo-50 text-indigo-700 ring-indigo-600/20';
      default: return 'bg-slate-50 text-slate-700 ring-slate-600/20';
    }
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('es-ES', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('es-GT', {
      style: 'currency',
      currency: 'GTQ',
      minimumFractionDigits: 2
    }).format(amount);
  };


  async function loadCompras() {
    if (loading) return;

    loading = true;
    try {
      const params: CompraListParams = {
        page: pagination.page,
        limit: pagination.limit,
        search: searchTerm || undefined,
        estado: estadoFilter || undefined,
        tipo_compra: tipoCompraFilter || undefined,
        fecha_desde: fechaDesde || undefined,
        fecha_hasta: fechaHasta || undefined,
        order_by: 'created_at',
        order_direction: 'desc'
      };

      const response = await comprasAPI.getCompras(params);
      compras = response.compras || [];
      pagination = response.pagination || {
        page: 1,
        limit: 10,
        total: 0,
        total_pages: 1,
        has_next: false,
        has_prev: false
      };
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al cargar compras',
        duration: 5000
      });
    } finally {
      loading = false;
    }
  }

  function handleSearch() {
    pagination.page = 1;
    loadCompras();
  }

  function handleFilterChange() {
    pagination.page = 1;
    loadCompras();
  }

  function goToPage(page: number) {
    pagination.page = page;
    loadCompras();
  }

  function openCreateCompra() {
    if (!$canCreateVentas) {
      notifications.add({
        type: 'error',
        title: 'Sin permisos',
        message: 'No tienes una caja asignada para crear compras',
        duration: 3000
      });
      return;
    }
    window.location.href = '/panel/compras/crear';
  }

  function openEditCompra(compra: Compra) {
    if (compra.estado !== 'CREADO') {
      notifications.add({
        type: 'warning',
        title: 'No editable',
        message: 'Solo se pueden editar compras en estado CREADO',
        duration: 3000
      });
      return;
    }
    window.location.href = `/panel/compras/editar/${compra.id}`;
  }

  function openViewModal(compra: Compra) {
    viewingCompra = compra;
    showViewModal = true;
  }

  function openStatusChange(compra: Compra, action: string, newStatus: string) {
    statusChangeData = { compra, action, newStatus };
    showConfirmStatusChange = true;
  }

  async function handleStatusChange() {
    if (!statusChangeData) return;

    try {
      const { compra, action, newStatus } = statusChangeData;

      switch (action) {
        case 'validar':
          await comprasAPI.validarCompra(compra.id!);
          break;
        case 'autorizar':
          await comprasAPI.autorizarCompra(compra.id!);
          break;
        case 'anular':
          await comprasAPI.anularCompra(compra.id!);
          break;
        case 'cambiar_estado':
          await comprasAPI.cambiarEstado(compra.id!, newStatus);
          break;
      }

      notifications.add({
        type: 'success',
        title: 'Estado actualizado',
        message: `La compra ${compra.numero_compra} ha sido ${action === 'anular' ? 'anulada' : 'actualizada'} exitosamente`,
        duration: 3000
      });

      showConfirmStatusChange = false;
      statusChangeData = null;
      loadCompras();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al cambiar estado de la compra',
        duration: 5000
      });
    }
  }

  function getAvailableActions(compra: Compra) {
    const actions = [];

    switch (compra.estado) {
      case 'CREADO':
        actions.push(
          { action: 'validar', label: 'Validar', icon: CheckCircle, class: 'text-blue-600 hover:bg-blue-50' },
          { action: 'anular', label: 'Anular', icon: XCircle, class: 'text-red-600 hover:bg-red-50' }
        );
        break;
      case 'VALIDADO':
        actions.push(
          { action: 'autorizar', label: 'Autorizar', icon: CheckCircle, class: 'text-green-600 hover:bg-green-50' },
          { action: 'anular', label: 'Anular', icon: XCircle, class: 'text-red-600 hover:bg-red-50' }
        );
        break;
      case 'AUTORIZADO':
        actions.push(
          { action: 'recibido', label: 'Recibido', icon: Package, class: 'text-purple-600 hover:bg-purple-50' },
          { action: 'anular', label: 'Anular', icon: XCircle, class: 'text-red-600 hover:bg-red-50' }
        );
        break;
      case 'RECIBIDO':
        actions.push(
          { action: 'cerrado', label: 'Cerrado', icon: CheckCircle, class: 'text-gray-600 hover:bg-gray-50' }
        );
        break;
    }

    return actions;
  }

  onMount(() => {
    loadCompras();
  });
</script>

<div>
  <!-- Header -->
  <div class="mb-6">
    <div class="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
      <div class="space-y-1">
        <h1 class="text-2xl font-bold bg-gradient-to-r from-slate-900 to-slate-700 bg-clip-text text-transparent">
          Gestión de Compras
        </h1>
        <p class="text-slate-600 text-sm">Administra las compras a proveedores del sistema</p>
      </div>
      <div class="flex gap-3">
        <a
          href="/panel/compras/pendientes-validacion"
          class="inline-flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-blue-600 to-blue-700 text-white text-sm font-medium rounded-xl hover:from-blue-700 hover:to-blue-800 transition-all duration-200 shadow-lg hover:shadow-xl transform hover:-translate-y-0.5"
        >
          <Clock class="h-4 w-4" />
          <span class="hidden sm:inline">Pendientes Validación</span>
        </a>
        <a
          href="/panel/compras/pendientes-autorizacion"
          class="inline-flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-green-600 to-green-700 text-white text-sm font-medium rounded-xl hover:from-green-700 hover:to-green-800 transition-all duration-200 shadow-lg hover:shadow-xl transform hover:-translate-y-0.5"
        >
          <CheckCircle class="h-4 w-4" />
          <span class="hidden sm:inline">Pendientes Autorización</span>
        </a>
        <button
          on:click={openCreateCompra}
          disabled={!$canCreateVentas}
          class="inline-flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-primary-600 to-primary-700 text-white text-sm font-medium rounded-xl hover:from-primary-700 hover:to-primary-800 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2 transition-all duration-200 shadow-lg hover:shadow-xl transform hover:-translate-y-0.5 disabled:opacity-50 disabled:cursor-not-allowed disabled:transform-none"
        >
          <Plus class="h-4 w-4" />
          <span class="hidden sm:inline">Nueva Compra</span>
          <span class="sm:hidden">Nueva</span>
        </button>
      </div>
    </div>
  </div>

  <!-- Main Content -->
  <div class="space-y-6">
    <!-- Filters Card -->
    <div class="bg-white rounded-lg border border-gray-200 p-6 shadow-sm">
      <div class="grid grid-cols-1 md:grid-cols-4 gap-4 items-end">
        <!-- Search -->
        <div class="md:col-span-2">
          <label class="block text-sm font-medium text-slate-700 mb-2">Buscar compras</label>
          <div class="relative">
            <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
              <Search class="h-4 w-4 text-slate-400" />
            </div>
            <input
              bind:value={searchTerm}
              on:keyup={(e) => e.key === 'Enter' && handleSearch()}
              type="text"
              placeholder="Número de compra, proveedor..."
              class="block w-full pl-10 pr-3 py-2.5 border border-slate-200 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 bg-white/50"
            />
          </div>
        </div>

        <!-- Estado Filter -->
        <div>
          <label class="block text-sm font-medium text-slate-700 mb-2">Estado</label>
          <select
            bind:value={estadoFilter}
            on:change={handleFilterChange}
            class="block w-full px-3 py-2.5 border border-slate-200 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 bg-white/50"
          >
            <option value="">Todos</option>
            <option value="CREADO">Creado</option>
            <option value="VALIDADO">Validado</option>
            <option value="AUTORIZADO">Autorizado</option>
            <option value="RECIBIDO">Recibido</option>
            <option value="CERRADO">Cerrado</option>
            <option value="ANULADO">Anulado</option>
          </select>
        </div>

        <!-- Tipo Compra Filter -->
        <div>
          <label class="block text-sm font-medium text-slate-700 mb-2">Tipo</label>
          <select
            bind:value={tipoCompraFilter}
            on:change={handleFilterChange}
            class="block w-full px-3 py-2.5 border border-slate-200 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 bg-white/50"
          >
            <option value="">Todos</option>
            <option value="CONTADO">Contado</option>
            <option value="CREDITO">Crédito</option>
            <option value="TRANSFERENCIA">Transferencia</option>
          </select>
        </div>

        <!-- Date Range -->
        <div class="grid grid-cols-2 gap-2">
          <div>
            <label class="block text-sm font-medium text-slate-700 mb-2">Desde</label>
            <input
              bind:value={fechaDesde}
              on:change={handleFilterChange}
              type="date"
              class="block w-full px-3 py-2.5 border border-slate-200 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 bg-white/50"
            />
          </div>
          <div>
            <label class="block text-sm font-medium text-slate-700 mb-2">Hasta</label>
            <input
              bind:value={fechaHasta}
              on:change={handleFilterChange}
              type="date"
              class="block w-full px-3 py-2.5 border border-slate-200 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 bg-white/50"
            />
          </div>
        </div>
      </div>
    </div>

    <!-- Loading -->
    {#if loading}
      <div class="flex justify-center items-center h-64">
        <LoadingSpinner />
      </div>
    {:else}
      <!-- Compras Table -->
      <div class="bg-white rounded-lg border border-gray-200 overflow-hidden shadow-sm">
        <div class="overflow-x-auto">
          <table class="min-w-full">
            <thead class="bg-gradient-to-r from-slate-50 to-slate-100/80 border-b border-slate-200/60">
              <tr>
                <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider">
                  Compra
                </th>
                <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider hidden sm:table-cell">
                  Proveedor
                </th>
                <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider">
                  Estado
                </th>
                <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider hidden lg:table-cell">
                  Tipo
                </th>
                <th class="px-6 py-4 text-right text-xs font-semibold text-slate-600 uppercase tracking-wider">
                  Total
                </th>
                <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider hidden lg:table-cell">
                  Fecha
                </th>
                <th class="px-6 py-4 text-center text-xs font-semibold text-slate-600 uppercase tracking-wider">
                  Acciones
                </th>
              </tr>
            </thead>
            <tbody class="bg-white/50 divide-y divide-slate-200/60">
              {#each (compras || []) as compra (compra.id)}
                <tr class="hover:bg-slate-50/50 transition-colors duration-150">
                  <!-- Compra Info -->
                  <td class="px-6 py-4">
                    <div class="flex items-center">
                      <div class="flex-shrink-0">
                        <div class="h-11 w-11 rounded-full bg-gradient-to-br from-primary-500 to-primary-600 flex items-center justify-center ring-2 ring-white shadow-sm">
                          <ShoppingBag class="h-5 w-5 text-white" />
                        </div>
                      </div>
                      <div class="ml-4">
                        <div class="flex items-center gap-2">
                          <div class="text-sm font-semibold text-slate-900">
                            #{compra.numero_compra || compra.id}
                          </div>
                        </div>
                        <div class="text-xs text-slate-500 flex items-center gap-2">
                          <span>ID: {compra.id}</span>
                        </div>
                      </div>
                    </div>
                  </td>

                  <!-- Proveedor (hidden on mobile) -->
                  <td class="px-6 py-4 hidden sm:table-cell">
                    <div class="text-sm text-slate-700">
                      <User class="h-3.5 w-3.5 inline mr-2 text-slate-400" />
                      {compra.proveedor_nombre || `Proveedor #${compra.proveedor_id}`}
                    </div>
                  </td>

                  <!-- Estado -->
                  <td class="px-6 py-4">
                    <span class="inline-flex px-3 py-1 text-xs font-medium rounded-full ring-1 ring-inset {getEstadoBadgeClass(compra.estado)}">
                      {estadoLabels[compra.estado]}
                    </span>
                  </td>

                  <!-- Tipo (hidden on mobile) -->
                  <td class="px-6 py-4 hidden lg:table-cell">
                    <span class="inline-flex px-3 py-1 text-xs font-medium rounded-full ring-1 ring-inset {getTipoCompraBadgeClass(compra.tipo_compra)}">
                      {tipoCompraLabels[compra.tipo_compra]}
                    </span>
                  </td>

                  <!-- Total -->
                  <td class="px-6 py-4 text-right">
                    <div class="text-sm font-semibold text-slate-900">
                      {formatCurrency(compra.total)}
                    </div>
                    {#if compra.total_descuento && compra.total_descuento > 0}
                      <div class="text-xs text-red-600">
                        -{formatCurrency(compra.total_descuento)} desc.
                      </div>
                    {/if}
                  </td>

                  <!-- Fecha (hidden on mobile) -->
                  <td class="px-6 py-4 hidden lg:table-cell">
                    <div class="text-sm text-slate-500">
                      <Calendar class="h-3.5 w-3.5 inline mr-1" />
                      {compra.created_at ? formatDate(compra.created_at) : '-'}
                    </div>
                  </td>

                  <!-- Actions -->
                  <td class="px-6 py-4 text-center">
                    <div class="flex items-center justify-center space-x-1">
                      <button
                        on:click={() => openViewModal(compra)}
                        class="p-2 text-slate-400 hover:text-primary-600 hover:bg-primary-50 rounded-lg transition-all duration-150"
                        title="Ver detalle"
                      >
                        <Eye class="h-4 w-4" />
                      </button>

                      {#if compra.estado === 'CREADO'}
                        <button
                          on:click={() => openEditCompra(compra)}
                          class="p-2 text-slate-400 hover:text-blue-600 hover:bg-blue-50 rounded-lg transition-all duration-150"
                          title="Editar compra"
                        >
                          <Edit class="h-4 w-4" />
                        </button>
                      {/if}

                      {#each getAvailableActions(compra) as actionItem}
                        <button
                          on:click={() => {
                            if (actionItem.action === 'validar') {
                              openStatusChange(compra, 'validar', 'VALIDADO');
                            } else if (actionItem.action === 'autorizar') {
                              openStatusChange(compra, 'autorizar', 'AUTORIZADO');
                            } else if (actionItem.action === 'anular') {
                              openStatusChange(compra, 'anular', 'ANULADO');
                            } else if (actionItem.action === 'recibido') {
                              openStatusChange(compra, 'cambiar_estado', 'RECIBIDO');
                            } else if (actionItem.action === 'cerrado') {
                              openStatusChange(compra, 'cambiar_estado', 'CERRADO');
                            }
                          }}
                          class="p-2 text-slate-400 hover:{actionItem.class} rounded-lg transition-all duration-150"
                          title={actionItem.label}
                        >
                          <svelte:component this={actionItem.icon} class="h-4 w-4" />
                        </button>
                      {/each}
                    </div>
                  </td>
                </tr>
              {:else}
                <tr>
                  <td colspan="7" class="px-6 py-16 text-center">
                    <div class="flex flex-col items-center">
                      <div class="h-16 w-16 rounded-full bg-slate-100 flex items-center justify-center mb-4">
                        <ShoppingBag class="h-8 w-8 text-slate-400" />
                      </div>
                      <h3 class="text-sm font-semibold text-slate-900 mb-1">No se encontraron compras</h3>
                      <p class="text-sm text-slate-500 mb-4">
                        {searchTerm || estadoFilter || tipoCompraFilter ? 'Intenta cambiar los filtros o crear una nueva compra' : 'Comienza creando tu primera compra'}
                      </p>
                      {#if !searchTerm && !estadoFilter && !tipoCompraFilter && $canCreateVentas}
                        <button
                          on:click={openCreateCompra}
                          class="inline-flex items-center gap-2 px-4 py-2 bg-primary-600 text-white text-sm font-medium rounded-lg hover:bg-primary-700 transition-colors"
                        >
                          <Plus class="h-4 w-4" />
                          Crear Compra
                        </button>
                      {/if}
                    </div>
                  </td>
                </tr>
              {/each}
            </tbody>
          </table>
        </div>

        <!-- Pagination -->
        {#if pagination.total_pages > 1}
          <div class="bg-white/50 backdrop-blur-sm px-6 py-4 flex items-center justify-between border-t border-slate-200/60">
            <!-- Mobile pagination -->
            <div class="flex-1 flex justify-between sm:hidden">
              <button
                on:click={() => goToPage(pagination.page - 1)}
                disabled={!pagination.has_prev}
                class="inline-flex items-center gap-2 px-4 py-2 border border-slate-300 text-sm font-medium rounded-xl text-slate-700 bg-white/80 hover:bg-white disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                <ChevronLeft class="h-4 w-4" />
                Anterior
              </button>
              <button
                on:click={() => goToPage(pagination.page + 1)}
                disabled={!pagination.has_next}
                class="inline-flex items-center gap-2 px-4 py-2 border border-slate-300 text-sm font-medium rounded-xl text-slate-700 bg-white/80 hover:bg-white disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                Siguiente
                <ChevronRight class="h-4 w-4" />
              </button>
            </div>

            <!-- Desktop pagination -->
            <div class="hidden sm:flex-1 sm:flex sm:items-center sm:justify-between">
              <div>
                <p class="text-sm text-slate-600">
                  Mostrando
                  <span class="font-semibold text-slate-900">{(pagination.page - 1) * pagination.limit + 1}</span>
                  -
                  <span class="font-semibold text-slate-900">{Math.min(pagination.page * pagination.limit, pagination.total)}</span>
                  de
                  <span class="font-semibold text-slate-900">{pagination.total}</span>
                  compras
                </p>
              </div>

              <nav class="flex items-center space-x-1">
                <button
                  on:click={() => goToPage(pagination.page - 1)}
                  disabled={!pagination.has_prev}
                  class="p-2 rounded-lg border border-slate-300 bg-white/80 hover:bg-white text-slate-500 hover:text-slate-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
                >
                  <ChevronLeft class="h-4 w-4" />
                </button>

                {#each Array(Math.min(5, pagination.total_pages)).fill(0) as _, i}
                  {@const page = i + Math.max(1, pagination.page - 2)}
                  {#if page <= pagination.total_pages}
                    <button
                      on:click={() => goToPage(page)}
                      class="px-3 py-2 text-sm font-medium rounded-lg transition-all {page === pagination.page
                        ? 'bg-primary-600 text-white shadow-sm'
                        : 'bg-white/80 border border-slate-300 text-slate-700 hover:bg-white hover:text-slate-900'}"
                    >
                      {page}
                    </button>
                  {/if}
                {/each}

                <button
                  on:click={() => goToPage(pagination.page + 1)}
                  disabled={!pagination.has_next}
                  class="p-2 rounded-lg border border-slate-300 bg-white/80 hover:bg-white text-slate-500 hover:text-slate-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
                >
                  <ChevronRight class="h-4 w-4" />
                </button>
              </nav>
            </div>
          </div>
        {/if}
      </div>
    {/if}
  </div>
</div>

<!-- Modals -->
{#if showViewModal && viewingCompra}
  <ViewCompraModal
    compra={viewingCompra}
    on:close={() => { showViewModal = false; viewingCompra = null; }}
  />
{/if}

{#if showConfirmStatusChange && statusChangeData}
  <ConfirmCompraStatusChangeModal
    compra={statusChangeData.compra}
    action={statusChangeData.action}
    newStatus={statusChangeData.newStatus}
    on:confirm={handleStatusChange}
    on:cancel={() => { showConfirmStatusChange = false; statusChangeData = null; }}
  />
{/if}

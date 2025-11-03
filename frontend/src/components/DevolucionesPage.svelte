<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Plus,
    Search,
    Eye,
    Edit,
    Trash2,
    CheckCircle,
    Clock,
    AlertTriangle,
    XCircle,
    PackageX,
    ChevronLeft,
    ChevronRight,
    Receipt,
    FileText,
    Image as ImageIcon
  } from 'lucide-svelte';
  import {
    devolucionesAPI,
    type Devolucion,
    type DevolucionPaginatedResponse,
    type DevolucionListParams,
    type EstadoDevolucion,
    type MotivoDevolucion,
    type MetodoReembolso
  } from '../lib/api/devoluciones';
  import { notifications } from '../lib/stores/notifications';
  import { currentUser } from '../lib/stores/auth';
  import LoadingSpinner from './LoadingSpinner.svelte';

  let devoluciones: Devolucion[] = [];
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
  let estadoFilter: EstadoDevolucion | '' = '';
  let motivoFilter: MotivoDevolucion | '' = '';
  let metodoReembolsoFilter: MetodoReembolso | '' = '';

  const estadoLabels = {
    CREADO: 'Creado',
    VALIDADO: 'Validado',
    AUTORIZADO: 'Autorizado',
    APROBADO: 'Aprobado',
    RECHAZADO: 'Rechazado',
    COMPLETADO: 'Completado'
  };

  const motivoLabels = {
    PRODUCTO_DEFECTUOSO: 'Producto Defectuoso',
    TALLA_INCORRECTA: 'Talla Incorrecta',
    COLOR_INCORRECTO: 'Color Incorrecto',
    NO_ES_LO_ESPERADO: 'No es lo Esperado',
    LLEGO_DANIADO: 'Llegó Dañado',
    ENVIO_INCORRECTO: 'Envío Incorrecto',
    CAMBIO_DE_OPINION: 'Cambio de Opinión',
    DUPLICADO: 'Duplicado',
    OTRO: 'Otro'
  };

  const metodoReembolsoLabels = {
    EFECTIVO: 'Efectivo',
    CREDITO_TIENDA: 'Crédito en Tienda',
    TRANSFERENCIA_BANCARIA: 'Transferencia Bancaria',
    TARJETA_CREDITO: 'Tarjeta de Crédito',
    CAMBIO_PRODUCTO: 'Cambio de Producto'
  };

  const getEstadoBadgeClass = (estado: string) => {
    switch (estado) {
      case 'CREADO':
        return 'bg-yellow-50 text-yellow-700 ring-yellow-600/20';
      case 'VALIDADO':
        return 'bg-blue-50 text-blue-700 ring-blue-600/20';
      case 'AUTORIZADO':
        return 'bg-purple-50 text-purple-700 ring-purple-600/20';
      case 'APROBADO':
        return 'bg-green-50 text-green-700 ring-green-600/20';
      case 'RECHAZADO':
        return 'bg-red-50 text-red-700 ring-red-600/20';
      case 'COMPLETADO':
        return 'bg-gray-50 text-gray-700 ring-gray-600/20';
      default:
        return 'bg-slate-50 text-slate-700 ring-slate-600/20';
    }
  };

  const formatDate = (dateString?: string) => {
    if (!dateString) return '-';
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

  async function loadDevoluciones() {
    if (loading) return;

    loading = true;
    try {
      const params: DevolucionListParams = {
        page: pagination.page,
        limit: pagination.limit,
        search: searchTerm || undefined,
        estado: estadoFilter || undefined,
        motivo: motivoFilter || undefined,
        metodo_reembolso: metodoReembolsoFilter || undefined
      };

      const response = await devolucionesAPI.getDevoluciones(params);
      devoluciones = response.devoluciones || [];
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
        message: error instanceof Error ? error.message : 'Error al cargar devoluciones',
        duration: 5000
      });
    } finally {
      loading = false;
    }
  }

  function handleSearch() {
    pagination.page = 1;
    loadDevoluciones();
  }

  function handleFilterChange() {
    pagination.page = 1;
    loadDevoluciones();
  }

  function goToPage(page: number) {
    pagination.page = page;
    loadDevoluciones();
  }

  function openCreateDevolucion() {
    window.location.href = '/panel/devoluciones/crear';
  }

  function openViewDevolucion(devolucion: Devolucion) {
    window.location.href = `/panel/devoluciones/${devolucion.id}`;
  }

  function openEditDevolucion(devolucion: Devolucion) {
    if (devolucion.estado !== 'CREADO') {
      notifications.add({
        type: 'warning',
        title: 'No editable',
        message: 'Solo se pueden editar devoluciones en estado CREADO',
        duration: 3000
      });
      return;
    }
    window.location.href = `/panel/devoluciones/editar/${devolucion.id}`;
  }

  async function handleQuickAction(devolucion: Devolucion, action: string) {
    try {
      let message = '';
      switch (action) {
        case 'validar':
          await devolucionesAPI.validarDevolucion(devolucion.id!);
          message = 'Devolución validada exitosamente';
          break;
        case 'autorizar':
          await devolucionesAPI.autorizarDevolucion(devolucion.id!);
          message = 'Devolución autorizada exitosamente';
          break;
        case 'aprobar':
          await devolucionesAPI.aprobarDevolucion(devolucion.id!);
          message = 'Devolución aprobada y procesada exitosamente';
          break;
      }

      notifications.add({
        type: 'success',
        title: 'Éxito',
        message,
        duration: 3000
      });

      loadDevoluciones();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al procesar la acción',
        duration: 5000
      });
    }
  }

  function getAvailableActions(devolucion: Devolucion) {
    const actions = [];

    switch (devolucion.estado) {
      case 'CREADO':
        actions.push({
          action: 'validar',
          label: 'Validar',
          icon: CheckCircle,
          class: 'text-blue-600 hover:bg-blue-50'
        });
        break;
      case 'VALIDADO':
        actions.push({
          action: 'autorizar',
          label: 'Autorizar',
          icon: CheckCircle,
          class: 'text-purple-600 hover:bg-purple-50'
        });
        break;
      case 'AUTORIZADO':
        actions.push({
          action: 'aprobar',
          label: 'Aprobar',
          icon: CheckCircle,
          class: 'text-green-600 hover:bg-green-50'
        });
        break;
    }

    return actions;
  }

  onMount(() => {
    loadDevoluciones();
  });
</script>

<div>
  <!-- Header -->
  <div class="mb-6">
    <div class="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
      <div class="space-y-1">
        <h1
          class="text-2xl font-bold bg-gradient-to-r from-slate-900 to-slate-700 bg-clip-text text-transparent"
        >
          Gestión de Devoluciones
        </h1>
        <p class="text-slate-600 text-sm">
          Administra las devoluciones de productos del sistema
        </p>
      </div>
      <div class="flex gap-3">
        <a
          href="/panel/devoluciones/pendientes-validacion"
          class="inline-flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-blue-600 to-blue-700 text-white text-sm font-medium rounded-xl hover:from-blue-700 hover:to-blue-800 transition-all duration-200 shadow-lg hover:shadow-xl transform hover:-translate-y-0.5"
        >
          <Clock class="h-4 w-4" />
          <span class="hidden sm:inline">Pendientes Validación</span>
        </a>
        <a
          href="/panel/devoluciones/pendientes-autorizacion"
          class="inline-flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-purple-600 to-purple-700 text-white text-sm font-medium rounded-xl hover:from-purple-700 hover:to-purple-800 transition-all duration-200 shadow-lg hover:shadow-xl transform hover:-translate-y-0.5"
        >
          <CheckCircle class="h-4 w-4" />
          <span class="hidden sm:inline">Pendientes Autorización</span>
        </a>
        <a
          href="/panel/devoluciones/pendientes-aprobacion"
          class="inline-flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-green-600 to-green-700 text-white text-sm font-medium rounded-xl hover:from-green-700 hover:to-green-800 transition-all duration-200 shadow-lg hover:shadow-xl transform hover:-translate-y-0.5"
        >
          <PackageX class="h-4 w-4" />
          <span class="hidden sm:inline">Pendientes Aprobación</span>
        </a>
        <button
          on:click={openCreateDevolucion}
          class="inline-flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-primary-600 to-primary-700 text-white text-sm font-medium rounded-xl hover:from-primary-700 hover:to-primary-800 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2 transition-all duration-200 shadow-lg hover:shadow-xl transform hover:-translate-y-0.5"
        >
          <Plus class="h-4 w-4" />
          <span class="hidden sm:inline">Nueva Devolución</span>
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
          <label class="block text-sm font-medium text-slate-700 mb-2"
            >Buscar devoluciones</label
          >
          <div class="relative">
            <div
              class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none"
            >
              <Search class="h-4 w-4 text-slate-400" />
            </div>
            <input
              bind:value={searchTerm}
              on:keyup={(e) => e.key === 'Enter' && handleSearch()}
              type="text"
              placeholder="Número de devolución, venta, cliente..."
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
            class="block w-full px-3 py-2.5 border border-slate-200 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 bg-white"
          >
            <option value="">Todos los estados</option>
            {#each Object.entries(estadoLabels) as [value, label]}
              <option {value}>{label}</option>
            {/each}
          </select>
        </div>

        <!-- Motivo Filter -->
        <div>
          <label class="block text-sm font-medium text-slate-700 mb-2">Motivo</label>
          <select
            bind:value={motivoFilter}
            on:change={handleFilterChange}
            class="block w-full px-3 py-2.5 border border-slate-200 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 bg-white"
          >
            <option value="">Todos los motivos</option>
            {#each Object.entries(motivoLabels) as [value, label]}
              <option {value}>{label}</option>
            {/each}
          </select>
        </div>
      </div>
    </div>

    <!-- Table Card -->
    <div class="bg-white rounded-lg border border-gray-200 shadow-sm overflow-hidden">
      {#if loading}
        <div class="flex justify-center items-center p-12">
          <LoadingSpinner />
        </div>
      {:else if devoluciones.length === 0}
        <div class="text-center py-12 px-4">
          <PackageX class="mx-auto h-12 w-12 text-slate-400 mb-4" />
          <h3 class="text-sm font-medium text-slate-900 mb-2">
            No hay devoluciones
          </h3>
          <p class="text-sm text-slate-500 mb-6">
            No se encontraron devoluciones con los filtros seleccionados
          </p>
          <button
            on:click={openCreateDevolucion}
            class="inline-flex items-center gap-2 px-4 py-2 bg-primary-600 text-white text-sm font-medium rounded-lg hover:bg-primary-700"
          >
            <Plus class="h-4 w-4" />
            Nueva Devolución
          </button>
        </div>
      {:else}
        <div class="overflow-x-auto">
          <table class="min-w-full divide-y divide-slate-200">
            <thead class="bg-slate-50">
              <tr>
                <th
                  class="px-6 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider"
                  >Número</th
                >
                <th
                  class="px-6 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider"
                  >Venta</th
                >
                <th
                  class="px-6 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider"
                  >Cliente</th
                >
                <th
                  class="px-6 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider"
                  >Fecha</th
                >
                <th
                  class="px-6 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider"
                  >Motivo</th
                >
                <th
                  class="px-6 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider"
                  >Estado</th
                >
                <th
                  class="px-6 py-3 text-right text-xs font-medium text-slate-700 uppercase tracking-wider"
                  >Total</th
                >
                <th
                  class="px-6 py-3 text-center text-xs font-medium text-slate-700 uppercase tracking-wider"
                  >Evidencias</th
                >
                <th
                  class="px-6 py-3 text-right text-xs font-medium text-slate-700 uppercase tracking-wider"
                  >Acciones</th
                >
              </tr>
            </thead>
            <tbody class="bg-white divide-y divide-slate-200">
              {#each devoluciones as devolucion}
                <tr class="hover:bg-slate-50 transition-colors">
                  <td class="px-6 py-4 whitespace-nowrap">
                    <div class="text-sm font-medium text-slate-900">
                      {devolucion.numero_devolucion || '-'}
                    </div>
                  </td>
                  <td class="px-6 py-4 whitespace-nowrap">
                    <div class="text-sm text-slate-900">
                      {devolucion.venta_numero || '-'}
                    </div>
                  </td>
                  <td class="px-6 py-4 whitespace-nowrap">
                    <div class="text-sm text-slate-900">
                      {devolucion.cliente_nombre || '-'}
                    </div>
                  </td>
                  <td class="px-6 py-4 whitespace-nowrap">
                    <div class="text-sm text-slate-600">
                      {formatDate(devolucion.fecha_devolucion)}
                    </div>
                  </td>
                  <td class="px-6 py-4 whitespace-nowrap">
                    <div class="text-xs text-slate-600">
                      {motivoLabels[devolucion.motivo_devolucion] || devolucion.motivo_devolucion}
                    </div>
                  </td>
                  <td class="px-6 py-4 whitespace-nowrap">
                    <span
                      class="inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset {getEstadoBadgeClass(
                        devolucion.estado
                      )}"
                    >
                      {estadoLabels[devolucion.estado] || devolucion.estado}
                    </span>
                  </td>
                  <td class="px-6 py-4 whitespace-nowrap text-right">
                    <div class="text-sm font-semibold text-slate-900">
                      {formatCurrency(devolucion.total)}
                    </div>
                  </td>
                  <td class="px-6 py-4 whitespace-nowrap text-center">
                    {#if devolucion.evidencias_urls && devolucion.evidencias_urls.length > 0}
                      <div
                        class="inline-flex items-center gap-1 text-blue-600 text-xs"
                      >
                        <ImageIcon class="h-3 w-3" />
                        <span>{devolucion.evidencias_urls.length}</span>
                      </div>
                    {:else}
                      <span class="text-slate-400 text-xs">-</span>
                    {/if}
                  </td>
                  <td class="px-6 py-4 whitespace-nowrap text-right">
                    <div class="flex items-center justify-end gap-2">
                      <!-- View Button -->
                      <button
                        on:click={() => openViewDevolucion(devolucion)}
                        class="p-2 text-slate-600 hover:bg-slate-50 rounded-lg transition-colors"
                        title="Ver detalles"
                      >
                        <Eye class="h-4 w-4" />
                      </button>

                      <!-- Edit Button (only for CREADO) -->
                      {#if devolucion.estado === 'CREADO'}
                        <button
                          on:click={() => openEditDevolucion(devolucion)}
                          class="p-2 text-blue-600 hover:bg-blue-50 rounded-lg transition-colors"
                          title="Editar"
                        >
                          <Edit class="h-4 w-4" />
                        </button>
                      {/if}

                      <!-- Quick Action Buttons -->
                      {#each getAvailableActions(devolucion) as action}
                        <button
                          on:click={() =>
                            handleQuickAction(devolucion, action.action)}
                          class="p-2 {action.class} rounded-lg transition-colors"
                          title={action.label}
                        >
                          <svelte:component this={action.icon} class="h-4 w-4" />
                        </button>
                      {/each}
                    </div>
                  </td>
                </tr>
              {/each}
            </tbody>
          </table>
        </div>

        <!-- Pagination -->
        {#if pagination.total_pages > 1}
          <div
            class="px-6 py-4 bg-slate-50 border-t border-slate-200 flex items-center justify-between"
          >
            <div class="text-sm text-slate-700">
              Mostrando <span class="font-medium"
                >{(pagination.page - 1) * pagination.limit + 1}</span
              >
              a
              <span class="font-medium"
                >{Math.min(pagination.page * pagination.limit, pagination.total)}</span
              >
              de <span class="font-medium">{pagination.total}</span> resultados
            </div>
            <div class="flex gap-2">
              <button
                on:click={() => goToPage(pagination.page - 1)}
                disabled={!pagination.has_prev}
                class="px-3 py-2 border border-slate-200 rounded-lg text-sm font-medium text-slate-700 hover:bg-white disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                <ChevronLeft class="h-4 w-4" />
              </button>
              <div class="flex items-center gap-2">
                {#each Array.from({ length: Math.min(5, pagination.total_pages) }, (_, i) => {
                  let pageNum;
                  if (pagination.total_pages <= 5) {
                    pageNum = i + 1;
                  } else if (pagination.page <= 3) {
                    pageNum = i + 1;
                  } else if (pagination.page >= pagination.total_pages - 2) {
                    pageNum = pagination.total_pages - 4 + i;
                  } else {
                    pageNum = pagination.page - 2 + i;
                  }
                  return pageNum;
                }) as pageNum}
                  <button
                    on:click={() => goToPage(pageNum)}
                    class="px-3 py-2 border rounded-lg text-sm font-medium transition-colors {pagination.page ===
                    pageNum
                      ? 'bg-primary-600 text-white border-primary-600'
                      : 'border-slate-200 text-slate-700 hover:bg-white'}"
                  >
                    {pageNum}
                  </button>
                {/each}
              </div>
              <button
                on:click={() => goToPage(pagination.page + 1)}
                disabled={!pagination.has_next}
                class="px-3 py-2 border border-slate-200 rounded-lg text-sm font-medium text-slate-700 hover:bg-white disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                <ChevronRight class="h-4 w-4" />
              </button>
            </div>
          </div>
        {/if}
      {/if}
    </div>
  </div>
</div>

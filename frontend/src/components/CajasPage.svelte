<script lang="ts">
  import { onMount } from 'svelte';
  import { 
    Plus, 
    Search, 
    Edit, 
    Trash2,
    ChevronLeft,
    ChevronRight,
    DollarSign,
    Calendar,
    MapPin,
    CreditCard,
    Lock,
    Unlock,
    Play,
    Square,
    TrendingUp,
    TrendingDown,
    RotateCcw,
    AlertTriangle,
    FileText
  } from 'lucide-svelte';
  import { cajasAPI, type Caja, type CajaPaginatedResponse, type CajaListParams } from '../lib/api/cajas';
  import { notifications } from '../lib/stores/notifications';
  import { currentUser } from '../lib/stores/auth';
  import CreateCajaModal from './CreateCajaModal.svelte';
  import EditCajaModal from './EditCajaModal.svelte';
  import AbrirCajaModal from './AbrirCajaModal.svelte';
  import CerrarCajaModal from './CerrarCajaModal.svelte';
  import MovimientoCajaModal from './MovimientoCajaModal.svelte';
  import TransferenciaCajaModal from './TransferenciaCajaModal.svelte';
  import ConfirmDialog from './shared/ConfirmDialog.svelte';
  import LoadingSpinner from './LoadingSpinner.svelte';

  let cajas: Caja[] = [];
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
  let estadoFilter: 'cerrada' | 'abierta' | 'arqueo_pendiente' | 'bloqueada' | '' = '';
  let monedaFilter: 'GTQ' | 'USD' | '' = '';
  let activaFilter: boolean | '' = '';
  
  // Modals
  let showCreateModal = false;
  let showEditModal = false;
  let editingCaja: Caja | null = null;
  let showAbrirModal = false;
  let showCerrarModal = false;
  let showMovimientoModal = false;
  let showTransferenciaModal = false;
  let cajaForAction: Caja | null = null;
  let showConfirmDelete = false;
  let cajaToDelete: Caja | null = null;
  let showConfirmBlock = false;
  let cajaToBlock: Caja | null = null;

  const estadoLabels = {
    cerrada: 'Cerrada',
    abierta: 'Abierta',
    arqueo_pendiente: 'Arqueo Pendiente',
    bloqueada: 'Bloqueada'
  };

  const getEstadoBadgeClass = (estado: string) => {
    switch (estado) {
      case 'abierta': 
        return 'bg-green-50 text-green-700 ring-green-600/20';
      case 'cerrada': 
        return 'bg-gray-50 text-gray-700 ring-gray-600/20';
      case 'arqueo_pendiente': 
        return 'bg-yellow-50 text-yellow-700 ring-yellow-600/20';
      case 'bloqueada': 
        return 'bg-red-50 text-red-700 ring-red-600/20';
      default: 
        return 'bg-slate-50 text-slate-700 ring-slate-600/20';
    }
  };

  const getMonedaBadgeClass = (moneda: string) => {
    return moneda === 'GTQ' 
      ? 'bg-blue-100 text-blue-800' 
      : 'bg-green-100 text-green-800';
  };

  const formatCurrency = (amount: string, currency: string) => {
    const num = parseFloat(amount);
    if (currency === 'GTQ') {
      return `Q ${num.toLocaleString('es-GT', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
    } else {
      return `$ ${num.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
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

  async function loadCajas() {
    if (loading) return;
    
    loading = true;
    try {
      const params: CajaListParams = {
        page: pagination.page,
        limit: pagination.limit,
        search: searchTerm || undefined,
        estado: estadoFilter || undefined,
        moneda: monedaFilter || undefined,
        activa: activaFilter === '' ? undefined : activaFilter,
        order_by: 'created_at',
        order_direction: 'desc'
      };

      const response = await cajasAPI.getCajas(params);
      cajas = response.cajas;
      pagination = response.pagination;
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al cargar cajas',
        duration: 5000
      });
    } finally {
      loading = false;
    }
  }

  function handleSearch() {
    pagination.page = 1;
    loadCajas();
  }

  function handleFilterChange() {
    pagination.page = 1;
    loadCajas();
  }

  function goToPage(page: number) {
    pagination.page = page;
    loadCajas();
  }

  function openCreateModal() {
    showCreateModal = true;
  }

  function openEditModal(caja: Caja) {
    editingCaja = caja;
    showEditModal = true;
  }

  function openAbrirModal(caja: Caja) {
    cajaForAction = caja;
    showAbrirModal = true;
  }

  function openCerrarModal(caja: Caja) {
    cajaForAction = caja;
    showCerrarModal = true;
  }

  function openMovimientoModal(caja: Caja) {
    cajaForAction = caja;
    showMovimientoModal = true;
  }

  function openTransferenciaModal(caja: Caja) {
    cajaForAction = caja;
    showTransferenciaModal = true;
  }

  function openDeleteConfirm(caja: Caja) {
    cajaToDelete = caja;
    showConfirmDelete = true;
  }

  function openBlockConfirm(caja: Caja) {
    cajaToBlock = caja;
    showConfirmBlock = true;
  }

  async function handleDeleteCaja() {
    if (!cajaToDelete || !$currentUser) return;

    try {
      await cajasAPI.deleteCaja(cajaToDelete.id, $currentUser.id);
      
      notifications.add({
        type: 'success',
        title: 'Caja eliminada',
        message: `La caja ${cajaToDelete.codigo} ha sido eliminada exitosamente`,
        duration: 3000
      });
      
      showConfirmDelete = false;
      cajaToDelete = null;
      loadCajas();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al eliminar caja',
        duration: 5000
      });
    }
  }

  async function handleBlockCaja() {
    if (!cajaToBlock) return;

    try {
      if (cajaToBlock.estado === 'bloqueada') {
        await cajasAPI.desbloquearCaja(cajaToBlock.id);
        notifications.add({
          type: 'success',
          title: 'Caja desbloqueada',
          message: `La caja ${cajaToBlock.codigo} ha sido desbloqueada`,
          duration: 3000
        });
      } else {
        await cajasAPI.bloquearCaja(cajaToBlock.id);
        notifications.add({
          type: 'success',
          title: 'Caja bloqueada',
          message: `La caja ${cajaToBlock.codigo} ha sido bloqueada`,
          duration: 3000
        });
      }
      
      showConfirmBlock = false;
      cajaToBlock = null;
      loadCajas();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al cambiar estado de la caja',
        duration: 5000
      });
    }
  }

  async function toggleCajaStatus(caja: Caja) {
    try {
      if (caja.activa) {
        await cajasAPI.deactivateCaja(caja.id);
        notifications.add({
          type: 'success',
          title: 'Caja desactivada',
          message: `La caja ${caja.codigo} ha sido desactivada`,
          duration: 3000
        });
      } else {
        await cajasAPI.activateCaja(caja.id);
        notifications.add({
          type: 'success',
          title: 'Caja activada',
          message: `La caja ${caja.codigo} ha sido activada`,
          duration: 3000
        });
      }
      
      loadCajas();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al cambiar estado de la caja',
        duration: 5000
      });
    }
  }

  function handleCajaCreated() {
    showCreateModal = false;
    loadCajas();
  }

  function handleCajaUpdated() {
    showEditModal = false;
    editingCaja = null;
    loadCajas();
  }

  function handleCajaAbierta() {
    showAbrirModal = false;
    cajaForAction = null;
    loadCajas();
  }

  function handleCajaCerrada() {
    showCerrarModal = false;
    cajaForAction = null;
    loadCajas();
  }

  function handleMovimientoRegistrado() {
    showMovimientoModal = false;
    cajaForAction = null;
    loadCajas();
  }

  function handleTransferenciaRealizada() {
    showTransferenciaModal = false;
    cajaForAction = null;
    loadCajas();
  }

  // Role-based permissions (as specified by user)
  $: canManageCajas = $currentUser?.role === 'admin' || $currentUser?.role === 'manager';
  $: canOperateCajas = canManageCajas || $currentUser?.role === 'cajero';

  onMount(() => {
    loadCajas();
  });
</script>

<div>
  <!-- Header -->
  <div class="mb-6">
    <div class="">
      <div class="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div class="space-y-1">
          <h1 class="text-2xl font-bold bg-gradient-to-r from-slate-900 to-slate-700 bg-clip-text text-transparent">
            Gestión de Cajas
          </h1>
          <p class="text-slate-600 text-sm">Administra las cajas del sistema de manera eficiente</p>
        </div>
        {#if canManageCajas}
          <button
            on:click={openCreateModal}
            class="inline-flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-primary-600 to-primary-700 text-white text-sm font-medium rounded-xl hover:from-primary-700 hover:to-primary-800 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2 transition-all duration-200 shadow-lg hover:shadow-xl transform hover:-translate-y-0.5"
          >
            <Plus class="h-4 w-4" />
            <span class="hidden sm:inline">Nueva Caja</span>
            <span class="sm:hidden">Nueva</span>
          </button>
        {/if}
      </div>
    </div>
  </div>

  <!-- Main Content -->
  <div class="space-y-6">

    <!-- Modern Filters Card -->
    <div class="bg-white rounded-lg border border-gray-200 p-6 shadow-sm">
      <div class="grid grid-cols-1 md:grid-cols-5 gap-4 items-end">
        <!-- Search with modern styling -->
        <div class="md:col-span-2">
          <label class="block text-sm font-medium text-slate-700 mb-2">Buscar cajas</label>
          <div class="relative">
            <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
              <Search class="h-4 w-4 text-slate-400" />
            </div>
            <input
              bind:value={searchTerm}
              on:keyup={(e) => e.key === 'Enter' && handleSearch()}
              type="text"
              placeholder="Código, nombre..."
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
            <option value="abierta">Abierta</option>
            <option value="cerrada">Cerrada</option>
            <option value="arqueo_pendiente">Arqueo Pendiente</option>
            <option value="bloqueada">Bloqueada</option>
          </select>
        </div>

        <!-- Moneda Filter -->
        <div>
          <label class="block text-sm font-medium text-slate-700 mb-2">Moneda</label>
          <select
            bind:value={monedaFilter}
            on:change={handleFilterChange}
            class="block w-full px-3 py-2.5 border border-slate-200 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 bg-white/50"
          >
            <option value="">Todas</option>
            <option value="GTQ">GTQ</option>
            <option value="USD">USD</option>
          </select>
        </div>

        <!-- Activa Filter -->
        <div>
          <label class="block text-sm font-medium text-slate-700 mb-2">Activa</label>
          <select
            bind:value={activaFilter}
            on:change={handleFilterChange}
            class="block w-full px-3 py-2.5 border border-slate-200 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 bg-white/50"
          >
            <option value="">Todas</option>
            <option value={true}>Activas</option>
            <option value={false}>Inactivas</option>
          </select>
        </div>
      </div>
    </div>

  <!-- Loading -->
  {#if loading}
    <div class="flex justify-center items-center h-64">
      <LoadingSpinner />
    </div>
  {:else}
    <!-- Modern Cajas Table -->
    <div class="bg-white rounded-lg border border-gray-200 overflow-hidden shadow-sm">
      <div class="overflow-x-auto">
        <table class="min-w-full">
          <thead class="bg-gradient-to-r from-slate-50 to-slate-100/80 border-b border-slate-200/60">
            <tr>
              <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider">
                Caja
              </th>
              <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider hidden sm:table-cell">
                Estado
              </th>
              <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider">
                Saldo Actual
              </th>
              <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider hidden lg:table-cell">
                Límite
              </th>
              <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider hidden lg:table-cell">
                Creado
              </th>
              <th class="px-6 py-4 text-center text-xs font-semibold text-slate-600 uppercase tracking-wider">
                Acciones
              </th>
            </tr>
          </thead>
          <tbody class="bg-white/50 divide-y divide-slate-200/60">
            {#each cajas as caja (caja.id)}
              <tr class="hover:bg-slate-50/50 transition-colors duration-150">
                <!-- Caja Info -->
                <td class="px-6 py-4">
                  <div class="flex items-center">
                    <div class="flex-shrink-0">
                      <div class="h-11 w-11 rounded-full bg-gradient-to-br from-green-500 to-green-600 flex items-center justify-center ring-2 ring-white shadow-sm">
                        <DollarSign class="h-5 w-5 text-white" />
                      </div>
                    </div>
                    <div class="ml-4">
                      <div class="text-sm font-semibold text-slate-900">
                        {caja.codigo} - {caja.nombre}
                      </div>
                      <div class="text-xs text-slate-500">
                        <span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium {getMonedaBadgeClass(caja.moneda)}">
                          {caja.moneda}
                        </span>
                      </div>
                      <!-- Show estado on mobile when estado column is hidden -->
                      <div class="text-xs text-slate-500 sm:hidden mt-1">
                        <span class="inline-flex px-2 py-1 text-xs font-medium rounded-full ring-1 ring-inset {getEstadoBadgeClass(caja.estado)}">
                          {estadoLabels[caja.estado]}
                        </span>
                      </div>
                    </div>
                  </div>
                </td>
                
                <!-- Estado (hidden on mobile) -->
                <td class="px-6 py-4 hidden sm:table-cell">
                  <span class="inline-flex px-3 py-1 text-xs font-medium rounded-full ring-1 ring-inset {getEstadoBadgeClass(caja.estado)}">
                    {estadoLabels[caja.estado]}
                  </span>
                  {#if !caja.activa}
                    <div class="text-xs text-red-600 mt-1">Inactiva</div>
                  {/if}
                </td>
                
                <!-- Saldo Actual -->
                <td class="px-6 py-4">
                  <div class="text-sm font-semibold text-slate-900">
                    {formatCurrency(caja.saldo_actual, caja.moneda)}
                  </div>
                  <div class="text-xs text-slate-500">
                    Correlativo: {caja.correlativo_recibo}
                  </div>
                </td>
                
                <!-- Límite (hidden on mobile) -->
                <td class="px-6 py-4 hidden lg:table-cell">
                  <div class="text-sm text-slate-700">
                    {#if caja.limite_efectivo}
                      {formatCurrency(caja.limite_efectivo, caja.moneda)}
                    {:else}
                      <span class="text-slate-400">Sin límite</span>
                    {/if}
                  </div>
                </td>
                
                <!-- Created Date (hidden on mobile) -->
                <td class="px-6 py-4 hidden lg:table-cell">
                  <div class="text-sm text-slate-500">
                    <Calendar class="h-3.5 w-3.5 inline mr-1" />
                    {formatDate(caja.created_at)}
                  </div>
                </td>
                
                <!-- Modern Actions -->
                <td class="px-6 py-4 text-center">
                  <div class="flex items-center justify-center space-x-1">
                    {#if canOperateCajas}
                      {#if caja.estado === 'cerrada' && caja.activa}
                        <button
                          on:click={() => openAbrirModal(caja)}
                          class="p-2 text-slate-400 hover:text-green-600 hover:bg-green-50 rounded-lg transition-all duration-150"
                          title="Abrir caja"
                        >
                          <Play class="h-4 w-4" />
                        </button>
                      {/if}
                      
                      {#if caja.estado === 'abierta'}
                        <button
                          on:click={() => openCerrarModal(caja)}
                          class="p-2 text-slate-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-all duration-150"
                          title="Cerrar caja"
                        >
                          <Square class="h-4 w-4" />
                        </button>
                        
                        <button
                          on:click={() => openMovimientoModal(caja)}
                          class="p-2 text-slate-400 hover:text-blue-600 hover:bg-blue-50 rounded-lg transition-all duration-150"
                          title="Registrar movimiento"
                        >
                          <TrendingUp class="h-4 w-4" />
                        </button>
                        
                        <button
                          on:click={() => openTransferenciaModal(caja)}
                          class="p-2 text-slate-400 hover:text-purple-600 hover:bg-purple-50 rounded-lg transition-all duration-150"
                          title="Transferir dinero"
                        >
                          <RotateCcw class="h-4 w-4" />
                        </button>
                      {/if}
                    {/if}
                    
                    {#if canManageCajas}
                      <button
                        on:click={() => openEditModal(caja)}
                        class="p-2 text-slate-400 hover:text-primary-600 hover:bg-primary-50 rounded-lg transition-all duration-150"
                        title="Editar caja"
                      >
                        <Edit class="h-4 w-4" />
                      </button>
                      
                      <button
                        on:click={() => toggleCajaStatus(caja)}
                        class="p-2 text-slate-400 hover:text-blue-600 hover:bg-blue-50 rounded-lg transition-all duration-150"
                        title={caja.activa ? 'Desactivar caja' : 'Activar caja'}
                      >
                        {#if caja.activa}
                          <Lock class="h-4 w-4" />
                        {:else}
                          <Unlock class="h-4 w-4" />
                        {/if}
                      </button>
                      
                      <button
                        on:click={() => openBlockConfirm(caja)}
                        class="p-2 text-slate-400 hover:text-yellow-600 hover:bg-yellow-50 rounded-lg transition-all duration-150"
                        title={caja.estado === 'bloqueada' ? 'Desbloquear caja' : 'Bloquear caja'}
                      >
                        {#if caja.estado === 'bloqueada'}
                          <Unlock class="h-4 w-4" />
                        {:else}
                          <Lock class="h-4 w-4" />
                        {/if}
                      </button>
                      
                      <button
                        on:click={() => openDeleteConfirm(caja)}
                        class="p-2 text-slate-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-all duration-150"
                        title="Eliminar caja"
                      >
                        <Trash2 class="h-4 w-4" />
                      </button>
                    {/if}
                  </div>
                </td>
              </tr>
            {:else}
              <tr>
                <td colspan="6" class="px-6 py-16 text-center">
                  <div class="flex flex-col items-center">
                    <div class="h-16 w-16 rounded-full bg-slate-100 flex items-center justify-center mb-4">
                      <DollarSign class="h-8 w-8 text-slate-400" />
                    </div>
                    <h3 class="text-sm font-semibold text-slate-900 mb-1">No se encontraron cajas</h3>
                    <p class="text-sm text-slate-500 mb-4">
                      {searchTerm || estadoFilter || monedaFilter || activaFilter !== '' ? 'Intenta cambiar los filtros o crear una nueva caja' : 'Comienza creando tu primera caja'}
                    </p>
                    {#if !searchTerm && !estadoFilter && !monedaFilter && activaFilter === '' && canManageCajas}
                      <button
                        on:click={openCreateModal}
                        class="inline-flex items-center gap-2 px-4 py-2 bg-primary-600 text-white text-sm font-medium rounded-lg hover:bg-primary-700 transition-colors"
                      >
                        <Plus class="h-4 w-4" />
                        Crear Caja
                      </button>
                    {/if}
                  </div>
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>

      <!-- Modern Pagination -->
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
                cajas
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
{#if showCreateModal}
  <CreateCajaModal 
    on:created={handleCajaCreated}
    on:close={() => showCreateModal = false} 
  />
{/if}

{#if showEditModal && editingCaja}
  <EditCajaModal 
    caja={editingCaja}
    on:updated={handleCajaUpdated}
    on:close={() => { showEditModal = false; editingCaja = null; }} 
  />
{/if}

{#if showAbrirModal && cajaForAction}
  <AbrirCajaModal 
    caja={cajaForAction}
    on:opened={handleCajaAbierta}
    on:close={() => { showAbrirModal = false; cajaForAction = null; }} 
  />
{/if}

{#if showCerrarModal && cajaForAction}
  <CerrarCajaModal 
    caja={cajaForAction}
    on:closed={handleCajaCerrada}
    on:close={() => { showCerrarModal = false; cajaForAction = null; }} 
  />
{/if}

{#if showMovimientoModal && cajaForAction}
  <MovimientoCajaModal 
    caja={cajaForAction}
    on:registered={handleMovimientoRegistrado}
    on:close={() => { showMovimientoModal = false; cajaForAction = null; }} 
  />
{/if}

{#if showTransferenciaModal && cajaForAction}
  <TransferenciaCajaModal 
    cajaOrigen={cajaForAction}
    on:transferred={handleTransferenciaRealizada}
    on:close={() => { showTransferenciaModal = false; cajaForAction = null; }} 
  />
{/if}

{#if showConfirmDelete && cajaToDelete}
  <ConfirmDialog
    show={true}
    title="Confirmar eliminación"
    message="¿Estás seguro de que deseas eliminar la caja {cajaToDelete.codigo}? Esta acción se puede deshacer más tarde."
    confirmText="Eliminar"
    type="danger"
    on:confirm={handleDeleteCaja}
    on:cancel={() => { showConfirmDelete = false; cajaToDelete = null; }}
    on:close={() => { showConfirmDelete = false; cajaToDelete = null; }}
  />
{/if}

{#if showConfirmBlock && cajaToBlock}
  <ConfirmDialog
    show={true}
    title="Confirmar {cajaToBlock.estado === 'bloqueada' ? 'desbloqueo' : 'bloqueo'}"
    message="¿Estás seguro de que deseas {cajaToBlock.estado === 'bloqueada' ? 'desbloquear' : 'bloquear'} la caja {cajaToBlock.codigo}?"
    confirmText={cajaToBlock.estado === 'bloqueada' ? 'Desbloquear' : 'Bloquear'}
    type="warning"
    on:confirm={handleBlockCaja}
    on:cancel={() => { showConfirmBlock = false; cajaToBlock = null; }}
    on:close={() => { showConfirmBlock = false; cajaToBlock = null; }}
  />
{/if}
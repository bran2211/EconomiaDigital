<script lang="ts">
  import { onMount } from 'svelte';
  import { 
    Plus, 
    Search, 
    Edit, 
    Trash2,
    ChevronLeft,
    ChevronRight,
    CreditCard,
    Calendar,
    MapPin,
    Building,
    Lock,
    Unlock,
    TrendingUp,
    TrendingDown,
    FileText,
    AlertTriangle,
    Play,
    Square
  } from 'lucide-svelte';
  import { cuentasBancariasAPI, type CuentaBancaria, type CuentaBancariaPaginatedResponse, type CuentaBancariaListParams } from '../lib/api/cuentasBancarias';
  import { notifications } from '../lib/stores/notifications';
  import { currentUser } from '../lib/stores/auth';
  import CreateCuentaBancariaModal from './CreateCuentaBancariaModal.svelte';
  import EditCuentaBancariaModal from './EditCuentaBancariaModal.svelte';
  import MovimientoCuentaModal from './MovimientoCuentaModal.svelte';
  import ConfirmDialog from './shared/ConfirmDialog.svelte';
  import LoadingSpinner from './LoadingSpinner.svelte';

  let cuentas: CuentaBancaria[] = [];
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
  let bancoFilter = '';
  let tipoFilter: 'monetaria' | 'ahorro' | 'cheques' | '' = '';
  let monedaFilter: 'GTQ' | 'USD' | '' = '';
  let activaFilter: boolean | '' = '';
  
  // Modals
  let showCreateModal = false;
  let showEditModal = false;
  let editingCuenta: CuentaBancaria | null = null;
  let showMovimientoModal = false;
  let cuentaForAction: CuentaBancaria | null = null;
  let showConfirmDelete = false;
  let cuentaToDelete: CuentaBancaria | null = null;

  const tipoLabels = {
    monetaria: 'Monetaria',
    ahorro: 'Ahorro',
    cheques: 'Cheques'
  };

  const getTipoBadgeClass = (tipo: string) => {
    switch (tipo) {
      case 'monetaria': 
        return 'bg-blue-50 text-blue-700 ring-blue-600/20';
      case 'ahorro': 
        return 'bg-green-50 text-green-700 ring-green-600/20';
      case 'cheques': 
        return 'bg-purple-50 text-purple-700 ring-purple-600/20';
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

  async function loadCuentas() {
    if (loading) return;
    
    loading = true;
    try {
      const params: CuentaBancariaListParams = {
        page: pagination.page,
        limit: pagination.limit,
        search: searchTerm || undefined,
        banco: bancoFilter || undefined,
        tipo: tipoFilter || undefined,
        moneda: monedaFilter || undefined,
        activa: activaFilter === '' ? undefined : activaFilter,
        order_by: 'created_at',
        order_direction: 'desc'
      };

      const response = await cuentasBancariasAPI.getCuentas(params);
      cuentas = response.cuentas;
      pagination = response.pagination;
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al cargar cuentas bancarias',
        duration: 5000
      });
    } finally {
      loading = false;
    }
  }

  function handleSearch() {
    pagination.page = 1;
    loadCuentas();
  }

  function handleFilterChange() {
    pagination.page = 1;
    loadCuentas();
  }

  function goToPage(page: number) {
    pagination.page = page;
    loadCuentas();
  }

  function openCreateModal() {
    showCreateModal = true;
  }

  function openEditModal(cuenta: CuentaBancaria) {
    editingCuenta = cuenta;
    showEditModal = true;
  }

  function openMovimientoModal(cuenta: CuentaBancaria) {
    cuentaForAction = cuenta;
    showMovimientoModal = true;
  }

  function openDeleteConfirm(cuenta: CuentaBancaria) {
    cuentaToDelete = cuenta;
    showConfirmDelete = true;
  }

  async function handleDeleteCuenta() {
    if (!cuentaToDelete || !$currentUser) return;

    try {
      await cuentasBancariasAPI.deleteCuenta(cuentaToDelete.id, $currentUser.id);
      
      notifications.add({
        type: 'success',
        title: 'Cuenta eliminada',
        message: `La cuenta ${cuentaToDelete.numero_cuenta} ha sido eliminada exitosamente`,
        duration: 3000
      });
      
      showConfirmDelete = false;
      cuentaToDelete = null;
      loadCuentas();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al eliminar cuenta',
        duration: 5000
      });
    }
  }

  async function toggleCuentaStatus(cuenta: CuentaBancaria) {
    try {
      if (cuenta.activa) {
        await cuentasBancariasAPI.deactivateCuenta(cuenta.id);
        notifications.add({
          type: 'success',
          title: 'Cuenta desactivada',
          message: `La cuenta ${cuenta.numero_cuenta} ha sido desactivada`,
          duration: 3000
        });
      } else {
        await cuentasBancariasAPI.activateCuenta(cuenta.id);
        notifications.add({
          type: 'success',
          title: 'Cuenta activada',
          message: `La cuenta ${cuenta.numero_cuenta} ha sido activada`,
          duration: 3000
        });
      }
      
      loadCuentas();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al cambiar estado de la cuenta',
        duration: 5000
      });
    }
  }

  function handleCuentaCreated() {
    showCreateModal = false;
    loadCuentas();
  }

  function handleCuentaUpdated() {
    showEditModal = false;
    editingCuenta = null;
    loadCuentas();
  }

  function handleMovimientoRegistrado() {
    showMovimientoModal = false;
    cuentaForAction = null;
    loadCuentas();
  }

  // Role-based permissions (as specified by user)
  $: canManageCuentas = $currentUser?.role === 'admin' || $currentUser?.role === 'manager';
  $: canOperateCuentas = canManageCuentas || $currentUser?.role === 'contador';

  onMount(() => {
    loadCuentas();
  });
</script>

<div>
  <!-- Header -->
  <div class="mb-6">
    <div class="">
      <div class="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div class="space-y-1">
          <h1 class="text-2xl font-bold bg-gradient-to-r from-slate-900 to-slate-700 bg-clip-text text-transparent">
            Gestión de Cuentas Bancarias
          </h1>
          <p class="text-slate-600 text-sm">Administra las cuentas bancarias del sistema de manera eficiente</p>
        </div>
        {#if canManageCuentas}
          <button
            on:click={openCreateModal}
            class="inline-flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-primary-600 to-primary-700 text-white text-sm font-medium rounded-xl hover:from-primary-700 hover:to-primary-800 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2 transition-all duration-200 shadow-lg hover:shadow-xl transform hover:-translate-y-0.5"
          >
            <Plus class="h-4 w-4" />
            <span class="hidden sm:inline">Nueva Cuenta</span>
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
      <div class="grid grid-cols-1 md:grid-cols-6 gap-4 items-end">
        <!-- Search with modern styling -->
        <div class="md:col-span-2">
          <label class="block text-sm font-medium text-slate-700 mb-2">Buscar cuentas</label>
          <div class="relative">
            <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
              <Search class="h-4 w-4 text-slate-400" />
            </div>
            <input
              bind:value={searchTerm}
              on:keyup={(e) => e.key === 'Enter' && handleSearch()}
              type="text"
              placeholder="Número cuenta, banco, titular..."
              class="block w-full pl-10 pr-3 py-2.5 border border-slate-200 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 bg-white/50"
            />
          </div>
        </div>

        <!-- Banco Filter -->
        <div>
          <label class="block text-sm font-medium text-slate-700 mb-2">Banco</label>
          <input
            bind:value={bancoFilter}
            on:input={handleFilterChange}
            type="text"
            placeholder="Banco..."
            class="block w-full px-3 py-2.5 border border-slate-200 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 bg-white/50"
          />
        </div>

        <!-- Tipo Filter -->
        <div>
          <label class="block text-sm font-medium text-slate-700 mb-2">Tipo</label>
          <select
            bind:value={tipoFilter}
            on:change={handleFilterChange}
            class="block w-full px-3 py-2.5 border border-slate-200 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 bg-white/50"
          >
            <option value="">Todos</option>
            <option value="monetaria">Monetaria</option>
            <option value="ahorro">Ahorro</option>
            <option value="cheques">Cheques</option>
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
    <!-- Modern Cuentas Table -->
    <div class="bg-white rounded-lg border border-gray-200 overflow-hidden shadow-sm">
      <div class="overflow-x-auto">
        <table class="min-w-full">
          <thead class="bg-gradient-to-r from-slate-50 to-slate-100/80 border-b border-slate-200/60">
            <tr>
              <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider">
                Cuenta
              </th>
              <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider hidden sm:table-cell">
                Banco / Titular
              </th>
              <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider">
                Tipo / Moneda
              </th>
              <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider">
                Saldo Actual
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
            {#each cuentas as cuenta (cuenta.id)}
              <tr class="hover:bg-slate-50/50 transition-colors duration-150">
                <!-- Cuenta Info -->
                <td class="px-6 py-4">
                  <div class="flex items-center">
                    <div class="flex-shrink-0">
                      <div class="h-11 w-11 rounded-full bg-gradient-to-br from-blue-500 to-blue-600 flex items-center justify-center ring-2 ring-white shadow-sm">
                        <CreditCard class="h-5 w-5 text-white" />
                      </div>
                    </div>
                    <div class="ml-4">
                      <div class="text-sm font-semibold text-slate-900">
                        {cuenta.numero_cuenta}
                      </div>
                      <div class="text-xs text-slate-500">
                        {#if cuenta.sucursal_id}
                          <MapPin class="h-3 w-3 inline mr-1" />
                          Sucursal {cuenta.sucursal_id}
                        {/if}
                      </div>
                      <!-- Show banco on mobile when banco column is hidden -->
                      <div class="text-xs text-slate-500 sm:hidden mt-1">
                        <Building class="h-3 w-3 inline mr-1" />
                        {cuenta.banco}
                      </div>
                    </div>
                  </div>
                </td>
                
                <!-- Banco / Titular (hidden on mobile) -->
                <td class="px-6 py-4 hidden sm:table-cell">
                  <div class="space-y-1">
                    <div class="flex items-center text-sm text-slate-700">
                      <Building class="h-3.5 w-3.5 text-slate-400 mr-2 flex-shrink-0" />
                      <span class="font-medium">{cuenta.banco}</span>
                    </div>
                    <div class="text-sm text-slate-600 truncate max-w-48">
                      {cuenta.titular}
                    </div>
                  </div>
                </td>
                
                <!-- Tipo / Moneda -->
                <td class="px-6 py-4">
                  <div class="space-y-1">
                    <span class="inline-flex px-3 py-1 text-xs font-medium rounded-full ring-1 ring-inset {getTipoBadgeClass(cuenta.tipo)}">
                      {tipoLabels[cuenta.tipo]}
                    </span>
                    <div>
                      <span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium {getMonedaBadgeClass(cuenta.moneda)}">
                        {cuenta.moneda}
                      </span>
                    </div>
                  </div>
                </td>
                
                <!-- Saldo Actual -->
                <td class="px-6 py-4">
                  <div class="text-sm font-semibold text-slate-900">
                    {formatCurrency(cuenta.saldo_actual, cuenta.moneda)}
                  </div>
                  {#if !cuenta.activa}
                    <div class="text-xs text-red-600 mt-1">Inactiva</div>
                  {/if}
                </td>
                
                <!-- Created Date (hidden on mobile) -->
                <td class="px-6 py-4 hidden lg:table-cell">
                  <div class="text-sm text-slate-500">
                    <Calendar class="h-3.5 w-3.5 inline mr-1" />
                    {formatDate(cuenta.created_at)}
                  </div>
                </td>
                
                <!-- Modern Actions -->
                <td class="px-6 py-4 text-center">
                  <div class="flex items-center justify-center space-x-1">
                    {#if canOperateCuentas && cuenta.activa}
                      <button
                        on:click={() => openMovimientoModal(cuenta)}
                        class="p-2 text-slate-400 hover:text-blue-600 hover:bg-blue-50 rounded-lg transition-all duration-150"
                        title="Registrar movimiento"
                      >
                        <TrendingUp class="h-4 w-4" />
                      </button>
                    {/if}
                    
                    {#if canManageCuentas}
                      <button
                        on:click={() => openEditModal(cuenta)}
                        class="p-2 text-slate-400 hover:text-primary-600 hover:bg-primary-50 rounded-lg transition-all duration-150"
                        title="Editar cuenta"
                      >
                        <Edit class="h-4 w-4" />
                      </button>
                      
                      <button
                        on:click={() => toggleCuentaStatus(cuenta)}
                        class="p-2 text-slate-400 hover:text-blue-600 hover:bg-blue-50 rounded-lg transition-all duration-150"
                        title={cuenta.activa ? 'Desactivar cuenta' : 'Activar cuenta'}
                      >
                        {#if cuenta.activa}
                          <Lock class="h-4 w-4" />
                        {:else}
                          <Unlock class="h-4 w-4" />
                        {/if}
                      </button>
                      
                      <button
                        on:click={() => openDeleteConfirm(cuenta)}
                        class="p-2 text-slate-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-all duration-150"
                        title="Eliminar cuenta"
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
                      <CreditCard class="h-8 w-8 text-slate-400" />
                    </div>
                    <h3 class="text-sm font-semibold text-slate-900 mb-1">No se encontraron cuentas bancarias</h3>
                    <p class="text-sm text-slate-500 mb-4">
                      {searchTerm || bancoFilter || tipoFilter || monedaFilter || activaFilter !== '' ? 'Intenta cambiar los filtros o crear una nueva cuenta' : 'Comienza creando tu primera cuenta bancaria'}
                    </p>
                    {#if !searchTerm && !bancoFilter && !tipoFilter && !monedaFilter && activaFilter === '' && canManageCuentas}
                      <button
                        on:click={openCreateModal}
                        class="inline-flex items-center gap-2 px-4 py-2 bg-primary-600 text-white text-sm font-medium rounded-lg hover:bg-primary-700 transition-colors"
                      >
                        <Plus class="h-4 w-4" />
                        Crear Cuenta Bancaria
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
                cuentas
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
  <CreateCuentaBancariaModal 
    on:created={handleCuentaCreated}
    on:close={() => showCreateModal = false} 
  />
{/if}

{#if showEditModal && editingCuenta}
  <EditCuentaBancariaModal 
    cuenta={editingCuenta}
    on:updated={handleCuentaUpdated}
    on:close={() => { showEditModal = false; editingCuenta = null; }} 
  />
{/if}

{#if showMovimientoModal && cuentaForAction}
  <MovimientoCuentaModal 
    cuenta={cuentaForAction}
    on:registered={handleMovimientoRegistrado}
    on:close={() => { showMovimientoModal = false; cuentaForAction = null; }} 
  />
{/if}

{#if showConfirmDelete && cuentaToDelete}
  <ConfirmDialog
    show={true}
    title="Confirmar eliminación"
    message="¿Estás seguro de que deseas eliminar la cuenta {cuentaToDelete.numero_cuenta}? Esta acción se puede deshacer más tarde."
    confirmText="Eliminar"
    type="danger"
    on:confirm={handleDeleteCuenta}
    on:cancel={() => { showConfirmDelete = false; cuentaToDelete = null; }}
    on:close={() => { showConfirmDelete = false; cuentaToDelete = null; }}
  />
{/if}
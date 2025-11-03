<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { Search, Filter, RotateCcw, Building2, DollarSign, ToggleLeft, ToggleRight } from 'lucide-svelte';
  import type { CajaListParams } from '../../lib/api/cajas';

  const dispatch = createEventDispatcher<{
    filter: CajaListParams;
    reset: void;
  }>();

  export let filters: CajaListParams = {};

  let searchDebounceTimer: NodeJS.Timeout;
  let sucursales: any[] = []; // TODO: Import proper type when sucursales API is ready

  // Mock sucursales - replace with real API call
  const mockSucursales = [
    { id: 1, nombre: 'Sucursal Central' },
    { id: 2, nombre: 'Sucursal Norte' },
    { id: 3, nombre: 'Sucursal Sur' }
  ];

  const estadoOptions = [
    { value: '', label: 'Todos los estados' },
    { value: 'abierta', label: 'Abierta' },
    { value: 'cerrada', label: 'Cerrada' },
    { value: 'bloqueada', label: 'Bloqueada' },
    { value: 'arqueo_pendiente', label: 'Arqueo Pendiente' }
  ];

  const monedaOptions = [
    { value: '', label: 'Todas las monedas' },
    { value: 'GTQ', label: 'Quetzales (GTQ)' },
    { value: 'USD', label: 'Dólares (USD)' }
  ];

  // Initialize filters if not provided
  let searchValue = filters.search || '';
  let sucursalId = filters.sucursal_id || '';
  let estado = filters.estado || '';
  let moneda = filters.moneda || '';
  let activa = filters.activa;
  let includeDeleted = filters.include_deleted || false;

  function handleSearchInput() {
    clearTimeout(searchDebounceTimer);
    searchDebounceTimer = setTimeout(() => {
      filters.search = searchValue.trim() || undefined;
      filters.page = 1; // Reset page when filtering
      dispatch('filter', filters);
    }, 350);
  }

  function handleSucursalChange() {
    filters.sucursal_id = sucursalId ? parseInt(sucursalId) : undefined;
    filters.page = 1; // Reset page when filtering
    dispatch('filter', filters);
  }

  function handleEstadoChange() {
    filters.estado = estado || undefined;
    filters.page = 1; // Reset page when filtering
    dispatch('filter', filters);
  }

  function handleMonedaChange() {
    filters.moneda = moneda || undefined;
    filters.page = 1; // Reset page when filtering
    dispatch('filter', filters);
  }

  function handleActivaChange() {
    filters.activa = activa;
    filters.page = 1; // Reset page when filtering
    dispatch('filter', filters);
  }

  function handleIncludeDeletedChange() {
    filters.include_deleted = includeDeleted;
    filters.page = 1; // Reset page when filtering
    dispatch('filter', filters);
  }

  function handleReset() {
    // Reset all filter values
    searchValue = '';
    sucursalId = '';
    estado = '';
    moneda = '';
    activa = undefined;
    includeDeleted = false;

    // Reset filters object
    filters = { page: 1, limit: filters.limit || 10 };

    dispatch('reset');
  }

  // Initialize mock sucursales
  sucursales = mockSucursales;

  // Watch for external filter changes
  $: {
    searchValue = filters.search || '';
    sucursalId = filters.sucursal_id?.toString() || '';
    estado = filters.estado || '';
    moneda = filters.moneda || '';
    activa = filters.activa;
    includeDeleted = filters.include_deleted || false;
  }
</script>

<div class="bg-white rounded-lg border border-gray-200 p-4 mb-6 shadow-sm">
  <div class="flex items-center justify-between mb-4">
    <div class="flex items-center gap-2">
      <Filter class="h-5 w-5 text-gray-400" />
      <h3 class="text-sm font-medium text-gray-900">Filtros</h3>
    </div>
    <button
      type="button"
      on:click={handleReset}
      class="inline-flex items-center gap-2 px-3 py-1.5 text-sm text-gray-600 hover:text-gray-900 hover:bg-gray-50 rounded-md transition-colors"
    >
      <RotateCcw class="h-4 w-4" />
      Limpiar
    </button>
  </div>

  <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
    <!-- Search -->
    <div class="lg:col-span-2">
      <label for="search" class="block text-sm font-medium text-gray-700 mb-1">
        Buscar
      </label>
      <div class="relative">
        <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
          <Search class="h-4 w-4 text-gray-400" />
        </div>
        <input
          id="search"
          type="text"
          bind:value={searchValue}
          on:input={handleSearchInput}
          placeholder="Buscar por código o nombre..."
          class="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm"
        />
      </div>
    </div>

    <!-- Sucursal -->
    <div>
      <label for="sucursal" class="block text-sm font-medium text-gray-700 mb-1">
        Sucursal
      </label>
      <div class="relative">
        <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
          <Building2 class="h-4 w-4 text-gray-400" />
        </div>
        <select
          id="sucursal"
          bind:value={sucursalId}
          on:change={handleSucursalChange}
          class="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm"
        >
          <option value="">Todas las sucursales</option>
          {#each sucursales as sucursal}
            <option value={sucursal.id}>{sucursal.nombre}</option>
          {/each}
        </select>
      </div>
    </div>

    <!-- Estado -->
    <div>
      <label for="estado" class="block text-sm font-medium text-gray-700 mb-1">
        Estado
      </label>
      <select
        id="estado"
        bind:value={estado}
        on:change={handleEstadoChange}
        class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm"
      >
        {#each estadoOptions as option}
          <option value={option.value}>{option.label}</option>
        {/each}
      </select>
    </div>

    <!-- Moneda -->
    <div>
      <label for="moneda" class="block text-sm font-medium text-gray-700 mb-1">
        Moneda
      </label>
      <div class="relative">
        <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
          <DollarSign class="h-4 w-4 text-gray-400" />
        </div>
        <select
          id="moneda"
          bind:value={moneda}
          on:change={handleMonedaChange}
          class="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm"
        >
          {#each monedaOptions as option}
            <option value={option.value}>{option.label}</option>
          {/each}
        </select>
      </div>
    </div>

    <!-- Activa Toggle -->
    <div>
      <label class="block text-sm font-medium text-gray-700 mb-1">
        Estado de Activación
      </label>
      <div class="flex items-center gap-4">
        <label class="flex items-center gap-2 cursor-pointer">
          <input
            type="radio"
            name="activa"
            value=""
            checked={activa === undefined}
            on:change={() => { activa = undefined; handleActivaChange(); }}
            class="text-primary-600 focus:ring-primary-500"
          />
          <span class="text-sm text-gray-700">Todas</span>
        </label>
        <label class="flex items-center gap-2 cursor-pointer">
          <input
            type="radio"
            name="activa"
            value="true"
            checked={activa === true}
            on:change={() => { activa = true; handleActivaChange(); }}
            class="text-primary-600 focus:ring-primary-500"
          />
          <span class="text-sm text-gray-700">Activas</span>
        </label>
        <label class="flex items-center gap-2 cursor-pointer">
          <input
            type="radio"
            name="activa"
            value="false"
            checked={activa === false}
            on:change={() => { activa = false; handleActivaChange(); }}
            class="text-primary-600 focus:ring-primary-500"
          />
          <span class="text-sm text-gray-700">Inactivas</span>
        </label>
      </div>
    </div>

    <!-- Include Deleted -->
    <div class="lg:col-span-3 flex items-center gap-2">
      <label class="flex items-center gap-2 cursor-pointer">
        <input
          type="checkbox"
          bind:checked={includeDeleted}
          on:change={handleIncludeDeletedChange}
          class="rounded border-gray-300 text-primary-600 focus:ring-primary-500"
        />
        <span class="text-sm text-gray-700">Incluir cajas eliminadas</span>
      </label>
    </div>
  </div>
</div>
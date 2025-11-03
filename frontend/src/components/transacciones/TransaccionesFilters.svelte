<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { Search, Filter, Download, X, Calendar } from 'lucide-svelte';
  import { debounce } from '../../lib/utils/debounce';
  import type { TransaccionFilters, TipoTransaccion, EstadoTransaccion, MonedaTransaccion } from '../../lib/api/transacciones';

  export let filters: TransaccionFilters = {};
  export let loading: boolean = false;
  export let total: number = 0;

  const dispatch = createEventDispatcher<{
    filter: TransaccionFilters;
    export: { format: 'csv' | 'json' };
    clear: void;
  }>();

  let showAdvanced = false;
  let searchValue = filters.search || '';
  let exportLoading = false;

  // Options for selects
  const tipoOptions: { value: TipoTransaccion; label: string }[] = [
    { value: 'ingreso', label: 'Ingreso' },
    { value: 'egreso', label: 'Egreso' },
    { value: 'transferencia', label: 'Transferencia' },
    { value: 'venta', label: 'Venta' },
    { value: 'compra', label: 'Compra' },
    { value: 'ajuste_inventario', label: 'Ajuste Inventario' },
    { value: 'devolucion', label: 'Devolución' }
  ];

  const estadoOptions: { value: EstadoTransaccion; label: string; class: string }[] = [
    { value: 'registrado', label: 'Registrado', class: 'text-slate-700' },
    { value: 'confirmado', label: 'Confirmado', class: 'text-green-700' },
    { value: 'anulado', label: 'Anulado', class: 'text-red-700' }
  ];

  const monedaOptions: { value: MonedaTransaccion; label: string }[] = [
    { value: 'GTQ', label: 'Quetzales (GTQ)' },
    { value: 'USD', label: 'Dólares (USD)' }
  ];

  // Debounced search
  const debouncedSearch = debounce((value: string) => {
    filters.search = value || undefined;
    dispatch('filter', filters);
  }, 400);

  function handleSearchInput() {
    debouncedSearch(searchValue);
  }

  function handleFilterChange() {
    dispatch('filter', filters);
  }

  function handleClear() {
    filters = {};
    searchValue = '';
    showAdvanced = false;
    dispatch('clear');
  }

  async function handleExport(format: 'csv' | 'json') {
    if (exportLoading) return;

    exportLoading = true;
    try {
      dispatch('export', { format });
    } finally {
      exportLoading = false;
    }
  }

  function getActiveFiltersCount(): number {
    let count = 0;
    if (filters.search) count++;
    if (filters.tipo) count++;
    if (filters.estado) count++;
    if (filters.sucursal_id) count++;
    if (filters.fecha_desde) count++;
    if (filters.fecha_hasta) count++;
    if (filters.moneda) count++;
    return count;
  }

  $: activeFiltersCount = getActiveFiltersCount();
  $: hasActiveFilters = activeFiltersCount > 0;
</script>

<div class="bg-white p-4 rounded-lg shadow-sm border border-gray-200 mb-6">
  <!-- Basic Filters Row -->
  <div class="flex flex-col sm:flex-row gap-4 items-start sm:items-center">
    <!-- Search Input -->
    <div class="flex-1 max-w-md">
      <div class="relative">
        <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
          <Search class="h-5 w-5 text-gray-400" />
        </div>
        <input
          type="text"
          bind:value={searchValue}
          on:input={handleSearchInput}
          placeholder="Buscar por número, referencia..."
          class="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-md leading-5 bg-white placeholder-gray-500 focus:outline-none focus:placeholder-gray-400 focus:ring-1 focus:ring-blue-500 focus:border-blue-500 text-sm"
        />
      </div>
    </div>

    <!-- Quick Filters -->
    <div class="flex flex-wrap gap-2 items-center">
      <!-- Tipo Filter -->
      <select
        bind:value={filters.tipo}
        on:change={handleFilterChange}
        class="text-sm border border-gray-300 rounded-md px-3 py-2 bg-white focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
      >
        <option value={undefined}>Todos los tipos</option>
        {#each tipoOptions as option}
          <option value={option.value}>{option.label}</option>
        {/each}
      </select>

      <!-- Estado Filter -->
      <select
        bind:value={filters.estado}
        on:change={handleFilterChange}
        class="text-sm border border-gray-300 rounded-md px-3 py-2 bg-white focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
      >
        <option value={undefined}>Todos los estados</option>
        {#each estadoOptions as option}
          <option value={option.value} class={option.class}>{option.label}</option>
        {/each}
      </select>

      <!-- Advanced Toggle -->
      <button
        type="button"
        on:click={() => showAdvanced = !showAdvanced}
        class="inline-flex items-center px-3 py-2 border border-gray-300 shadow-sm text-sm leading-4 font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
        class:bg-blue-50={showAdvanced}
        class:border-blue-300={showAdvanced}
        class:text-blue-700={showAdvanced}
      >
        <Filter class="h-4 w-4 mr-1" />
        Filtros
        {#if activeFiltersCount > 0}
          <span class="ml-1 bg-blue-100 text-blue-800 text-xs font-medium px-2 py-0.5 rounded-full">
            {activeFiltersCount}
          </span>
        {/if}
      </button>
    </div>

    <!-- Action Buttons -->
    <div class="flex gap-2">
      <!-- Export Dropdown -->
      <div class="relative">
        <button
          type="button"
          on:click={() => handleExport('csv')}
          disabled={exportLoading || total === 0}
          class="inline-flex items-center px-3 py-2 border border-gray-300 shadow-sm text-sm leading-4 font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
          title="Exportar resultados"
        >
          {#if exportLoading}
            <svg class="animate-spin -ml-1 mr-2 h-4 w-4 text-gray-700" fill="none" viewBox="0 0 24 24">
              <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
              <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
          {:else}
            <Download class="h-4 w-4 mr-1" />
          {/if}
          CSV
        </button>
      </div>

      <!-- Clear Filters -->
      {#if hasActiveFilters}
        <button
          type="button"
          on:click={handleClear}
          class="inline-flex items-center px-3 py-2 border border-gray-300 shadow-sm text-sm leading-4 font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
          title="Limpiar filtros"
        >
          <X class="h-4 w-4" />
        </button>
      {/if}
    </div>
  </div>

  <!-- Advanced Filters Panel -->
  {#if showAdvanced}
    <div class="mt-4 pt-4 border-t border-gray-200">
      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <!-- Date Range -->
        <div class="md:col-span-2">
          <label class="block text-sm font-medium text-gray-700 mb-2">
            <Calendar class="inline h-4 w-4 mr-1" />
            Rango de fechas
          </label>
          <div class="flex gap-2">
            <input
              type="date"
              bind:value={filters.fecha_desde}
              on:change={handleFilterChange}
              class="block w-full text-sm border border-gray-300 rounded-md px-3 py-2 bg-white focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
              max={filters.fecha_hasta}
            />
            <span class="text-gray-500 self-center">a</span>
            <input
              type="date"
              bind:value={filters.fecha_hasta}
              on:change={handleFilterChange}
              class="block w-full text-sm border border-gray-300 rounded-md px-3 py-2 bg-white focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
              min={filters.fecha_desde}
            />
          </div>
        </div>

        <!-- Moneda -->
        <div>
          <label for="moneda-filter" class="block text-sm font-medium text-gray-700 mb-2">
            Moneda
          </label>
          <select
            id="moneda-filter"
            bind:value={filters.moneda}
            on:change={handleFilterChange}
            class="block w-full text-sm border border-gray-300 rounded-md px-3 py-2 bg-white focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
          >
            <option value={undefined}>Todas las monedas</option>
            {#each monedaOptions as option}
              <option value={option.value}>{option.label}</option>
            {/each}
          </select>
        </div>

        <!-- Sucursal (placeholder - implement async loading) -->
        <div>
          <label for="sucursal-filter" class="block text-sm font-medium text-gray-700 mb-2">
            Sucursal
          </label>
          <select
            id="sucursal-filter"
            bind:value={filters.sucursal_id}
            on:change={handleFilterChange}
            class="block w-full text-sm border border-gray-300 rounded-md px-3 py-2 bg-white focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
          >
            <option value={undefined}>Todas las sucursales</option>
            <!-- TODO: Load sucursales dynamically -->
            <option value={1}>Sucursal Central</option>
            <option value={2}>Sucursal Norte</option>
          </select>
        </div>

        <!-- Include Deleted -->
        <div class="lg:col-span-4">
          <label class="inline-flex items-center">
            <input
              type="checkbox"
              bind:checked={filters.include_deleted}
              on:change={handleFilterChange}
              class="rounded border-gray-300 text-blue-600 shadow-sm focus:border-blue-300 focus:ring focus:ring-blue-200 focus:ring-opacity-50"
            />
            <span class="ml-2 text-sm text-gray-700">Incluir transacciones eliminadas</span>
          </label>
        </div>
      </div>

      <!-- Advanced Actions -->
      <div class="mt-4 flex justify-between items-center">
        <div class="text-sm text-gray-600">
          {total} transacciones encontradas
        </div>

        <div class="flex gap-2">
          <button
            type="button"
            on:click={() => handleExport('json')}
            disabled={exportLoading || total === 0}
            class="inline-flex items-center px-3 py-2 border border-gray-300 shadow-sm text-sm leading-4 font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <Download class="h-4 w-4 mr-1" />
            JSON
          </button>
        </div>
      </div>
    </div>
  {/if}
</div>

<style>
  /* Hide calendar icon in date inputs for cleaner look */
  input[type="date"]::-webkit-calendar-picker-indicator {
    opacity: 0.6;
  }

  input[type="date"]::-webkit-calendar-picker-indicator:hover {
    opacity: 1;
  }
</style>
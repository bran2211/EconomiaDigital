<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import { Search, Filter, X } from 'lucide-svelte';
  import { productosAPI, type TipoCategoria, type ClaseCategoria, type ProductoListParams } from '../lib/api/productos';
  import { notifications } from '../lib/stores/notifications';
  import { debounce } from '../lib/utils/debounce';

  const dispatch = createEventDispatcher<{
    filter: ProductoListParams;
    clear: void;
  }>();

  // Filter state
  let search = '';
  let tipo_id: number | undefined = undefined;
  let clase_id: number | undefined = undefined;
  let is_status: boolean | undefined = undefined;
  let precio_min: number | undefined = undefined;
  let precio_max: number | undefined = undefined;
  let saldo_min: number | undefined = undefined;
  let order_by: ProductoListParams['order_by'] = 'created_at';
  let order: 'asc' | 'desc' = 'desc';

  // Catalogs
  let tipos: TipoCategoria[] = [];
  let clases: ClaseCategoria[] = [];
  let clasesFiltered: ClaseCategoria[] = [];
  
  // Loading states
  let loadingTipos = false;
  let loadingClases = false;

  // Debounced search
  const debouncedSearch = debounce((searchTerm: string) => {
    emitFilters();
  }, 400);

  // Order options
  const orderOptions = [
    { value: 'created_at', label: 'Fecha creación' },
    { value: 'nombre', label: 'Nombre' },
    { value: 'codigo', label: 'Código' },
    { value: 'marca', label: 'Marca' },
    { value: 'modelo', label: 'Modelo' },
    { value: 'precio_unitario', label: 'Precio' },
    { value: 'saldo', label: 'Saldo' }
  ];

  // Status options
  const statusOptions = [
    { value: undefined, label: 'Todos' },
    { value: true, label: 'Activos' },
    { value: false, label: 'Inactivos' }
  ];

  onMount(async () => {
    await loadTipos();
    emitFilters(); // Emit initial filters
  });

  async function loadTipos() {
    loadingTipos = true;
    try {
      tipos = await productosAPI.getTipos();
    } catch (error) {
      console.error('Error loading tipos:', error);
      notifications.error('Error al cargar tipos de producto');
    } finally {
      loadingTipos = false;
    }
  }

  async function loadClases(tipoId?: number) {
    if (!tipoId) {
      clases = [];
      clasesFiltered = [];
      return;
    }

    loadingClases = true;
    try {
      clases = await productosAPI.getClases(tipoId);
      clasesFiltered = clases;
    } catch (error) {
      console.error('Error loading clases:', error);
      notifications.error('Error al cargar clases de producto');
    } finally {
      loadingClases = false;
    }
  }

  function handleTipoChange() {
    clase_id = undefined; // Reset clase when tipo changes
    if (tipo_id) {
      loadClases(tipo_id);
    } else {
      clases = [];
      clasesFiltered = [];
    }
    emitFilters();
  }

  function handleSearchInput() {
    debouncedSearch(search);
  }

  function emitFilters() {
    const filters: ProductoListParams = {};
    
    if (search.trim()) filters.search = search.trim();
    if (tipo_id !== undefined) filters.tipo_id = tipo_id;
    if (clase_id !== undefined) filters.clase_id = clase_id;
    if (is_status !== undefined) filters.is_status = is_status;
    if (precio_min !== undefined && precio_min > 0) filters.precio_min = precio_min;
    if (precio_max !== undefined && precio_max > 0) filters.precio_max = precio_max;
    if (saldo_min !== undefined && saldo_min >= 0) filters.saldo_min = saldo_min;
    if (order_by) filters.order_by = order_by;
    if (order) filters.order = order;

    dispatch('filter', filters);
  }

  function clearFilters() {
    search = '';
    tipo_id = undefined;
    clase_id = undefined;
    is_status = undefined;
    precio_min = undefined;
    precio_max = undefined;
    saldo_min = undefined;
    order_by = 'created_at';
    order = 'desc';
    
    clases = [];
    clasesFiltered = [];
    
    dispatch('clear');
    emitFilters();
  }

  function formatCurrency(value: number | undefined): string {
    if (value === undefined || value === null) return '';
    return value.toLocaleString('es-GT', {
      style: 'currency',
      currency: 'GTQ',
      minimumFractionDigits: 2
    });
  }

  function parseCurrency(value: string): number | undefined {
    if (!value || value.trim() === '') return undefined;
    // Remove currency symbols and format, keep only numbers and decimal point
    const cleaned = value.replace(/[^\d.,]/g, '').replace(',', '.');
    const parsed = parseFloat(cleaned);
    return isNaN(parsed) ? undefined : parsed;
  }

  // Handle input change for currency fields
  function handlePrecioMinChange(event: Event) {
    const target = event.target as HTMLInputElement;
    precio_min = parseCurrency(target.value);
    emitFilters();
  }

  function handlePrecioMaxChange(event: Event) {
    const target = event.target as HTMLInputElement;
    precio_max = parseCurrency(target.value);
    emitFilters();
  }
</script>

<div class="bg-white shadow-sm border rounded-lg p-6 mb-6">
  <div class="flex items-center justify-between mb-4">
    <h3 class="text-lg font-semibold text-gray-900 flex items-center gap-2">
      <Filter class="h-5 w-5" />
      Filtros de búsqueda
    </h3>
    <button
      type="button"
      on:click={clearFilters}
      class="inline-flex items-center gap-2 px-3 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2"
    >
      <X class="h-4 w-4" />
      Limpiar filtros
    </button>
  </div>

  <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-4">
    <!-- Search -->
    <div class="lg:col-span-2">
      <label for="search" class="block text-sm font-medium text-gray-700 mb-1">
        Búsqueda
      </label>
      <div class="relative">
        <Search class="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
        <input
          id="search"
          type="text"
          bind:value={search}
          on:input={handleSearchInput}
          placeholder="Buscar por código, nombre, marca o modelo..."
          class="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
        />
      </div>
    </div>

    <!-- Tipo -->
    <div>
      <label for="tipo" class="block text-sm font-medium text-gray-700 mb-1">
        Tipo
      </label>
      <select
        id="tipo"
        bind:value={tipo_id}
        on:change={handleTipoChange}
        disabled={loadingTipos}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:bg-gray-50"
      >
        <option value={undefined}>Todos los tipos</option>
        {#each tipos as tipo}
          <option value={tipo.id}>{tipo.nombre}</option>
        {/each}
      </select>
    </div>

    <!-- Clase -->
    <div>
      <label for="clase" class="block text-sm font-medium text-gray-700 mb-1">
        Clase
      </label>
      <select
        id="clase"
        bind:value={clase_id}
        on:change={emitFilters}
        disabled={loadingClases || !tipo_id}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:bg-gray-50"
      >
        <option value={undefined}>Todas las clases</option>
        {#each clasesFiltered as clase}
          <option value={clase.id}>{clase.nombre}</option>
        {/each}
      </select>
    </div>
  </div>

  <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
    <!-- Status -->
    <div>
      <label for="status" class="block text-sm font-medium text-gray-700 mb-1">
        Estado
      </label>
      <select
        id="status"
        bind:value={is_status}
        on:change={emitFilters}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
      >
        {#each statusOptions as option}
          <option value={option.value}>{option.label}</option>
        {/each}
      </select>
    </div>

    <!-- Precio Min -->
    <div>
      <label for="precio-min" class="block text-sm font-medium text-gray-700 mb-1">
        Precio mínimo
      </label>
      <input
        id="precio-min"
        type="text"
        placeholder="Q 0.00"
        on:input={handlePrecioMinChange}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
      />
    </div>

    <!-- Precio Max -->
    <div>
      <label for="precio-max" class="block text-sm font-medium text-gray-700 mb-1">
        Precio máximo
      </label>
      <input
        id="precio-max"
        type="text"
        placeholder="Q 0.00"
        on:input={handlePrecioMaxChange}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
      />
    </div>

    <!-- Saldo Min -->
    <div>
      <label for="saldo-min" class="block text-sm font-medium text-gray-700 mb-1">
        Saldo mínimo
      </label>
      <input
        id="saldo-min"
        type="number"
        min="0"
        bind:value={saldo_min}
        on:input={emitFilters}
        placeholder="0"
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
      />
    </div>

    <!-- Order -->
    <div>
      <label for="order" class="block text-sm font-medium text-gray-700 mb-1">
        Ordenar por
      </label>
      <div class="flex gap-2">
        <select
          id="order"
          bind:value={order_by}
          on:change={emitFilters}
          class="flex-1 px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
        >
          {#each orderOptions as option}
            <option value={option.value}>{option.label}</option>
          {/each}
        </select>
        <select
          bind:value={order}
          on:change={emitFilters}
          class="px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
        >
          <option value="desc">↓ Desc</option>
          <option value="asc">↑ Asc</option>
        </select>
      </div>
    </div>
  </div>

  <!-- Active filters summary -->
  {#if search || tipo_id || clase_id || is_status !== undefined || precio_min || precio_max || saldo_min}
    <div class="mt-4 pt-4 border-t border-gray-200">
      <div class="flex flex-wrap items-center gap-2">
        <span class="text-sm font-medium text-gray-700">Filtros activos:</span>
        {#if search}
          <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
            Búsqueda: {search}
          </span>
        {/if}
        {#if tipo_id}
          <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-purple-100 text-purple-800">
            Tipo: {tipos.find(t => t.id === tipo_id)?.nombre}
          </span>
        {/if}
        {#if clase_id}
          <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-indigo-100 text-indigo-800">
            Clase: {clasesFiltered.find(c => c.id === clase_id)?.nombre}
          </span>
        {/if}
        {#if is_status !== undefined}
          <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">
            {is_status ? 'Activos' : 'Inactivos'}
          </span>
        {/if}
        {#if precio_min}
          <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800">
            Precio ≥ {formatCurrency(precio_min)}
          </span>
        {/if}
        {#if precio_max}
          <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800">
            Precio ≤ {formatCurrency(precio_max)}
          </span>
        {/if}
        {#if saldo_min !== undefined && saldo_min > 0}
          <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-orange-100 text-orange-800">
            Saldo ≥ {saldo_min}
          </span>
        {/if}
      </div>
    </div>
  {/if}
</div>
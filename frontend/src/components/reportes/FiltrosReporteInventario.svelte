<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import type { ReporteInventarioFiltros } from '../../lib/api/reportes';
  import { branchesAPI, type Branch } from '../../lib/api/branches';
  import { tiposAPI, type TipoCategoria } from '../../lib/api/tipos';
  import { clasesAPI, type ClaseCategoria } from '../../lib/api/clases';

  const dispatch = createEventDispatcher<{
    generar: ReporteInventarioFiltros;
    descargarPdf: ReporteInventarioFiltros;
  }>();

  let filtros: ReporteInventarioFiltros = {
    sucursal_id: null,
    tipo_id: null,
    clase_id: null,
    stock_minimo: null,
    stock_maximo: null,
    solo_stock_bajo: false,
    solo_sin_stock: false,
    estado: null,
    busqueda: null,
    agrupar_por: 'sucursal',
    incluir_valorizado: true
  };

  // Opciones para los dropdowns
  let sucursales: Branch[] = [];
  let tipos: TipoCategoria[] = [];
  let clases: ClaseCategoria[] = [];

  // Estados de carga
  let cargandoSucursales = true;
  let cargandoTipos = true;
  let cargandoClases = true;
  let errorCarga = '';

  // Cargar opciones al montar el componente
  onMount(async () => {
    await Promise.all([
      cargarSucursales(),
      cargarTipos(),
      cargarClases()
    ]);
  });

  async function cargarSucursales() {
    try {
      cargandoSucursales = true;
      sucursales = await branchesAPI.getBranches({ is_active: true });
    } catch (error) {
      console.error('Error cargando sucursales:', error);
      errorCarga = 'Error al cargar sucursales';
    } finally {
      cargandoSucursales = false;
    }
  }

  async function cargarTipos() {
    try {
      cargandoTipos = true;
      const response = await tiposAPI.getAll({
        is_active: true,
        limit: 100,
        sort_by: 'nombre',
        order: 'asc'
      });
      tipos = response.tipos;
    } catch (error) {
      console.error('Error cargando tipos:', error);
      errorCarga = 'Error al cargar tipos de productos';
    } finally {
      cargandoTipos = false;
    }
  }

  async function cargarClases() {
    try {
      cargandoClases = true;
      const response = await clasesAPI.getAll({
        is_active: true,
        limit: 100,
        sort_by: 'nombre',
        order: 'asc'
      });
      clases = response.clases;
    } catch (error) {
      console.error('Error cargando clases:', error);
      errorCarga = 'Error al cargar clases de productos';
    } finally {
      cargandoClases = false;
    }
  }

  // Filtrar clases cuando cambia el tipo
  $: clasesFiltradas = filtros.tipo_id
    ? clases.filter(c => c.tipo_id === filtros.tipo_id)
    : clases;

  // Limpiar clase si el tipo cambia
  function handleTipoChange() {
    if (filtros.tipo_id && filtros.clase_id) {
      const claseValida = clases.find(
        c => c.id_clase === filtros.clase_id && c.tipo_id === filtros.tipo_id
      );
      if (!claseValida) {
        filtros.clase_id = null;
      }
    }
  }

  function handleGenerar() {
    dispatch('generar', filtros);
  }

  function handleDescargarPdf() {
    dispatch('descargarPdf', filtros);
  }

  // Limpiar filtros de stock si se activan los checkboxes especiales
  function handleSoloStockBajo() {
    if (filtros.solo_stock_bajo) {
      filtros.solo_sin_stock = false;
    }
  }

  function handleSoloSinStock() {
    if (filtros.solo_sin_stock) {
      filtros.solo_stock_bajo = false;
    }
  }
</script>

<div class="bg-white rounded-lg shadow-md p-6 mb-6">
  <h3 class="text-lg font-semibold text-gray-800 mb-4">Filtros de Búsqueda</h3>

  {#if errorCarga}
    <div class="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded mb-4">
      {errorCarga}
    </div>
  {/if}

  <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 mb-4">
    <!-- Sucursal -->
    <div>
      <label for="sucursal-id" class="block text-sm font-medium text-gray-700 mb-1">
        Sucursal
      </label>
      <select
        id="sucursal-id"
        bind:value={filtros.sucursal_id}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
        disabled={cargandoSucursales}
      >
        <option value={null}>Todas las sucursales</option>
        {#each sucursales as sucursal}
          <option value={sucursal.id}>
            {sucursal.name} {sucursal.is_main ? '(Principal)' : ''}
          </option>
        {/each}
      </select>
      {#if cargandoSucursales}
        <span class="text-xs text-gray-500 mt-1">Cargando...</span>
      {/if}
    </div>

    <!-- Tipo de Producto -->
    <div>
      <label for="tipo-id" class="block text-sm font-medium text-gray-700 mb-1">
        Tipo de Producto
      </label>
      <select
        id="tipo-id"
        bind:value={filtros.tipo_id}
        on:change={handleTipoChange}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
        disabled={cargandoTipos}
      >
        <option value={null}>Todos los tipos</option>
        {#each tipos as tipo}
          <option value={tipo.id_tipo}>
            {tipo.nombre}
          </option>
        {/each}
      </select>
      {#if cargandoTipos}
        <span class="text-xs text-gray-500 mt-1">Cargando...</span>
      {/if}
    </div>

    <!-- Clase de Producto -->
    <div>
      <label for="clase-id" class="block text-sm font-medium text-gray-700 mb-1">
        Clase de Producto
      </label>
      <select
        id="clase-id"
        bind:value={filtros.clase_id}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
        disabled={cargandoClases || clasesFiltradas.length === 0}
      >
        <option value={null}>Todas las clases</option>
        {#each clasesFiltradas as clase}
          <option value={clase.id_clase}>
            {clase.nombre}
          </option>
        {/each}
      </select>
      {#if cargandoClases}
        <span class="text-xs text-gray-500 mt-1">Cargando...</span>
      {:else if filtros.tipo_id && clasesFiltradas.length === 0}
        <span class="text-xs text-gray-500 mt-1">No hay clases para este tipo</span>
      {/if}
    </div>

    <!-- Stock Mínimo -->
    <div>
      <label for="stock-minimo" class="block text-sm font-medium text-gray-700 mb-1">
        Stock Mínimo
      </label>
      <input
        type="number"
        id="stock-minimo"
        bind:value={filtros.stock_minimo}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
        placeholder="Sin límite"
        min="0"
      />
    </div>

    <!-- Stock Máximo -->
    <div>
      <label for="stock-maximo" class="block text-sm font-medium text-gray-700 mb-1">
        Stock Máximo
      </label>
      <input
        type="number"
        id="stock-maximo"
        bind:value={filtros.stock_maximo}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
        placeholder="Sin límite"
        min="0"
      />
    </div>

    <!-- Estado -->
    <div>
      <label for="estado" class="block text-sm font-medium text-gray-700 mb-1">
        Estado del Producto
      </label>
      <select
        id="estado"
        bind:value={filtros.estado}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
      >
        <option value={null}>Todos</option>
        <option value={true}>Activos</option>
        <option value={false}>Inactivos</option>
      </select>
    </div>

    <!-- Búsqueda -->
    <div class="lg:col-span-2">
      <label for="busqueda" class="block text-sm font-medium text-gray-700 mb-1">
        Búsqueda
      </label>
      <input
        type="text"
        id="busqueda"
        bind:value={filtros.busqueda}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
        placeholder="Buscar por código, nombre, marca o modelo"
        maxlength="100"
      />
    </div>

    <!-- Agrupar Por -->
    <div>
      <label for="agrupar-por" class="block text-sm font-medium text-gray-700 mb-1">
        Agrupar Por
      </label>
      <select
        id="agrupar-por"
        bind:value={filtros.agrupar_por}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
      >
        <option value="sucursal">Sucursal</option>
        <option value="tipo">Tipo de Producto</option>
        <option value="clase">Clase de Producto</option>
        <option value="estado_stock">Estado de Stock</option>
        <option value="ninguno">Sin Agrupar</option>
      </select>
    </div>
  </div>

  <!-- Checkboxes -->
  <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3 mb-4">
    <label class="flex items-center">
      <input
        type="checkbox"
        bind:checked={filtros.solo_stock_bajo}
        on:change={handleSoloStockBajo}
        class="w-4 h-4 text-orange-600 border-gray-300 rounded focus:ring-orange-500"
      />
      <span class="ml-2 text-sm text-gray-700">Solo productos con stock bajo</span>
    </label>

    <label class="flex items-center">
      <input
        type="checkbox"
        bind:checked={filtros.solo_sin_stock}
        on:change={handleSoloSinStock}
        class="w-4 h-4 text-red-600 border-gray-300 rounded focus:ring-red-500"
      />
      <span class="ml-2 text-sm text-gray-700">Solo productos sin stock</span>
    </label>

    <label class="flex items-center">
      <input
        type="checkbox"
        bind:checked={filtros.incluir_valorizado}
        class="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
      />
      <span class="ml-2 text-sm text-gray-700">Incluir valorización de inventario</span>
    </label>
  </div>

  <!-- Botones de Acción -->
  <div class="flex gap-3">
    <button
      type="button"
      on:click={handleGenerar}
      class="flex-1 bg-blue-600 text-white px-4 py-2 rounded-md hover:bg-blue-700 transition-colors font-medium"
    >
      Generar Reporte
    </button>
    <button
      type="button"
      on:click={handleDescargarPdf}
      class="flex-1 bg-green-600 text-white px-4 py-2 rounded-md hover:bg-green-700 transition-colors font-medium"
    >
      Descargar PDF
    </button>
  </div>
</div>

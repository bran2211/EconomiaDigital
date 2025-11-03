<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import type { ReporteClientesFiltros } from '../../lib/api/reportes';

  const dispatch = createEventDispatcher<{
    generar: ReporteClientesFiltros;
    descargarPdf: ReporteClientesFiltros;
  }>();

  let loading: boolean = false;

  // Formatear fecha para input type="date"
  function formatDateForInput(date: Date): string {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
  }

  // Inicializar fechas por defecto (último mes)
  const hoy = new Date();
  const haceUnMes = new Date();
  haceUnMes.setMonth(haceUnMes.getMonth() - 1);

  let fechaDesdeInput = formatDateForInput(haceUnMes);
  let fechaHastaInput = formatDateForInput(hoy);
  let estadoSelect = 'todos';
  let busquedaInput = '';
  let agruparPorSelect = 'sucursal';

  // Construir filtros reactivamente
  $: filtros = {
    fecha_desde: fechaDesdeInput || null,
    fecha_hasta: fechaHastaInput || null,
    estado: estadoSelect === 'todos' ? null : estadoSelect === 'activos',
    busqueda: busquedaInput.trim() || null,
    agrupar_por: agruparPorSelect
  } as ReporteClientesFiltros;

  function handleGenerar() {
    dispatch('generar', filtros);
  }

  function handleDescargarPdf() {
    dispatch('descargarPdf', filtros);
  }

  function limpiarFiltros() {
    fechaDesdeInput = '';
    fechaHastaInput = '';
    estadoSelect = 'todos';
    busquedaInput = '';
    agruparPorSelect = 'sucursal';
  }
</script>

<div class="bg-white rounded-lg shadow-md p-6 mb-6">
  <h2 class="text-xl font-semibold mb-4 text-gray-800">Filtros del Reporte</h2>

  <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 mb-4">
    <!-- Fecha Desde -->
    <div>
      <label for="fecha-desde" class="block text-sm font-medium text-gray-700 mb-1">
        Fecha Desde
      </label>
      <input
        type="date"
        id="fecha-desde"
        bind:value={fechaDesdeInput}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
        disabled={loading}
      />
    </div>

    <!-- Fecha Hasta -->
    <div>
      <label for="fecha-hasta" class="block text-sm font-medium text-gray-700 mb-1">
        Fecha Hasta
      </label>
      <input
        type="date"
        id="fecha-hasta"
        bind:value={fechaHastaInput}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
        disabled={loading}
      />
    </div>

    <!-- Estado -->
    <div>
      <label for="estado" class="block text-sm font-medium text-gray-700 mb-1">
        Estado
      </label>
      <select
        id="estado"
        bind:value={estadoSelect}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
        disabled={loading}
      >
        <option value="todos">Todos</option>
        <option value="activos">Activos</option>
        <option value="inactivos">Inactivos</option>
      </select>
    </div>

    <!-- Búsqueda -->
    <div>
      <label for="busqueda" class="block text-sm font-medium text-gray-700 mb-1">
        Búsqueda (Nombre/Email)
      </label>
      <input
        type="text"
        id="busqueda"
        bind:value={busquedaInput}
        placeholder="Buscar por nombre o email..."
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
        disabled={loading}
      />
    </div>

    <!-- Agrupar Por -->
    <div>
      <label for="agrupar-por" class="block text-sm font-medium text-gray-700 mb-1">
        Agrupar Por
      </label>
      <select
        id="agrupar-por"
        bind:value={agruparPorSelect}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
        disabled={loading}
      >
        <option value="sucursal">Sucursal</option>
        <option value="estado">Estado</option>
        <option value="mes_registro">Mes de Registro</option>
        <option value="ninguno">Sin Agrupar</option>
      </select>
    </div>
  </div>

  <!-- Botones de acción -->
  <div class="flex flex-wrap gap-3">
    <button
      type="button"
      on:click={handleGenerar}
      disabled={loading}
      class="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
    >
      {loading ? 'Generando...' : 'Generar Reporte'}
    </button>

    <button
      type="button"
      on:click={handleDescargarPdf}
      disabled={loading}
      class="px-4 py-2 bg-green-600 text-white rounded-md hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-green-500 disabled:opacity-50 disabled:cursor-not-allowed"
    >
      {loading ? 'Descargando...' : 'Descargar PDF'}
    </button>

    <button
      type="button"
      on:click={limpiarFiltros}
      disabled={loading}
      class="px-4 py-2 bg-gray-300 text-gray-700 rounded-md hover:bg-gray-400 focus:outline-none focus:ring-2 focus:ring-gray-500 disabled:opacity-50 disabled:cursor-not-allowed"
    >
      Limpiar Filtros
    </button>
  </div>
</div>

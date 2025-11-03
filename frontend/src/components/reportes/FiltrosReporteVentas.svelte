<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import type { ReporteVentasFiltros } from '../../lib/api/reportes';

  // Props
  export let origenPredeterminado: string | null = null;

  const dispatch = createEventDispatcher<{
    generar: ReporteVentasFiltros;
    descargarPdf: ReporteVentasFiltros;
  }>();

  // Fechas por defecto: último mes
  const hoy = new Date();
  const haceMes = new Date();
  haceMes.setMonth(haceMes.getMonth() - 1);

  let filtros: ReporteVentasFiltros = {
    fecha_desde: haceMes.toISOString().split('T')[0],
    fecha_hasta: hoy.toISOString().split('T')[0],
    estado: null,
    tipo_venta: null,
    origen_venta: origenPredeterminado,
    sucursal_id: null,
    vendedor_id: null,
    incluir_detalles: false,
    agrupar_por: 'fecha'
  };

  function handleGenerar() {
    dispatch('generar', filtros);
  }

  function handleDescargarPdf() {
    dispatch('descargarPdf', filtros);
  }
</script>

<div class="bg-white rounded-lg shadow-md p-6 mb-6">
  <h3 class="text-lg font-semibold text-gray-800 mb-4">Filtros de Búsqueda</h3>

  <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 mb-4">
    <!-- Fecha Desde -->
    <div>
      <label for="fecha-desde" class="block text-sm font-medium text-gray-700 mb-1">
        Fecha Desde *
      </label>
      <input
        type="date"
        id="fecha-desde"
        bind:value={filtros.fecha_desde}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
        required
      />
    </div>

    <!-- Fecha Hasta -->
    <div>
      <label for="fecha-hasta" class="block text-sm font-medium text-gray-700 mb-1">
        Fecha Hasta *
      </label>
      <input
        type="date"
        id="fecha-hasta"
        bind:value={filtros.fecha_hasta}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
        required
      />
    </div>

    <!-- Estado -->
    <div>
      <label for="estado" class="block text-sm font-medium text-gray-700 mb-1">
        Estado
      </label>
      <select
        id="estado"
        bind:value={filtros.estado}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
      >
        <option value={null}>Todos</option>
        <option value="CREADO">Creado</option>
        <option value="VALIDADO">Validado</option>
        <option value="AUTORIZADO">Autorizado</option>
        <option value="COMPLETADO">Completado</option>
        <option value="ANULADO">Anulado</option>
      </select>
    </div>

    <!-- Tipo de Venta -->
    <div>
      <label for="tipo-venta" class="block text-sm font-medium text-gray-700 mb-1">
        Tipo de Venta
      </label>
      <select
        id="tipo-venta"
        bind:value={filtros.tipo_venta}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
      >
        <option value={null}>Todos</option>
        <option value="CONTADO">Contado</option>
        <option value="CREDITO">Crédito</option>
      </select>
    </div>

    <!-- Origen de Venta -->
    <div>
      <label for="origen-venta" class="block text-sm font-medium text-gray-700 mb-1">
        Origen
      </label>
      <select
        id="origen-venta"
        bind:value={filtros.origen_venta}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
      >
        <option value={null}>Todos</option>
        <option value="TIENDA">Tienda</option>
        <option value="ONLINE">Online</option>
      </select>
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
        <option value="fecha">Fecha</option>
        <option value="mes">Mes</option>
        <option value="vendedor">Vendedor</option>
        <option value="sucursal">Sucursal</option>
        <option value="tipo">Tipo</option>
        <option value="estado">Estado</option>
        <option value="ninguno">Sin Agrupar</option>
      </select>
    </div>
  </div>

  <!-- Incluir Detalles -->
  <div class="mb-4">
    <label class="flex items-center">
      <input
        type="checkbox"
        bind:checked={filtros.incluir_detalles}
        class="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
      />
      <span class="ml-2 text-sm text-gray-700">Incluir detalles de productos en el reporte</span>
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

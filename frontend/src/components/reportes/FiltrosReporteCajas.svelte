<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import type { ReporteCajasFiltros } from '../../lib/api/reportes';
  import { cajasAPI } from '../../lib/api/cajas';
  import { branchesAPI } from '../../lib/api/branches';
  import { authStore } from '../../lib/stores/auth';

  const dispatch = createEventDispatcher<{
    generar: ReporteCajasFiltros;
    descargarPdf: ReporteCajasFiltros;
  }>();

  // Fechas por defecto: último mes
  const hoy = new Date();
  const haceMes = new Date();
  haceMes.setMonth(haceMes.getMonth() - 1);

  let filtros: ReporteCajasFiltros = {
    fecha_desde: haceMes.toISOString().split('T')[0],
    fecha_hasta: hoy.toISOString().split('T')[0],
    sucursal_id: undefined,
    caja_id: undefined,
    tipo_movimiento: undefined,
    origen: undefined,
    incluir_movimientos: true
  };

  let sucursales: any[] = [];
  let cajas: any[] = [];
  let loadingSucursales = false;
  let loadingCajas = false;
  let lastSucursalId: number | undefined = undefined;

  onMount(async () => {
    await cargarSucursales();
  });

  async function cargarSucursales() {
    try {
      loadingSucursales = true;
      const token = $authStore.tokens?.access_token;
      if (!token) return;

      const response = await branchesAPI.getBranches();
      sucursales = response;
    } catch (error) {
      console.error('Error cargando sucursales:', error);
    } finally {
      loadingSucursales = false;
    }
  }

  async function cargarCajas() {
    if (!filtros.sucursal_id) {
      cajas = [];
      filtros.caja_id = undefined;
      return;
    }

    try {
      loadingCajas = true;
      const token = $authStore.tokens?.access_token;
      if (!token) return;

      const response = await cajasAPI.getCajas({
        page: 1,
        limit: 100,
        sucursal_id: filtros.sucursal_id,
        include_deleted: true
      });

      cajas = response.cajas || [];
      filtros.caja_id = undefined;
    } catch (error) {
      console.error('Error cargando cajas:', error);
      cajas = [];
    } finally {
      loadingCajas = false;
    }
  }

  // Solo cargar cajas cuando sucursal_id realmente cambia
  $: if (filtros.sucursal_id !== lastSucursalId) {
    lastSucursalId = filtros.sucursal_id;
    if (filtros.sucursal_id) {
      cargarCajas();
    } else {
      cajas = [];
      filtros.caja_id = undefined;
    }
  }

  // Función para convertir undefined a null antes de enviar al backend
  function limpiarFiltros(filtros: ReporteCajasFiltros): ReporteCajasFiltros {
    return {
      fecha_desde: filtros.fecha_desde,
      fecha_hasta: filtros.fecha_hasta,
      sucursal_id: filtros.sucursal_id ?? null,
      caja_id: filtros.caja_id ?? null,
      tipo_movimiento: filtros.tipo_movimiento ?? null,
      origen: filtros.origen ?? null,
      incluir_movimientos: filtros.incluir_movimientos ?? true
    };
  }

  function handleGenerar() {
    dispatch('generar', limpiarFiltros(filtros));
  }

  function handleDescargarPdf() {
    dispatch('descargarPdf', limpiarFiltros(filtros));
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

    <!-- Sucursal -->
    <div>
      <label for="sucursal" class="block text-sm font-medium text-gray-700 mb-1">
        Sucursal
      </label>
      <select
        id="sucursal"
        bind:value={filtros.sucursal_id}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
        disabled={loadingSucursales}
      >
        <option value={undefined}>Todas las sucursales</option>
        {#each sucursales as sucursal}
          <option value={sucursal.id}>{sucursal.name}</option>
        {/each}
      </select>
    </div>

    <!-- Caja -->
    <div>
      <label for="caja" class="block text-sm font-medium text-gray-700 mb-1">
        Caja
      </label>
      <select
        id="caja"
        bind:value={filtros.caja_id}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
        disabled={!filtros.sucursal_id || loadingCajas}
      >
        <option value={undefined}>
          {#if loadingCajas}
            Cargando cajas...
          {:else}
            Todas las cajas
          {/if}
        </option>
        {#each cajas as caja}
          <option value={caja.id}>{caja.nombre} ({caja.codigo})</option>
        {/each}
      </select>
      {#if !filtros.sucursal_id}
        <p class="text-xs text-gray-500 mt-1">Selecciona una sucursal primero</p>
      {:else if filtros.sucursal_id && !loadingCajas && cajas.length === 0}
        <p class="text-xs text-yellow-600 mt-1">⚠️ No hay cajas activas para esta sucursal</p>
      {:else if loadingCajas}
        <p class="text-xs text-blue-600 mt-1">⏳ Cargando cajas...</p>
      {/if}
    </div>

    <!-- Tipo de Movimiento -->
    <div>
      <label for="tipo-movimiento" class="block text-sm font-medium text-gray-700 mb-1">
        Tipo de Movimiento
      </label>
      <select
        id="tipo-movimiento"
        bind:value={filtros.tipo_movimiento}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
      >
        <option value={undefined}>Todos</option>
        <option value="INGRESO">Ingreso</option>
        <option value="EGRESO">Egreso</option>
      </select>
    </div>

    <!-- Origen -->
    <div>
      <label for="origen" class="block text-sm font-medium text-gray-700 mb-1">
        Origen
      </label>
      <select
        id="origen"
        bind:value={filtros.origen}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
      >
        <option value={undefined}>Todos</option>
        <option value="VENTA">Venta</option>
        <option value="COMPRA">Compra</option>
        <option value="DEVOLUCION">Devolución</option>
        <option value="AJUSTE">Ajuste</option>
        <option value="TRANSFERENCIA">Transferencia</option>
        <option value="OTROS">Otros</option>
      </select>
    </div>
  </div>

  <!-- Incluir Movimientos -->
  <div class="mb-4">
    <label class="flex items-center">
      <input
        type="checkbox"
        bind:checked={filtros.incluir_movimientos}
        class="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
      />
      <span class="ml-2 text-sm text-gray-700">Incluir movimientos detallados en el reporte</span>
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

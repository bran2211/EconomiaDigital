<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import {
    X,
    Wallet,
    Calendar,
    Filter,
    Download,
    FileDown,
    ChevronLeft,
    ChevronRight,
    TrendingUp,
    TrendingDown,
    RotateCcw,
    RefreshCcw,
    ArrowUpCircle,
    ArrowDownCircle,
    Settings,
    User,
    Search
  } from 'lucide-svelte';
  import { notifications } from '../../lib/stores/notifications';
  import LoadingSpinner from '../LoadingSpinner.svelte';
  import Cookies from 'js-cookie';
  import { API_BASE_URL } from '../../config/env';

  const dispatch = createEventDispatcher<{
    close: void;
  }>();

  export let open = false;
  export let cajaId: number | null = null;

  // Estados del componente
  let loading = false;
  let kardexData: any = null;
  let usuarios: any[] = [];

  // Filtros
  let filtros = {
    page: 1,
    page_size: 50,
    fecha_desde: '',
    fecha_hasta: '',
    tipo_movimiento: '',
    origen: '',
    usuario_id: '',
    buscar: '',
    solo_efectivo: false
  };

  // Tipos de movimiento disponibles
  const tiposMovimiento = [
    { value: 'INGRESO', label: 'Ingresos', color: 'text-green-600', bgColor: 'bg-green-100' },
    { value: 'EGRESO', label: 'Egresos', color: 'text-red-600', bgColor: 'bg-red-100' }
  ];

  // Orígenes de movimiento disponibles
  const origenes = [
    { value: 'VENTA', label: 'Ventas', color: 'text-blue-600', bgColor: 'bg-blue-100' },
    { value: 'DEVOLUCION', label: 'Devoluciones', color: 'text-orange-600', bgColor: 'bg-orange-100' },
    { value: 'AJUSTE', label: 'Ajustes', color: 'text-purple-600', bgColor: 'bg-purple-100' },
    { value: 'OTROS', label: 'Otros', color: 'text-gray-600', bgColor: 'bg-gray-100' }
  ];

  $: if (open && cajaId) {
    loadUsuarios();
    loadKardex();
  }

  async function loadUsuarios() {
    try {
      // Cargar usuarios disponibles para filtrar
      const accessToken = Cookies.get('access_token');
      const headers: Record<string, string> = {
        'Content-Type': 'application/json'
      };

      if (accessToken) {
        headers['Authorization'] = `Bearer ${accessToken}`;
      }

      const response = await fetch(resolveUrl('/users?limit=100&is_active=true'), {
        headers
      });
      if (!response.ok) {
        throw new Error('Error al cargar usuarios');
      }
      const data = await response.json();
      usuarios = data.users || [];
    } catch (error) {
      console.error('Error loading usuarios:', error);
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'Error al cargar usuarios',
        duration: 5000
      });
    }
  }

  async function loadKardex() {
    if (!cajaId) return;

    loading = true;
    try {
      const params = new URLSearchParams();

      params.append('page', filtros.page.toString());
      params.append('page_size', filtros.page_size.toString());
      if (filtros.fecha_desde) params.append('fecha_desde', filtros.fecha_desde);
      if (filtros.fecha_hasta) params.append('fecha_hasta', filtros.fecha_hasta);
      if (filtros.tipo_movimiento) params.append('tipo_movimiento', filtros.tipo_movimiento);
      if (filtros.origen) params.append('origen', filtros.origen);
      if (filtros.usuario_id) params.append('usuario_id', filtros.usuario_id);
      if (filtros.buscar) params.append('buscar', filtros.buscar);
      if (filtros.solo_efectivo) params.append('solo_efectivo', 'true');

      const accessToken = Cookies.get('access_token');
      const headers: Record<string, string> = {
        'Content-Type': 'application/json'
      };

      if (accessToken) {
        headers['Authorization'] = `Bearer ${accessToken}`;
      }

      const response = await fetch(resolveUrl(`/cajas/${cajaId}/kardex?${params}`), {
        headers
      });
      if (!response.ok) {
        throw new Error('Error al cargar kardex');
      }

      kardexData = await response.json();
    } catch (error) {
      console.error('Error loading kardex:', error);
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'Error al cargar kardex de la caja',
        duration: 5000
      });
    } finally {
      loading = false;
    }
  }

  function closeDrawer() {
    open = false;
    dispatch('close');
  }

  function handleFilterChange() {
    filtros.page = 1; // Reset a la primera página
    loadKardex();
  }

  function changePage(newPage: number) {
    filtros.page = newPage;
    loadKardex();
  }

  function getMovimientoIcon(tipo: string) {
    switch (tipo) {
      case 'INGRESO':
        return ArrowUpCircle;
      case 'EGRESO':
        return ArrowDownCircle;
      default:
        return Wallet;
    }
  }

  function getOrigenIcon(origen: string) {
    switch (origen) {
      case 'VENTA':
        return TrendingUp;
      case 'DEVOLUCION':
        return RotateCcw;
      case 'AJUSTE':
        return Settings;
      case 'OTROS':
        return RefreshCcw;
      default:
        return Wallet;
    }
  }

  function getTipoConfig(tipo: string) {
    return tiposMovimiento.find(t => t.value === tipo) ||
           { value: tipo, label: tipo, color: 'text-gray-600', bgColor: 'bg-gray-100' };
  }

  function getOrigenConfig(origen: string) {
    return origenes.find(o => o.value === origen) ||
           { value: origen, label: origen, color: 'text-gray-600', bgColor: 'bg-gray-100' };
  }

  function formatCurrency(value: number): string {
    return value.toLocaleString('es-GT', {
      style: 'currency',
      currency: 'GTQ',
      minimumFractionDigits: 2
    });
  }

  function formatDate(dateString: string): string {
    return new Date(dateString).toLocaleDateString('es-GT', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  }

  function exportToCsv() {
    if (!kardexData?.movimientos) return;

    const headers = ['Fecha/Hora', 'Referencia', 'Tipo', 'Origen', 'Concepto', 'Monto +', 'Monto -', 'Saldo', 'Usuario', 'Recibo #'];

    const csvContent = [
      headers.join(','),
      ...kardexData.movimientos.map((item: any) => [
        item.fecha_hora,
        item.referencia,
        item.tipo,
        item.origen,
        `"${item.concepto}"`,
        item.monto_mas,
        item.monto_menos,
        item.saldo,
        `"${item.usuario}"`,
        item.recibo_num || ''
      ].join(','))
    ].join('\n');

    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    const url = URL.createObjectURL(blob);
    link.setAttribute('href', url);
    link.setAttribute('download', `kardex_caja_${cajaId}.csv`);
    link.style.visibility = 'hidden';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  }

  async function exportToPdf() {
    if (!cajaId) return;

    try {
      const params = new URLSearchParams();
      params.append('formato', 'pdf');
      if (filtros.fecha_desde) params.append('fecha_desde', filtros.fecha_desde);
      if (filtros.fecha_hasta) params.append('fecha_hasta', filtros.fecha_hasta);
      if (filtros.tipo_movimiento) params.append('tipo_movimiento', filtros.tipo_movimiento);
      if (filtros.origen) params.append('origen', filtros.origen);
      if (filtros.usuario_id) params.append('usuario_id', filtros.usuario_id);
      if (filtros.buscar) params.append('buscar', filtros.buscar);

      const accessToken = Cookies.get('access_token');
      const headers: Record<string, string> = {};

      if (accessToken) {
        headers['Authorization'] = `Bearer ${accessToken}`;
      }

      const response = await fetch(`/api/cajas/${cajaId}/kardex/export?${params}`, {
        headers
      });
      if (!response.ok) {
        throw new Error('Error al exportar PDF');
      }

      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.setAttribute('href', url);
      link.setAttribute('download', `kardex_caja_${cajaId}.pdf`);
      link.style.visibility = 'hidden';
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(url);
    } catch (error) {
      console.error('Error exporting PDF:', error);
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'Error al exportar PDF',
        duration: 5000
      });
    }
  }

  function resetFilters() {
    filtros = {
      page: 1,
      page_size: 50,
      fecha_desde: '',
      fecha_hasta: '',
      tipo_movimiento: '',
      origen: '',
      usuario_id: '',
      buscar: '',
      solo_efectivo: false
    };
    loadKardex();
  }

  function resolveUrl(path: string): string {
    if (path.startsWith('http://') || path.startsWith('https://')) {
      return path;
    }
    return `${API_BASE_URL}${path.startsWith('/') ? path : `/${path}`}`;
  }
</script>

<!-- Overlay -->
{#if open}
  <div
    class="fixed inset-0 bg-black bg-opacity-50 z-40 transition-opacity duration-300"
    on:click={closeDrawer}
  ></div>
{/if}

<!-- Drawer -->
<div
  class="fixed top-0 right-0 h-full w-full max-w-6xl bg-white shadow-2xl transform transition-transform duration-300 ease-in-out z-50 overflow-hidden flex flex-col {open ? 'translate-x-0' : 'translate-x-full'}"
>
  <!-- Header -->
  <div class="flex items-center justify-between p-6 border-b border-gray-200 bg-gray-50">
    <div class="flex items-center space-x-3">
      <Wallet class="h-6 w-6 text-blue-600" />
      <div>
        <h2 class="text-xl font-semibold text-gray-900">
          Kardex de Caja - {kardexData?.caja?.nombre || 'Cargando...'}
        </h2>
        {#if kardexData?.caja}
          <p class="text-sm text-gray-600">
            {kardexData.caja.codigo} • Saldo actual: {formatCurrency(parseFloat(kardexData.caja.saldo_actual))}
          </p>
        {/if}
      </div>
    </div>
    <button
      on:click={closeDrawer}
      class="p-2 text-gray-400 hover:text-gray-600 transition-colors duration-200 hover:bg-gray-100 rounded-lg"
    >
      <X class="h-6 w-6" />
    </button>
  </div>

  <!-- Filtros -->
  <div class="p-6 border-b border-gray-200 bg-white">
    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-4">
      <!-- Fecha desde -->
      <div>
        <label class="block text-sm font-medium text-gray-700 mb-2">Fecha desde</label>
        <input
          type="date"
          bind:value={filtros.fecha_desde}
          on:change={handleFilterChange}
          class="w-full rounded-lg border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
        />
      </div>

      <!-- Fecha hasta -->
      <div>
        <label class="block text-sm font-medium text-gray-700 mb-2">Fecha hasta</label>
        <input
          type="date"
          bind:value={filtros.fecha_hasta}
          on:change={handleFilterChange}
          class="w-full rounded-lg border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
        />
      </div>

      <!-- Tipo de movimiento -->
      <div>
        <label class="block text-sm font-medium text-gray-700 mb-2">Tipo</label>
        <select
          bind:value={filtros.tipo_movimiento}
          on:change={handleFilterChange}
          class="w-full rounded-lg border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
        >
          <option value="">Todos los tipos</option>
          {#each tiposMovimiento as tipo}
            <option value={tipo.value}>{tipo.label}</option>
          {/each}
        </select>
      </div>

      <!-- Origen -->
      <div>
        <label class="block text-sm font-medium text-gray-700 mb-2">Origen</label>
        <select
          bind:value={filtros.origen}
          on:change={handleFilterChange}
          class="w-full rounded-lg border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
        >
          <option value="">Todos los orígenes</option>
          {#each origenes as origen}
            <option value={origen.value}>{origen.label}</option>
          {/each}
        </select>
      </div>

      <!-- Usuario -->
      <div>
        <label class="block text-sm font-medium text-gray-700 mb-2">Usuario</label>
        <select
          bind:value={filtros.usuario_id}
          on:change={handleFilterChange}
          class="w-full rounded-lg border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
        >
          <option value="">Todos los usuarios</option>
          {#each usuarios as usuario}
            <option value={usuario.id}>{usuario.nombre} {usuario.apellido}</option>
          {/each}
        </select>
      </div>

      <!-- Búsqueda -->
      <div>
        <label class="block text-sm font-medium text-gray-700 mb-2">Buscar</label>
        <div class="relative">
          <input
            type="text"
            bind:value={filtros.buscar}
            on:input={handleFilterChange}
            placeholder="Buscar en concepto, referencia..."
            class="w-full pl-10 rounded-lg border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
          />
          <Search class="h-4 w-4 text-gray-400 absolute left-3 top-3" />
        </div>
      </div>

      <!-- Solo efectivo -->
      <div class="flex items-center">
        <input
          type="checkbox"
          id="solo_efectivo"
          bind:checked={filtros.solo_efectivo}
          on:change={handleFilterChange}
          class="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
        />
        <label for="solo_efectivo" class="ml-2 block text-sm text-gray-900">Solo efectivo</label>
      </div>

      <!-- Acciones -->
      <div class="flex items-end space-x-2">
        <button
          on:click={resetFilters}
          class="flex items-center px-3 py-2 bg-gray-600 text-white rounded-lg hover:bg-gray-700 transition-colors duration-200"
        >
          <RotateCcw class="h-4 w-4 mr-2" />
          Reset
        </button>
        <button
          on:click={exportToCsv}
          disabled={!kardexData?.movimientos?.length}
          class="flex items-center px-3 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors duration-200"
        >
          <Download class="h-4 w-4 mr-2" />
          CSV
        </button>
        <button
          on:click={exportToPdf}
          disabled={!kardexData?.movimientos?.length}
          class="flex items-center px-3 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors duration-200"
        >
          <FileDown class="h-4 w-4 mr-2" />
          PDF
        </button>
      </div>
    </div>
  </div>

  <!-- Totales -->
  {#if kardexData?.totales}
    <div class="p-6 border-b border-gray-200 bg-blue-50">
      <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div class="text-center">
          <div class="text-2xl font-bold text-green-600">{formatCurrency(kardexData.totales.ingresos)}</div>
          <div class="text-sm text-gray-600">Ingresos</div>
        </div>
        <div class="text-center">
          <div class="text-2xl font-bold text-red-600">{formatCurrency(kardexData.totales.egresos)}</div>
          <div class="text-sm text-gray-600">Egresos</div>
        </div>
        <div class="text-center">
          <div class="text-2xl font-bold text-blue-600">{formatCurrency(kardexData.totales.saldo_inicial)}</div>
          <div class="text-sm text-gray-600">Saldo Inicial</div>
        </div>
        <div class="text-center">
          <div class="text-2xl font-bold text-purple-600">{formatCurrency(kardexData.totales.saldo_final)}</div>
          <div class="text-sm text-gray-600">Saldo Final</div>
        </div>
      </div>
    </div>
  {/if}

  <!-- Contenido principal - Tabla -->
  <div class="flex-1 overflow-auto">
    {#if loading}
      <div class="flex items-center justify-center h-64">
        <LoadingSpinner />
      </div>
    {:else if kardexData?.movimientos?.length}
      <div class="overflow-x-auto">
        <table class="min-w-full divide-y divide-gray-200">
          <thead class="bg-gray-50 sticky top-0">
            <tr>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Fecha/Hora</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Referencia</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Tipo</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Origen</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Concepto</th>
              <th class="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Monto +</th>
              <th class="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Monto -</th>
              <th class="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Saldo</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Usuario</th>
              <th class="px-6 py-3 text-center text-xs font-medium text-gray-500 uppercase tracking-wider">Recibo #</th>
            </tr>
          </thead>
          <tbody class="bg-white divide-y divide-gray-200">
            {#each kardexData.movimientos as item, index}
              <tr class="hover:bg-gray-50 transition-colors duration-150 {index % 2 === 0 ? 'bg-white' : 'bg-gray-25'}">
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  {formatDate(item.fecha_hora)}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900 font-medium">
                  {item.referencia}
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                  <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium {getTipoConfig(item.tipo).color} {getTipoConfig(item.tipo).bgColor}">
                    <svelte:component this={getMovimientoIcon(item.tipo)} class="h-3 w-3 mr-1" />
                    {item.tipo}
                  </span>
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                  <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium {getOrigenConfig(item.origen).color} {getOrigenConfig(item.origen).bgColor}">
                    <svelte:component this={getOrigenIcon(item.origen)} class="h-3 w-3 mr-1" />
                    {item.origen}
                  </span>
                </td>
                <td class="px-6 py-4 text-sm text-gray-900 max-w-xs">
                  <div class="truncate" title={item.concepto}>
                    {item.concepto}
                  </div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-right {item.monto_mas > 0 ? 'text-green-600 font-medium' : 'text-gray-400'}">
                  {item.monto_mas > 0 ? formatCurrency(item.monto_mas) : '-'}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-right {item.monto_menos > 0 ? 'text-red-600 font-medium' : 'text-gray-400'}">
                  {item.monto_menos > 0 ? formatCurrency(item.monto_menos) : '-'}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-right font-bold text-gray-900">
                  {formatCurrency(item.saldo)}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  <div class="flex items-center">
                    <User class="h-4 w-4 text-gray-400 mr-2" />
                    {item.usuario}
                  </div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-center text-gray-900">
                  {item.recibo_num || '-'}
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
    {:else}
      <div class="flex flex-col items-center justify-center h-64 text-gray-500">
        <Wallet class="h-16 w-16 text-gray-300 mb-4" />
        <p class="text-lg font-medium">No hay movimientos registrados</p>
        <p class="text-sm">No se encontraron movimientos para los filtros seleccionados</p>
      </div>
    {/if}
  </div>

  <!-- Paginación -->
  {#if kardexData?.pagination && kardexData.pagination.total > 0}
    <div class="px-6 py-4 border-t border-gray-200 bg-white">
      <div class="flex items-center justify-between">
        <div class="text-sm text-gray-700">
          Mostrando página {kardexData.pagination.page} de {kardexData.pagination.pages}
          ({kardexData.pagination.total} movimientos en total)
        </div>
        <div class="flex items-center space-x-2">
          <button
            on:click={() => changePage(kardexData.pagination.page - 1)}
            disabled={!kardexData.pagination.has_prev}
            class="p-2 text-gray-400 hover:text-gray-600 disabled:opacity-50 disabled:cursor-not-allowed transition-colors duration-200"
          >
            <ChevronLeft class="h-5 w-5" />
          </button>

          <span class="px-3 py-1 text-sm font-medium text-gray-700 bg-gray-100 rounded">
            {kardexData.pagination.page}
          </span>

          <button
            on:click={() => changePage(kardexData.pagination.page + 1)}
            disabled={!kardexData.pagination.has_next}
            class="p-2 text-gray-400 hover:text-gray-600 disabled:opacity-50 disabled:cursor-not-allowed transition-colors duration-200"
          >
            <ChevronRight class="h-5 w-5" />
          </button>
        </div>
      </div>
    </div>
  {/if}
</div>

<style>
  @media print {
    /* Ocultar elementos no necesarios en impresión */
    .fixed, button, input, select {
      display: none !important;
    }

    /* Estilos específicos para impresión */
    table {
      width: 100% !important;
      font-size: 10px !important;
    }
  }
</style>

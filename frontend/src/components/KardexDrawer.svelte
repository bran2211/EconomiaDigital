<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import {
    X,
    Package,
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
    Settings
  } from 'lucide-svelte';
  import { notifications } from '../lib/stores/notifications';
  import LoadingSpinner from './LoadingSpinner.svelte';
  import Cookies from 'js-cookie';
  import { API_BASE_URL } from '../config/env';

  const dispatch = createEventDispatcher<{
    close: void;
  }>();

  export let open = false;
  export let productoId: number | null = null;

  // Estados del componente
  let loading = false;
  let kardexData: any = null;
  let bodegas: any[] = [];

  // Filtros
  let filtros = {
    bodega_id: '',
    fecha_desde: '',
    fecha_hasta: '',
    tipos: [] as string[],
    page: 1,
    page_size: 50
  };

  // Tipos de movimiento disponibles
  const tiposMovimiento = [
    { value: 'ENTRADA', label: 'Entradas', color: 'text-green-600', bgColor: 'bg-green-100' },
    { value: 'SALIDA', label: 'Salidas', color: 'text-red-600', bgColor: 'bg-red-100' },
    { value: 'AJUSTE', label: 'Ajustes', color: 'text-amber-600', bgColor: 'bg-amber-100' },
    { value: 'TRANSFERENCIA', label: 'Transferencias', color: 'text-blue-600', bgColor: 'bg-blue-100' },
    { value: 'VENTA', label: 'Ventas', color: 'text-purple-600', bgColor: 'bg-purple-100' },
    { value: 'COMPRA', label: 'Compras', color: 'text-indigo-600', bgColor: 'bg-indigo-100' }
  ];

  // Helper para requests autenticadas
  function resolveUrl(path: string): string {
    if (path.startsWith('http://') || path.startsWith('https://')) {
      return path;
    }
    return `${API_BASE_URL}${path.startsWith('/') ? path : `/${path}`}`;
  }

  async function authenticatedFetch(url: string, options: RequestInit = {}) {
    const accessToken = Cookies.get('access_token');
    const headers = {
      'Content-Type': 'application/json',
      ...options.headers,
    };

    if (accessToken) {
      headers['Authorization'] = `Bearer ${accessToken}`;
    }

    return fetch(resolveUrl(url), { ...options, headers });
  }

  $: if (open && productoId) {
    loadBodegas();
    loadKardex();
  }

  async function loadBodegas() {
    try {
      // Cargar bodegas/sucursales disponibles
      const response = await authenticatedFetch('/productos/sucursales');
      if (!response.ok) {
        throw new Error('Error al cargar bodegas');
      }
      bodegas = await response.json();
    } catch (error) {
      console.error('Error loading bodegas:', error);
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'Error al cargar bodegas',
        duration: 5000
      });
    }
  }

  async function loadKardex() {
    if (!productoId) return;

    loading = true;
    try {
      const params = new URLSearchParams();

      if (filtros.bodega_id) params.append('bodega_id', filtros.bodega_id);
      if (filtros.fecha_desde) params.append('fecha_desde', filtros.fecha_desde);
      if (filtros.fecha_hasta) params.append('fecha_hasta', filtros.fecha_hasta);
      if (filtros.tipos.length > 0) {
        filtros.tipos.forEach(tipo => params.append('tipos', tipo));
      }
      params.append('page', filtros.page.toString());
      params.append('page_size', filtros.page_size.toString());

      const response = await authenticatedFetch(`/productos/${productoId}/kardex?${params}`);
      if (!response.ok) {
        throw new Error('Error al cargar kardex');
      }

      kardexData = await response.json();
    } catch (error) {
      console.error('Error loading kardex:', error);
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'Error al cargar kardex del producto',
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

  function toggleTipoFilter(tipo: string) {
    if (filtros.tipos.includes(tipo)) {
      filtros.tipos = filtros.tipos.filter(t => t !== tipo);
    } else {
      filtros.tipos = [...filtros.tipos, tipo];
    }
    handleFilterChange();
  }

  function changePage(newPage: number) {
    filtros.page = newPage;
    loadKardex();
  }

  function getMovimientoIcon(tipo: string) {
    switch (tipo) {
      case 'ENTRADA':
      case 'COMPRA':
        return ArrowUpCircle;
      case 'SALIDA':
      case 'VENTA':
        return ArrowDownCircle;
      case 'AJUSTE':
        return Settings;
      case 'TRANSFERENCIA':
        return RefreshCcw;
      default:
        return Package;
    }
  }

  function getMovimientoConfig(tipo: string) {
    return tiposMovimiento.find(t => t.value === tipo) ||
           { value: tipo, label: tipo, color: 'text-gray-600', bgColor: 'bg-gray-100' };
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
      year: 'numeric'
    });
  }

  async function exportToPdf() {
    if (!productoId) return;

    try {
      const params = new URLSearchParams();
      params.append('formato', 'pdf');

      if (filtros.bodega_id) params.append('bodega_id', filtros.bodega_id);
      if (filtros.fecha_desde) params.append('fecha_desde', filtros.fecha_desde);
      if (filtros.fecha_hasta) params.append('fecha_hasta', filtros.fecha_hasta);
      if (filtros.tipos.length > 0) {
        filtros.tipos.forEach(tipo => params.append('tipos', tipo));
      }

      const response = await authenticatedFetch(`/productos/${productoId}/kardex/export?${params}`);

      if (!response.ok) {
        throw new Error('Error al exportar kardex');
      }

      // Descargar el archivo
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `kardex_producto_${productoId}.pdf`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);

      notifications.add({
        type: 'success',
        title: 'Éxito',
        message: 'Kardex exportado correctamente',
        duration: 3000
      });
    } catch (error) {
      console.error('Error exporting PDF:', error);
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'Error al exportar kardex a PDF',
        duration: 5000
      });
    }
  }

  async function exportToCsv() {
    if (!productoId) return;

    try {
      const params = new URLSearchParams();
      params.append('formato', 'csv');

      if (filtros.bodega_id) params.append('bodega_id', filtros.bodega_id);
      if (filtros.fecha_desde) params.append('fecha_desde', filtros.fecha_desde);
      if (filtros.fecha_hasta) params.append('fecha_hasta', filtros.fecha_hasta);
      if (filtros.tipos.length > 0) {
        filtros.tipos.forEach(tipo => params.append('tipos', tipo));
      }

      const response = await authenticatedFetch(`/productos/${productoId}/kardex/export?${params}`);

      if (!response.ok) {
        throw new Error('Error al exportar kardex');
      }

      // Descargar el archivo
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `kardex_producto_${productoId}.csv`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);

      notifications.add({
        type: 'success',
        title: 'Éxito',
        message: 'Kardex exportado correctamente',
        duration: 3000
      });
    } catch (error) {
      console.error('Error exporting CSV:', error);
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'Error al exportar kardex a CSV',
        duration: 5000
      });
    }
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
      <Package class="h-6 w-6 text-blue-600" />
      <div>
        <h2 class="text-xl font-semibold text-gray-900">
          Kardex - {kardexData?.producto?.nombre || 'Cargando...'}
        </h2>
        {#if kardexData?.producto}
          <p class="text-sm text-gray-600">
            {kardexData.producto.codigo} • Stock actual: {kardexData.producto.stock_actual} unidades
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
      <!-- Bodega -->
      <div>
        <label class="block text-sm font-medium text-gray-700 mb-2">Bodega</label>
        <select
          bind:value={filtros.bodega_id}
          on:change={handleFilterChange}
          class="w-full rounded-lg border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
        >
          <option value="">Todas las bodegas</option>
          {#each bodegas as bodega}
            <option value={bodega.id}>{bodega.name}</option>
          {/each}
        </select>
      </div>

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

      <!-- Acciones -->
      <div class="flex items-end space-x-2">
        <button
          on:click={exportToCsv}
          disabled={!kardexData?.items?.length}
          class="flex items-center px-3 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors duration-200"
        >
          <Download class="h-4 w-4 mr-2" />
          CSV
        </button>
        <button
          on:click={exportToPdf}
          disabled={!kardexData?.items?.length}
          class="flex items-center px-3 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors duration-200"
        >
          <FileDown class="h-4 w-4 mr-2" />
          PDF
        </button>
      </div>
    </div>

    <!-- Filtros de tipo -->
    <div>
      <label class="block text-sm font-medium text-gray-700 mb-2">Tipos de movimiento</label>
      <div class="flex flex-wrap gap-2">
        {#each tiposMovimiento as tipo}
          <button
            on:click={() => toggleTipoFilter(tipo.value)}
            class="flex items-center px-3 py-1 rounded-full text-sm font-medium transition-all duration-200 {
              filtros.tipos.includes(tipo.value)
                ? `${tipo.color} ${tipo.bgColor} ring-2 ring-offset-1`
                : 'text-gray-600 bg-gray-100 hover:bg-gray-200'
            }"
          >
            <svelte:component this={getMovimientoIcon(tipo.value)} class="h-4 w-4 mr-1" />
            {tipo.label}
          </button>
        {/each}
      </div>
    </div>
  </div>

  <!-- Totales -->
  {#if kardexData?.totales}
    <div class="p-6 border-b border-gray-200 bg-blue-50">
      <div class="grid grid-cols-2 md:grid-cols-5 gap-4">
        <div class="text-center">
          <div class="text-2xl font-bold text-green-600">{kardexData.totales.entradas}</div>
          <div class="text-sm text-gray-600">Entradas</div>
        </div>
        <div class="text-center">
          <div class="text-2xl font-bold text-red-600">{kardexData.totales.salidas}</div>
          <div class="text-sm text-gray-600">Salidas</div>
        </div>
        <div class="text-center">
          <div class="text-2xl font-bold text-amber-600">{kardexData.totales.ajustes}</div>
          <div class="text-sm text-gray-600">Ajustes</div>
        </div>
        <div class="text-center">
          <div class="text-2xl font-bold text-blue-600">{kardexData.totales.saldo_inicial}</div>
          <div class="text-sm text-gray-600">Saldo Inicial</div>
        </div>
        <div class="text-center">
          <div class="text-2xl font-bold text-purple-600">{kardexData.totales.saldo_final}</div>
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
    {:else if kardexData?.items?.length}
      <div class="overflow-x-auto">
        <table class="min-w-full divide-y divide-gray-200">
          <thead class="bg-gray-50 sticky top-0">
            <tr>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Fecha</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Tipo</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Documento</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Bodega</th>
              <th class="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Entrada</th>
              <th class="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Salida</th>
              <th class="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Saldo</th>
              <th class="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Costo Unit.</th>
              <th class="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Valor Total</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Observaciones</th>
            </tr>
          </thead>
          <tbody class="bg-white divide-y divide-gray-200">
            {#each kardexData.items as item, index}
              <tr class="hover:bg-gray-50 transition-colors duration-150 {index % 2 === 0 ? 'bg-white' : 'bg-gray-25'}">
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  {formatDate(item.fecha)}
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                  <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium {getMovimientoConfig(item.tipo).color} {getMovimientoConfig(item.tipo).bgColor}">
                    <svelte:component this={getMovimientoIcon(item.tipo)} class="h-3 w-3 mr-1" />
                    {item.tipo}
                  </span>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  <div class="font-medium">{item.doc_tipo}</div>
                  <div class="text-gray-500">{item.doc_ref}</div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  {item.bodega || '-'}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-right {item.in > 0 ? 'text-green-600 font-medium' : 'text-gray-400'}">
                  {item.in > 0 ? item.in : '-'}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-right {item.out > 0 ? 'text-red-600 font-medium' : 'text-gray-400'}">
                  {item.out > 0 ? item.out : '-'}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-right font-medium text-gray-900">
                  {item.saldo}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-right text-gray-900">
                  {formatCurrency(item.costo_unitario)}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-right font-medium text-gray-900">
                  {formatCurrency(item.valor_total)}
                </td>
                <td class="px-6 py-4 text-sm text-gray-500 max-w-xs truncate">
                  {item.observaciones || '-'}
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
    {:else}
      <div class="flex flex-col items-center justify-center h-64 text-gray-500">
        <Package class="h-16 w-16 text-gray-300 mb-4" />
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

<script lang="ts">
  import type { ReporteInventarioResponse } from '../../lib/api/reportes';

  export let reporte: ReporteInventarioResponse;

  function formatCurrency(value: number | null): string {
    if (value === null || value === undefined) return 'N/A';
    return new Intl.NumberFormat('es-GT', {
      style: 'currency',
      currency: 'GTQ'
    }).format(value);
  }

  function getEstadoStockClass(estado: string): string {
    const classes: Record<string, string> = {
      'SIN_STOCK': 'bg-red-100 text-red-800',
      'BAJO': 'bg-orange-100 text-orange-800',
      'NORMAL': 'bg-green-100 text-green-800',
      'EXCESO': 'bg-blue-100 text-blue-800'
    };
    return classes[estado] || 'bg-gray-100 text-gray-800';
  }

  function formatDate(dateStr: string): string {
    const date = new Date(dateStr);
    return date.toLocaleString('es-GT', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit'
    });
  }
</script>

{#if reporte}
  <!-- Estadísticas Generales -->
  <div class="bg-white rounded-lg shadow-md p-6 mb-6">
    <div class="flex justify-between items-center mb-4">
      <h3 class="text-lg font-semibold text-gray-800">Estadísticas Generales</h3>
      <span class="text-xs text-gray-500">Generado: {formatDate(reporte.estadisticas.fecha_generacion)}</span>
    </div>

    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
      <div class="bg-blue-50 rounded-lg p-4">
        <p class="text-sm text-blue-600 font-medium mb-1">Total Productos</p>
        <p class="text-2xl font-bold text-blue-900">{reporte.estadisticas.total_productos}</p>
      </div>

      <div class="bg-green-50 rounded-lg p-4">
        <p class="text-sm text-green-600 font-medium mb-1">Total Unidades</p>
        <p class="text-2xl font-bold text-green-900">{reporte.estadisticas.total_unidades}</p>
      </div>

      {#if reporte.filtros_aplicados.incluir_valorizado}
        <div class="bg-purple-50 rounded-lg p-4">
          <p class="text-sm text-purple-600 font-medium mb-1">Valor Total</p>
          <p class="text-2xl font-bold text-purple-900">{formatCurrency(reporte.estadisticas.valor_total_inventario)}</p>
        </div>
      {/if}

      <div class="bg-gray-50 rounded-lg p-4">
        <p class="text-sm text-gray-600 font-medium mb-1">Productos Activos</p>
        <p class="text-2xl font-bold text-gray-900">{reporte.estadisticas.productos_activos}</p>
      </div>
    </div>

    <!-- Estado de Stock -->
    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mt-4">
      <div class="border border-red-200 rounded-lg p-4 bg-red-50">
        <p class="text-sm text-red-700 font-medium mb-1">Sin Stock</p>
        <p class="text-xl font-bold text-red-800">{reporte.estadisticas.productos_sin_stock}</p>
      </div>

      <div class="border border-orange-200 rounded-lg p-4 bg-orange-50">
        <p class="text-sm text-orange-700 font-medium mb-1">Stock Bajo</p>
        <p class="text-xl font-bold text-orange-800">{reporte.estadisticas.productos_stock_bajo}</p>
      </div>

      <div class="border border-green-200 rounded-lg p-4 bg-green-50">
        <p class="text-sm text-green-700 font-medium mb-1">Stock Normal</p>
        <p class="text-xl font-bold text-green-800">{reporte.estadisticas.productos_stock_normal}</p>
      </div>

      <div class="border border-blue-200 rounded-lg p-4 bg-blue-50">
        <p class="text-sm text-blue-700 font-medium mb-1">Stock Exceso</p>
        <p class="text-xl font-bold text-blue-800">{reporte.estadisticas.productos_stock_exceso}</p>
      </div>
    </div>
  </div>

  <!-- Grupos de Productos -->
  {#each reporte.grupos as grupo}
    <div class="bg-white rounded-lg shadow-md p-6 mb-6">
      <div class="flex justify-between items-center mb-4">
        <h3 class="text-lg font-semibold text-gray-800">{grupo.nombre_grupo}</h3>
        <div class="text-right">
          <p class="text-sm text-gray-600">Productos: <span class="font-semibold">{grupo.total_productos}</span></p>
          <p class="text-sm text-gray-600">Unidades: <span class="font-semibold">{grupo.total_unidades}</span></p>
          {#if grupo.valor_total !== null && reporte.filtros_aplicados.incluir_valorizado}
            <p class="text-sm text-gray-600">Valor: <span class="font-semibold text-green-600">{formatCurrency(grupo.valor_total)}</span></p>
          {/if}
        </div>
      </div>

      <!-- Tabla de Productos -->
      <div class="overflow-x-auto">
        <table class="min-w-full divide-y divide-gray-200">
          <thead class="bg-gray-50">
            <tr>
              <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Código
              </th>
              <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Producto
              </th>
              <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Tipo/Clase
              </th>
              <th class="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase tracking-wider">
                Cantidad
              </th>
              <th class="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase tracking-wider">
                Min/Max
              </th>
              <th class="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase tracking-wider">
                Estado
              </th>
              {#if reporte.filtros_aplicados.incluir_valorizado}
                <th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                  P. Unit.
                </th>
                <th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Valor Total
                </th>
              {/if}
            </tr>
          </thead>
          <tbody class="bg-white divide-y divide-gray-200">
            {#each grupo.productos as producto}
              <tr class="hover:bg-gray-50">
                <td class="px-4 py-3 whitespace-nowrap text-sm font-medium text-gray-900">
                  {producto.codigo}
                </td>
                <td class="px-4 py-3 text-sm text-gray-900">
                  <div class="font-medium">{producto.nombre}</div>
                  {#if producto.marca || producto.modelo}
                    <div class="text-xs text-gray-500">
                      {producto.marca || ''} {producto.modelo || ''}
                    </div>
                  {/if}
                </td>
                <td class="px-4 py-3 text-sm text-gray-600">
                  <div class="text-xs">
                    <div>{producto.tipo_nombre}</div>
                    <div class="text-gray-400">{producto.clase_nombre}</div>
                  </div>
                </td>
                <td class="px-4 py-3 whitespace-nowrap text-center text-sm font-semibold text-gray-900">
                  {producto.cantidad}
                </td>
                <td class="px-4 py-3 whitespace-nowrap text-center text-xs text-gray-500">
                  {producto.stock_minimo || '-'} / {producto.stock_maximo || '-'}
                </td>
                <td class="px-4 py-3 whitespace-nowrap text-center text-sm">
                  <span class="px-2 py-1 rounded-full text-xs font-medium {getEstadoStockClass(producto.estado_stock)}">
                    {producto.estado_stock}
                  </span>
                </td>
                {#if reporte.filtros_aplicados.incluir_valorizado}
                  <td class="px-4 py-3 whitespace-nowrap text-sm text-right text-gray-700">
                    {formatCurrency(producto.precio_unitario)}
                  </td>
                  <td class="px-4 py-3 whitespace-nowrap text-sm text-right font-semibold text-gray-900">
                    {formatCurrency(producto.valor_total)}
                  </td>
                {/if}
              </tr>
            {/each}
          </tbody>
        </table>
      </div>

      <!-- Total del Grupo (si hay valorización) -->
      {#if grupo.valor_total !== null && reporte.filtros_aplicados.incluir_valorizado}
        <div class="mt-4 flex justify-end">
          <div class="bg-gray-50 rounded-lg px-6 py-3 border border-gray-200">
            <span class="text-sm text-gray-600 mr-4">Total del Grupo:</span>
            <span class="text-lg font-bold text-green-600">{formatCurrency(grupo.valor_total)}</span>
          </div>
        </div>
      {/if}
    </div>
  {/each}

  <!-- Resumen Final -->
  {#if reporte.filtros_aplicados.incluir_valorizado}
    <div class="bg-gradient-to-r from-green-50 to-blue-50 rounded-lg shadow-lg p-6 mt-6">
      <div class="flex justify-between items-center">
        <div>
          <h3 class="text-lg font-semibold text-gray-800 mb-1">Valor Total del Inventario</h3>
          <p class="text-sm text-gray-600">Basado en {reporte.estadisticas.total_productos} productos</p>
        </div>
        <div class="text-right">
          <p class="text-3xl font-bold text-green-700">{formatCurrency(reporte.estadisticas.valor_total_inventario)}</p>
          <p class="text-sm text-gray-500 mt-1">{reporte.estadisticas.total_unidades} unidades en total</p>
        </div>
      </div>
    </div>
  {/if}
{:else}
  <div class="bg-gray-50 rounded-lg p-8 text-center">
    <p class="text-gray-500">No hay datos de reporte para mostrar.</p>
    <p class="text-sm text-gray-400 mt-2">Aplica los filtros y genera el reporte para ver los resultados.</p>
  </div>
{/if}

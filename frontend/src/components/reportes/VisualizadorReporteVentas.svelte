<script lang="ts">
  import type { ReporteVentasResponse } from '../../lib/api/reportes';

  export let reporte: ReporteVentasResponse;

  function formatCurrency(value: number): string {
    return new Intl.NumberFormat('es-GT', {
      style: 'currency',
      currency: 'GTQ'
    }).format(value);
  }

  function formatDate(dateStr: string): string {
    const date = new Date(dateStr);
    return date.toLocaleDateString('es-GT', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit'
    });
  }

  function getEstadoBadgeClass(estado: string): string {
    const classes: Record<string, string> = {
      'CREADO': 'bg-gray-100 text-gray-800',
      'VALIDADO': 'bg-blue-100 text-blue-800',
      'AUTORIZADO': 'bg-yellow-100 text-yellow-800',
      'COMPLETADO': 'bg-green-100 text-green-800',
      'ANULADO': 'bg-red-100 text-red-800'
    };
    return classes[estado] || 'bg-gray-100 text-gray-800';
  }
</script>

{#if reporte}
  <!-- Estadísticas Generales -->
  <div class="bg-white rounded-lg shadow-md p-6 mb-6">
    <h3 class="text-lg font-semibold text-gray-800 mb-4">Estadísticas Generales</h3>

    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
      <div class="bg-blue-50 rounded-lg p-4">
        <p class="text-sm text-blue-600 font-medium mb-1">Total Ventas</p>
        <p class="text-2xl font-bold text-blue-900">{reporte.estadisticas.total_ventas}</p>
      </div>

      <div class="bg-green-50 rounded-lg p-4">
        <p class="text-sm text-green-600 font-medium mb-1">Monto Total</p>
        <p class="text-2xl font-bold text-green-900">{formatCurrency(reporte.estadisticas.monto_total)}</p>
      </div>

      <div class="bg-purple-50 rounded-lg p-4">
        <p class="text-sm text-purple-600 font-medium mb-1">Promedio por Venta</p>
        <p class="text-2xl font-bold text-purple-900">{formatCurrency(reporte.estadisticas.promedio_venta)}</p>
      </div>

      <div class="bg-orange-50 rounded-lg p-4">
        <p class="text-sm text-orange-600 font-medium mb-1">Descuentos</p>
        <p class="text-2xl font-bold text-orange-900">{formatCurrency(reporte.estadisticas.monto_descuentos)}</p>
      </div>
    </div>

    <!-- Ventas por Estado y Tipo -->
    <div class="grid grid-cols-1 md:grid-cols-2 gap-4 mt-6">
      <!-- Por Estado -->
      {#if Object.keys(reporte.estadisticas.ventas_por_estado).length > 0}
        <div class="border border-gray-200 rounded-lg p-4">
          <h4 class="font-semibold text-gray-700 mb-3">Ventas por Estado</h4>
          <div class="space-y-2">
            {#each Object.entries(reporte.estadisticas.ventas_por_estado) as [estado, cantidad]}
              <div class="flex justify-between items-center">
                <span class="text-gray-600">{estado}</span>
                <span class="font-semibold text-gray-900">{cantidad}</span>
              </div>
            {/each}
          </div>
        </div>
      {/if}

      <!-- Por Tipo -->
      {#if Object.keys(reporte.estadisticas.ventas_por_tipo).length > 0}
        <div class="border border-gray-200 rounded-lg p-4">
          <h4 class="font-semibold text-gray-700 mb-3">Ventas por Tipo</h4>
          <div class="space-y-2">
            {#each Object.entries(reporte.estadisticas.ventas_por_tipo) as [tipo, cantidad]}
              <div class="flex justify-between items-center">
                <span class="text-gray-600">{tipo}</span>
                <span class="font-semibold text-gray-900">{cantidad}</span>
              </div>
            {/each}
          </div>
        </div>
      {/if}
    </div>
  </div>

  <!-- Grupos de Ventas -->
  {#each reporte.grupos as grupo}
    <div class="bg-white rounded-lg shadow-md p-6 mb-6">
      <div class="flex justify-between items-center mb-4">
        <h3 class="text-lg font-semibold text-gray-800">{grupo.nombre_grupo}</h3>
        <div class="text-right">
          <p class="text-sm text-gray-600">Ventas: <span class="font-semibold">{grupo.total_ventas}</span></p>
          <p class="text-sm text-gray-600">Total: <span class="font-semibold text-green-600">{formatCurrency(grupo.monto_total)}</span></p>
        </div>
      </div>

      <!-- Tabla de Ventas -->
      <div class="overflow-x-auto">
        <table class="min-w-full divide-y divide-gray-200">
          <thead class="bg-gray-50">
            <tr>
              <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Nº Venta
              </th>
              <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Fecha
              </th>
              <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Cliente
              </th>
              <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Vendedor
              </th>
              <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Tipo
              </th>
              <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Estado
              </th>
              <th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                Total
              </th>
            </tr>
          </thead>
          <tbody class="bg-white divide-y divide-gray-200">
            {#each grupo.ventas as venta}
              <tr class="hover:bg-gray-50">
                <td class="px-4 py-3 whitespace-nowrap text-sm font-medium text-gray-900">
                  {venta.numero_venta}
                </td>
                <td class="px-4 py-3 whitespace-nowrap text-sm text-gray-600">
                  {formatDate(venta.fecha_venta)}
                </td>
                <td class="px-4 py-3 text-sm text-gray-600">
                  {venta.cliente_nombre}
                </td>
                <td class="px-4 py-3 text-sm text-gray-600">
                  {venta.vendedor_nombre}
                </td>
                <td class="px-4 py-3 whitespace-nowrap text-sm text-gray-600">
                  {venta.tipo_venta}
                </td>
                <td class="px-4 py-3 whitespace-nowrap text-sm">
                  <span class="px-2 py-1 rounded-full text-xs font-medium {getEstadoBadgeClass(venta.estado)}">
                    {venta.estado}
                  </span>
                </td>
                <td class="px-4 py-3 whitespace-nowrap text-sm text-right font-semibold text-gray-900">
                  {formatCurrency(venta.total)}
                </td>
              </tr>

              <!-- Detalles de productos (si están incluidos) -->
              {#if venta.detalles && venta.detalles.length > 0}
                <tr class="bg-gray-50">
                  <td colspan="7" class="px-4 py-2">
                    <div class="text-xs">
                      <p class="font-semibold text-gray-700 mb-2">Detalles de Productos:</p>
                      <table class="w-full">
                        <thead>
                          <tr class="border-b border-gray-300">
                            <th class="text-left py-1 text-gray-600">Producto</th>
                            <th class="text-center py-1 text-gray-600">Cantidad</th>
                            <th class="text-right py-1 text-gray-600">P. Unitario</th>
                            <th class="text-right py-1 text-gray-600">Descuento</th>
                            <th class="text-right py-1 text-gray-600">Subtotal</th>
                          </tr>
                        </thead>
                        <tbody>
                          {#each venta.detalles as detalle}
                            <tr class="border-b border-gray-200">
                              <td class="py-1">{detalle.producto_nombre}</td>
                              <td class="text-center py-1">{detalle.cantidad}</td>
                              <td class="text-right py-1">{formatCurrency(detalle.precio_unitario)}</td>
                              <td class="text-right py-1">{formatCurrency(detalle.descuento)}</td>
                              <td class="text-right py-1 font-semibold">{formatCurrency(detalle.subtotal)}</td>
                            </tr>
                          {/each}
                        </tbody>
                      </table>
                    </div>
                  </td>
                </tr>
              {/if}
            {/each}
          </tbody>
        </table>
      </div>
    </div>
  {/each}
{:else}
  <div class="bg-gray-50 rounded-lg p-8 text-center">
    <p class="text-gray-500">No hay datos de reporte para mostrar.</p>
    <p class="text-sm text-gray-400 mt-2">Aplica los filtros y genera el reporte para ver los resultados.</p>
  </div>
{/if}

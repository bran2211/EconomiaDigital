<script lang="ts">
  import type { ReporteCajasResponse } from '../../lib/api/reportes';

  export let reporte: ReporteCajasResponse;

  function formatCurrency(value: number): string {
    return new Intl.NumberFormat('es-GT', {
      style: 'currency',
      currency: 'GTQ'
    }).format(value);
  }

  function formatDateTime(dateStr: string): string {
    const date = new Date(dateStr);
    return date.toLocaleString('es-GT', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit'
    });
  }

  function getTipoBadgeClass(tipo: string): string {
    return tipo === 'INGRESO' ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800';
  }

  function getOrigenLabel(origen: string): string {
    const labels: Record<string, string> = {
      'VENTA': 'Venta',
      'COMPRA': 'Compra',
      'DEVOLUCION': 'Devolución',
      'AJUSTE': 'Ajuste',
      'TRANSFERENCIA': 'Transferencia',
      'OTROS': 'Otros'
    };
    return labels[origen] || origen;
  }
</script>

{#if reporte}
  <!-- Información de Caja (si aplica) -->
  {#if reporte.caja_info}
    <div class="bg-white rounded-lg shadow-md p-6 mb-6">
      <h3 class="text-lg font-semibold text-gray-800 mb-4">Información de Caja</h3>

      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <div>
          <p class="text-sm text-gray-600">Código</p>
          <p class="font-semibold text-gray-900">{reporte.caja_info.codigo}</p>
        </div>
        <div>
          <p class="text-sm text-gray-600">Nombre</p>
          <p class="font-semibold text-gray-900">{reporte.caja_info.nombre}</p>
        </div>
        <div>
          <p class="text-sm text-gray-600">Sucursal</p>
          <p class="font-semibold text-gray-900">{reporte.caja_info.sucursal_nombre}</p>
        </div>
        <div>
          <p class="text-sm text-gray-600">Estado</p>
          <p class="font-semibold text-gray-900">{reporte.caja_info.estado}</p>
        </div>
      </div>
    </div>
  {/if}

  <!-- Estadísticas Generales -->
  <div class="bg-white rounded-lg shadow-md p-6 mb-6">
    <h3 class="text-lg font-semibold text-gray-800 mb-4">Estadísticas del Periodo</h3>

    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
      <div class="bg-green-50 rounded-lg p-4">
        <p class="text-sm text-green-600 font-medium mb-1">Total Ingresos</p>
        <p class="text-2xl font-bold text-green-900">{formatCurrency(reporte.estadisticas.total_ingresos)}</p>
        <p class="text-xs text-green-600 mt-1">{reporte.estadisticas.cantidad_ingresos} movimientos</p>
      </div>

      <div class="bg-red-50 rounded-lg p-4">
        <p class="text-sm text-red-600 font-medium mb-1">Total Egresos</p>
        <p class="text-2xl font-bold text-red-900">{formatCurrency(reporte.estadisticas.total_egresos)}</p>
        <p class="text-xs text-red-600 mt-1">{reporte.estadisticas.cantidad_egresos} movimientos</p>
      </div>

      <div class="bg-blue-50 rounded-lg p-4">
        <p class="text-sm text-blue-600 font-medium mb-1">Saldo Inicial</p>
        <p class="text-2xl font-bold text-blue-900">{formatCurrency(reporte.estadisticas.saldo_inicial_periodo)}</p>
      </div>

      <div class="bg-purple-50 rounded-lg p-4">
        <p class="text-sm text-purple-600 font-medium mb-1">Saldo Final</p>
        <p class="text-2xl font-bold text-purple-900">{formatCurrency(reporte.estadisticas.saldo_final_periodo)}</p>
        <p class="text-xs {reporte.estadisticas.diferencia >= 0 ? 'text-green-600' : 'text-red-600'} mt-1">
          Diferencia: {formatCurrency(reporte.estadisticas.diferencia)}
        </p>
      </div>
    </div>

    <!-- Resumen por Origen -->
    {#if reporte.estadisticas.resumen_por_origen && reporte.estadisticas.resumen_por_origen.length > 0}
      <div class="mt-6">
        <h4 class="font-semibold text-gray-700 mb-3">Resumen por Origen</h4>
        <div class="overflow-x-auto">
          <table class="min-w-full divide-y divide-gray-200">
            <thead class="bg-gray-50">
              <tr>
                <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Origen
                </th>
                <th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Ingresos
                </th>
                <th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Egresos
                </th>
                <th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Cantidad
                </th>
              </tr>
            </thead>
            <tbody class="bg-white divide-y divide-gray-200">
              {#each reporte.estadisticas.resumen_por_origen as resumen}
                <tr class="hover:bg-gray-50">
                  <td class="px-4 py-3 whitespace-nowrap text-sm font-medium text-gray-900">
                    {getOrigenLabel(resumen.origen)}
                  </td>
                  <td class="px-4 py-3 whitespace-nowrap text-sm text-right text-green-600 font-semibold">
                    {formatCurrency(resumen.total_ingresos)}
                  </td>
                  <td class="px-4 py-3 whitespace-nowrap text-sm text-right text-red-600 font-semibold">
                    {formatCurrency(resumen.total_egresos)}
                  </td>
                  <td class="px-4 py-3 whitespace-nowrap text-sm text-right text-gray-600">
                    {resumen.cantidad_movimientos}
                  </td>
                </tr>
              {/each}
            </tbody>
          </table>
        </div>
      </div>
    {/if}
  </div>

  <!-- Movimientos Detallados -->
  {#if reporte.movimientos && reporte.movimientos.length > 0}
    <div class="bg-white rounded-lg shadow-md p-6 mb-6">
      <h3 class="text-lg font-semibold text-gray-800 mb-4">Movimientos Detallados</h3>

      <div class="overflow-x-auto">
        <table class="min-w-full divide-y divide-gray-200">
          <thead class="bg-gray-50">
            <tr>
              <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Fecha/Hora
              </th>
              <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Tipo
              </th>
              <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Origen
              </th>
              <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Concepto
              </th>
              <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Referencia
              </th>
              <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Usuario
              </th>
              <th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                Monto
              </th>
              <th class="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase tracking-wider">
                Recibo
              </th>
            </tr>
          </thead>
          <tbody class="bg-white divide-y divide-gray-200">
            {#each reporte.movimientos as movimiento}
              <tr class="hover:bg-gray-50">
                <td class="px-4 py-3 whitespace-nowrap text-sm text-gray-600">
                  {formatDateTime(movimiento.fecha_hora)}
                </td>
                <td class="px-4 py-3 whitespace-nowrap text-sm">
                  <span class="px-2 py-1 rounded-full text-xs font-medium {getTipoBadgeClass(movimiento.tipo)}">
                    {movimiento.tipo}
                  </span>
                </td>
                <td class="px-4 py-3 whitespace-nowrap text-sm text-gray-600">
                  {getOrigenLabel(movimiento.origen)}
                </td>
                <td class="px-4 py-3 text-sm text-gray-600">
                  {movimiento.concepto}
                </td>
                <td class="px-4 py-3 whitespace-nowrap text-sm text-gray-600">
                  {movimiento.referencia || '-'}
                </td>
                <td class="px-4 py-3 text-sm text-gray-600">
                  {movimiento.usuario_nombre || '-'}
                </td>
                <td class="px-4 py-3 whitespace-nowrap text-sm text-right font-semibold {movimiento.tipo === 'INGRESO' ? 'text-green-600' : 'text-red-600'}">
                  {movimiento.tipo === 'INGRESO' ? '+' : '-'}{formatCurrency(movimiento.monto)}
                </td>
                <td class="px-4 py-3 whitespace-nowrap text-sm text-center text-gray-600">
                  {movimiento.recibo_num || '-'}
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
    </div>
  {/if}

  <!-- Información de Generación -->
  <div class="bg-gray-50 rounded-lg p-4 text-sm text-gray-600">
    <p>
      <strong>Reporte generado:</strong> {formatDateTime(reporte.estadisticas.fecha_generacion)}
    </p>
    <p class="mt-1">
      <strong>Periodo:</strong> {reporte.filtros_aplicados.fecha_desde} al {reporte.filtros_aplicados.fecha_hasta}
    </p>
  </div>
{:else}
  <div class="bg-gray-50 rounded-lg p-8 text-center">
    <p class="text-gray-500">No hay datos de reporte para mostrar.</p>
    <p class="text-sm text-gray-400 mt-2">Aplica los filtros y genera el reporte para ver los resultados.</p>
  </div>
{/if}

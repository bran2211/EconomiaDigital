<script lang="ts">
  import type { ReporteClientesResponse } from '../../lib/api/reportes';

  export let reporte: ReporteClientesResponse | null = null;
</script>

{#if reporte}
  <div class="bg-white rounded-lg shadow-md p-6">
    <!-- Estadísticas -->
    <div class="mb-6">
      <h2 class="text-xl font-semibold mb-4 text-gray-800">Resumen Estadístico</h2>
      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <div class="bg-blue-50 rounded-lg p-4">
          <p class="text-sm text-gray-600 mb-1">Total de Clientes</p>
          <p class="text-2xl font-bold text-blue-600">{reporte.estadisticas.total_clientes}</p>
        </div>

        <div class="bg-green-50 rounded-lg p-4">
          <p class="text-sm text-gray-600 mb-1">Clientes Activos</p>
          <p class="text-2xl font-bold text-green-600">{reporte.estadisticas.clientes_activos}</p>
        </div>

        <div class="bg-red-50 rounded-lg p-4">
          <p class="text-sm text-gray-600 mb-1">Clientes Inactivos</p>
          <p class="text-2xl font-bold text-red-600">{reporte.estadisticas.clientes_inactivos}</p>
        </div>

        <div class="bg-purple-50 rounded-lg p-4">
          <p class="text-sm text-gray-600 mb-1">Con Email</p>
          <p class="text-2xl font-bold text-purple-600">{reporte.estadisticas.clientes_con_email}</p>
        </div>
      </div>
    </div>

    <!-- Grupos de Clientes -->
    <div>
      <h2 class="text-xl font-semibold mb-4 text-gray-800">Clientes por Grupo</h2>

      {#each reporte.grupos as grupo}
        <div class="mb-6">
          <h3 class="text-lg font-semibold mb-2 text-gray-700 bg-gray-100 px-3 py-2 rounded">
            {grupo.nombre_grupo} ({grupo.total_clientes} clientes)
          </h3>

          <div class="overflow-x-auto">
            <table class="min-w-full divide-y divide-gray-200">
              <thead class="bg-gray-50">
                <tr>
                  <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Código
                  </th>
                  <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Nombre
                  </th>
                  <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Email
                  </th>
                  <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Teléfono
                  </th>
                  <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Estado
                  </th>
                  <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Sucursal
                  </th>
                </tr>
              </thead>
              <tbody class="bg-white divide-y divide-gray-200">
                {#each grupo.clientes as cliente}
                  <tr class="hover:bg-gray-50">
                    <td class="px-4 py-3 whitespace-nowrap text-sm text-gray-900">
                      {cliente.codigo}
                    </td>
                    <td class="px-4 py-3 whitespace-nowrap text-sm text-gray-900">
                      {cliente.nombre_completo}
                    </td>
                    <td class="px-4 py-3 whitespace-nowrap text-sm text-gray-600">
                      {cliente.email || 'N/A'}
                    </td>
                    <td class="px-4 py-3 whitespace-nowrap text-sm text-gray-600">
                      {cliente.telefono}
                    </td>
                    <td class="px-4 py-3 whitespace-nowrap">
                      <span class={`px-2 py-1 text-xs font-semibold rounded-full ${
                        cliente.estado === 'Activo'
                          ? 'bg-green-100 text-green-800'
                          : 'bg-red-100 text-red-800'
                      }`}>
                        {cliente.estado}
                      </span>
                    </td>
                    <td class="px-4 py-3 whitespace-nowrap text-sm text-gray-600">
                      {cliente.sucursal || 'N/A'}
                    </td>
                  </tr>
                {/each}
              </tbody>
            </table>
          </div>
        </div>
      {/each}
    </div>
  </div>
{:else}
  <div class="bg-white rounded-lg shadow-md p-12 text-center">
    <svg class="mx-auto h-12 w-12 text-gray-400 mb-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
    </svg>
    <h3 class="text-lg font-medium text-gray-900 mb-2">No hay datos de reporte</h3>
    <p class="text-sm text-gray-500">
      Aplica filtros y genera el reporte para ver los resultados
    </p>
  </div>
{/if}

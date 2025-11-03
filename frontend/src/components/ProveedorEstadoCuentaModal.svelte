<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import { X, AlertCircle, CheckCircle, Clock, DollarSign } from 'lucide-svelte';
  import { proveedoresAPI, type ProveedorEstadoCuenta } from '../lib/api/proveedores';
  import { notifications } from '../lib/stores/notifications';

  export let proveedorId: number;
  export let proveedorNombre: string;

  const dispatch = createEventDispatcher();

  let loading = false;
  let estadoCuenta: ProveedorEstadoCuenta | null = null;

  onMount(() => {
    loadEstadoCuenta();
  });

  async function loadEstadoCuenta() {
    loading = true;
    try {
      estadoCuenta = await proveedoresAPI.getEstadoCuenta(proveedorId);
    } catch (error) {
      console.error('Error loading estado cuenta:', error);
      notifications.add({
        type: 'error',
        message: 'Error al cargar el estado de cuenta'
      });
    } finally {
      loading = false;
    }
  }

  function formatCurrency(amount: number): string {
    return proveedoresAPI.formatCurrency(amount);
  }

  function formatDate(dateString: string): string {
    return new Date(dateString).toLocaleDateString('es-GT');
  }

  function getDaysOverdue(dateString: string): number {
    const today = new Date();
    const dueDate = new Date(dateString);
    const diffTime = today.getTime() - dueDate.getTime();
    return Math.ceil(diffTime / (1000 * 60 * 60 * 24));
  }

  function close() {
    dispatch('close');
  }
</script>

<div class="fixed inset-0 bg-gray-500 bg-opacity-75 flex items-center justify-center p-4 z-50">
  <div class="bg-white rounded-lg shadow-xl max-w-4xl w-full max-h-[90vh] overflow-hidden flex flex-col">
    <!-- Header -->
    <div class="px-6 py-4 border-b border-gray-200 flex items-center justify-between">
      <div>
        <h3 class="text-lg font-medium text-gray-900">Estado de Cuenta</h3>
        <p class="text-sm text-gray-500">{proveedorNombre}</p>
      </div>
      <button
        on:click={close}
        class="text-gray-400 hover:text-gray-600"
      >
        <X class="h-6 w-6" />
      </button>
    </div>

    <!-- Content -->
    <div class="flex-1 overflow-y-auto p-6">
      {#if loading}
        <div class="flex justify-center items-center py-12">
          <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
        </div>
      {:else if estadoCuenta}
        <div class="space-y-6">
          <!-- Summary Cards -->
          <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <!-- Saldo Actual -->
            <div class="bg-blue-50 border border-blue-200 rounded-lg p-4">
              <div class="flex items-center">
                <div class="flex-shrink-0">
                  <DollarSign class="h-6 w-6 text-blue-600" />
                </div>
                <div class="ml-3">
                  <p class="text-sm font-medium text-blue-900">Saldo Actual</p>
                  <p class="text-lg font-semibold text-blue-600">
                    {formatCurrency(estadoCuenta.saldo_actual)}
                  </p>
                </div>
              </div>
            </div>

            <!-- Límite de Crédito -->
            <div class="bg-green-50 border border-green-200 rounded-lg p-4">
              <div class="flex items-center">
                <div class="flex-shrink-0">
                  <CheckCircle class="h-6 w-6 text-green-600" />
                </div>
                <div class="ml-3">
                  <p class="text-sm font-medium text-green-900">Límite de Crédito</p>
                  <p class="text-lg font-semibold text-green-600">
                    {formatCurrency(estadoCuenta.limite_credito)}
                  </p>
                </div>
              </div>
            </div>

            <!-- Crédito Disponible -->
            <div class="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
              <div class="flex items-center">
                <div class="flex-shrink-0">
                  <Clock class="h-6 w-6 text-yellow-600" />
                </div>
                <div class="ml-3">
                  <p class="text-sm font-medium text-yellow-900">Crédito Disponible</p>
                  <p class="text-lg font-semibold text-yellow-600">
                    {formatCurrency(estadoCuenta.credito_disponible)}
                  </p>
                </div>
              </div>
            </div>

            <!-- Facturas Abiertas -->
            <div class="bg-red-50 border border-red-200 rounded-lg p-4">
              <div class="flex items-center">
                <div class="flex-shrink-0">
                  <AlertCircle class="h-6 w-6 text-red-600" />
                </div>
                <div class="ml-3">
                  <p class="text-sm font-medium text-red-900">Facturas Abiertas</p>
                  <p class="text-lg font-semibold text-red-600">
                    {estadoCuenta.facturas_abiertas}
                  </p>
                </div>
              </div>
            </div>
          </div>

          <!-- KPIs Row -->
          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <!-- Días Atraso Promedio -->
            <div class="bg-white border border-gray-200 rounded-lg p-4">
              <h4 class="text-sm font-medium text-gray-900 mb-2">Días Atraso Promedio</h4>
              <p class="text-2xl font-bold text-gray-900">
                {estadoCuenta.dias_atraso_promedio} días
              </p>
              <div class="mt-2">
                {#if estadoCuenta.dias_atraso_promedio <= 7}
                  <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">
                    Excelente
                  </span>
                {:else if estadoCuenta.dias_atraso_promedio <= 15}
                  <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800">
                    Bueno
                  </span>
                {:else}
                  <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-800">
                    Necesita atención
                  </span>
                {/if}
              </div>
            </div>

            <!-- Promedio Días Pago -->
            <div class="bg-white border border-gray-200 rounded-lg p-4">
              <h4 class="text-sm font-medium text-gray-900 mb-2">Promedio Días Pago</h4>
              <p class="text-2xl font-bold text-gray-900">
                {estadoCuenta.promedio_dias_pago} días
              </p>
              <div class="mt-2">
                {#if estadoCuenta.promedio_dias_pago <= 30}
                  <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">
                    Pago rápido
                  </span>
                {:else if estadoCuenta.promedio_dias_pago <= 60}
                  <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800">
                    Pago normal
                  </span>
                {:else}
                  <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-800">
                    Pago lento
                  </span>
                {/if}
              </div>
            </div>
          </div>

          <!-- Facturas Vencidas -->
          {#if estadoCuenta.facturas_vencidas && estadoCuenta.facturas_vencidas.length > 0}
            <div class="bg-white border border-gray-200 rounded-lg">
              <div class="px-4 py-3 border-b border-gray-200">
                <h4 class="text-lg font-medium text-gray-900">Facturas Vencidas</h4>
              </div>
              <div class="overflow-x-auto">
                <table class="min-w-full divide-y divide-gray-200">
                  <thead class="bg-gray-50">
                    <tr>
                      <th scope="col" class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Número
                      </th>
                      <th scope="col" class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Fecha Vencimiento
                      </th>
                      <th scope="col" class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Monto
                      </th>
                      <th scope="col" class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Días Vencida
                      </th>
                      <th scope="col" class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Estado
                      </th>
                    </tr>
                  </thead>
                  <tbody class="bg-white divide-y divide-gray-200">
                    {#each estadoCuenta.facturas_vencidas as factura}
                      <tr>
                        <td class="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                          {factura.numero}
                        </td>
                        <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          {formatDate(factura.fecha_vencimiento)}
                        </td>
                        <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                          {formatCurrency(factura.monto)}
                        </td>
                        <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          {factura.dias_vencida} días
                        </td>
                        <td class="px-6 py-4 whitespace-nowrap">
                          {#if factura.dias_vencida <= 30}
                            <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800">
                              Vencida
                            </span>
                          {:else if factura.dias_vencida <= 60}
                            <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-orange-100 text-orange-800">
                              Muy vencida
                            </span>
                          {:else}
                            <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-800">
                              Crítica
                            </span>
                          {/if}
                        </td>
                      </tr>
                    {/each}
                  </tbody>
                </table>
              </div>
            </div>
          {:else}
            <div class="bg-green-50 border border-green-200 rounded-lg p-4 text-center">
              <CheckCircle class="mx-auto h-8 w-8 text-green-600 mb-2" />
              <h3 class="text-lg font-medium text-green-900">¡Sin facturas vencidas!</h3>
              <p class="text-sm text-green-700">El proveedor está al día con todos sus pagos.</p>
            </div>
          {/if}

          <!-- Credit Utilization -->
          <div class="bg-white border border-gray-200 rounded-lg p-4">
            <h4 class="text-sm font-medium text-gray-900 mb-3">Utilización de Crédito</h4>
            <div class="w-full bg-gray-200 rounded-full h-3">
              <div 
                class="bg-blue-600 h-3 rounded-full transition-all duration-300"
                style="width: {Math.min((estadoCuenta.saldo_actual / estadoCuenta.limite_credito) * 100, 100)}%"
              ></div>
            </div>
            <div class="flex justify-between mt-2 text-sm text-gray-600">
              <span>{formatCurrency(estadoCuenta.saldo_actual)}</span>
              <span>{Math.round((estadoCuenta.saldo_actual / estadoCuenta.limite_credito) * 100)}% utilizado</span>
              <span>{formatCurrency(estadoCuenta.limite_credito)}</span>
            </div>
          </div>
        </div>
      {:else}
        <div class="text-center py-12">
          <AlertCircle class="mx-auto h-12 w-12 text-gray-400" />
          <h3 class="mt-2 text-sm font-medium text-gray-900">No se pudo cargar el estado de cuenta</h3>
          <p class="mt-1 text-sm text-gray-500">Inténtelo de nuevo más tarde.</p>
          <div class="mt-6">
            <button
              on:click={loadEstadoCuenta}
              class="inline-flex items-center px-4 py-2 border border-transparent shadow-sm text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
            >
              Reintentar
            </button>
          </div>
        </div>
      {/if}
    </div>

    <!-- Footer -->
    <div class="px-6 py-4 bg-gray-50 border-t border-gray-200 flex justify-end">
      <button
        type="button"
        on:click={close}
        class="px-4 py-2 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
      >
        Cerrar
      </button>
    </div>
  </div>
</div>
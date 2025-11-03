<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import { X, Square, Wallet, AlertTriangle, Building2, Download, CheckCircle } from 'lucide-svelte';
  import { cajasAPI, type Caja, type CajaCerrarRequest } from '../../lib/api/cajas';
  import { notifications } from '../../lib/stores/notifications';
  import CurrencyInput from '../shared/CurrencyInput.svelte';
  import DenominacionesInput from '../shared/DenominacionesInput.svelte';

  export let caja: Caja;
  export let montoTeorico: string = '0.00'; // Should be calculated by parent or API

  const dispatch = createEventDispatcher();

  let loading = false;
  let loadingCuentas = false;
  let loadingPDF = false;
  let cajaCerrada = false;

  // Lista de cuentas receptoras disponibles
  let cuentasReceptoras: Caja[] = [];

  // Form data
  let formData: CajaCerrarRequest = {
    monto_declarado: '0.00',
    detalle_denom: {},
    caja_destino_id: undefined,
    observaciones: ''
  };

  // Validation errors
  let errors: Record<string, string> = {};

  // Show denominaciones input
  let showDenominaciones = false;

  onMount(async () => {
    await cargarCuentasReceptoras();
  });

  async function cargarCuentasReceptoras() {
    loadingCuentas = true;
    try {
      const response = await cajasAPI.getCajas({
        tipo_caja: 'cuenta_receptora',
        sucursal_id: caja.sucursal_id,
        activa: true,
        limit: 100,
        page: 1
      });
      cuentasReceptoras = response.cajas;
    } catch (error) {
      console.error('Error cargando cuentas receptoras:', error);
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'No se pudieron cargar las cuentas receptoras',
        duration: 3000
      });
    } finally {
      loadingCuentas = false;
    }
  }

  function validateForm() {
    errors = {};

    // Monto declarado validation
    if (!formData.monto_declarado) {
      errors.monto_declarado = 'El monto declarado es obligatorio';
    } else if (parseFloat(formData.monto_declarado) < 0) {
      errors.monto_declarado = 'El monto declarado no puede ser negativo';
    }

    // Cuenta destino validation - solo requerido si hay saldo a transferir
    if (parseFloat(formData.monto_declarado) > 0 && !formData.caja_destino_id) {
      errors.caja_destino_id = 'Debe seleccionar una cuenta destino para transferir el cierre';
    }

    return Object.keys(errors).length === 0;
  }

  async function handleSubmit() {
    if (!validateForm()) {
      return;
    }

    loading = true;
    try {
      // Cerrar la caja
      await cajasAPI.cerrarCaja(caja.id, formData);

      cajaCerrada = true;

      // Notificar al componente padre que la caja fue cerrada (para actualizar la tabla)
      dispatch('closed');

      notifications.add({
        type: 'success',
        title: 'Caja cerrada',
        message: `La caja ${caja.codigo} ha sido cerrada exitosamente. Puede descargar el comprobante si lo desea.`,
        duration: 5000
      });
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al cerrar caja',
        duration: 5000
      });
    } finally {
      loading = false;
    }
  }

  async function descargarComprobante() {
    loadingPDF = true;
    try {
      // Usar la API de cajas para descargar el comprobante
      const blob = await cajasAPI.descargarComprobanteCierre(caja.id, formData);

      // Descargar el PDF
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `cierre_caja_${caja.codigo}_${new Date().getTime()}.pdf`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);

      notifications.add({
        type: 'success',
        title: 'Comprobante descargado',
        message: 'El comprobante se ha descargado exitosamente',
        duration: 3000
      });
    } catch (error) {
      console.error('Error al descargar comprobante:', error);
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al descargar comprobante',
        duration: 5000
      });
    } finally {
      loadingPDF = false;
    }
  }

  function handleClose() {
    dispatch('close');
  }

  function handleBackdropClick(event: MouseEvent) {
    if (event.target === event.currentTarget) {
      handleClose();
    }
  }

  function handleKeydown(event: KeyboardEvent) {
    if (event.key === 'Escape') {
      handleClose();
    }
  }

  function formatCurrency(amount: string): string {
    const num = parseFloat(amount);
    return `Q ${num.toLocaleString('es-GT', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  }

  function handleDenominacionesChange(event: CustomEvent<any>) {
    formData.detalle_denom = event.detail;

    // Calculate total from denominaciones
    const total = Object.entries(event.detail).reduce((sum, [denom, cantidad]) => {
      return sum + (parseFloat(denom) * (cantidad as number));
    }, 0);

    formData.monto_declarado = total.toFixed(2);
  }

  // Calculate difference
  $: diferencia = parseFloat(formData.monto_declarado) - parseFloat(montoTeorico);
  $: diferenciasClass = diferencia === 0 ? 'text-green-600' : diferencia > 0 ? 'text-blue-600' : 'text-red-600';
  $: diferenciaBadgeClass = diferencia === 0 ? 'bg-green-100 text-green-800' : diferencia > 0 ? 'bg-blue-100 text-blue-800' : 'bg-red-100 text-red-800';
</script>

<svelte:window on:keydown={handleKeydown} />

<div
  class="fixed inset-0 z-50 overflow-y-auto"
  on:click={handleBackdropClick}
  role="dialog"
  aria-modal="true"
  aria-labelledby="modal-title"
>
  <div class="flex items-center justify-center min-h-screen pt-4 px-4 pb-20 text-center sm:block sm:p-0">
    <div class="fixed inset-0 bg-gray-500 bg-opacity-75 transition-opacity"></div>

    <!-- This element is to trick the browser into centering the modal contents. -->
    <span class="hidden sm:inline-block sm:align-middle sm:h-screen" aria-hidden="true">&#8203;</span>

    <div class="inline-block align-bottom bg-white rounded-lg text-left shadow-xl transform transition-all sm:my-8 sm:align-middle sm:max-w-4xl sm:w-full max-h-[90vh] overflow-y-auto">
      <!-- Header -->
      <div class="bg-white px-4 pt-5 pb-4 sm:p-6 sm:pb-4 sticky top-0 z-10 bg-white border-b border-gray-200">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-lg leading-6 font-medium text-gray-900" id="modal-title">
            Cerrar Caja - {caja.codigo}
          </h3>
          <button
            type="button"
            on:click={handleClose}
            class="rounded-md text-gray-400 hover:text-gray-500 focus:outline-none focus:ring-2 focus:ring-primary-500"
          >
            <X class="h-6 w-6" />
          </button>
        </div>

        <!-- Caja Info -->
        <div class="bg-red-50 border border-red-200 rounded-lg p-4 mb-6">
          <div class="flex items-center gap-3 mb-3">
            <div class="h-10 w-10 rounded-full bg-red-100 flex items-center justify-center">
              <Wallet class="h-5 w-5 text-red-600" />
            </div>
            <div>
              <h4 class="font-medium text-red-900">{caja.nombre}</h4>
              <p class="text-sm text-red-700">Estado: {caja.estado} • Moneda: {caja.moneda}</p>
            </div>
          </div>
          <div class="grid grid-cols-2 gap-4 text-sm">
            <div>
              <span class="font-medium text-red-800">Saldo Actual:</span>
              <span class="ml-2 text-red-900 font-mono">{formatCurrency(caja.saldo_actual)}</span>
            </div>
            <div>
              <span class="font-medium text-red-800">Correlativo:</span>
              <span class="ml-2 text-red-900">#{caja.correlativo_recibo}</span>
            </div>
          </div>
        </div>

        <!-- Warning -->
        {#if caja.estado !== 'abierta'}
          <div class="bg-yellow-50 border border-yellow-200 rounded-lg p-4 mb-6">
            <div class="flex">
              <div class="flex-shrink-0">
                <AlertTriangle class="h-5 w-5 text-yellow-400" />
              </div>
              <div class="ml-3">
                <p class="text-sm text-yellow-800">
                  <strong>Advertencia:</strong> La caja no está en estado "abierta". Solo se pueden cerrar cajas que estén abiertas.
                </p>
              </div>
            </div>
          </div>
        {/if}

        <!-- Monto Teórico vs Declarado -->
        <div class="bg-gray-50 border border-gray-200 rounded-lg p-4 mb-6">
          <h4 class="font-medium text-gray-900 mb-3">Resumen de Cierre</h4>
          <div class="grid grid-cols-3 gap-4 text-sm">
            <div>
              <span class="font-medium text-gray-500">Monto Teórico:</span>
              <div class="text-lg font-mono text-gray-900">{formatCurrency(montoTeorico)}</div>
            </div>
            <div>
              <span class="font-medium text-gray-500">Monto Declarado:</span>
              <div class="text-lg font-mono text-gray-900">{formatCurrency(formData.monto_declarado)}</div>
            </div>
            <div>
              <span class="font-medium text-gray-500">Diferencia:</span>
              <div class="flex items-center gap-2">
                <div class="text-lg font-mono {diferenciasClass}">
                  {diferencia > 0 ? '+' : ''}{formatCurrency(diferencia.toFixed(2))}
                </div>
                <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium {diferenciaBadgeClass}">
                  {diferencia === 0 ? 'Cuadrada' : diferencia > 0 ? 'Sobrante' : 'Faltante'}
                </span>
              </div>
            </div>
          </div>
        </div>

        <!-- Form -->
        <form on:submit|preventDefault={handleSubmit} class="space-y-4">
          <!-- Monto Declarado -->
          <div>
            <div class="flex items-center justify-between mb-2">
              <label class="block text-sm font-medium text-gray-700">
                Monto Declarado *
              </label>
              <button
                type="button"
                on:click={() => showDenominaciones = !showDenominaciones}
                class="text-sm text-primary-600 hover:text-primary-800 underline"
              >
                {showDenominaciones ? 'Ocultar' : 'Usar'} denominaciones
              </button>
            </div>

            {#if showDenominaciones}
              <DenominacionesInput
                moneda={caja.moneda}
                bind:value={formData.detalle_denom}
                on:change={handleDenominacionesChange}
              />
            {:else}
              <CurrencyInput
                bind:value={formData.monto_declarado}
                error={errors.monto_declarado}
                min="0.00"
                placeholder="Q 0.00"
                id="monto_declarado"
                required
              />
            {/if}

            <p class="mt-1 text-xs text-gray-500">
              Ingrese el monto real contado en la caja al momento del cierre.
            </p>
          </div>

          <!-- Cuenta Destino -->
          <div>
            <label for="caja_destino_id" class="block text-sm font-medium text-gray-700 mb-1">
              Cuenta Destino para Transferencia *
            </label>
            <div class="relative">
              <Building2 class="absolute left-3 top-1/2 transform -translate-y-1/2 h-5 w-5 text-gray-400" />
              <select
                id="caja_destino_id"
                bind:value={formData.caja_destino_id}
                class="block w-full pl-10 pr-3 py-2 border {errors.caja_destino_id ? 'border-red-300' : 'border-gray-300'} rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm"
                required={parseFloat(formData.monto_declarado) > 0}
                disabled={loadingCuentas}
              >
                <option value="">
                  {#if loadingCuentas}
                    Cargando cuentas...
                  {:else if cuentasReceptoras.length === 0}
                    No hay cuentas receptoras disponibles
                  {:else}
                    Seleccione cuenta destino
                  {/if}
                </option>
                {#each cuentasReceptoras as cuenta}
                  <option value={cuenta.id}>
                    {cuenta.codigo} - {cuenta.nombre} ({cuenta.moneda}) - Saldo: Q {parseFloat(cuenta.saldo_actual).toLocaleString('es-GT', { minimumFractionDigits: 2 })}
                  </option>
                {/each}
              </select>
            </div>
            {#if errors.caja_destino_id}
              <p class="mt-1 text-xs text-red-600">{errors.caja_destino_id}</p>
            {/if}
            <p class="mt-1 text-xs text-gray-500">
              El monto del cierre será transferido a esta cuenta receptora.
            </p>
          </div>

          <!-- Observaciones -->
          <div>
            <label for="observaciones" class="block text-sm font-medium text-gray-700 mb-1">
              Observaciones
            </label>
            <textarea
              id="observaciones"
              bind:value={formData.observaciones}
              rows="3"
              class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm"
              placeholder="Notas sobre el cierre de caja..."
            ></textarea>
          </div>

          <!-- Diferencia Warning -->
          {#if diferencia !== 0}
            <div class="bg-yellow-50 border border-yellow-200 rounded-lg p-3">
              <div class="flex">
                <div class="flex-shrink-0">
                  <AlertTriangle class="h-5 w-5 text-yellow-400" />
                </div>
                <div class="ml-3">
                  <p class="text-sm text-yellow-800">
                    <strong>Atención:</strong>
                    {#if diferencia > 0}
                      Hay un sobrante de {formatCurrency(diferencia.toFixed(2))}. Verifique el conteo.
                    {:else}
                      Hay un faltante de {formatCurrency(Math.abs(diferencia).toFixed(2))}. Verifique el conteo.
                    {/if}
                  </p>
                </div>
              </div>
            </div>
          {/if}

          <!-- Information -->
          {#if !cajaCerrada}
            <div class="bg-gray-50 border border-gray-200 rounded-lg p-3">
              <p class="text-sm text-gray-600">
                <strong>Nota:</strong> Al cerrar la caja, el estado cambiará a "cerrada" y se generará un reporte de cierre con las diferencias encontradas.
              </p>
            </div>
          {:else}
            <!-- Success Message with Download Option -->
            <div class="bg-green-50 border border-green-200 rounded-lg p-4">
              <div class="flex items-start">
                <div class="flex-shrink-0">
                  <CheckCircle class="h-6 w-6 text-green-600" />
                </div>
                <div class="ml-3 flex-1">
                  <h4 class="text-sm font-medium text-green-800 mb-2">
                    ¡Caja cerrada exitosamente!
                  </h4>
                  <p class="text-sm text-green-700 mb-3">
                    La caja ha sido cerrada y el monto ha sido transferido a la cuenta destino.
                  </p>
                  <button
                    type="button"
                    on:click={descargarComprobante}
                    disabled={loadingPDF}
                    class="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-green-600 hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500 disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    {#if loadingPDF}
                      <div class="relative mr-2">
                        <div class="h-4 w-4 border-2 border-white/30 rounded-full"></div>
                        <div class="absolute top-0 left-0 h-4 w-4 border-2 border-white rounded-full border-t-transparent animate-spin"></div>
                      </div>
                      Generando...
                    {:else}
                      <Download class="h-4 w-4 mr-2" />
                      Descargar Comprobante PDF
                    {/if}
                  </button>
                </div>
              </div>
            </div>
          {/if}
        </form>
      </div>

      <!-- Footer -->
      <div class="bg-gray-50 px-4 py-3 sm:px-6 sm:flex sm:flex-row-reverse sticky bottom-0 z-10 border-t border-gray-200">
        {#if !cajaCerrada}
          <button
            type="button"
            on:click={handleSubmit}
            disabled={loading || caja.estado !== 'abierta'}
            class="w-full inline-flex justify-center items-center rounded-md border border-transparent shadow-sm px-6 py-2 bg-red-600 text-base font-medium text-white hover:bg-red-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-red-500 sm:ml-3 sm:w-auto sm:text-sm disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 min-w-[120px]"
          >
            {#if loading}
              <div class="relative">
                <div class="h-5 w-5 border-2 border-white/30 rounded-full"></div>
                <div class="absolute top-0 left-0 h-5 w-5 border-2 border-white rounded-full border-t-transparent animate-spin"></div>
              </div>
            {:else}
              <Square class="h-4 w-4 mr-2" />
              Cerrar Caja
            {/if}
          </button>

          <button
            type="button"
            on:click={handleClose}
            disabled={loading}
            class="mt-3 w-full inline-flex justify-center rounded-md border border-gray-300 shadow-sm px-4 py-2 bg-white text-base font-medium text-gray-700 hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 sm:mt-0 sm:ml-3 sm:w-auto sm:text-sm disabled:opacity-50 transition-all duration-200"
          >
            Cancelar
          </button>
        {:else}
          <button
            type="button"
            on:click={handleClose}
            class="w-full inline-flex justify-center rounded-md border border-gray-300 shadow-sm px-4 py-2 bg-white text-base font-medium text-gray-700 hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 sm:w-auto sm:text-sm"
          >
            Cerrar
          </button>
        {/if}
      </div>
    </div>
  </div>
</div>
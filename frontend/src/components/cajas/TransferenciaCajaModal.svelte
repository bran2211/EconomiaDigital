<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import { X, ArrowRightLeft, AlertTriangle, Building2 } from 'lucide-svelte';
  import { cajasAPI, type Caja, type CajaTransferenciaRequest } from '../../lib/api/cajas';
  import { notifications } from '../../lib/stores/notifications';
  import CurrencyInput from '../shared/CurrencyInput.svelte';

  export let caja: Caja; // Caja origen seleccionada

  const dispatch = createEventDispatcher();

  let loading = false;
  let loadingCajas = false;
  let cajasDestino: Caja[] = [];

  // Form data
  let formData: CajaTransferenciaRequest = {
    caja_origen_id: caja.id,
    caja_destino_id: 0,
    monto: '0.00',
    observaciones: ''
  };

  // Validation errors
  let errors: Record<string, string> = {};

  async function loadCajasDestino() {
    loadingCajas = true;
    try {
      // Get all open cajas except the current one
      const response = await cajasAPI.getCajas({
        estado: 'abierta',
        activa: true,
        limit: 100 // Get a large number to show all available cajas
      });

      cajasDestino = response.cajas.filter(c =>
        c.id !== caja.id && // Exclude current caja
        c.moneda === caja.moneda // Same currency only
      );
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'Error al cargar cajas disponibles',
        duration: 5000
      });
    } finally {
      loadingCajas = false;
    }
  }

  function validateForm() {
    errors = {};

    // Caja destino validation
    if (!formData.caja_destino_id || formData.caja_destino_id === 0) {
      errors.caja_destino_id = 'Debe seleccionar una caja de destino';
    } else if (formData.caja_destino_id === formData.caja_origen_id) {
      errors.caja_destino_id = 'La caja de destino debe ser diferente a la de origen';
    }

    // Monto validation
    if (!formData.monto) {
      errors.monto = 'El monto es obligatorio';
    } else if (parseFloat(formData.monto) <= 0) {
      errors.monto = 'El monto debe ser mayor a cero';
    } else if (parseFloat(formData.monto) > parseFloat(caja.saldo_actual)) {
      errors.monto = `El monto supera el saldo disponible (${formatCurrency(caja.saldo_actual)})`;
    }

    return Object.keys(errors).length === 0;
  }

  async function handleSubmit() {
    if (!validateForm()) {
      return;
    }

    loading = true;
    try {
      await cajasAPI.transferir(formData);

      const cajaDestino = cajasDestino.find(c => c.id === formData.caja_destino_id);

      notifications.add({
        type: 'success',
        title: 'Transferencia realizada',
        message: `Transferencia de ${formatCurrency(formData.monto)} de ${caja.codigo} a ${cajaDestino?.codigo} realizada exitosamente`,
        duration: 4000
      });

      dispatch('transfer_completed');
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al realizar transferencia',
        duration: 5000
      });
    } finally {
      loading = false;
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

  function getCajaDestinoInfo(): Caja | null {
    return cajasDestino.find(c => c.id === formData.caja_destino_id) || null;
  }

  function isInterSucursal(): boolean {
    const cajaDestino = getCajaDestinoInfo();
    return cajaDestino ? cajaDestino.sucursal_id !== caja.sucursal_id : false;
  }

  // Calculate new balances
  function calculateNewBalances() {
    const cajaDestino = getCajaDestinoInfo();
    const montoTransferencia = parseFloat(formData.monto) || 0;

    const nuevoSaldoOrigen = parseFloat(caja.saldo_actual) - montoTransferencia;
    const nuevoSaldoDestino = cajaDestino ? parseFloat(cajaDestino.saldo_actual) + montoTransferencia : 0;

    return {
      origen: nuevoSaldoOrigen.toFixed(2),
      destino: nuevoSaldoDestino.toFixed(2)
    };
  }

  onMount(() => {
    loadCajasDestino();
  });

  $: nuevosBalances = calculateNewBalances();
  $: cajaDestinoSeleccionada = getCajaDestinoInfo();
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

    <div class="inline-block align-bottom bg-white rounded-lg text-left overflow-hidden shadow-xl transform transition-all sm:my-8 sm:align-middle sm:max-w-2xl sm:w-full">
      <!-- Header -->
      <div class="bg-white px-4 pt-5 pb-4 sm:p-6 sm:pb-4">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-lg leading-6 font-medium text-gray-900" id="modal-title">
            Transferir entre Cajas
          </h3>
          <button
            type="button"
            on:click={handleClose}
            class="rounded-md text-gray-400 hover:text-gray-500 focus:outline-none focus:ring-2 focus:ring-primary-500"
          >
            <X class="h-6 w-6" />
          </button>
        </div>

        <!-- Transfer Overview -->
        <div class="bg-purple-50 border border-purple-200 rounded-lg p-4 mb-6">
          <div class="flex items-center justify-center gap-4">
            <!-- Caja Origen -->
            <div class="flex-1 text-center">
              <div class="bg-white rounded-lg p-3 shadow-sm">
                <h4 class="font-medium text-gray-900">{caja.codigo}</h4>
                <p class="text-sm text-gray-600">{caja.nombre}</p>
                <p class="text-xs text-gray-500">Sucursal {caja.sucursal_id}</p>
                <div class="mt-2">
                  <p class="text-xs text-gray-500">Saldo Actual</p>
                  <p class="text-lg font-mono text-gray-900">{formatCurrency(caja.saldo_actual)}</p>
                  {#if formData.monto}
                    <p class="text-xs text-gray-500 mt-1">Nuevo Saldo</p>
                    <p class="text-sm font-mono text-red-600">{formatCurrency(nuevosBalances.origen)}</p>
                  {/if}
                </div>
              </div>
            </div>

            <!-- Arrow -->
            <div class="flex-shrink-0">
              <div class="h-12 w-12 rounded-full bg-purple-100 flex items-center justify-center">
                <ArrowRightLeft class="h-6 w-6 text-purple-600" />
              </div>
            </div>

            <!-- Caja Destino -->
            <div class="flex-1 text-center">
              {#if cajaDestinoSeleccionada}
                <div class="bg-white rounded-lg p-3 shadow-sm">
                  <h4 class="font-medium text-gray-900">{cajaDestinoSeleccionada.codigo}</h4>
                  <p class="text-sm text-gray-600">{cajaDestinoSeleccionada.nombre}</p>
                  <p class="text-xs text-gray-500">
                    Sucursal {cajaDestinoSeleccionada.sucursal_id}
                    {#if isInterSucursal()}
                      <span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-yellow-100 text-yellow-800 ml-1">
                        Inter-sucursal
                      </span>
                    {/if}
                  </p>
                  <div class="mt-2">
                    <p class="text-xs text-gray-500">Saldo Actual</p>
                    <p class="text-lg font-mono text-gray-900">{formatCurrency(cajaDestinoSeleccionada.saldo_actual)}</p>
                    {#if formData.monto}
                      <p class="text-xs text-gray-500 mt-1">Nuevo Saldo</p>
                      <p class="text-sm font-mono text-green-600">{formatCurrency(nuevosBalances.destino)}</p>
                    {/if}
                  </div>
                </div>
              {:else}
                <div class="bg-gray-100 rounded-lg p-3 flex items-center justify-center h-full min-h-[120px]">
                  <p class="text-gray-500 text-sm">Seleccione caja de destino</p>
                </div>
              {/if}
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
                  <strong>Advertencia:</strong> La caja origen no está abierta. Solo se pueden realizar transferencias desde cajas abiertas.
                </p>
              </div>
            </div>
          </div>
        {/if}

        <!-- Form -->
        <form on:submit|preventDefault={handleSubmit} class="space-y-4">
          <!-- Caja Destino -->
          <div>
            <label for="caja_destino" class="block text-sm font-medium text-gray-700 mb-1">
              Caja de Destino *
            </label>
            {#if loadingCajas}
              <div class="flex items-center justify-center py-4">
                <div class="animate-spin rounded-full h-6 w-6 border-b-2 border-primary-600"></div>
                <span class="ml-2 text-sm text-gray-500">Cargando cajas...</span>
              </div>
            {:else if cajasDestino.length === 0}
              <div class="bg-yellow-50 border border-yellow-200 rounded-lg p-3">
                <p class="text-sm text-yellow-800">
                  No hay cajas disponibles para transferencia. Las cajas deben estar abiertas y activas, y usar la misma moneda ({caja.moneda}).
                </p>
              </div>
            {:else}
              <select
                id="caja_destino"
                bind:value={formData.caja_destino_id}
                required
                class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm {errors.caja_destino_id ? 'border-red-300' : ''}"
              >
                <option value={0}>Seleccionar caja de destino</option>
                {#each cajasDestino as cajaDestino}
                  <option value={cajaDestino.id}>
                    {cajaDestino.codigo} - {cajaDestino.nombre}
                    (Sucursal {cajaDestino.sucursal_id})
                    - {formatCurrency(cajaDestino.saldo_actual)}
                  </option>
                {/each}
              </select>
            {/if}
            {#if errors.caja_destino_id}
              <p class="mt-1 text-sm text-red-600">{errors.caja_destino_id}</p>
            {/if}
          </div>

          <!-- Monto -->
          <div>
            <CurrencyInput
              label="Monto a Transferir *"
              bind:value={formData.monto}
              error={errors.monto}
              min="0.01"
              max={caja.saldo_actual}
              placeholder="Q 0.00"
              id="monto"
              required
            />
            <p class="mt-1 text-xs text-gray-500">
              Máximo disponible: {formatCurrency(caja.saldo_actual)}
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
              placeholder="Motivo de la transferencia..."
            ></textarea>
          </div>

          <!-- Inter-sucursal warning -->
          {#if isInterSucursal()}
            <div class="bg-blue-50 border border-blue-200 rounded-lg p-3">
              <div class="flex">
                <div class="flex-shrink-0">
                  <Building2 class="h-5 w-5 text-blue-400" />
                </div>
                <div class="ml-3">
                  <p class="text-sm text-blue-800">
                    <strong>Transferencia Inter-sucursal:</strong> Esta transferencia es entre diferentes sucursales y puede requerir aprobación adicional.
                  </p>
                </div>
              </div>
            </div>
          {/if}

          <!-- Information -->
          <div class="bg-gray-50 border border-gray-200 rounded-lg p-3">
            <p class="text-sm text-gray-600">
              <strong>Nota:</strong> La transferencia se registrará inmediatamente en ambas cajas.
              Esta operación no se puede deshacer automáticamente.
            </p>
          </div>
        </form>
      </div>

      <!-- Footer -->
      <div class="bg-gray-50 px-4 py-3 sm:px-6 sm:flex sm:flex-row-reverse">
        <button
          type="button"
          on:click={handleSubmit}
          disabled={loading || caja.estado !== 'abierta' || cajasDestino.length === 0}
          class="w-full inline-flex justify-center items-center rounded-md border border-transparent shadow-sm px-6 py-2 bg-purple-600 text-base font-medium text-white hover:bg-purple-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-purple-500 sm:ml-3 sm:w-auto sm:text-sm disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 min-w-[140px]"
        >
          {#if loading}
            <div class="relative">
              <div class="h-5 w-5 border-2 border-white/30 rounded-full"></div>
              <div class="absolute top-0 left-0 h-5 w-5 border-2 border-white rounded-full border-t-transparent animate-spin"></div>
            </div>
          {:else}
            <ArrowRightLeft class="h-4 w-4 mr-2" />
            Realizar Transferencia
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
      </div>
    </div>
  </div>
</div>
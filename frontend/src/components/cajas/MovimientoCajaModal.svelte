<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { X, ArrowDownCircle, ArrowUpCircle, AlertTriangle } from 'lucide-svelte';
  import { cajasAPI, type Caja, type CajaMovimientoRequest } from '../../lib/api/cajas';
  import { notifications } from '../../lib/stores/notifications';
  import { currentUser } from '../../lib/stores/auth';
  import CurrencyInput from '../shared/CurrencyInput.svelte';

  export let caja: Caja;

  const dispatch = createEventDispatcher();

  let loading = false;

  // Form data
  let formData: CajaMovimientoRequest = {
    tipo: 'ingreso',
    monto: '0.00',
    concepto: '',
    origen: 'otros',
    referencia: ''
  };

  // Validation errors
  let errors: Record<string, string> = {};

  const tipoOptions = [
    { value: 'ingreso', label: 'Ingreso', icon: ArrowDownCircle, color: 'text-green-600' },
    { value: 'egreso', label: 'Egreso', icon: ArrowUpCircle, color: 'text-red-600' }
  ];

  const origenOptions = [
    { value: 'venta', label: 'Venta' },
    { value: 'devolucion', label: 'Devolución' },
    { value: 'ajuste', label: 'Ajuste' },
    { value: 'otros', label: 'Otros' }
  ];

  function validateForm() {
    errors = {};

    // Monto validation
    if (!formData.monto) {
      errors.monto = 'El monto es obligatorio';
    } else if (parseFloat(formData.monto) <= 0) {
      errors.monto = 'El monto debe ser mayor a cero';
    }

    // Concepto validation
    if (!formData.concepto) {
      errors.concepto = 'El concepto es obligatorio';
    } else if (formData.concepto.length < 3) {
      errors.concepto = 'El concepto debe tener al menos 3 caracteres';
    }

    // Egreso validation - check if there's enough balance
    if (formData.tipo === 'egreso') {
      const montoMovimiento = parseFloat(formData.monto);
      const saldoActual = parseFloat(caja.saldo_actual);

      if (montoMovimiento > saldoActual) {
        // Check if user has permission for negative balance (supervisor/admin role)
        const userRole = $currentUser?.role || 'sales';
        const canAllowNegative = ['admin', 'supervisor'].includes(userRole) && formData.origen === 'ajuste';

        if (!canAllowNegative) {
          errors.monto = `El monto supera el saldo disponible (${formatCurrency(caja.saldo_actual)})`;
        }
      }
    }

    return Object.keys(errors).length === 0;
  }

  async function handleSubmit() {
    if (!validateForm()) {
      return;
    }

    loading = true;
    try {
      await cajasAPI.registrarMovimiento(caja.id, formData);

      notifications.add({
        type: 'success',
        title: 'Movimiento registrado',
        message: `${formData.tipo === 'ingreso' ? 'Ingreso' : 'Egreso'} de ${formatCurrency(formData.monto)} registrado exitosamente`,
        duration: 3000
      });

      dispatch('movement_registered');
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al registrar movimiento',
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

  function calculateNewBalance(): string {
    const saldoActual = parseFloat(caja.saldo_actual);
    const montoMovimiento = parseFloat(formData.monto) || 0;

    const nuevoSaldo = formData.tipo === 'ingreso'
      ? saldoActual + montoMovimiento
      : saldoActual - montoMovimiento;

    return nuevoSaldo.toFixed(2);
  }

  // Check if adjustment with negative balance needs higher permissions
  $: needsHigherPermission = formData.tipo === 'egreso' &&
    parseFloat(formData.monto) > parseFloat(caja.saldo_actual) &&
    formData.origen === 'ajuste';

  $: userRole = $currentUser?.role || 'sales';
  $: canAllowNegative = ['admin', 'supervisor'].includes(userRole);

  // Reset concepto when tipo changes to provide better UX
  $: if (formData.tipo) {
    // Don't reset if user has already typed something
    if (!formData.concepto || formData.concepto.length === 0) {
      formData.concepto = '';
    }
  }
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

    <div class="inline-block align-bottom bg-white rounded-lg text-left overflow-hidden shadow-xl transform transition-all sm:my-8 sm:align-middle sm:max-w-lg sm:w-full">
      <!-- Header -->
      <div class="bg-white px-4 pt-5 pb-4 sm:p-6 sm:pb-4">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-lg leading-6 font-medium text-gray-900" id="modal-title">
            Registrar Movimiento - {caja.codigo}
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
        <div class="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-6">
          <div class="flex items-center gap-3 mb-3">
            <div class="h-10 w-10 rounded-full bg-blue-100 flex items-center justify-center">
              {#if formData.tipo === 'ingreso'}
                <ArrowDownCircle class="h-5 w-5 text-green-600" />
              {:else}
                <ArrowUpCircle class="h-5 w-5 text-red-600" />
              {/if}
            </div>
            <div>
              <h4 class="font-medium text-blue-900">{caja.nombre}</h4>
              <p class="text-sm text-blue-700">Estado: {caja.estado} • Moneda: {caja.moneda}</p>
            </div>
          </div>
          <div class="grid grid-cols-2 gap-4 text-sm">
            <div>
              <span class="font-medium text-blue-800">Saldo Actual:</span>
              <span class="ml-2 text-blue-900 font-mono">{formatCurrency(caja.saldo_actual)}</span>
            </div>
            <div>
              <span class="font-medium text-blue-800">Nuevo Saldo:</span>
              <span class="ml-2 font-mono {parseFloat(calculateNewBalance()) >= 0 ? 'text-green-700' : 'text-red-700'}">
                {formatCurrency(calculateNewBalance())}
              </span>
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
                  <strong>Advertencia:</strong> La caja no está abierta. Solo se pueden registrar movimientos en cajas abiertas.
                </p>
              </div>
            </div>
          </div>
        {/if}

        <!-- Form -->
        <form on:submit|preventDefault={handleSubmit} class="space-y-4">
          <!-- Tipo de Movimiento -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-2">
              Tipo de Movimiento *
            </label>
            <div class="grid grid-cols-2 gap-3">
              {#each tipoOptions as option}
                <label class="flex items-center gap-3 p-3 border rounded-lg cursor-pointer hover:bg-gray-50 {formData.tipo === option.value ? 'border-primary-500 bg-primary-50' : 'border-gray-300'}">
                  <input
                    type="radio"
                    bind:group={formData.tipo}
                    value={option.value}
                    class="text-primary-600 focus:ring-primary-500"
                  />
                  <svelte:component this={option.icon} class="h-5 w-5 {option.color}" />
                  <span class="text-sm font-medium text-gray-900">{option.label}</span>
                </label>
              {/each}
            </div>
          </div>

          <!-- Monto -->
          <div>
            <CurrencyInput
              label="Monto *"
              bind:value={formData.monto}
              error={errors.monto}
              min="0.01"
              placeholder="Q 0.00"
              id="monto"
              required
            />
          </div>

          <!-- Concepto -->
          <div>
            <label for="concepto" class="block text-sm font-medium text-gray-700 mb-1">
              Concepto *
            </label>
            <input
              id="concepto"
              bind:value={formData.concepto}
              type="text"
              required
              class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm {errors.concepto ? 'border-red-300' : ''}"
              placeholder={formData.tipo === 'ingreso' ? 'Ej: Venta de productos' : 'Ej: Pago a proveedor'}
            />
            {#if errors.concepto}
              <p class="mt-1 text-sm text-red-600">{errors.concepto}</p>
            {/if}
          </div>

          <!-- Origen -->
          <div>
            <label for="origen" class="block text-sm font-medium text-gray-700 mb-1">
              Origen *
            </label>
            <select
              id="origen"
              bind:value={formData.origen}
              required
              class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm"
            >
              {#each origenOptions as option}
                <option value={option.value}>{option.label}</option>
              {/each}
            </select>
          </div>

          <!-- Referencia -->
          <div>
            <label for="referencia" class="block text-sm font-medium text-gray-700 mb-1">
              Referencia
            </label>
            <input
              id="referencia"
              bind:value={formData.referencia}
              type="text"
              class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm"
              placeholder="Número de factura, recibo, etc."
            />
          </div>

          <!-- Negative balance warning -->
          {#if needsHigherPermission}
            <div class="bg-yellow-50 border border-yellow-200 rounded-lg p-3">
              <div class="flex">
                <div class="flex-shrink-0">
                  <AlertTriangle class="h-5 w-5 text-yellow-400" />
                </div>
                <div class="ml-3">
                  <p class="text-sm text-yellow-800">
                    <strong>Atención:</strong> Este movimiento resultará en saldo negativo.
                    {#if !canAllowNegative}
                      Solo usuarios con rol de Supervisor o Administrador pueden realizar ajustes con saldo negativo.
                    {:else}
                      Como {userRole}, tiene permisos para realizar este ajuste.
                    {/if}
                  </p>
                </div>
              </div>
            </div>
          {/if}

          <!-- Information -->
          <div class="bg-gray-50 border border-gray-200 rounded-lg p-3">
            <p class="text-sm text-gray-600">
              <strong>Nota:</strong> Este movimiento se registrará inmediatamente y afectará el saldo de la caja.
              Asegúrese de que la información sea correcta antes de continuar.
            </p>
          </div>
        </form>
      </div>

      <!-- Footer -->
      <div class="bg-gray-50 px-4 py-3 sm:px-6 sm:flex sm:flex-row-reverse">
        <button
          type="button"
          on:click={handleSubmit}
          disabled={loading || caja.estado !== 'abierta' || (needsHigherPermission && !canAllowNegative)}
          class="w-full inline-flex justify-center items-center rounded-md border border-transparent shadow-sm px-6 py-2 text-base font-medium text-white sm:ml-3 sm:w-auto sm:text-sm disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 min-w-[120px]
                 {formData.tipo === 'ingreso' ? 'bg-green-600 hover:bg-green-700 focus:ring-green-500' : 'bg-red-600 hover:bg-red-700 focus:ring-red-500'}"
        >
          {#if loading}
            <div class="relative">
              <div class="h-5 w-5 border-2 border-white/30 rounded-full"></div>
              <div class="absolute top-0 left-0 h-5 w-5 border-2 border-white rounded-full border-t-transparent animate-spin"></div>
            </div>
          {:else}
            {#if formData.tipo === 'ingreso'}
              <ArrowDownCircle class="h-4 w-4 mr-2" />
              Registrar Ingreso
            {:else}
              <ArrowUpCircle class="h-4 w-4 mr-2" />
              Registrar Egreso
            {/if}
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
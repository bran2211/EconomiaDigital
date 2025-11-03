<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { X, Wallet, Building2, DollarSign, ToggleLeft, ToggleRight, Calendar, User } from 'lucide-svelte';
  import { cajasAPI, type Caja, type CajaUpdate } from '../../lib/api/cajas';
  import { notifications } from '../../lib/stores/notifications';
  import CurrencyInput from '../shared/CurrencyInput.svelte';

  export let caja: Caja;

  const dispatch = createEventDispatcher();

  let loading = false;
  let sucursales: any[] = []; // TODO: Import proper type when sucursales API is ready

  // Form data - initialize with caja data
  let formData: CajaUpdate & { id: number } = {
    id: caja.id,
    codigo: caja.codigo,
    nombre: caja.nombre,
    moneda: caja.moneda,
    tipo_caja: caja.tipo_caja,
    limite_efectivo: caja.limite_efectivo || '',
    observaciones: caja.observaciones || ''
  };

  // Validation errors
  let errors: Record<string, string> = {};

  const monedaOptions = [
    { value: 'GTQ', label: 'Quetzales (GTQ)' },
    { value: 'USD', label: 'Dólares (USD)' }
  ];

  const tipoCajaOptions = [
    { value: 'operativa', label: 'Operativa (Abre/Cierra Diariamente)', description: 'Caja que se abre y cierra al finalizar el día' },
    { value: 'cuenta_receptora', label: 'Cuenta Receptora', description: 'Cuenta que recibe transferencias de cierres de cajas operativas' }
  ];

  // Mock sucursales - replace with real API call
  const mockSucursales = [
    { id: 1, nombre: 'Sucursal Central' },
    { id: 2, nombre: 'Sucursal Norte' },
    { id: 3, nombre: 'Sucursal Sur' }
  ];

  function validateForm() {
    errors = {};

    // Código validation
    if (!formData.codigo) {
      errors.codigo = 'El código es obligatorio';
    } else if (!/^[A-Z0-9_-]+$/.test(formData.codigo)) {
      errors.codigo = 'El código solo puede contener letras mayúsculas, números, guiones y guiones bajos';
    } else if (formData.codigo.length < 2) {
      errors.codigo = 'El código debe tener al menos 2 caracteres';
    }

    // Nombre validation
    if (!formData.nombre) {
      errors.nombre = 'El nombre es obligatorio';
    } else if (formData.nombre.length < 3) {
      errors.nombre = 'El nombre debe tener al menos 3 caracteres';
    }

    // Límite efectivo validation
    if (formData.limite_efectivo && parseFloat(formData.limite_efectivo) < 0) {
      errors.limite_efectivo = 'El límite de efectivo no puede ser negativo';
    }

    return Object.keys(errors).length === 0;
  }

  async function handleSubmit() {
    if (!validateForm()) {
      return;
    }

    loading = true;
    try {
      // Ensure codigo is uppercase
      formData.codigo = formData.codigo.toUpperCase();

      const { id, ...updateData } = formData;

      // Only send fields that have changed
      const changedData: CajaUpdate = {};
      if (updateData.codigo !== caja.codigo) changedData.codigo = updateData.codigo;
      if (updateData.nombre !== caja.nombre) changedData.nombre = updateData.nombre;
      if (updateData.moneda !== caja.moneda) changedData.moneda = updateData.moneda;
      if (updateData.limite_efectivo !== (caja.limite_efectivo || '')) changedData.limite_efectivo = updateData.limite_efectivo;
      if (updateData.observaciones !== (caja.observaciones || '')) changedData.observaciones = updateData.observaciones;

      // Only make API call if something changed
      if (Object.keys(changedData).length === 0) {
        notifications.add({
          type: 'info',
          title: 'Sin cambios',
          message: 'No se detectaron cambios para actualizar',
          duration: 3000
        });
        dispatch('updated');
        return;
      }

      await cajasAPI.updateCaja(caja.id, changedData);

      notifications.add({
        type: 'success',
        title: 'Caja actualizada',
        message: `La caja ${formData.codigo} ha sido actualizada exitosamente`,
        duration: 3000
      });

      dispatch('updated');
    } catch (error) {
      // Handle 422 validation errors from backend
      if (error instanceof Error && error.message.includes('código ya existe')) {
        errors.codigo = 'El código ya existe en esta sucursal';
      } else {
        notifications.add({
          type: 'error',
          title: 'Error',
          message: error instanceof Error ? error.message : 'Error al actualizar caja',
          duration: 5000
        });
      }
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

  function handleCodigoBlur() {
    if (formData.codigo) {
      formData.codigo = formData.codigo.toUpperCase();
    }
  }

  function formatDate(dateString: string): string {
    return new Date(dateString).toLocaleDateString('es-GT', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit'
    });
  }

  function formatCurrency(amount: string): string {
    const num = parseFloat(amount);
    return `Q ${num.toLocaleString('es-GT', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  }

  function getEstadoBadgeClass(estado: string): string {
    switch (estado) {
      case 'abierta':
        return 'bg-green-100 text-green-800';
      case 'cerrada':
        return 'bg-gray-100 text-gray-800';
      case 'bloqueada':
        return 'bg-red-100 text-red-800';
      case 'arqueo_pendiente':
        return 'bg-yellow-100 text-yellow-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  }

  // Initialize mock sucursales
  sucursales = mockSucursales;

  // Find sucursal name
  const sucursalNombre = sucursales.find(s => s.id === caja.sucursal_id)?.nombre || 'Desconocida';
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
            Editar Caja - {caja.codigo}
          </h3>
          <button
            type="button"
            on:click={handleClose}
            class="rounded-md text-gray-400 hover:text-gray-500 focus:outline-none focus:ring-2 focus:ring-primary-500"
          >
            <X class="h-6 w-6" />
          </button>
        </div>

        <!-- Caja Info Summary -->
        <div class="bg-gray-50 rounded-lg p-4 mb-6">
          <div class="grid grid-cols-2 gap-4 text-sm">
            <div>
              <span class="font-medium text-gray-500">ID:</span>
              <span class="ml-2 text-gray-900">#{caja.id}</span>
            </div>
            <div>
              <span class="font-medium text-gray-500">Sucursal:</span>
              <span class="ml-2 text-gray-900">{sucursalNombre}</span>
            </div>
            <div>
              <span class="font-medium text-gray-500">Estado:</span>
              <span class="ml-2 inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium {getEstadoBadgeClass(caja.estado)}">
                {caja.estado.replace('_', ' ')}
              </span>
            </div>
            <div>
              <span class="font-medium text-gray-500">Saldo Actual:</span>
              <span class="ml-2 text-gray-900 font-mono">{formatCurrency(caja.saldo_actual)}</span>
            </div>
            <div>
              <span class="font-medium text-gray-500">Activa:</span>
              <span class="ml-2 text-gray-900">{caja.activa ? 'Sí' : 'No'}</span>
            </div>
            <div>
              <span class="font-medium text-gray-500">Correlativo:</span>
              <span class="ml-2 text-gray-900">#{caja.correlativo_recibo}</span>
            </div>
            <div class="col-span-2">
              <span class="font-medium text-gray-500">Creado:</span>
              <span class="ml-2 text-gray-900">{formatDate(caja.created_at)}</span>
            </div>
            {#if caja.updated_at}
              <div class="col-span-2">
                <span class="font-medium text-gray-500">Actualizado:</span>
                <span class="ml-2 text-gray-900">{formatDate(caja.updated_at)}</span>
              </div>
            {/if}
          </div>
        </div>

        <!-- Form -->
        <form on:submit|preventDefault={handleSubmit} class="space-y-4">
          <!-- Código y Nombre -->
          <div class="grid grid-cols-2 gap-4">
            <div>
              <label for="codigo" class="block text-sm font-medium text-gray-700 mb-1">
                Código *
              </label>
              <div class="relative">
                <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                  <Wallet class="h-4 w-4 text-gray-400" />
                </div>
                <input
                  id="codigo"
                  bind:value={formData.codigo}
                  on:blur={handleCodigoBlur}
                  type="text"
                  required
                  class="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm uppercase {errors.codigo ? 'border-red-300' : ''}"
                  placeholder="CAJA01"
                  style="text-transform: uppercase;"
                />
              </div>
              {#if errors.codigo}
                <p class="mt-1 text-sm text-red-600">{errors.codigo}</p>
              {/if}
            </div>

            <div>
              <label for="nombre" class="block text-sm font-medium text-gray-700 mb-1">
                Nombre *
              </label>
              <input
                id="nombre"
                bind:value={formData.nombre}
                type="text"
                required
                class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm {errors.nombre ? 'border-red-300' : ''}"
                placeholder="Caja Principal"
              />
              {#if errors.nombre}
                <p class="mt-1 text-sm text-red-600">{errors.nombre}</p>
              {/if}
            </div>
          </div>

          <!-- Tipo de Caja -->
          <div>
            <label for="tipo_caja" class="block text-sm font-medium text-gray-700 mb-1">
              Tipo de Caja *
            </label>
            <select
              id="tipo_caja"
              bind:value={formData.tipo_caja}
              required
              class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm"
            >
              {#each tipoCajaOptions as option}
                <option value={option.value}>{option.label}</option>
              {/each}
            </select>
            <p class="mt-1 text-xs text-gray-500">
              {tipoCajaOptions.find(o => o.value === formData.tipo_caja)?.description}
            </p>
          </div>

          <!-- Moneda -->
          <div>
            <label for="moneda" class="block text-sm font-medium text-gray-700 mb-1">
              Moneda *
            </label>
            <div class="relative">
              <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                <DollarSign class="h-4 w-4 text-gray-400" />
              </div>
              <select
                id="moneda"
                bind:value={formData.moneda}
                required
                class="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm"
              >
                {#each monedaOptions as option}
                  <option value={option.value}>{option.label}</option>
                {/each}
              </select>
            </div>
          </div>

          <!-- Límite Efectivo -->
          <div>
            <CurrencyInput
              label="Límite de Efectivo"
              bind:value={formData.limite_efectivo}
              error={errors.limite_efectivo}
              min="0.00"
              placeholder="Q 0.00 (opcional)"
              id="limite_efectivo"
            />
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
              placeholder="Notas adicionales sobre la caja..."
            ></textarea>
          </div>

          <!-- Read-only fields info -->
          <div class="bg-blue-50 border border-blue-200 rounded-lg p-3">
            <p class="text-sm text-blue-800">
              <strong>Nota:</strong> Los campos como sucursal, saldo actual, estado y configuración de activa no se pueden modificar desde aquí.
              Use las acciones específicas en la lista de cajas para esas operaciones.
            </p>
          </div>
        </form>
      </div>

      <!-- Footer -->
      <div class="bg-gray-50 px-4 py-3 sm:px-6 sm:flex sm:flex-row-reverse">
        <button
          type="button"
          on:click={handleSubmit}
          disabled={loading}
          class="w-full inline-flex justify-center items-center rounded-md border border-transparent shadow-sm px-6 py-2 bg-primary-600 text-base font-medium text-white hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 sm:ml-3 sm:w-auto sm:text-sm disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 min-w-[120px]"
        >
          {#if loading}
            <div class="relative">
              <div class="h-5 w-5 border-2 border-white/30 rounded-full"></div>
              <div class="absolute top-0 left-0 h-5 w-5 border-2 border-white rounded-full border-t-transparent animate-spin"></div>
            </div>
          {:else}
            Actualizar Caja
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
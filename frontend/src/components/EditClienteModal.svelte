<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import { 
    X, 
    User, 
    Mail, 
    Phone, 
    CreditCard, 
    Calendar,
    MapPin,
    AlertTriangle,
    Building2,
    Clock,
    UserCheck,
    Shield
  } from 'lucide-svelte';
  import { clientesAPI, type Cliente, type ClienteUpdate, type Sucursal } from '../lib/api/clientes';
  import { notifications } from '../lib/stores/notifications';
  import { validateClienteFields } from '../lib/utils/validators';
  import { formatPhoneGT, normalizePhoneGT, normalizeNIT, formatDateTime, formatDateForInput } from '../lib/utils/formatters';
  import LoadingSpinner from './LoadingSpinner.svelte';

  export let cliente: Cliente;

  const dispatch = createEventDispatcher();

  let loading = false;
  let loadingSucursales = false;
  let sucursales: Sucursal[] = [];

  // Form data with change tracking
  let formData: Cliente = { ...cliente };
  let originalData: Cliente = { ...cliente };

  // Validation errors
  let errors: Record<string, string> = {};
  let showPhonePreview = false;

  // Track changes (avoid comparing full objects to prevent circular deps)
  $: hasChanges = (
    formData.nombres !== originalData.nombres ||
    formData.apellidos !== originalData.apellidos ||
    formData.email !== originalData.email ||
    formData.telefono !== originalData.telefono ||
    formData.nit !== originalData.nit ||
    formData.dpi !== originalData.dpi ||
    formData.fecha_nacimiento !== originalData.fecha_nacimiento ||
    formData.genero !== originalData.genero ||
    formData.sucursal_id !== originalData.sucursal_id ||
    formData.tiene_credito !== originalData.tiene_credito ||
    formData.lista_negra !== originalData.lista_negra ||
    formData.is_status !== originalData.is_status ||
    formData.limite_credito !== originalData.limite_credito ||
    formData.plazo_max_meses !== originalData.plazo_max_meses ||
    formData.score_riesgo !== originalData.score_riesgo
  );

  // Reactive nombre completo
  $: nombreCompleto = `${formData.nombres.trim()} ${formData.apellidos.trim()}`.trim();

  // Reactive phone preview
  $: phonePreview = formData.telefono ? formatPhoneGT(formData.telefono) : '';

  // Reactive credit fields state
  $: creditFieldsDisabled = !formData.tiene_credito || formData.lista_negra || !formData.is_status;

  const generoOptions = [
    { value: 'masculino', label: 'Masculino' },
    { value: 'femenino', label: 'Femenino' },
    { value: 'otro', label: 'Otro' },
    { value: 'no_especifica', label: 'No especifica' }
  ];

  onMount(async () => {
    await loadSucursales();
    // Format date for input
    if (formData.fecha_nacimiento) {
      formData.fecha_nacimiento = formatDateForInput(formData.fecha_nacimiento);
    }
  });

  async function loadSucursales() {
    try {
      loadingSucursales = true;
      sucursales = await clientesAPI.getSucursales();
    } catch (error) {
      console.error('Error loading sucursales:', error);
      notifications.add({
        type: 'error',
        message: 'Error al cargar las sucursales'
      });
    } finally {
      loadingSucursales = false;
    }
  }

  function validateForm() {
    errors = validateClienteFields(formData);
    return Object.keys(errors).length === 0;
  }

  function handlePhoneInput(event: Event) {
    const target = event.target as HTMLInputElement;
    formData.telefono = target.value;
    showPhonePreview = formData.telefono.length > 0;
    
    // Clear phone error on input
    if (errors.telefono) {
      errors.telefono = '';
    }
  }

  function handleNitInput(event: Event) {
    const target = event.target as HTMLInputElement;
    formData.nit = target.value;
    
    // Show normalized preview for CF variations
    if (['cf', 'c/f', 'c.f'].includes(formData.nit?.toLowerCase() || '')) {
      target.value = 'CF';
      formData.nit = 'CF';
    }
  }

  function handleTieneCreditoChange() {
    if (!formData.tiene_credito) {
      formData.limite_credito = 0;
      formData.plazo_max_meses = 0;
    } else if (formData.lista_negra) {
      formData.tiene_credito = false;
      notifications.add({
        type: 'warning',
        message: 'No se puede habilitar crédito para clientes en lista negra'
      });
    } else if (!formData.is_status) {
      formData.tiene_credito = false;
      notifications.add({
        type: 'warning',
        message: 'No se puede habilitar crédito para clientes inactivos'
      });
    }
  }

  function handleListaNegraChange() {
    if (formData.lista_negra && formData.tiene_credito) {
      formData.tiene_credito = false;
      formData.limite_credito = 0;
      formData.plazo_max_meses = 0;
      notifications.add({
        type: 'info',
        message: 'El crédito ha sido deshabilitado automáticamente'
      });
    }
  }

  function handleStatusChange() {
    if (!formData.is_status && formData.tiene_credito) {
      formData.tiene_credito = false;
      formData.limite_credito = 0;
      formData.plazo_max_meses = 0;
      notifications.add({
        type: 'info',
        message: 'El crédito ha sido deshabilitado automáticamente'
      });
    }
  }

  async function handleSubmit() {
    if (!validateForm()) {
      notifications.add({
        type: 'error',
        message: 'Por favor corrige los errores en el formulario'
      });
      return;
    }

    if (!hasChanges) {
      notifications.add({
        type: 'info',
        message: 'No hay cambios para guardar'
      });
      return;
    }

    try {
      loading = true;

      // Prepare only changed fields for API
      const updateData: ClienteUpdate = {};
      
      if (formData.nombres !== originalData.nombres) {
        updateData.nombres = formData.nombres.trim();
      }
      if (formData.apellidos !== originalData.apellidos) {
        updateData.apellidos = formData.apellidos.trim();
      }
      if (formData.email !== originalData.email) {
        updateData.email = formData.email?.trim()?.toLowerCase() || undefined;
      }
      if (formData.telefono !== originalData.telefono) {
        updateData.telefono = normalizePhoneGT(formData.telefono);
      }
      if (formData.nit !== originalData.nit) {
        updateData.nit = formData.nit ? normalizeNIT(formData.nit) : undefined;
      }
      if (formData.dpi !== originalData.dpi) {
        updateData.dpi = formData.dpi || undefined;
      }
      if (formData.fecha_nacimiento !== originalData.fecha_nacimiento) {
        updateData.fecha_nacimiento = formData.fecha_nacimiento || undefined;
      }
      if (formData.genero !== originalData.genero) {
        updateData.genero = formData.genero || undefined;
      }
      if (formData.sucursal_id !== originalData.sucursal_id) {
        updateData.sucursal_id = formData.sucursal_id || undefined;
      }
      if (formData.is_status !== originalData.is_status) {
        updateData.is_status = formData.is_status;
      }

      const response = await clientesAPI.update(cliente.id, updateData);

      notifications.add({
        type: 'success',
        message: `Cliente ${response.nombre_completo} actualizado exitosamente`
      });

      dispatch('updated', response);
      close();

    } catch (error: any) {
      console.error('Error updating cliente:', error);
      
      // Handle validation errors (422)
      if (error.status === 422 && error.errors) {
        error.errors.forEach((err: any) => {
          errors[err.field] = err.message;
        });
        notifications.add({
          type: 'error',
          message: error.message || 'Errores de validación'
        });
      }
      // Handle duplicate errors (409)
      else if (error.status === 409) {
        if (error.field) {
          errors[error.field] = 'Ya existe un cliente con este valor';
        }
        notifications.add({
          type: 'error',
          message: error.message || 'Ya existe un cliente con estos datos'
        });
      }
      else {
        notifications.add({
          type: 'error',
          message: error.message || 'Error al actualizar el cliente'
        });
      }
    } finally {
      loading = false;
    }
  }

  function close() {
    dispatch('close');
  }

  function handleKeydown(event: KeyboardEvent) {
    if (event.key === 'Escape') {
      close();
    }
  }

  function handleBackdropClick(event: MouseEvent) {
    if (event.target === event.currentTarget) {
      close();
    }
  }
</script>

<svelte:window on:keydown={handleKeydown} />

<!-- Modal backdrop -->
<!-- svelte-ignore a11y-click-events-have-key-events -->
<!-- svelte-ignore a11y-no-static-element-interactions -->
<div 
  class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50"
  on:click={handleBackdropClick}
>
  <!-- Modal content -->
  <div class="bg-white rounded-lg shadow-xl w-full max-w-5xl max-h-[90vh] overflow-hidden">
    <!-- Header -->
    <div class="flex items-center justify-between p-6 border-b border-gray-200">
      <div class="flex items-center gap-3">
        <div class="p-2 bg-blue-100 rounded-lg">
          <User class="w-5 h-5 text-blue-600" />
        </div>
        <div>
          <h2 class="text-xl font-semibold text-gray-900">Editar Cliente</h2>
          <p class="text-sm text-gray-500">{cliente.codigo} - {cliente.nombre_completo}</p>
        </div>
      </div>
      <button
        type="button"
        on:click={close}
        class="p-2 hover:bg-gray-100 rounded-lg transition-colors"
        aria-label="Cerrar modal"
      >
        <X class="w-5 h-5" />
      </button>
    </div>

    <!-- Form -->
    <form on:submit|preventDefault={handleSubmit} class="p-6 overflow-y-auto max-h-[calc(90vh-140px)]">
      <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        <!-- Información Personal -->
        <div class="lg:col-span-2 space-y-4">
          <h3 class="text-lg font-medium text-gray-900 border-b pb-2">Información Personal</h3>
          
          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <!-- Nombres -->
            <div>
              <label for="nombres" class="block text-sm font-medium text-gray-700 mb-1">
                Nombres <span class="text-red-500">*</span>
              </label>
              <input
                id="nombres"
                type="text"
                bind:value={formData.nombres}
                placeholder="Juan Carlos"
                class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                class:border-red-300={errors.nombres}
                required
              />
              {#if errors.nombres}
                <p class="text-red-500 text-sm mt-1">{errors.nombres}</p>
              {/if}
            </div>

            <!-- Apellidos -->
            <div>
              <label for="apellidos" class="block text-sm font-medium text-gray-700 mb-1">
                Apellidos <span class="text-red-500">*</span>
              </label>
              <input
                id="apellidos"
                type="text"
                bind:value={formData.apellidos}
                placeholder="López González"
                class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                class:border-red-300={errors.apellidos}
                required
              />
              {#if errors.apellidos}
                <p class="text-red-500 text-sm mt-1">{errors.apellidos}</p>
              {/if}
            </div>
          </div>

          <!-- Nombre Completo (readonly) -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">
              Nombre Completo
            </label>
            <input
              type="text"
              value={nombreCompleto}
              readonly
              class="w-full px-3 py-2 border border-gray-200 rounded-md bg-gray-50 text-gray-600"
            />
          </div>

          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <!-- Email -->
            <div>
              <label for="email" class="block text-sm font-medium text-gray-700 mb-1">
                <Mail class="w-4 h-4 inline mr-1" />
                Email
              </label>
              <input
                id="email"
                type="email"
                bind:value={formData.email}
                placeholder="cliente@email.com"
                class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                class:border-red-300={errors.email}
              />
              {#if errors.email}
                <p class="text-red-500 text-sm mt-1">{errors.email}</p>
              {/if}
            </div>

            <!-- Teléfono -->
            <div>
              <label for="telefono" class="block text-sm font-medium text-gray-700 mb-1">
                <Phone class="w-4 h-4 inline mr-1" />
                Teléfono <span class="text-red-500">*</span>
              </label>
              <input
                id="telefono"
                type="tel"
                value={formData.telefono}
                on:input={handlePhoneInput}
                placeholder="12345678 o +502 1234-5678"
                class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                class:border-red-300={errors.telefono}
                required
              />
              {#if showPhonePreview && phonePreview}
                <p class="text-blue-600 text-sm mt-1">Vista previa: {phonePreview}</p>
              {/if}
              {#if errors.telefono}
                <p class="text-red-500 text-sm mt-1">{errors.telefono}</p>
              {/if}
            </div>
          </div>

          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <!-- NIT -->
            <div>
              <label for="nit" class="block text-sm font-medium text-gray-700 mb-1">
                NIT
              </label>
              <input
                id="nit"
                type="text"
                value={formData.nit}
                on:input={handleNitInput}
                placeholder="1234567-8 o CF"
                class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                class:border-red-300={errors.nit}
              />
              {#if errors.nit}
                <p class="text-red-500 text-sm mt-1">{errors.nit}</p>
              {/if}
            </div>

            <!-- DPI -->
            <div>
              <label for="dpi" class="block text-sm font-medium text-gray-700 mb-1">
                DPI
              </label>
              <input
                id="dpi"
                type="text"
                bind:value={formData.dpi}
                placeholder="1234567890123 (13 dígitos)"
                maxlength="13"
                class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                class:border-red-300={errors.dpi}
              />
              {#if errors.dpi}
                <p class="text-red-500 text-sm mt-1">{errors.dpi}</p>
              {/if}
            </div>
          </div>

          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <!-- Fecha de Nacimiento -->
            <div>
              <label for="fecha_nacimiento" class="block text-sm font-medium text-gray-700 mb-1">
                <Calendar class="w-4 h-4 inline mr-1" />
                Fecha de Nacimiento
              </label>
              <input
                id="fecha_nacimiento"
                type="date"
                bind:value={formData.fecha_nacimiento}
                class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                class:border-red-300={errors.fecha_nacimiento}
              />
              {#if errors.fecha_nacimiento}
                <p class="text-red-500 text-sm mt-1">{errors.fecha_nacimiento}</p>
              {/if}
            </div>

            <!-- Género -->
            <div>
              <label for="genero" class="block text-sm font-medium text-gray-700 mb-1">
                Género
              </label>
              <select
                id="genero"
                bind:value={formData.genero}
                class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              >
                <option value="">Seleccionar género</option>
                {#each generoOptions as option}
                  <option value={option.value}>{option.label}</option>
                {/each}
              </select>
            </div>
          </div>

          <!-- Sucursal -->
          <div>
            <label for="sucursal_id" class="block text-sm font-medium text-gray-700 mb-1">
              <Building2 class="w-4 h-4 inline mr-1" />
              Sucursal
            </label>
            <select
              id="sucursal_id"
              bind:value={formData.sucursal_id}
              disabled={loadingSucursales}
              class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:bg-gray-100"
            >
              <option value="">Seleccionar sucursal</option>
              {#each sucursales as sucursal}
                <option value={sucursal.id}>{sucursal.name}</option>
              {/each}
            </select>
            {#if loadingSucursales}
              <p class="text-gray-500 text-sm mt-1">Cargando sucursales...</p>
            {/if}
          </div>

          <!-- Configuración de Crédito -->
          <div class="space-y-4">
            <h3 class="text-lg font-medium text-gray-900 border-b pb-2 mt-6">Configuración de Crédito</h3>

            <div class="flex items-center justify-between p-4 bg-green-50 rounded-lg">
              <div>
                <label class="text-sm font-medium text-gray-700">
                  <CreditCard class="w-4 h-4 inline mr-1" />
                  Tiene Crédito
                </label>
                <p class="text-xs text-gray-500">Habilitar línea de crédito</p>
              </div>
              <label class="relative inline-flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  bind:checked={formData.tiene_credito}
                  on:change={handleTieneCreditoChange}
                  disabled={formData.lista_negra || !formData.is_status}
                  class="sr-only peer disabled:cursor-not-allowed"
                />
                <div class="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-green-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-green-600 peer-disabled:bg-gray-100"></div>
              </label>
            </div>

            {#if formData.lista_negra || !formData.is_status}
              <div class="flex items-center gap-2 p-3 bg-yellow-50 border border-yellow-200 rounded-lg">
                <AlertTriangle class="w-4 h-4 text-yellow-600 flex-shrink-0" />
                <p class="text-sm text-yellow-700">
                  {#if formData.lista_negra}
                    Los clientes en lista negra no pueden tener crédito
                  {:else}
                    Los clientes inactivos no pueden tener crédito
                  {/if}
                </p>
              </div>
            {/if}

            <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
              <!-- Límite de Crédito -->
              <div>
                <label for="limite_credito" class="block text-sm font-medium text-gray-700 mb-1">
                  Límite de Crédito (GTQ)
                  {#if formData.tiene_credito}<span class="text-red-500">*</span>{/if}
                </label>
                <input
                  id="limite_credito"
                  type="number"
                  bind:value={formData.limite_credito}
                  min="0"
                  step="0.01"
                  disabled={creditFieldsDisabled}
                  placeholder="0.00"
                  class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:bg-gray-100 disabled:text-gray-500"
                  class:border-red-300={errors.limite_credito}
                />
                {#if errors.limite_credito}
                  <p class="text-red-500 text-sm mt-1">{errors.limite_credito}</p>
                {/if}
              </div>

              <!-- Plazo Máximo -->
              <div>
                <label for="plazo_max_meses" class="block text-sm font-medium text-gray-700 mb-1">
                  Plazo Máximo (meses)
                  {#if formData.tiene_credito}<span class="text-red-500">*</span>{/if}
                </label>
                <input
                  id="plazo_max_meses"
                  type="number"
                  bind:value={formData.plazo_max_meses}
                  min="0"
                  max="18"
                  disabled={creditFieldsDisabled}
                  placeholder="0"
                  class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:bg-gray-100 disabled:text-gray-500"
                  class:border-red-300={errors.plazo_max_meses}
                />
                {#if errors.plazo_max_meses}
                  <p class="text-red-500 text-sm mt-1">{errors.plazo_max_meses}</p>
                {:else if formData.tiene_credito}
                  <p class="text-gray-500 text-sm mt-1">Entre 3 y 18 meses</p>
                {/if}
              </div>
            </div>

            <!-- Score de Riesgo -->
            <div>
              <label for="score_riesgo" class="block text-sm font-medium text-gray-700 mb-1">
                Score de Riesgo (0-100)
              </label>
              <input
                id="score_riesgo"
                type="number"
                bind:value={formData.score_riesgo}
                min="0"
                max="100"
                class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              />
            </div>
          </div>
        </div>

        <!-- Información Adicional y Estado -->
        <div class="space-y-4">
          <h3 class="text-lg font-medium text-gray-900 border-b pb-2">Estado y Configuración</h3>

          <!-- Estado -->
          <div class="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
            <div>
              <label class="text-sm font-medium text-gray-700">Estado del Cliente</label>
              <p class="text-xs text-gray-500">Cliente activo en el sistema</p>
            </div>
            <label class="relative inline-flex items-center cursor-pointer">
              <input
                type="checkbox"
                bind:checked={formData.is_status}
                on:change={handleStatusChange}
                class="sr-only peer"
              />
              <div class="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-blue-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"></div>
            </label>
          </div>

          <!-- Lista Negra -->
          <div class="flex items-center justify-between p-4 bg-red-50 rounded-lg">
            <div>
              <label class="text-sm font-medium text-gray-700">Lista Negra</label>
              <p class="text-xs text-gray-500">Bloquea operaciones de crédito</p>
            </div>
            <label class="relative inline-flex items-center cursor-pointer">
              <input
                type="checkbox"
                bind:checked={formData.lista_negra}
                on:change={handleListaNegraChange}
                class="sr-only peer"
              />
              <div class="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-red-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-red-600"></div>
            </label>
          </div>

          <!-- Metadatos -->
          <div class="space-y-4">
            <h3 class="text-lg font-medium text-gray-900 border-b pb-2">Información del Sistema</h3>
            
            <div class="space-y-2 text-sm">
              <div class="flex items-center gap-2">
                <Shield class="w-4 h-4 text-gray-500" />
                <span class="font-medium">Código:</span>
                <span class="text-gray-600">{cliente.codigo}</span>
              </div>
              
              <div class="flex items-center gap-2">
                <Clock class="w-4 h-4 text-gray-500" />
                <span class="font-medium">Creado:</span>
                <span class="text-gray-600">{formatDateTime(cliente.created_at)}</span>
              </div>
              
              {#if cliente.updated_at}
                <div class="flex items-center gap-2">
                  <Clock class="w-4 h-4 text-gray-500" />
                  <span class="font-medium">Actualizado:</span>
                  <span class="text-gray-600">{formatDateTime(cliente.updated_at)}</span>
                </div>
              {/if}
              
              {#if cliente.deleted_at}
                <div class="flex items-center gap-2">
                  <Clock class="w-4 h-4 text-red-500" />
                  <span class="font-medium">Eliminado:</span>
                  <span class="text-red-600">{formatDateTime(cliente.deleted_at)}</span>
                </div>
              {/if}

              {#if cliente.created_by}
                <div class="flex items-center gap-2">
                  <UserCheck class="w-4 h-4 text-gray-500" />
                  <span class="font-medium">Creado por:</span>
                  <span class="text-gray-600">Usuario #{cliente.created_by}</span>
                </div>
              {/if}
              
              {#if cliente.updated_by}
                <div class="flex items-center gap-2">
                  <UserCheck class="w-4 h-4 text-gray-500" />
                  <span class="font-medium">Actualizado por:</span>
                  <span class="text-gray-600">Usuario #{cliente.updated_by}</span>
                </div>
              {/if}
            </div>
          </div>

          <!-- Propiedades Calculadas -->
          <div class="space-y-4">
            <h3 class="text-lg font-medium text-gray-900 border-b pb-2">Propiedades</h3>
            
            <div class="space-y-2">
              <div class="flex items-center justify-between">
                <span class="text-sm font-medium text-gray-700">Mayor de edad:</span>
                <span class={`text-sm px-2 py-1 rounded-full ${cliente.es_mayor_de_edad ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'}`}>
                  {cliente.es_mayor_de_edad ? 'Sí' : 'No'}
                </span>
              </div>
              
              <div class="flex items-center justify-between">
                <span class="text-sm font-medium text-gray-700">Puede solicitar crédito:</span>
                <span class={`text-sm px-2 py-1 rounded-full ${cliente.puede_solicitar_credito ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'}`}>
                  {cliente.puede_solicitar_credito ? 'Sí' : 'No'}
                </span>
              </div>
              
              <div class="flex items-center justify-between">
                <span class="text-sm font-medium text-gray-700">Bloqueado para crédito:</span>
                <span class={`text-sm px-2 py-1 rounded-full ${cliente.esta_bloqueado_para_credito ? 'bg-red-100 text-red-800' : 'bg-green-100 text-green-800'}`}>
                  {cliente.esta_bloqueado_para_credito ? 'Sí' : 'No'}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Footer -->
      <div class="flex justify-between items-center pt-6 border-t border-gray-200 mt-6">
        <div class="text-sm text-gray-500">
          {#if hasChanges}
            <span class="text-orange-600">● Hay cambios sin guardar</span>
          {:else}
            <span>No hay cambios</span>
          {/if}
        </div>
        
        <div class="flex gap-3">
          <button
            type="button"
            on:click={close}
            disabled={loading}
            class="px-4 py-2 text-gray-700 bg-gray-100 hover:bg-gray-200 rounded-md transition-colors disabled:opacity-50"
          >
            Cancelar
          </button>
          <button
            type="submit"
            disabled={loading || !hasChanges}
            class="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors disabled:opacity-50 flex items-center gap-2"
          >
            {#if loading}
              <LoadingSpinner size="sm" />
            {/if}
            Guardar Cambios
          </button>
        </div>
      </div>
    </form>
  </div>
</div>
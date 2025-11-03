<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { X, Plus, Trash2, Shield, ShieldOff } from 'lucide-svelte';
  import { proveedoresAPI, type Proveedor, type ProveedorUpdate } from '../lib/api/proveedores';
  import { notifications } from '../lib/stores/notifications';
  import { authStore } from '../lib/stores/auth';

  export let proveedor: Proveedor;

  const dispatch = createEventDispatcher();

  let loading = false;
  let activeTab = 'general';
  
  // Create a copy for editing
  let formData: ProveedorUpdate = {
    nombre_legal: proveedor.nombre_legal,
    nombre_comercial: proveedor.nombre_comercial || '',
    nit: proveedor.nit,
    tipo_persona: proveedor.tipo_persona,
    email: proveedor.email || '',
    telefono: proveedor.telefono || '',
    website: proveedor.website || '',
    categoria: proveedor.categoria,
    pais: proveedor.pais,
    departamento: proveedor.departamento || '',
    municipio: proveedor.municipio || '',
    direccion: proveedor.direccion || '',
    observaciones: proveedor.observaciones || '',
    activo: proveedor.activo,
    credito_habilitado: proveedor.credito_habilitado,
    dias_credito: proveedor.dias_credito,
    limite_credito: proveedor.limite_credito,
    termino_pago: proveedor.termino_pago,
    metodo_pago_preferido: proveedor.metodo_pago_preferido,
    contactos: [...(proveedor.contactos || [])],
    direcciones: [...(proveedor.direcciones || [])],
    bancos: [...(proveedor.bancos || [])]
  };

  // Original data for comparison
  const originalData = { ...proveedor };
  let errors: Record<string, string> = {};

  // Validation functions (similar to create modal)
  function validateRequired(field: string, value: any): boolean {
    if (!value || (typeof value === 'string' && value.trim() === '')) {
      errors[field] = 'Este campo es requerido';
      return false;
    }
    delete errors[field];
    return true;
  }

  function validateNIT(nit: string): boolean {
    if (!nit) {
      errors.nit = 'El NIT es requerido';
      return false;
    }
    if (!proveedoresAPI.validateNIT(nit)) {
      errors.nit = 'Formato de NIT inválido';
      return false;
    }
    delete errors.nit;
    return true;
  }

  function validatePhone(phone: string): boolean {
    if (phone && !proveedoresAPI.validatePhone(phone)) {
      errors.telefono = 'Formato de teléfono inválido. Debe ser: +502 1234 5678';
      return false;
    }
    delete errors.telefono;
    return true;
  }

  function validateEmail(email: string): boolean {
    if (email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      errors.email = 'Formato de email inválido';
      return false;
    }
    delete errors.email;
    return true;
  }

  function validateWebsite(website: string): boolean {
    if (website && !/^https?:\/\/.+/.test(website)) {
      errors.website = 'La URL debe comenzar con http:// o https://';
      return false;
    }
    delete errors.website;
    return true;
  }

  function validateCredit(): boolean {
    if (formData.credito_habilitado) {
      if (!formData.dias_credito || formData.dias_credito < 1 || formData.dias_credito > 120) {
        errors.dias_credito = 'Los días de crédito deben estar entre 1 y 120';
        return false;
      }
      if (!formData.limite_credito || formData.limite_credito <= 0) {
        errors.limite_credito = 'El límite de crédito debe ser mayor a 0';
        return false;
      }
      formData.termino_pago = 'credito';
    }
    delete errors.dias_credito;
    delete errors.limite_credito;
    return true;
  }

  function validateForm(): boolean {
    errors = {};
    
    let isValid = true;
    isValid = validateRequired('nombre_legal', formData.nombre_legal) && isValid;
    isValid = validateNIT(formData.nit || '') && isValid;
    isValid = validatePhone(formData.telefono || '') && isValid;
    isValid = validateEmail(formData.email || '') && isValid;
    isValid = validateWebsite(formData.website || '') && isValid;
    isValid = validateCredit() && isValid;
    
    return isValid;
  }

  // Get only changed fields
  function getChangedFields(): ProveedorUpdate {
    const changes: ProveedorUpdate = {};
    
    // Compare basic fields
    Object.keys(formData).forEach((key) => {
      const typedKey = key as keyof ProveedorUpdate;
      if (formData[typedKey] !== originalData[typedKey as keyof Proveedor]) {
        if (formData[typedKey] !== undefined) {
          (changes as any)[typedKey] = formData[typedKey];
        }
      }
    });

    return changes;
  }

  // Handle tipo_persona changes
  function handleTipoPersonaChange() {
    if (formData.tipo_persona === 'consumidor_final_excepcional') {
      formData.termino_pago = 'contado';
      formData.credito_habilitado = false;
    }
  }

  // Handle credit toggle
  function handleCreditoToggle() {
    if (!formData.credito_habilitado) {
      formData.dias_credito = undefined;
      formData.limite_credito = undefined;
      if (formData.termino_pago === 'credito') {
        formData.termino_pago = 'contado';
      }
    } else {
      formData.termino_pago = 'credito';
    }
  }

  // Quick actions
  async function toggleActivation() {
    try {
      if (proveedor.activo) {
        await proveedoresAPI.deactivate(proveedor.id);
        notifications.add({
          type: 'success',
          message: 'Proveedor desactivado exitosamente'
        });
      } else {
        await proveedoresAPI.activate(proveedor.id);
        notifications.add({
          type: 'success',
          message: 'Proveedor activado exitosamente'
        });
      }
      dispatch('updated');
    } catch (error) {
      notifications.add({
        type: 'error',
        message: 'Error al cambiar el estado del proveedor'
      });
    }
  }

  async function toggleBlocked() {
    try {
      if (proveedor.bloqueado) {
        await proveedoresAPI.unblock(proveedor.id);
        notifications.add({
          type: 'success',
          message: 'Proveedor desbloqueado exitosamente'
        });
      } else {
        await proveedoresAPI.block(proveedor.id);
        notifications.add({
          type: 'success',
          message: 'Proveedor bloqueado exitosamente'
        });
      }
      dispatch('updated');
    } catch (error) {
      notifications.add({
        type: 'error',
        message: 'Error al cambiar el estado de bloqueo'
      });
    }
  }

  // Contactos functions
  function addContacto() {
    if (!formData.contactos) formData.contactos = [];
    formData.contactos.push({
      nombre: '',
      cargo: '',
      email: '',
      telefono: '',
      whatsapp: false,
      notas: '',
      principal: formData.contactos.length === 0
    });
    formData.contactos = [...formData.contactos];
  }

  function removeContacto(index: number) {
    if (formData.contactos) {
      formData.contactos.splice(index, 1);
      formData.contactos = [...formData.contactos];
    }
  }

  function setPrincipalContacto(index: number) {
    if (formData.contactos) {
      formData.contactos.forEach((contacto, i) => {
        contacto.principal = i === index;
      });
      formData.contactos = [...formData.contactos];
    }
  }

  // Submit form
  async function handleSubmit() {
    if (!validateForm() || loading) return;

    const changes = getChangedFields();
    if (Object.keys(changes).length === 0) {
      notifications.add({
        type: 'info',
        message: 'No hay cambios que guardar'
      });
      return;
    }

    loading = true;
    try {
      await proveedoresAPI.update(proveedor.id, changes);
      dispatch('updated');
      close();
    } catch (error) {
      console.error('Error updating proveedor:', error);
      notifications.add({
        type: 'error',
        message: error instanceof Error ? error.message : 'Error al actualizar el proveedor'
      });
    } finally {
      loading = false;
    }
  }

  function close() {
    dispatch('close');
  }

  function canBlockUnblock(): boolean {
    return $authStore.user?.role === 'admin' || $authStore.user?.role === 'manager';
  }
</script>

<div class="fixed inset-0 bg-gray-500 bg-opacity-75 flex items-center justify-center p-4 z-50">
  <div class="bg-white rounded-lg shadow-xl max-w-5xl w-full max-h-[90vh] overflow-hidden flex flex-col">
    <!-- Header -->
    <div class="px-6 py-4 border-b border-gray-200 flex items-center justify-between">
      <div>
        <h3 class="text-lg font-medium text-gray-900">Editar Proveedor</h3>
        <p class="text-sm text-gray-500">{proveedor.codigo} - {proveedor.nombre_legal}</p>
      </div>
      <div class="flex items-center space-x-2">
        <!-- Quick actions -->
        <button
          on:click={toggleActivation}
          class="inline-flex items-center px-3 py-1.5 border border-transparent text-xs font-medium rounded text-white {proveedor.activo ? 'bg-red-600 hover:bg-red-700' : 'bg-green-600 hover:bg-green-700'}"
        >
          {proveedor.activo ? 'Desactivar' : 'Activar'}
        </button>
        
        {#if canBlockUnblock()}
          <button
            on:click={toggleBlocked}
            class="inline-flex items-center px-3 py-1.5 border border-transparent text-xs font-medium rounded text-white {proveedor.bloqueado ? 'bg-green-600 hover:bg-green-700' : 'bg-orange-600 hover:bg-orange-700'}"
          >
            {#if proveedor.bloqueado}
              <ShieldOff class="h-3 w-3 mr-1" />
              Desbloquear
            {:else}
              <Shield class="h-3 w-3 mr-1" />
              Bloquear
            {/if}
          </button>
        {/if}
        
        <button
          on:click={close}
          class="text-gray-400 hover:text-gray-600"
        >
          <X class="h-6 w-6" />
        </button>
      </div>
    </div>

    <!-- Status badges -->
    <div class="px-6 py-2 bg-gray-50 border-b border-gray-200">
      <div class="flex items-center space-x-2">
        <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium {proveedor.activo ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'}">
          {proveedor.activo ? 'Activo' : 'Inactivo'}
        </span>
        {#if proveedor.bloqueado}
          <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-800">
            Bloqueado
          </span>
        {/if}
        <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium {proveedor.credito_habilitado ? 'bg-blue-100 text-blue-800' : 'bg-gray-100 text-gray-800'}">
          {proveedor.credito_habilitado ? 'Con crédito' : 'Sin crédito'}
        </span>
        <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-800 capitalize">
          {proveedor.categoria}
        </span>
      </div>
    </div>

    <!-- Tabs -->
    <div class="px-6 py-2 border-b border-gray-200">
      <nav class="flex space-x-4">
        <button
          class="px-3 py-2 text-sm font-medium rounded-md {activeTab === 'general' ? 'bg-blue-100 text-blue-700' : 'text-gray-500 hover:text-gray-700'}"
          on:click={() => activeTab = 'general'}
        >
          General
        </button>
        <button
          class="px-3 py-2 text-sm font-medium rounded-md {activeTab === 'credito' ? 'bg-blue-100 text-blue-700' : 'text-gray-500 hover:text-gray-700'}"
          on:click={() => activeTab = 'credito'}
        >
          Crédito
        </button>
        <button
          class="px-3 py-2 text-sm font-medium rounded-md {activeTab === 'contactos' ? 'bg-blue-100 text-blue-700' : 'text-gray-500 hover:text-gray-700'}"
          on:click={() => activeTab = 'contactos'}
        >
          Contactos {formData.contactos?.length ? `(${formData.contactos.length})` : ''}
        </button>
      </nav>
    </div>

    <!-- Content -->
    <div class="flex-1 overflow-y-auto p-6">
      <!-- General Tab -->
      {#if activeTab === 'general'}
        <div class="space-y-6">
          <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
            <!-- Nombre Legal -->
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">
                Nombre Legal <span class="text-red-500">*</span>
              </label>
              <input
                type="text"
                bind:value={formData.nombre_legal}
                class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 {errors.nombre_legal ? 'border-red-300' : ''}"
              />
              {#if errors.nombre_legal}
                <p class="mt-1 text-sm text-red-600">{errors.nombre_legal}</p>
              {/if}
            </div>

            <!-- Nombre Comercial -->
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">
                Nombre Comercial
              </label>
              <input
                type="text"
                bind:value={formData.nombre_comercial}
                class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
              />
            </div>

            <!-- NIT -->
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">
                NIT <span class="text-red-500">*</span>
              </label>
              <input
                type="text"
                bind:value={formData.nit}
                class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 {errors.nit ? 'border-red-300' : ''}"
              />
              {#if errors.nit}
                <p class="mt-1 text-sm text-red-600">{errors.nit}</p>
              {/if}
            </div>

            <!-- Tipo de Persona -->
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">
                Tipo de Persona
              </label>
              <select
                bind:value={formData.tipo_persona}
                on:change={handleTipoPersonaChange}
                class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
              >
                <option value="individual">Individual</option>
                <option value="juridica">Jurídica</option>
                <option value="consumidor_final_excepcional">Consumidor Final Excepcional</option>
              </select>
            </div>

            <!-- Email -->
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">Email</label>
              <input
                type="email"
                bind:value={formData.email}
                class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 {errors.email ? 'border-red-300' : ''}"
              />
              {#if errors.email}
                <p class="mt-1 text-sm text-red-600">{errors.email}</p>
              {/if}
            </div>

            <!-- Teléfono -->
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">Teléfono</label>
              <input
                type="tel"
                bind:value={formData.telefono}
                class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 {errors.telefono ? 'border-red-300' : ''}"
                placeholder="+502 1234 5678"
              />
              {#if errors.telefono}
                <p class="mt-1 text-sm text-red-600">{errors.telefono}</p>
              {/if}
            </div>

            <!-- Website -->
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">Sitio Web</label>
              <input
                type="url"
                bind:value={formData.website}
                class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 {errors.website ? 'border-red-300' : ''}"
              />
              {#if errors.website}
                <p class="mt-1 text-sm text-red-600">{errors.website}</p>
              {/if}
            </div>

            <!-- Categoría -->
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">Categoría</label>
              <select
                bind:value={formData.categoria}
                class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
              >
                <option value="fabricante">Fabricante</option>
                <option value="distribuidor">Distribuidor</option>
                <option value="mayorista">Mayorista</option>
                <option value="servicios">Servicios</option>
                <option value="logistica">Logística</option>
                <option value="otro">Otro</option>
              </select>
            </div>
          </div>

          <!-- Dirección -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">Dirección</label>
            <textarea
              bind:value={formData.direccion}
              rows="3"
              class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
            ></textarea>
          </div>

          <!-- Observaciones -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">Observaciones</label>
            <textarea
              bind:value={formData.observaciones}
              rows="3"
              class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
            ></textarea>
          </div>
        </div>
      {/if}

      <!-- Crédito Tab -->
      {#if activeTab === 'credito'}
        <div class="space-y-6">
          <div class="flex items-center">
            <input
              type="checkbox"
              bind:checked={formData.credito_habilitado}
              on:change={handleCreditoToggle}
              disabled={formData.tipo_persona === 'consumidor_final_excepcional'}
              class="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
            />
            <label class="ml-2 text-sm font-medium text-gray-700">
              Habilitar Crédito
            </label>
          </div>

          {#if formData.credito_habilitado}
            <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div>
                <label class="block text-sm font-medium text-gray-700 mb-1">
                  Días de Crédito <span class="text-red-500">*</span>
                </label>
                <input
                  type="number"
                  bind:value={formData.dias_credito}
                  min="1"
                  max="120"
                  class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 {errors.dias_credito ? 'border-red-300' : ''}"
                />
                {#if errors.dias_credito}
                  <p class="mt-1 text-sm text-red-600">{errors.dias_credito}</p>
                {/if}
              </div>

              <div>
                <label class="block text-sm font-medium text-gray-700 mb-1">
                  Límite de Crédito (GTQ) <span class="text-red-500">*</span>
                </label>
                <input
                  type="number"
                  bind:value={formData.limite_credito}
                  min="0"
                  step="0.01"
                  class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 {errors.limite_credito ? 'border-red-300' : ''}"
                />
                {#if errors.limite_credito}
                  <p class="mt-1 text-sm text-red-600">{errors.limite_credito}</p>
                {/if}
              </div>
            </div>
          {/if}

          <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">Término de Pago</label>
              <select
                bind:value={formData.termino_pago}
                disabled={formData.credito_habilitado}
                class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
              >
                <option value="contado">Contado</option>
                <option value="credito">Crédito</option>
                <option value="transferencia_anticipada">Transferencia Anticipada</option>
              </select>
            </div>

            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">Método de Pago Preferido</label>
              <select
                bind:value={formData.metodo_pago_preferido}
                class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
              >
                <option value="efectivo">Efectivo</option>
                <option value="transferencia">Transferencia</option>
                <option value="tarjeta">Tarjeta</option>
                <option value="cheque">Cheque</option>
              </select>
            </div>
          </div>
        </div>
      {/if}

      <!-- Contactos Tab (simplified) -->
      {#if activeTab === 'contactos'}
        <div class="space-y-4">
          <div class="flex justify-between items-center">
            <h4 class="text-lg font-medium text-gray-900">Contactos</h4>
            <button
              type="button"
              on:click={addContacto}
              class="inline-flex items-center px-3 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700"
            >
              <Plus class="h-4 w-4 mr-2" />
              Agregar
            </button>
          </div>

          {#if formData.contactos && formData.contactos.length > 0}
            <div class="space-y-4">
              {#each formData.contactos as contacto, index}
                <div class="border border-gray-200 rounded-lg p-4">
                  <div class="flex justify-between items-start mb-4">
                    <h5 class="font-medium text-gray-900">Contacto {index + 1}</h5>
                    <button
                      type="button"
                      on:click={() => removeContacto(index)}
                      class="text-red-600 hover:text-red-900"
                    >
                      <Trash2 class="h-4 w-4" />
                    </button>
                  </div>
                  
                  <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                      <label class="block text-sm font-medium text-gray-700 mb-1">Nombre</label>
                      <input
                        type="text"
                        bind:value={contacto.nombre}
                        class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                      />
                    </div>
                    <div>
                      <label class="block text-sm font-medium text-gray-700 mb-1">Email</label>
                      <input
                        type="email"
                        bind:value={contacto.email}
                        class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                      />
                    </div>
                    <div>
                      <label class="block text-sm font-medium text-gray-700 mb-1">Teléfono</label>
                      <input
                        type="tel"
                        bind:value={contacto.telefono}
                        class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                      />
                    </div>
                    <div class="flex items-center pt-6">
                      <input
                        type="radio"
                        checked={contacto.principal}
                        on:change={() => setPrincipalContacto(index)}
                        name="principal"
                        class="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300"
                      />
                      <label class="ml-2 text-sm text-gray-700">Contacto Principal</label>
                    </div>
                  </div>
                </div>
              {/each}
            </div>
          {:else}
            <p class="text-sm text-gray-500 text-center py-4">No hay contactos</p>
          {/if}
        </div>
      {/if}
    </div>

    <!-- Footer -->
    <div class="px-6 py-4 bg-gray-50 border-t border-gray-200 flex justify-end space-x-3">
      <button
        type="button"
        on:click={close}
        class="px-4 py-2 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
      >
        Cancelar
      </button>
      <button
        type="button"
        on:click={handleSubmit}
        disabled={loading}
        class="px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed flex items-center"
      >
        {#if loading}
          <div class="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
        {/if}
        Guardar Cambios
      </button>
    </div>
  </div>
</div>